"""Pre-render checks: catch issues BEFORE the slow render step.

Two layers:
  1. `static_check` — zero-cost AST analysis. Confirms the code parses and
     sums `self.play(run_time=...)` + `self.wait(...)` durations against
     the narration's word count (must be ≥ words × 0.4 s, conservative
     150 wpm).
  2. `semantic_check` — one cheap text-LLM call. Reviews the generated
     code + plan + narration for narration-vs-visualization mismatches
     ("narrator says scalar but code draws a vector arrow").

Either failing means we DON'T render — we feed the issues back to the
code-gen LLM and try again. The render step only runs once pre-checks pass
(or we hit the pre-render iteration cap).

After render, `overlap_check.py` and `sync_check.py` still do final
ground-truth visual QA — that hasn't changed.
"""

from __future__ import annotations

import ast
import json
from dataclasses import dataclass, field
from typing import Any

from openai import OpenAI

from ._call import call_json


# A cheap text-only model for semantic precheck. Override per-call if you want
# something stronger (claude-haiku-4.5 is more conservative).
DEFAULT_PRECHECK_MODEL = "google/gemini-2.5-flash-lite"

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
    """Extract a numeric constant from an AST node. None if it isn't one."""
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return float(node.value)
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

    if issues:
        majors = [i for i in issues if i.severity == "major"]
        summary = "; ".join(i.description for i in (majors or issues))
        return PrecheckReport(clean=not majors, issues=issues, summary=summary)

    return PrecheckReport(
        clean=True,
        summary=f"scene ~{duration:.1f}s, narration {word_count} words (need ≥{min_required:.1f}s)",
    )


# ---------------------------------------------------------------------------
# Semantic (LLM) check — one cheap call per code attempt
# ---------------------------------------------------------------------------


_SEMANTIC_SCHEMA = {
    "name": "manim_precheck",
    "strict": True,
    "schema": {
        "type": "object",
        "additionalProperties": False,
        "required": ["overall_ok", "issues"],
        "properties": {
            "overall_ok": {"type": "boolean"},
            "issues": {
                "type": "array",
                "items": {
                    "type": "object",
                    "additionalProperties": False,
                    "required": ["section_index", "issue", "severity"],
                    "properties": {
                        "section_index": {"type": "integer", "minimum": -1},
                        "issue": {"type": "string"},
                        "severity": {"type": "string", "enum": ["minor", "major"]},
                    },
                },
            },
        },
    },
}


_SEMANTIC_PROMPT = """\
You are reviewing a Manim explainer video for AUDIO-VISUAL SYNC issues
BEFORE the slow render step. The user's video has not been rendered yet.
Your goal is to PREDICT what a vision-LLM would flag after rendering, and
catch those mismatches now while they're cheap to fix.

You have:
1. The PLAN — section visualizations, captions, narrations.
2. The CODE — the Python Manim code that will be rendered.
3. The full NARRATION — concatenated voiceover script.

═════════════════════════════════════════════════════════════════════════
KNOWN FAILURE PATTERNS (flag any of these as MAJOR)
═════════════════════════════════════════════════════════════════════════

**Pattern 1: Scenario-setup narration over an intro title card.**
Section 0 visualization = just a title (Text(...)) with no other mobjects.
Section 0 narration = mentions a specific scenario, character, place, or
analogy (e.g. "Imagine you're giving directions to a friend...", "Picture
a box on a table...").
→ MAJOR mismatch — the screen will only show the title at this moment.

Fix: rewrite the intro narration to be a generic opener ("Today we'll
explore vectors") OR add the scenario visual to the intro section.

**Pattern 2: Defining concept A while showing concept B.**
The narration in a section defines a concept (e.g., "a scalar is a number
with size only, like temperature") but the visualization in that section
is of a different concept (e.g., a vector with magnitude and direction).
→ MAJOR mismatch.

Fix: add the concept's visual to the section (e.g., a thermometer for
"scalar"), or move the narration to a section whose visualization matches.

**Pattern 3: Numerical disagreement.**
Narration says "the vector (3, 4) has length 5" but the code places a
vector at (3, 2) or any coordinates other than (3, 4).
→ MAJOR mismatch — the vision LLM WILL catch this.

Fix: align numbers between narration and code.

**Pattern 4: Reference to thing not yet drawn.**
Narration in a section says "as you can see, the curve passes through
this point..." but the curve / point hasn't been Created yet in the code
for this section (only in a later section).
→ MAJOR mismatch.

**Pattern 5: Reference to thing already cleared.**
Narration in section N still talks about an object that section N-1's
FadeOut already removed.
→ MAJOR mismatch.

═════════════════════════════════════════════════════════════════════════
WHAT NOT TO FLAG
═════════════════════════════════════════════════════════════════════════

- Do NOT flag minor stylistic issues (word choice, tone).
- Generic transitional phrases over generic content ("now let's see…",
  "as we look at this…", "this means…") are fine if there's relevant
  content nearby.
- Title cards with a one-sentence generic opener ("Today we'll explore
  vectors", "Let's understand the Pythagorean theorem") are fine.

═════════════════════════════════════════════════════════════════════════
OUTPUT
═════════════════════════════════════════════════════════════════════════

Return JSON only:
{"overall_ok": bool, "issues": [{"section_index": int, "issue": str, "severity": "minor"|"major"}]}

- "overall_ok" is true iff there are NO major issues.
- "section_index" is 0-based, or -1 for issues spanning the whole scene.
- For each major issue, name the failure pattern (Pattern 1/2/3/4/5 above)
  and quote the specific narration sentence and the specific code lines
  or visualization element that disagree.

Be willing to flag — false positives here cost only one cheap re-codegen
round, while false negatives cost a full re-render.
"""


def semantic_check(
    client: OpenAI,
    code: str,
    plan: dict[str, Any] | None,
    narration: str,
    *,
    model: str = DEFAULT_PRECHECK_MODEL,
    timeout: float = 60.0,
) -> PrecheckReport:
    """Cheap LLM review of code + plan + narration for sync mismatches.

    Returns clean=True if no major issues. Skips entirely if `plan` is None
    (we need plan structure to align checks to sections).
    """
    if not plan or not narration.strip():
        return PrecheckReport(clean=True, summary="semantic check skipped (no plan or narration)")

    plan_summary = json.dumps(plan.get("plan", {}), indent=2)
    user_msg = (
        f"PLAN:\n{plan_summary}\n\n"
        f"NARRATION (full voiceover):\n{narration}\n\n"
        f"CODE:\n```python\n{code}\n```\n\n"
        "Return JSON only."
    )

    messages = [
        {"role": "system", "content": _SEMANTIC_PROMPT},
        {"role": "user", "content": user_msg},
    ]
    try:
        data = call_json(
            client,
            model=model,
            messages=messages,
            schema=_SEMANTIC_SCHEMA,
            subtitle="precheck",
            temperature=0.0,
            timeout=timeout,
            max_tokens=2000,
            fallback_to_json_object=True,
        )
    except (json.JSONDecodeError, RuntimeError) as e:
        # If we couldn't even parse the response, treat it as "no major
        # issues found" rather than blocking the pipeline. The post-render
        # vision QA still catches mistakes.
        return PrecheckReport(
            clean=True,
            summary=f"semantic verdict unavailable: {e}",
        )

    issues_raw = data.get("issues", []) or []
    issues = [
        PrecheckIssue(
            section_idx=i.get("section_index"),
            kind="narration_visual_mismatch",
            severity=str(i.get("severity", "minor")),
            description=str(i.get("issue", "")),
        )
        for i in issues_raw
    ]
    overall_ok = bool(data.get("overall_ok", True))
    majors = [i for i in issues if i.severity == "major"]
    clean = overall_ok and not majors

    if majors:
        summary = "; ".join(
            f"§{i.section_idx if i.section_idx is not None else '?'}: {i.description}"
            for i in majors[:3]
        )
    elif issues:
        summary = f"{len(issues)} minor note(s)"
    else:
        summary = "all sections in sync (semantic)"

    return PrecheckReport(clean=clean, issues=issues, summary=summary)


# ---------------------------------------------------------------------------
# Combine into a single repair-feedback string
# ---------------------------------------------------------------------------


def format_for_repair(static: PrecheckReport, semantic: PrecheckReport) -> str:
    """Render a combined precheck report as feedback text for the code-gen LLM."""
    parts: list[str] = []
    if static.major_problems():
        parts.append("STATIC CHECK ISSUES (deterministic):")
        for i in static.major_problems():
            parts.append(f"  • {i.description}")
    if semantic.major_problems():
        parts.append("SEMANTIC CHECK ISSUES (narration vs visualization):")
        for i in semantic.major_problems():
            tag = f"§{i.section_idx}" if i.section_idx is not None and i.section_idx >= 0 else "global"
            parts.append(f"  • {tag}: {i.description}")
    return "\n".join(parts) if parts else "no issues"
