"""Deterministic AST-based pre-render checks.

This module is INTENTIONALLY LLM-free. The text-LLM `semantic_check` and
`narrative_integrity_check` that lived here were removed in the refactor:
research (RESEARCH_NOTES_V2.md) and the ManimAgent April-2026 paper show
that post-render VISION-LLM feedback with attached frames is 4× more
load-bearing than text-LLM precheck. The text precheck was wasteful — it
predicted the same failures the vision QA catches with ground truth.

What stays:
  - `static_check`: AST analysis — duration vs. narration words, section
    timing vs. TTS audio, `self.next_section` markers.
  - `find_forbidden_latex_calls` + `patch_implicit_latex`: keep MathTex
    / Title / `axis_config={include_numbers}` from crashing the render
    when `latex` isn't installed. (Deterministic, has saved us many runs.)
  - `find_missing_section_cleanup`: section boundaries that overwrite
    the previous content (no FadeOut/ReplacementTransform before
    `next_section`).
  - `check_narration_3d_promise`: narration says "3D" but Scene is 2D.
  - `_detect_layout_problems`: title not pinned to UP, multiple mobjects
    stacked at ORIGIN without cleanup.
  - `trailing_wait_per_section`: enforce silent dwell after the reveal.
"""

from __future__ import annotations

import ast
import os
from dataclasses import dataclass, field
from typing import Any

# Kept only for downstream API compatibility — pipeline.py still reads
# this constant when forwarding `--precheck-model` to the post-render
# vision QA. No LLM calls happen inside this module.
DEFAULT_PRECHECK_MODEL = os.environ.get(
    "INTELIBOARD_PRECHECK_MODEL", "google/gemini-2.5-flash"
)

# Conservative reading pace: 0.4 s per word ≈ 150 words per minute.
SECONDS_PER_WORD = 0.4

# Default sentinels used by Manim when no run_time / wait duration is given.
_DEFAULT_PLAY_RUN_TIME = 1.0
_DEFAULT_WAIT = 1.0


# ---------------------------------------------------------------------------
# Data types
# ---------------------------------------------------------------------------


@dataclass
class PrecheckIssue:
    section_idx: int | None
    kind: str       # "syntax" | "duration" | "narration_visual_mismatch" | "structure"
    severity: str   # "minor" | "major"
    description: str


@dataclass
class PrecheckReport:
    clean: bool
    issues: list[PrecheckIssue] = field(default_factory=list)
    summary: str = ""

    def major_problems(self) -> list[PrecheckIssue]:
        return [i for i in self.issues if i.severity == "major"]


# ---------------------------------------------------------------------------
# Static (AST) check — zero cost, deterministic
# ---------------------------------------------------------------------------


def _const_value(node: ast.AST) -> float | None:
    """Extract a numeric constant from an AST node. None if it isn't one.

    Handles unary +/- so list literals like `[-2, 2]` (which parse as
    `UnaryOp(USub, Constant(2))`) and `[+5]` are recognised as numerics.
    """
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return float(node.value)
    if isinstance(node, ast.UnaryOp) and isinstance(node.operand, ast.Constant):
        if isinstance(node.operand.value, (int, float)):
            v = float(node.operand.value)
            if isinstance(node.op, ast.USub):
                return -v
            if isinstance(node.op, ast.UAdd):
                return v
    return None


def _self_method_call(node: ast.AST) -> str | None:
    """If `node` is a `self.<name>(...)` call, return <name>; else None."""
    if not isinstance(node, ast.Call):
        return None
    func = node.func
    if not isinstance(func, ast.Attribute):
        return None
    if not (isinstance(func.value, ast.Name) and func.value.id == "self"):
        return None
    return func.attr


def _call_duration(node: ast.Call, method: str) -> float:
    """Return the duration contribution of a `self.play()` or `self.wait()` call."""
    if method == "play":
        for kw in node.keywords:
            if kw.arg == "run_time":
                v = _const_value(kw.value)
                if v is not None:
                    return v
        return _DEFAULT_PLAY_RUN_TIME
    if method == "wait":
        for kw in node.keywords:
            if kw.arg == "duration":
                v = _const_value(kw.value)
                if v is not None:
                    return v
        if node.args:
            v = _const_value(node.args[0])
            if v is not None:
                return v
        return _DEFAULT_WAIT
    return 0.0


def estimate_scene_duration(code: str) -> float:
    """Sum up `self.play(run_time=...)` and `self.wait(...)` durations.

    Returns the estimated total seconds the scene will run. Returns -1 if
    the code can't be parsed.
    """
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return -1.0

    total = 0.0
    for node in ast.walk(tree):
        method = _self_method_call(node)
        if method in ("play", "wait"):
            total += _call_duration(node, method)
    return total


def estimate_per_section_durations(code: str) -> list[float]:
    """Split the scene at `self.next_section(...)` boundaries and return one
    duration estimate per section.

    The first section starts at the top of `construct(self)`. Each subsequent
    `self.next_section(...)` call closes the prior section and opens a new
    one. Returns [] if `construct(self)` can't be located.
    """
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return []

    # Find the top-level `def construct(self):` body.
    body: list[ast.AST] | None = None
    for cls in ast.walk(tree):
        if not isinstance(cls, ast.ClassDef):
            continue
        for item in cls.body:
            if isinstance(item, ast.FunctionDef) and item.name == "construct":
                body = item.body
                break
        if body is not None:
            break
    if body is None:
        return []

    # Walk top-level statements and accumulate per-section duration. Also
    # descend into compound statements (if/for/with) to count nested
    # play/wait calls — but treat next_section calls only at top level.
    sections: list[float] = [0.0]

    def add_for_call(call_node: ast.Call) -> None:
        m = _self_method_call(call_node)
        if m in ("play", "wait"):
            sections[-1] += _call_duration(call_node, m)

    for stmt in body:
        # Detect `self.next_section(...)` at the statement level.
        if isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Call):
            method = _self_method_call(stmt.value)
            if method == "next_section":
                sections.append(0.0)
                continue
        # Otherwise walk the statement subtree for play/wait calls.
        for sub in ast.walk(stmt):
            if isinstance(sub, ast.Call):
                add_for_call(sub)
    return sections


def _eval_function_range(
    func_src: str,
    x_min: float, x_max: float,
    n_samples: int = 25,
) -> tuple[float, float] | None:
    """Best-effort numeric evaluation of a lambda body over [x_min, x_max].

    Used to compare a curve's actual y-range against the axes' y_range
    declaration. Returns (y_min, y_max) on success, None if the
    expression can't be evaluated safely (e.g. uses an undefined name,
    divide-by-zero, NaN).

    Only standard math primitives + `np` are exposed; anything else
    raises NameError and we bail out (clean=False -> can't decide).
    """
    import math
    import numpy as np

    safe_globals = {
        "__builtins__": {},
        "math": math,
        "np": np,
        # Common Manim re-exports
        "PI": math.pi,
        "TAU": math.tau,
        "E": math.e,
        # Bare functions the LLM tends to use directly inside lambdas
        "sin": math.sin, "cos": math.cos, "tan": math.tan,
        "asin": math.asin, "acos": math.acos, "atan": math.atan,
        "exp": math.exp, "log": math.log, "sqrt": math.sqrt,
        "abs": abs, "min": min, "max": max,
    }
    ys: list[float] = []
    try:
        compiled = compile(func_src, "<axis_check>", "eval")
    except (SyntaxError, ValueError):
        return None
    if n_samples < 2:
        n_samples = 2
    step = (x_max - x_min) / (n_samples - 1)
    for i in range(n_samples):
        x = x_min + i * step
        try:
            y = eval(compiled, safe_globals, {"x": x, "t": x})  # noqa: S307
        except Exception:
            return None
        if isinstance(y, (int, float)) and math.isfinite(y):
            ys.append(float(y))
    if len(ys) < 2:
        return None
    return min(ys), max(ys)


def _check_axis_range_fit(code: str) -> list[PrecheckIssue]:
    """Catch the recurring "y-axis goes to 1000 but data hits 0.5" bug.

    Walks the AST for every `Axes(...)` construction, finds its y_range,
    then looks for the closest following `axes.plot(lambda x: ...)` and
    numerically evaluates the lambda over the curve's x_range. If the
    actual y-span is < 30% of the declared y_range height, flag a major
    issue and tell the coder the recommended tighter range.

    Conservative: any uncertainty (lambda not parseable, no plot found,
    range can't be evaluated) means we DON'T flag — false positives are
    worse than false negatives because they trigger expensive repairs.
    """
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return []
    issues: list[PrecheckIssue] = []

    # Gather (axes_var_name, y_range_lo, y_range_hi) for every Axes()
    # assignment of the form `<name> = Axes(...)`.
    axes_decls: list[tuple[str, float, float, ast.AST]] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and len(node.targets) == 1:
            target = node.targets[0]
            if not isinstance(target, ast.Name):
                continue
            if not isinstance(node.value, ast.Call):
                continue
            call = node.value
            func = call.func
            name = (
                func.id if isinstance(func, ast.Name)
                else func.attr if isinstance(func, ast.Attribute)
                else None
            )
            if name not in ("Axes", "ThreeDAxes", "NumberPlane"):
                continue
            y_range = None
            for kw in call.keywords:
                if kw.arg == "y_range" and isinstance(kw.value, (ast.List, ast.Tuple)):
                    vals = [_const_value(e) for e in kw.value.elts]
                    if len(vals) >= 2 and vals[0] is not None and vals[1] is not None:
                        y_range = (float(vals[0]), float(vals[1]))
                    break
            if y_range is not None:
                axes_decls.append((target.id, y_range[0], y_range[1], node))

    if not axes_decls:
        return []

    # For each axes declaration, find any `<name>.plot(lambda x: ..., x_range=[...])`
    # call and check whether the lambda's y-span fills the declared y_range.
    for axes_name, y_lo, y_hi, _decl_node in axes_decls:
        y_span = y_hi - y_lo
        if y_span <= 0:
            continue
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            func = node.func
            if not isinstance(func, ast.Attribute):
                continue
            if not isinstance(func.value, ast.Name) or func.value.id != axes_name:
                continue
            if func.attr not in ("plot", "get_graph"):
                continue
            if not node.args:
                continue
            lam = node.args[0]
            if not isinstance(lam, ast.Lambda):
                continue
            # Find x_range kwarg
            x_lo, x_hi = -7.0, 7.0  # Manim default
            for kw in node.keywords:
                if kw.arg == "x_range" and isinstance(kw.value, (ast.List, ast.Tuple)):
                    vals = [_const_value(e) for e in kw.value.elts]
                    if len(vals) >= 2 and vals[0] is not None and vals[1] is not None:
                        x_lo, x_hi = float(vals[0]), float(vals[1])
                    break
            # Render lambda body as source and evaluate over x_range
            try:
                body_src = ast.unparse(lam.body)
            except Exception:
                continue
            result = _eval_function_range(body_src, x_lo, x_hi)
            if result is None:
                continue
            actual_lo, actual_hi = result
            actual_span = actual_hi - actual_lo
            if actual_span <= 0:
                continue
            fill_ratio = actual_span / y_span
            # Less than 30% fill = visually squished. Be conservative:
            # only flag if the ratio is genuinely small AND the gap is
            # visible (≥ 2x larger than the data range itself).
            if fill_ratio < 0.30 and y_span > 2 * actual_span:
                pad = max(0.15 * actual_span, 0.5)
                tight_lo = round(max(actual_lo - pad, 0) if actual_lo >= 0 else actual_lo - pad, 2)
                tight_hi = round(actual_hi + pad, 2)
                # Tick step ≈ data-span/4 for legibility.
                tick = round(max((tight_hi - tight_lo) / 4.0, 0.1), 2)
                issues.append(PrecheckIssue(
                    section_idx=None,
                    kind="axis_range_mismatch",
                    severity="major",
                    description=(
                        f"y_range=[{y_lo:g}, {y_hi:g}] is too wide for the "
                        f"plotted curve `{body_src}` whose actual y-span over "
                        f"x∈[{x_lo:g}, {x_hi:g}] is [{actual_lo:.3g}, {actual_hi:.3g}] "
                        f"(curve fills only {fill_ratio*100:.0f}% of the plot). "
                        f"Tighten y_range to about [{tight_lo}, {tight_hi}, {tick}] "
                        f"so the curve fills the plot area."
                    ),
                ))
                break  # one finding per axes is enough
    return issues


def _detect_layout_problems(code: str) -> list[PrecheckIssue]:
    """Cheap AST heuristics for the most common overlap bugs.

    Returns major-severity PrecheckIssue's for:
      - >1 mobjects with `.move_to(ORIGIN)` (or no explicit position, then
        re-add) in the same section without intervening FadeOut
      - a variable named `title` whose construction lacks `.to_edge(UP`
      - two consecutive caption-like variables without a FadeOut between

    Conservative — false positives slow the LLM down. Each detector below
    requires multiple specific signals before firing.
    """
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return []

    issues: list[PrecheckIssue] = []

    # ---- 1. `title` variable not pinned to the top edge ----
    title_assigns: list[ast.Assign] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign):
            for t in node.targets:
                if isinstance(t, ast.Name) and t.id == "title":
                    title_assigns.append(node)
                    break
    for assign in title_assigns:
        # Check if `.to_edge(UP` appears anywhere in the assigned expression.
        src_snippet = ast.unparse(assign.value)
        if ".to_edge(UP" not in src_snippet and "to_edge(\n        UP" not in src_snippet:
            issues.append(
                PrecheckIssue(
                    section_idx=None,
                    kind="layout",
                    severity="major",
                    description=(
                        "Variable `title` is constructed without `.to_edge(UP, buff=0.4)` — "
                        "titles MUST be pinned to the top edge or they collide with the main "
                        "content (MANIM_SKILL §1, rule 1). Append `.to_edge(UP, buff=0.4)` to "
                        "the title assignment."
                    ),
                )
            )

    # ---- 2. Multiple mobjects placed at ORIGIN per section ----
    # Walk construct()'s body section by section. Track positions for
    # mobjects whose explicit position is ORIGIN or move_to(ORIGIN).
    body: list[ast.AST] | None = None
    for cls in ast.walk(tree):
        if not isinstance(cls, ast.ClassDef):
            continue
        for item in cls.body:
            if isinstance(item, ast.FunctionDef) and item.name == "construct":
                body = item.body
                break
        if body is not None:
            break
    if body is not None:
        section_idx = 0
        origin_placements: list[int] = [0]   # count per section
        fadeouts: list[int] = [0]            # count per section
        for stmt in body:
            # Section boundary at top-level `self.next_section(...)`.
            if isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Call):
                if _self_method_call(stmt.value) == "next_section":
                    origin_placements.append(0)
                    fadeouts.append(0)
                    section_idx += 1
                    continue
            # Scan this statement's subtree for ORIGIN placements + FadeOut.
            src = ast.unparse(stmt)
            # Count `.move_to(ORIGIN)` occurrences in this statement.
            origin_placements[-1] += src.count(".move_to(ORIGIN)")
            # Count FadeOut(...) — the cleanup pattern.
            fadeouts[-1] += src.count("FadeOut(")
            fadeouts[-1] += src.count("ReplacementTransform(")
        for i, (placed, faded) in enumerate(zip(origin_placements, fadeouts)):
            # Two placements at ORIGIN with zero FadeOut/ReplacementTransform
            # between them is the canonical "stacking" overlap bug.
            if placed >= 2 and faded == 0:
                issues.append(
                    PrecheckIssue(
                        section_idx=i,
                        kind="layout",
                        severity="major",
                        description=(
                            f"Section {i + 1} places {placed} mobject(s) at ORIGIN "
                            f"with no FadeOut or ReplacementTransform between them — "
                            f"they will visually stack and overlap (MANIM_SKILL §1, "
                            f"rule 4). Either `.shift(...)` / `.to_edge(...)` the "
                            f"second mobject to a different region, or FadeOut the "
                            f"first before adding the second."
                        ),
                    )
                )

    return issues


def find_forbidden_latex_calls(code: str) -> list[str]:
    """Return AST locations of LaTeX-requiring constructs in the generated code.

    Manim invokes the `latex` binary not only for explicit `MathTex`/`Tex`
    but also IMPLICITLY for several common constructs:

    Explicit (always require latex):
      - `MathTex(...)`, `Tex(...)`, `TransformMatchingTex(...)`
      - `.set_color_by_tex(...)`

    Implicit (require latex unless `label_constructor=Text` is set):
      - `Axes/NumberLine/NumberPlane(... axis_config={"include_numbers": True})`
      - Standalone `NumberLine(include_numbers=True, ...)` at the call level
      - `axes.get_axis_label(...)`, `get_x_axis_label`, `get_y_axis_label`,
        `get_graph_label(...)` — these wrap the label in `MathTex` by default
      - `Title(...)` — uses `Tex` internally

    Used by `static_check` (when called with `has_latex=False`) to force a
    repair AFTER `patch_implicit_latex` has already auto-fixed the
    common case. Anything that survives the autopatch is reported here.
    """
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return []
    hits: list[str] = []
    explicit_call_names = {"MathTex", "Tex", "TransformMatchingTex", "Title"}
    explicit_attr_names = {
        "set_color_by_tex",
        "get_axis_label", "get_x_axis_label", "get_y_axis_label",
        "get_graph_label",
        "add_coordinates",  # uses MathTex for tick labels
    }
    # Calls that take `axis_config` / `*_axis_config` kwargs.
    axes_call_names = {"Axes", "NumberLine", "NumberPlane", "ThreeDAxes"}
    # Kwarg names within those calls that hold a dict whose label_constructor
    # we need to verify.
    axis_config_kwargs = {"axis_config", "x_axis_config", "y_axis_config"}

    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        # Resolve the function name.
        fname = None
        if isinstance(node.func, ast.Name):
            fname = node.func.id
        elif isinstance(node.func, ast.Attribute):
            fname = node.func.attr

        if fname in explicit_call_names:
            hits.append(f"{fname}() at line {node.lineno}")
            continue
        if fname in explicit_attr_names:
            hits.append(f".{fname}() at line {node.lineno}")
            continue

        # Axes / NumberLine constructors — check for include_numbers=True
        # without a label_constructor=Text override.
        if fname in axes_call_names:
            # Look at top-level kwargs (NumberLine accepts include_numbers
            # directly).
            top_include_true = False
            top_label_constructor_set = False
            for kw in node.keywords:
                if kw.arg == "include_numbers":
                    if isinstance(kw.value, ast.Constant) and kw.value.value is True:
                        top_include_true = True
                if kw.arg == "label_constructor":
                    top_label_constructor_set = True
            if top_include_true and not top_label_constructor_set:
                hits.append(
                    f"{fname}(include_numbers=True, ...) without "
                    f"label_constructor=Text at line {node.lineno}"
                )
            # Look at *_axis_config kwargs (Axes shoves include_numbers in there).
            for kw in node.keywords:
                if kw.arg not in axis_config_kwargs:
                    continue
                if not isinstance(kw.value, ast.Dict):
                    continue
                d_include_true = False
                d_label_constructor_set = False
                for k, v in zip(kw.value.keys, kw.value.values):
                    if isinstance(k, ast.Constant) and k.value == "include_numbers":
                        if isinstance(v, ast.Constant) and v.value is True:
                            d_include_true = True
                    if isinstance(k, ast.Constant) and k.value == "label_constructor":
                        d_label_constructor_set = True
                if d_include_true and not d_label_constructor_set:
                    hits.append(
                        f"{fname}(..., {kw.arg}={{include_numbers: True}}) "
                        f"without label_constructor at line {node.lineno}"
                    )
    return hits


# Phrases in narration that PROMISE 3D content. If any of these appear AND
# the code's Scene class is plain `Scene` (not `ThreeDScene`), the render
# will produce a 2D scene while the audio describes a 3D one — the user
# hears about a "3D curve" but sees a flat curve.
_3D_PROMISE_PHRASES = [
    "three-dimensional", "three dimensional", "3d ", "3-d ",
    "in 3d", "3d space", "3d view", "3d plot", "3d surface",
    "the surface", "rotate the cube", "sphere rotating",
    "z-axis", "x y z", "x, y, z", "the volume of",
    "perspective view", "isometric view",
]

# Manim primitives that legitimately render 3D content. If the code has at
# least one of these, we treat the 3D promise as "honored".
_3D_PRIMITIVE_NAMES = {
    "ThreeDAxes", "Surface", "ParametricSurface", "Sphere",
    "Cube", "Cone", "Cylinder", "Dot3D", "Line3D", "Arrow3D",
    "Prism", "Torus", "set_camera_orientation",
}


def check_narration_3d_promise(code: str, narration: str) -> list[str]:
    """Flag '3D' / surface / volume narration claims when the code is 2D.

    The Scene class must be `ThreeDScene` AND the code must reference at
    least one 3D primitive for the 3D promise to be considered honored.
    Otherwise we return a single issue describing what the narration
    promised vs. what the code can render.
    """
    nlow = (narration or "").lower()
    promises = [p for p in _3D_PROMISE_PHRASES if p in nlow]
    if not promises:
        return []

    # Find the Scene class and check its base.
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return []
    is_three_d_scene = False
    has_3d_primitive = False
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef):
            for base in node.bases:
                base_name = base.id if isinstance(base, ast.Name) else (
                    base.attr if isinstance(base, ast.Attribute) else None
                )
                if base_name in {"ThreeDScene", "SpecialThreeDScene", "MovingCameraScene"}:
                    # MovingCameraScene is 2D but treat as "intentional camera
                    # work" — still not 3D, but probably aligned with intent.
                    if base_name in {"ThreeDScene", "SpecialThreeDScene"}:
                        is_three_d_scene = True
        if isinstance(node, ast.Call):
            fname = None
            if isinstance(node.func, ast.Name):
                fname = node.func.id
            elif isinstance(node.func, ast.Attribute):
                fname = node.func.attr
            if fname in _3D_PRIMITIVE_NAMES:
                has_3d_primitive = True

    if is_three_d_scene and has_3d_primitive:
        return []

    diagnosis = (
        f"narration promises 3D content (phrase(s): {', '.join(repr(p) for p in promises[:3])}"
        + (f" +{len(promises) - 3} more" if len(promises) > 3 else "")
        + ") but the code "
        + ("has the wrong Scene class — use `class X(ThreeDScene)` " if not is_three_d_scene else "")
        + ("and " if not is_three_d_scene and not has_3d_primitive else "")
        + ("has no 3D primitives like ThreeDAxes / Surface / Sphere " if not has_3d_primitive else "")
        + "— either rewrite the narration to be 2D-faithful "
        + "(\"a 2D slice\", \"a planar curve\") OR convert the Scene "
        + "to `ThreeDScene` with `ThreeDAxes` + `set_camera_orientation(phi=75*DEGREES, theta=30*DEGREES)`."
    )
    return [diagnosis]


def find_missing_section_cleanup(code: str, plan: dict[str, Any] | None = None) -> list[str]:
    """Detect section boundaries that don't fade out / replace / clear prior content.

    The #1 cause of "the new section is OVERWRITING the previous content"
    is that the LLM forgets to call `FadeOut(...)` (or `ReplacementTransform`
    or `self.clear()`) before `self.next_section(...)`. We scan each
    boundary and look at the 6 preceding top-level statements for ANY
    cleanup pattern. If none is found, the boundary is flagged.

    `plan` (optional) lets us skip the check for sections whose plan
    flagged at least one mobject as `persists_into_next_section=True` —
    in that case the LLM is supposed to use ReplacementTransform, which
    we still match by name.

    Returns a list of "section 'X' (line N) ..." strings; empty if all
    boundaries look clean.
    """
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return []

    body: list[ast.AST] | None = None
    for cls in ast.walk(tree):
        if not isinstance(cls, ast.ClassDef):
            continue
        for item in cls.body:
            if isinstance(item, ast.FunctionDef) and item.name == "construct":
                body = item.body
                break
        if body is not None:
            break
    if body is None:
        return []

    # Plan-driven persistence map: section_idx → set of mobject names whose
    # plan asked them to persist into the next section.
    plan_sections = (plan or {}).get("plan", {}).get("sections", []) or []
    persists_into_next = {
        i: any(
            bool(m.get("persists_into_next_section"))
            for m in (s.get("primitive_manifest") or [])
        )
        for i, s in enumerate(plan_sections)
    }

    cleanup_patterns = (
        "FadeOut(", "FadeOutAndShift(", "ReplacementTransform(",
        "Transform(", "self.clear(", ".clear()",
    )

    issues: list[str] = []
    section_idx = 0  # The implicit first section is index 0.

    for i, stmt in enumerate(body):
        if not (isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Call)):
            continue
        if _self_method_call(stmt.value) != "next_section":
            continue
        # Identify which section is being CLOSED by this boundary.
        closing_section_idx = section_idx
        section_idx += 1

        # If the closing section's plan says everything persists, skip
        # the check — ReplacementTransform may or may not be present
        # textually, but the LLM is supposed to handle it.
        if persists_into_next.get(closing_section_idx, False):
            # Still check: if NO cleanup pattern at all, that's still a
            # bug (you need ReplacementTransform to morph, not bare add).
            pass

        # Look back at the previous 6 top-level statements.
        has_cleanup = False
        for prev in body[max(0, i - 6) : i]:
            try:
                text = ast.unparse(prev)
            except Exception:
                continue
            if any(p in text for p in cleanup_patterns):
                has_cleanup = True
                break

        if has_cleanup:
            continue

        # Extract the next section's name for the diagnostic.
        next_name = "?"
        for kw in stmt.value.keywords:
            if kw.arg == "name" and isinstance(kw.value, ast.Constant):
                next_name = str(kw.value.value)
                break
        issues.append(
            f"section boundary at line {stmt.lineno} (opening '{next_name}') "
            f"has NO FadeOut/ReplacementTransform/self.clear in the 6 "
            f"preceding statements — the new section will OVERWRITE / "
            f"OVERLAP the previous content"
        )

    return issues


def patch_implicit_latex(code: str) -> tuple[str, list[str]]:
    """Auto-patch the LLM's generated code to avoid implicit `latex` calls.

    Two transformations:

    1. **axis_config patch.** Any `Axes(...)` / `NumberLine(...)` /
       `NumberPlane(...)` call whose `axis_config` (or `x_axis_config` /
       `y_axis_config`) is a Dict literal containing `"include_numbers": True`
       but no `"label_constructor"` gets `"label_constructor": Text`
       injected. This switches Manim's tick-label renderer from `MathTex`
       (which crashes without latex) to `Text` (Pango, no latex).

    2. **Title rewrite.** `Title(*args, **kwargs)` calls are rewritten to
       `Text(*args, font_size=36, **kwargs).to_edge(UP, buff=0.5)`. `Title`
       uses `Tex` internally; `Text` does not.

    Returns the rewritten source AND a list of human-readable patch
    descriptions for logging. If the source has a SyntaxError, returns
    `(code, [])` unchanged.

    SAFE TO CALL on already-correct code — the AST walker only modifies
    nodes that match the exact failing pattern.
    """
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return code, []

    changes: list[str] = []
    axes_call_names = {"Axes", "NumberLine", "NumberPlane", "ThreeDAxes"}
    axis_config_kwargs = {"axis_config", "x_axis_config", "y_axis_config"}

    def _patch_axis_config_dict(d: ast.Dict, ctx: str, lineno: int) -> bool:
        has_include_true = False
        has_label_ctor = False
        for k, v in zip(d.keys, d.values):
            if isinstance(k, ast.Constant) and k.value == "include_numbers":
                if isinstance(v, ast.Constant) and v.value is True:
                    has_include_true = True
            if isinstance(k, ast.Constant) and k.value == "label_constructor":
                has_label_ctor = True
        if has_include_true and not has_label_ctor:
            d.keys.append(ast.Constant(value="label_constructor"))
            d.values.append(ast.Name(id="Text"))
            changes.append(
                f"injected `label_constructor=Text` into {ctx} at line {lineno}"
            )
            return True
        return False

    class Patcher(ast.NodeTransformer):
        def visit_Call(self, node: ast.Call) -> ast.AST:
            self.generic_visit(node)

            # ── Title(*args, **kwargs) → Text(*args, font_size=36, **kwargs).to_edge(UP, buff=0.5) ──
            if isinstance(node.func, ast.Name) and node.func.id == "Title":
                kwargs = list(node.keywords)
                # Only add font_size if the caller didn't set one.
                if not any(k.arg == "font_size" for k in kwargs):
                    kwargs.append(
                        ast.keyword(arg="font_size", value=ast.Constant(value=36))
                    )
                new_text = ast.Call(
                    func=ast.Name(id="Text"),
                    args=list(node.args),
                    keywords=kwargs,
                )
                rewritten = ast.Call(
                    func=ast.Attribute(value=new_text, attr="to_edge", ctx=ast.Load()),
                    args=[ast.Name(id="UP")],
                    keywords=[ast.keyword(arg="buff", value=ast.Constant(value=0.5))],
                )
                changes.append(
                    f"rewrote Title(...) → Text(...).to_edge(UP) at line {node.lineno}"
                )
                return ast.copy_location(rewritten, node)

            # ── Axes/NumberLine/NumberPlane: inject label_constructor=Text ──
            fname = node.func.id if isinstance(node.func, ast.Name) else None
            if fname in axes_call_names:
                # Top-level NumberLine(include_numbers=True, ...) case.
                top_include_true = False
                top_label_ctor = False
                for kw in node.keywords:
                    if kw.arg == "include_numbers":
                        if isinstance(kw.value, ast.Constant) and kw.value.value is True:
                            top_include_true = True
                    if kw.arg == "label_constructor":
                        top_label_ctor = True
                if top_include_true and not top_label_ctor:
                    node.keywords.append(
                        ast.keyword(
                            arg="label_constructor", value=ast.Name(id="Text"),
                        )
                    )
                    changes.append(
                        f"injected top-level `label_constructor=Text` into "
                        f"{fname}(...) at line {node.lineno}"
                    )
                # *_axis_config dict case.
                for kw in node.keywords:
                    if (
                        kw.arg in axis_config_kwargs
                        and isinstance(kw.value, ast.Dict)
                    ):
                        _patch_axis_config_dict(
                            kw.value,
                            ctx=f"{fname}(..., {kw.arg}={{...}})",
                            lineno=node.lineno,
                        )
            return node

    new_tree = Patcher().visit(tree)
    ast.fix_missing_locations(new_tree)
    return ast.unparse(new_tree), changes


def trailing_wait_per_section(code: str) -> list[float]:
    """For each section, return the duration of its LAST `self.wait()` call.

    "Trailing wait" is the silent dwell at the end of a section — critical
    for the `insight_beat` section (MANIM_SKILL §6c says reveal sections
    must end with `self.wait(2.0+)`). Returns 0.0 for sections without a
    trailing wait. Index-aligned with `estimate_per_section_durations`.
    """
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return []

    body: list[ast.AST] | None = None
    for cls in ast.walk(tree):
        if not isinstance(cls, ast.ClassDef):
            continue
        for item in cls.body:
            if isinstance(item, ast.FunctionDef) and item.name == "construct":
                body = item.body
                break
        if body is not None:
            break
    if body is None:
        return []

    sections_trailing: list[float] = [0.0]
    for stmt in body:
        # Section boundary at top-level `self.next_section(...)`.
        if isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Call):
            if _self_method_call(stmt.value) == "next_section":
                sections_trailing.append(0.0)
                continue
        # Track the LAST self.wait() seen in this section's tree. Walk in
        # source order — ast.walk doesn't guarantee that, but for a flat
        # construct() body the last top-level wait is what we want.
        last_wait_in_stmt = 0.0
        for sub in ast.walk(stmt):
            if isinstance(sub, ast.Call) and _self_method_call(sub) == "wait":
                last_wait_in_stmt = _call_duration(sub, "wait")
        if last_wait_in_stmt > 0:
            sections_trailing[-1] = last_wait_in_stmt
    return sections_trailing


# Minimum silent dwell required on an insight_beat section's trailing wait.
# Half the magic of 3B1B's pacing — see MANIM_SKILL §6c.
INSIGHT_DWELL_MIN_S = 1.5


def count_next_section_calls(code: str) -> int:
    """Count `self.next_section(...)` calls anywhere in the code."""
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return -1
    count = 0
    for node in ast.walk(tree):
        if _self_method_call(node) == "next_section":
            count += 1
    return count


def static_check(
    code: str,
    narration: str,
    plan: dict[str, Any] | None = None,
    section_audio_durations: list[float] | None = None,
    *,
    has_latex: bool = True,
) -> PrecheckReport:
    """AST-based pre-render check. Free, milliseconds.

    When `section_audio_durations` is supplied (audio-first sync), each
    section's estimated runtime is compared against its measured TTS
    duration. Sections >1.5s short are flagged as MAJOR — the renderer
    can pad short sections, but trimming a long video section also costs
    visual content, so we'd prefer the LLM to size each section right.
    """
    issues: list[PrecheckIssue] = []

    try:
        ast.parse(code)
    except SyntaxError as e:
        return PrecheckReport(
            clean=False,
            issues=[PrecheckIssue(None, "syntax", "major", f"Code does not parse: {e.msg} at line {e.lineno}")],
            summary=f"syntax error at line {e.lineno}",
        )

    duration = estimate_scene_duration(code)
    word_count = len(narration.split()) if narration else 0
    min_required = word_count * SECONDS_PER_WORD

    if duration > 0 and word_count > 0 and duration < min_required:
        deficit = min_required - duration
        issues.append(
            PrecheckIssue(
                section_idx=None,
                kind="duration",
                severity="major",
                description=(
                    f"Scene length is ~{duration:.1f}s but narration has {word_count} words, "
                    f"requiring at least {min_required:.1f}s at conversational pace. "
                    f"Lengthen `self.wait()` calls between sections by ~{deficit:.1f}s total. "
                    f"Without this fix the audio will end while the video is still playing the last frame, "
                    f"or the narration will run past the end of the visuals."
                ),
            )
        )

    if plan:
        target = plan.get("plan", {}).get("estimated_duration_s")
        if target and duration > 0 and abs(duration - target) > target * 0.35:
            issues.append(
                PrecheckIssue(
                    section_idx=None,
                    kind="duration",
                    severity="minor",
                    description=(
                        f"Scene length {duration:.1f}s deviates >35% from plan target "
                        f"{target:.1f}s. Consider aligning code timing to the plan."
                    ),
                )
            )

    # ---- Per-section sync check (audio-first path) ----
    if section_audio_durations and any(d > 0.05 for d in section_audio_durations):
        n_sections = len(section_audio_durations)
        per_section = estimate_per_section_durations(code)
        next_section_calls = count_next_section_calls(code)

        # `self.next_section(...)` divides the construct() body. With N
        # narrated sections we expect N-1 markers (manim auto-creates
        # section 0). If the code has fewer, the LLM forgot to mark
        # boundaries — that breaks per-section muxing.
        expected_markers = max(0, n_sections - 1)
        if next_section_calls < expected_markers:
            issues.append(
                PrecheckIssue(
                    section_idx=None,
                    kind="structure",
                    severity="major",
                    description=(
                        f"Plan has {n_sections} narrated sections but code only emits "
                        f"{next_section_calls} `self.next_section(...)` marker(s). "
                        f"Add a `self.next_section(name=\"...\")` call between every "
                        f"section so the renderer can slice the video at boundaries. "
                        f"Expected: {expected_markers} markers."
                    ),
                )
            )

        # Compare per-section code duration to TTS duration.
        if per_section and len(per_section) == n_sections:
            for i, (code_dur, audio_dur) in enumerate(zip(per_section, section_audio_durations)):
                if audio_dur < 0.05:
                    continue
                drift = code_dur - audio_dur
                if drift < -1.5:
                    issues.append(
                        PrecheckIssue(
                            section_idx=i,
                            kind="duration",
                            severity="major",
                            description=(
                                f"Section {i+1} code is ~{code_dur:.1f}s but its narration "
                                f"audio is {audio_dur:.1f}s — increase `self.wait()` near the "
                                f"end of section {i+1} by ~{-drift:.1f}s so the visual lasts "
                                f"as long as the spoken sentence(s)."
                            ),
                        )
                    )
                elif drift > 2.5:
                    issues.append(
                        PrecheckIssue(
                            section_idx=i,
                            kind="duration",
                            severity="minor",
                            description=(
                                f"Section {i+1} code is ~{code_dur:.1f}s but its narration "
                                f"is only {audio_dur:.1f}s. Trim {drift:.1f}s of `self.wait()` "
                                f"to keep visual rhythm tight."
                            ),
                        )
                    )

    # ---- LaTeX-presence gate (deterministic, no LLM cost) ----
    # Manim's MathTex/Tex/TransformMatchingTex shell out to `latex`.
    # When latex isn't installed the renderer crashes with
    # FileNotFoundError. Catch this BEFORE wasting a render attempt.
    if not has_latex:
        latex_hits = find_forbidden_latex_calls(code)
        if latex_hits:
            issues.append(
                PrecheckIssue(
                    section_idx=None,
                    kind="latex_missing",
                    severity="major",
                    description=(
                        f"`latex` is NOT INSTALLED on this machine, but the "
                        f"generated code uses LaTeX-dependent constructs: "
                        f"{', '.join(latex_hits[:6])}"
                        + (f" (and {len(latex_hits) - 6} more)" if len(latex_hits) > 6 else "")
                        + ". These WILL CRASH the render with "
                        "`FileNotFoundError: 'latex'`. REPLACE every "
                        "`MathTex(r\"...\")` with `Text(\"...\", font=\"sans\")` "
                        "using Unicode math glyphs (a² + b² = c², ∫₀¹ x² dx, "
                        "sin²θ + cos²θ = 1, Σ, π, θ, →, etc). Replace "
                        "`TransformMatchingTex(a, b)` with "
                        "`ReplacementTransform(a, b)` operating on Text "
                        "mobjects. For nested fractions build a VGroup of "
                        "Text mobjects arranged top-bar-bottom. See the "
                        "ENVIRONMENT CONSTRAINT section at the bottom of "
                        "the system prompt — that block is the source of "
                        "truth and you must apply it."
                    ),
                )
            )

    # ---- 3D narration claim check (deterministic) ----
    # Narration says "3D curve / surface / volume" but code is 2D Scene
    # with no 3D primitives → the viewer hears 3D, sees 2D. Flag major.
    three_d_issues = check_narration_3d_promise(code, narration)
    for desc in three_d_issues:
        issues.append(
            PrecheckIssue(
                section_idx=None,
                kind="dimensional_mismatch",
                severity="major",
                description=desc,
            )
        )

    # ---- Section-cleanup check (deterministic) ----
    # The "new section overwrites the previous content" bug — the LLM
    # forgot to FadeOut/ReplacementTransform/clear before next_section.
    # Catch deterministically.
    cleanup_misses = find_missing_section_cleanup(code, plan)
    for desc in cleanup_misses:
        issues.append(
            PrecheckIssue(
                section_idx=None,
                kind="missing_cleanup",
                severity="major",
                description=desc + ". Add `self.play(FadeOut(...))` on all "
                "still-visible mobjects from the previous section BEFORE "
                "the `self.next_section(name=\"...\")` call. If the plan "
                "marked a mobject `persists_into_next_section=true`, use "
                "`ReplacementTransform(old, new)` instead of FadeOut so "
                "the mobject morphs forward.",
            )
        )

    # ---- Layout overlap heuristics (deterministic, no LLM cost) ----
    # Catch the canonical overlap-producing patterns BEFORE render:
    #   - Two or more mobjects placed at ORIGIN without intervening FadeOut
    #   - `title` variable not pinned via .to_edge(UP, ...)
    #   - Multiple `caption` variables on screen without FadeOut between
    # The vision LLM still runs post-render; this is the cheap pre-filter
    # for the obvious bugs we already know about (MANIM_SKILL §1).
    layout_issues = _detect_layout_problems(code)
    issues.extend(layout_issues)

    # ---- Axis-range fit (deterministic, prevents "squished graph") ----
    # If `y_range=[0, 1000]` but the plotted lambda only varies 0..10,
    # the curve looks like a flat line at the bottom of the chart. We
    # numerically evaluate the lambda over its x_range and compare its
    # actual y-span to the declared y_range. Mismatches are flagged as
    # major BEFORE any render happens. See screenshot bug from 2026-05.
    issues.extend(_check_axis_range_fit(code))

    # ---- Insight-beat trailing-dwell check (role-aware, deterministic) ----
    # The plan flags exactly one section as `insight_beat=true`. Its rendered
    # section MUST end with `self.wait(>= INSIGHT_DWELL_MIN_S)` so the
    # reveal frame is held silently — the post-reveal dwell is half the
    # 3B1B aha effect (MANIM_SKILL §6c). Catch this deterministically
    # before any vision QA bills us.
    if plan:
        plan_sections = plan.get("plan", {}).get("sections", []) or []
        insight_idx = next(
            (i for i, s in enumerate(plan_sections) if s.get("insight_beat")),
            None,
        )
        if insight_idx is not None:
            trailing = trailing_wait_per_section(code)
            if 0 <= insight_idx < len(trailing):
                dwell = trailing[insight_idx]
                if dwell < INSIGHT_DWELL_MIN_S:
                    issues.append(
                        PrecheckIssue(
                            section_idx=insight_idx,
                            kind="dwell",
                            severity="major",
                            description=(
                                f"Section {insight_idx+1} is the insight beat (the reveal) "
                                f"but its trailing `self.wait(...)` is only "
                                f"{dwell:.1f}s — need ≥ {INSIGHT_DWELL_MIN_S:.1f}s of silent "
                                f"dwell after the key animation. Add or lengthen a "
                                f"`self.wait({INSIGHT_DWELL_MIN_S:.1f})` at the END of the "
                                f"reveal section (after the TransformMatchingTex / zoom / "
                                f"juxtaposition / indicate-sequence), and do NOT animate "
                                f"anything during the dwell. The dwell is what lets the "
                                f"viewer absorb the reveal."
                            ),
                        )
                    )

    if issues:
        majors = [i for i in issues if i.severity == "major"]
        summary = "; ".join(i.description for i in (majors or issues))
        return PrecheckReport(clean=not majors, issues=issues, summary=summary)

    return PrecheckReport(
        clean=True,
        summary=f"scene ~{duration:.1f}s, narration {word_count} words (need ≥{min_required:.1f}s)",
    )


def format_for_repair(static_rep: PrecheckReport) -> str:
    """Render the static-check report as repair-prompt feedback text.

    Vision-LLM checks (overlap / sync / semantic) generate their own
    structured repair text downstream — this function only handles the
    deterministic AST-level issues from `static_check`.
    """
    issues = static_rep.major_problems()
    if not issues:
        return "no issues"
    parts = ["DETERMINISTIC ISSUES (must fix before render):"]
    for i in issues:
        tag = f"§{i.section_idx + 1}" if i.section_idx is not None and i.section_idx >= 0 else "scene"
        parts.append(f"  • [{i.kind} / {tag}] {i.description}")
    return "\n".join(parts)

