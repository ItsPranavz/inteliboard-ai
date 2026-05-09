"""Planning phase: brainstorm approaches + produce a structured plan before code-gen."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Literal

from openai import OpenAI

from ._call import call_json
from .schema import PLAN_SCHEMA
from .viz_catalog import compositions_index_for_planning

Difficulty = Literal["beginner", "intermediate", "advanced"]
Length = Literal["auto", "short", "medium", "long"]
Style = Literal[
    "auto",
    "technical",
    "storytelling",
    "socratic",
    "example-driven",
    "visual-first",
    "historical",
]

DEFAULT_PLANNING_MODEL = "deepseek/deepseek-chat-v3.1"
DEFAULT_REPAIR_MODEL = "anthropic/claude-haiku-4.5"

_PLANNING_SKILL_PATH = Path(__file__).parent / "PLANNING_SKILL.md"
try:
    _PLANNING_SKILL = _PLANNING_SKILL_PATH.read_text()
except FileNotFoundError:
    _PLANNING_SKILL = ""


# Tightened bounds: short videos consistently produce better quality than
# long ones (less narration drift, less audio cut-off, more coherence).
_LENGTH_RANGES_S: dict[str, tuple[int, int]] = {
    "auto":   (15, 120),
    "short":  (15, 30),
    "medium": (30, 60),
    "long":   (60, 120),
}


def _length_directive(length: str) -> str:
    lo, hi = _LENGTH_RANGES_S.get(length, _LENGTH_RANGES_S["auto"])
    if length == "auto":
        return (
            f"Length is AUTO — pick whatever the topic deserves between {lo}s "
            f"and {hi}s. Don't pad simple topics; don't truncate complex ones."
        )
    return f"Length is {length.upper()} — `estimated_duration_s` MUST be in [{lo}, {hi}]."


def _style_directive(style: str) -> str:
    if style == "auto":
        return (
            "Style is AUTO — pick whichever archetype best serves this topic at the "
            "chosen difficulty (technical, storytelling, socratic, example-driven, "
            "visual-first, or historical). State which one in selection_rationale."
        )
    return (
        f"Style MUST be {style.upper()}. See PLANNING_SKILL section 4 for what "
        "this implies. The selected approach must embody this style."
    )


def _build_system_prompt(difficulty: str, length: str, style: str) -> str:
    return f"""\
You are an expert educational designer planning a 3Blue1Brown-style
explainer video. DO NOT write Manim code yet — that's the next phase. Your
job: think, brainstorm 5-10 distinct approaches, pick the strongest, and
produce a structured JSON plan.

═════════════════════════════════════════════════════════════════════════
USER SETTINGS
═════════════════════════════════════════════════════════════════════════
• Difficulty: **{difficulty}**.
• {_length_directive(length)}
• {_style_directive(style)}

═════════════════════════════════════════════════════════════════════════
OUTPUT
═════════════════════════════════════════════════════════════════════════
Return JSON only matching the schema. No prose, no markdown fences.
Narration is spoken English ("a squared plus b squared", not "a^2 + b^2").
Captions are short on-screen labels (≤ 8 words).

═════════════════════════════════════════════════════════════════════════
PLANNING_SKILL — the source of truth (read this carefully)
═════════════════════════════════════════════════════════════════════════
{_PLANNING_SKILL}
"""


def make_plan(
    client: OpenAI,
    model: str,
    user_prompt: str,
    *,
    difficulty: Difficulty = "intermediate",
    length: Length = "auto",
    style: Style = "auto",
    extra_context: str = "",
    temperature: float = 0.6,
    timeout: float = 120.0,
    max_tokens: int = 8000,
) -> dict[str, Any]:
    """Run the planning phase. Returns the plan dict matching PLAN_SCHEMA.

    `extra_context` (e.g. answers from the Q&A step) is appended to the
    user message so the plan honours those preferences.

    The visualization catalog of pre-validated COMPOSITIONS is injected
    into the user message so the planner can pick approaches that map
    cleanly to existing templates when the topic matches.
    """
    system_prompt = _build_system_prompt(difficulty, length, style)

    catalog_block = ""
    try:
        catalog_block = compositions_index_for_planning(user_prompt)
    except Exception:
        pass

    user_text = f"Concept to explain: {user_prompt}\n\n"
    if catalog_block:
        user_text += f"{catalog_block}\n\n"
    user_text += (
        "Brainstorm 5-10 approaches, pick the strongest, and return the "
        "plan as JSON matching the provided schema."
    )
    if extra_context.strip():
        user_text = f"{extra_context}\n\n{user_text}"

    messages = [
        {
            "role": "system",
            "content": [
                {
                    "type": "text",
                    "text": system_prompt,
                    "cache_control": {"type": "ephemeral"},
                }
            ],
        },
        {"role": "user", "content": user_text},
    ]

    return call_json(
        client,
        model=model,
        messages=messages,
        schema=PLAN_SCHEMA,
        subtitle="planning",
        temperature=temperature,
        timeout=timeout,
        max_tokens=max_tokens,
    )


def summarize_plan_for_codegen(
    plan_obj: dict[str, Any],
    section_audio_durations: list[float] | None = None,
) -> str:
    """Render the plan as a compact text spec for the code-gen LLM.

    The full planning JSON (with all 5-10 approaches) is overkill for the
    code-gen phase — we only need the chosen plan. Strips the brainstorm.

    If `section_audio_durations` is provided, each section's HARD target
    duration is the actual TTS audio length for that section (this is the
    "audio-first" timing path). Otherwise we fall back to the planner's
    estimate (`duration_s` from the plan).

    The output instructs the LLM to use `self.next_section(name=...)` as
    a marker between sections so the renderer can emit per-section MP4s
    that we later pad/trim to match audio lengths exactly.
    """
    plan = plan_obj.get("plan", {})
    sections = plan.get("sections", [])
    use_audio_targets = (
        section_audio_durations is not None
        and len(section_audio_durations) == len(sections)
        and any(d > 0.05 for d in section_audio_durations)
    )

    if use_audio_targets:
        total_target = sum(section_audio_durations)
        target_label = (
            f"TARGET TOTAL DURATION (driven by TTS audio): {total_target:.1f} seconds"
        )
    else:
        target_label = (
            f"TARGET TOTAL DURATION: {plan.get('estimated_duration_s', 0):.0f} seconds"
        )

    lines: list[str] = [
        f"PLAN TITLE: {plan.get('title', '')}",
        target_label,
        f"AUDIENCE: {plan_obj.get('target_audience', '')}",
        f"CONCEPT: {plan_obj.get('concept_summary', '')}",
        f"CHOSEN APPROACH: {_approach_name(plan_obj)}",
        "",
        "SECTION TIMING — IMPORTANT",
        "-" * 60,
        (
            "Use `self.next_section(name=\"<section_name>\")` BETWEEN sections "
            "(not before the first one). The renderer slices the video on these "
            "markers and we pad/trim each slice to match its audio length. So:"
        ),
        " 1. Build section 1's content; total time should be close to its target.",
        " 2. `self.next_section(name=\"<section 2 name>\")` ends section 1.",
        " 3. Build section 2's content; etc.",
        (
            "Each section's animations + final `self.wait()` should sum to its "
            "target duration. We'll pad shortfalls (clone last frame) and trim "
            "overruns automatically, but staying within ±1s of the target keeps "
            "the visual rhythm tight."
        ),
        "",
        "SECTIONS (implement these in order):",
    ]
    for i, section in enumerate(sections, 1):
        if use_audio_targets:
            target_s = section_audio_durations[i - 1]
            target_line = f"target: {target_s:.1f}s (TTS audio)"
        else:
            target_s = section.get("duration_s", 0)
            target_line = f"target: {target_s:.1f}s (planner estimate)"
        lines.append(
            f"\n[{i}] {section['name']}  —  {target_line}\n"
            f"    visualization: {section['visualization']}\n"
            f"    caption (on-screen): {section['caption']!r}\n"
            f"    narration (spoken):  {section['narration']!r}"
        )
    return "\n".join(lines)


def _approach_name(plan_obj: dict[str, Any]) -> str:
    idx = plan_obj.get("selected_approach_index", 0)
    approaches = plan_obj.get("approaches", [])
    if 0 <= idx < len(approaches):
        return approaches[idx].get("name", f"approach #{idx}")
    return f"approach #{idx}"


def save_plan(plan_obj: dict[str, Any], path: Path) -> None:
    """Write the full plan JSON to disk for inspection."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(plan_obj, indent=2))
