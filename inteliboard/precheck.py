"""Deterministic AST-based pre-render checks.

INTENTIONALLY LLM-free. Catches deterministic, well-understood bugs
*before* a render is attempted — saves ~30 s of Manim render time
each time a bug fires here. Post-render vision QA still runs and is
the source of truth for visual issues.

What stays (proven valuable, low false-positive rate):
  • `find_forbidden_latex_calls` + `patch_implicit_latex`: keep
    `MathTex` / `Tex` / `Title(...)` / `axis_config{include_numbers}`
    from crashing the render when `latex` isn't installed.
  • `_check_axis_range_fit`: the "y_range = [0, 1000] but data hits
    0.5" squished-graph bug — found by the user via screenshot,
    catches it deterministically with a tiny numpy eval.
  • `check_narration_3d_promise`: narration says "3D surface" but
    Scene is `Scene` not `ThreeDScene`.
  • Basic duration sanity check (narration words × 0.4 s ≤ total
    `self.play(run_time=...)` + `self.wait(...)`).

What was DROPPED in the 2026-05-18 refactor (vision QA handles
the same signal post-render, faster and more accurately):
  • `_detect_layout_problems` — pattern-matched "title not pinned",
    "stacked at ORIGIN", "multiple captions visible". Vision overlap
    sweep catches the rendered version.
  • `find_missing_section_cleanup` — required FadeOut/Replacement-
    Transform between `next_section` markers. Vision overlap sees
    the actual stacked mobjects.
  • `estimate_per_section_durations` + `count_next_section_calls`
    + insight-beat dwell check. Per-section drift is caught by the
    sync check (narration vs. screen at sentence midpoints).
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

# Defaults Manim uses when no run_time / duration is given.
_DEFAULT_PLAY_RUN_TIME = 1.0
_DEFAULT_WAIT = 1.0


# ---------------------------------------------------------------------------
# Data types
# ---------------------------------------------------------------------------


@dataclass
class PrecheckIssue:
    section_idx: int | None
    kind: str        # "syntax" | "duration" | "latex_missing" | "axis_range_mismatch" | "dimensional_mismatch"
    severity: str    # "minor" | "major"
    description: str


@dataclass
class PrecheckReport:
    clean: bool
    issues: list[PrecheckIssue] = field(default_factory=list)
    summary: str = ""

    def major_problems(self) -> list[PrecheckIssue]:
        return [i for i in self.issues if i.severity == "major"]


# ---------------------------------------------------------------------------
# AST helpers
# ---------------------------------------------------------------------------


def _const_value(node: ast.AST) -> float | None:
    """Extract a numeric constant. Handles unary +/- so `[-2, 2]` parses."""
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
    """Return duration contribution of `self.play()` / `self.wait()`."""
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
    """Sum `self.play(run_time=...)` + `self.wait(...)` durations. -1 on parse error."""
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


# ---------------------------------------------------------------------------
# Axis-range fit check — the "y_range=[0, 1000] but data hits 0.5" bug
# ---------------------------------------------------------------------------


def _eval_function_range(
    func_src: str,
    x_min: float, x_max: float,
    n_samples: int = 25,
) -> tuple[float, float] | None:
    """Numerically evaluate a lambda body over [x_min, x_max]. None on failure."""
    import math
    import numpy as np

    safe_globals = {
        "__builtins__": {},
        "math": math, "np": np,
        "PI": math.pi, "TAU": math.tau, "E": math.e,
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
    """Catch "y-axis goes to 1000 but data hits 0.5" squished-graph bugs."""
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return []
    issues: list[PrecheckIssue] = []

    # Gather (axes_var_name, y_lo, y_hi) for every Axes() assignment.
    axes_decls: list[tuple[str, float, float]] = []
    for node in ast.walk(tree):
        if not (isinstance(node, ast.Assign) and len(node.targets) == 1):
            continue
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
            axes_decls.append((target.id, y_range[0], y_range[1]))

    if not axes_decls:
        return []

    # For each axes declaration, find a matching .plot(lambda...) call.
    for axes_name, y_lo, y_hi in axes_decls:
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
            x_lo, x_hi = -7.0, 7.0
            for kw in node.keywords:
                if kw.arg == "x_range" and isinstance(kw.value, (ast.List, ast.Tuple)):
                    vals = [_const_value(e) for e in kw.value.elts]
                    if len(vals) >= 2 and vals[0] is not None and vals[1] is not None:
                        x_lo, x_hi = float(vals[0]), float(vals[1])
                    break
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
            if fill_ratio < 0.30 and y_span > 2 * actual_span:
                pad = max(0.15 * actual_span, 0.5)
                tight_lo = round(
                    max(actual_lo - pad, 0) if actual_lo >= 0 else actual_lo - pad, 2,
                )
                tight_hi = round(actual_hi + pad, 2)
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
                break
    return issues


# ---------------------------------------------------------------------------
# Forbidden-LaTeX detection (when `latex` binary isn't installed)
# ---------------------------------------------------------------------------


def find_forbidden_latex_calls(code: str) -> list[str]:
    """AST scan for LaTeX-requiring constructs that crash without `latex`."""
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
        "add_coordinates",
    }
    axes_call_names = {"Axes", "NumberLine", "NumberPlane", "ThreeDAxes"}
    axis_config_kwargs = {"axis_config", "x_axis_config", "y_axis_config"}

    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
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

        if fname in axes_call_names:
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


# ---------------------------------------------------------------------------
# 3D narration vs. 2D code mismatch
# ---------------------------------------------------------------------------


_3D_PROMISE_PHRASES = [
    "three-dimensional", "three dimensional", "3d ", "3-d ",
    "in 3d", "3d space", "3d view", "3d plot", "3d surface",
    "the surface", "rotate the cube", "sphere rotating",
    "z-axis", "x y z", "x, y, z", "the volume of",
    "perspective view", "isometric view",
]

_3D_PRIMITIVE_NAMES = {
    "ThreeDAxes", "Surface", "ParametricSurface", "Sphere",
    "Cube", "Cone", "Cylinder", "Dot3D", "Line3D", "Arrow3D",
    "Prism", "Torus", "set_camera_orientation",
}


def check_narration_3d_promise(code: str, narration: str) -> list[str]:
    """Flag 3D narration claims when code is 2D Scene."""
    nlow = (narration or "").lower()
    promises = [p for p in _3D_PROMISE_PHRASES if p in nlow]
    if not promises:
        return []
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


# ---------------------------------------------------------------------------
# Auto-patch implicit LaTeX (Title, axis_config{include_numbers})
# ---------------------------------------------------------------------------


def patch_implicit_latex(code: str) -> tuple[str, list[str]]:
    """Auto-rewrite to avoid implicit `latex` calls.

    1. `Axes(..., axis_config={"include_numbers": True})` → inject
       `"label_constructor": Text` so tick labels use Pango not LaTeX.
    2. `Title(*args)` → `Text(*args, font_size=36).to_edge(UP, buff=0.5)`.

    Returns `(patched_source, patch_descriptions)`. On SyntaxError
    returns `(code, [])` unchanged. Idempotent.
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

            # Title → Text.to_edge(UP)
            if isinstance(node.func, ast.Name) and node.func.id == "Title":
                kwargs = list(node.keywords)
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

            # Axes / NumberLine: inject label_constructor=Text
            fname = node.func.id if isinstance(node.func, ast.Name) else None
            if fname in axes_call_names:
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


# ---------------------------------------------------------------------------
# Orchestrator
# ---------------------------------------------------------------------------


def static_check(
    code: str,
    narration: str,
    plan: dict[str, Any] | None = None,
    section_audio_durations: list[float] | None = None,
    *,
    has_latex: bool = True,
) -> PrecheckReport:
    """Run every AST check in order. Fast (milliseconds), no API cost.

    Returns a `PrecheckReport`. Issues are split major/minor; only
    majors block. The caller (`pipeline.py`) re-runs code-gen at
    most `MAX_PRE_RENDER_ITERS` times to fix majors before render.
    """
    del section_audio_durations  # accepted for API compat, unused
    issues: list[PrecheckIssue] = []

    # 1. Syntax: bail immediately, every other check needs a parse tree.
    try:
        ast.parse(code)
    except SyntaxError as e:
        return PrecheckReport(
            clean=False,
            issues=[PrecheckIssue(
                None, "syntax", "major",
                f"Code does not parse: {e.msg} at line {e.lineno}",
            )],
            summary=f"syntax error at line {e.lineno}",
        )

    # 2. Narration-vs-scene-length sanity (the LLM forgot self.wait()).
    duration = estimate_scene_duration(code)
    word_count = len(narration.split()) if narration else 0
    min_required = word_count * SECONDS_PER_WORD
    if duration > 0 and word_count > 0 and duration < min_required:
        deficit = min_required - duration
        issues.append(PrecheckIssue(
            section_idx=None, kind="duration", severity="major",
            description=(
                f"Scene length is ~{duration:.1f}s but narration has "
                f"{word_count} words (needs ≥{min_required:.1f}s at "
                f"conversational pace). Lengthen `self.wait()` calls by "
                f"~{deficit:.1f}s total — otherwise the audio outlasts "
                f"the video and the viewer sees a frozen frame."
            ),
        ))

    # 3. LaTeX gate (when latex isn't installed and code uses MathTex etc).
    if not has_latex:
        latex_hits = find_forbidden_latex_calls(code)
        if latex_hits:
            issues.append(PrecheckIssue(
                section_idx=None, kind="latex_missing", severity="major",
                description=(
                    f"`latex` is NOT INSTALLED but the code uses "
                    f"LaTeX-dependent constructs: "
                    f"{', '.join(latex_hits[:6])}"
                    + (f" (+{len(latex_hits) - 6} more)" if len(latex_hits) > 6 else "")
                    + ". These WILL CRASH with `FileNotFoundError: 'latex'`. "
                    "Replace `MathTex(r\"...\")` with `Text(\"...\", font=\"sans\")` "
                    "using Unicode math glyphs (a² + b² = c², ∫₀¹, sin²θ, Σ, π, →). "
                    "Replace `TransformMatchingTex(a, b)` with "
                    "`ReplacementTransform(a, b)` on Text mobjects."
                ),
            ))

    # 4. 3D narration claim vs. 2D code.
    for desc in check_narration_3d_promise(code, narration):
        issues.append(PrecheckIssue(
            section_idx=None, kind="dimensional_mismatch", severity="major",
            description=desc,
        ))

    # 5. Axis range mismatch — the squished-graph bug.
    issues.extend(_check_axis_range_fit(code))

    if issues:
        majors = [i for i in issues if i.severity == "major"]
        summary = "; ".join(i.description[:120] for i in (majors or issues)[:3])
        return PrecheckReport(clean=not majors, issues=issues, summary=summary)

    return PrecheckReport(
        clean=True,
        summary=f"scene ~{duration:.1f}s, narration {word_count} words "
                f"(need ≥{min_required:.1f}s)",
    )


def format_for_repair(static_rep: PrecheckReport) -> str:
    """Render the static-check report as repair-prompt feedback text."""
    if static_rep.clean and not static_rep.issues:
        return "no issues"
    majors = static_rep.major_problems()
    if not majors:
        return "no major issues"
    lines = []
    for i in majors:
        loc = f"§{i.section_idx + 1} " if i.section_idx is not None else ""
        lines.append(f"• [{i.kind}] {loc}{i.description}")
    return "\n".join(lines)
