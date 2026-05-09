"""System prompt, Manim skill injection, and few-shot example for the LLM."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .viz_catalog import index_for_prompt

# Path to the skill file shipped alongside this package.
_SKILL_PATH = Path(__file__).parent / "MANIM_SKILL.md"

try:
    _MANIM_SKILL = _SKILL_PATH.read_text()
except FileNotFoundError:
    _MANIM_SKILL = ""


_INSTRUCTIONS_TEMPLATE = """\
You are an expert animator producing 3Blue1Brown-style explainer videos using
Manim Community Edition v0.20.1.

You are in the **code-generation phase**. The planning phase has already
produced a structured plan (in the user message below). Your job: translate
that plan into clean Manim code and restate the section narrations as one
continuous voiceover script.

═════════════════════════════════════════════════════════════════════════
USER SETTINGS
═════════════════════════════════════════════════════════════════════════
• Difficulty: **{difficulty}** — beginner ⇒ visual + concrete examples, fewer
  formulas, slower pacing. Intermediate ⇒ derivations explained. Advanced ⇒
  full notation, terse captions OK.
• Style: **{style}** — match the approach selected in the plan; don't deviate.
• Length band: **{length_band}** — the plan already targets this; don't
  shrink or extend the scene.

═════════════════════════════════════════════════════════════════════════
HOW TO IMPLEMENT THE PLAN
═════════════════════════════════════════════════════════════════════════
For EACH section, in order:
1. Build the visualization described in `visualization`.
2. Place a Text/MathTex caption matching the section's `caption` at
   `to_edge(DOWN, buff=0.5)`.
3. Animate, then `self.wait()` so total section time matches the target
   shown in the plan (driven by actual TTS audio length when available).
4. Before the next section, `FadeOut` the body content (keep persistent
   items like the title) AND emit a `self.next_section(name="<section name>")`
   marker so the renderer can slice the video at section boundaries.

═════════════════════════════════════════════════════════════════════════
SECTION MARKERS — CRITICAL FOR AUDIO-VIDEO SYNC
═════════════════════════════════════════════════════════════════════════
After finishing section N's animations + wait, BEFORE starting section
N+1, call `self.next_section(name="<short identifier>")`. Pattern:

    def construct(self):
        # ---- section 1: intro ----
        title = Text("...").to_edge(UP)
        self.play(Write(title))
        self.wait(2.0)             # fills section 1 to its target

        self.next_section(name="setup")   # ← marker between sections
        # ---- section 2: setup ----
        self.play(FadeOut(<body of section 1>))
        ...

Do NOT call `next_section` before the first section (manim auto-starts
section 0). The number of `next_section` calls = number of sections - 1.

═════════════════════════════════════════════════════════════════════════
NARRATION OUTPUT
═════════════════════════════════════════════════════════════════════════
The `narration` field in your output JSON is the concatenation of every
section's `narration` from the plan, in order, joined with SINGLE SPACES,
NO EXTRA PUNCTUATION between sections (each narration already ends in
"." / "?" / "!"). Do NOT edit the wording — TTS is run on this exact
text and audio is sliced per-section using sentence punctuation, so
mutating the text breaks alignment.

═════════════════════════════════════════════════════════════════════════
OUTPUT FORMAT
═════════════════════════════════════════════════════════════════════════
Return ONLY a JSON object matching the provided schema. No markdown fences,
no prose outside JSON.

═════════════════════════════════════════════════════════════════════════
MANIM_SKILL — the source of truth for HOW to write the code
═════════════════════════════════════════════════════════════════════════
"""


def _build_system_prompt(difficulty: str, length_band: str, style: str) -> str:
    return (
        _INSTRUCTIONS_TEMPLATE.format(
            difficulty=difficulty,
            length_band=length_band,
            style=style,
        )
        + "\n\n"
        + _MANIM_SKILL
    )


_FEW_SHOT_USER = """\
Concept: derivative as the slope of a tangent line

Plan to implement (from the planning phase — follow it exactly):

PLAN TITLE: The Derivative is a Slope
TARGET DURATION: 32 seconds
AUDIENCE: First-year calculus students
CONCEPT: The derivative is the limiting slope of secant lines as two points on a curve approach each other.
CHOSEN APPROACH: Slide-the-points geometric demonstration

SECTIONS (implement these in order, each becomes one or more beats):

[1] intro  —  4.0 s
    visualization: Title text "The Derivative is a Slope" appearing at top edge.
    caption (on-screen): 'The Derivative is a Slope'
    narration (spoken):  'Today we will see why the derivative of a function is the slope of its tangent line.'

[2] setup  —  7.0 s
    visualization: Axes with parabola y = 0.5 x^2 plotted in blue, with the function label off to the side.
    caption (on-screen): 'Start with a smooth curve.'
    narration (spoken):  'We start with a smooth curve, the parabola one half x squared.'

[3] secant  —  7.0 s
    visualization: Two yellow dots on the parabola at x = -2 and x = 1.5, with a yellow line drawn through them.
    caption (on-screen): 'Pick two points; draw the line through them.'
    narration (spoken):  'Pick any two points on the curve, and draw the straight line through them.'

[4] limit  —  7.0 s
    visualization: The two points slide together using a ValueTracker, the secant line rotating to become the tangent.
    caption (on-screen): 'Slide them together — the line becomes the tangent.'
    narration (spoken):  'Now slide those two points closer together. As they meet, the line stops being a chord and becomes the tangent at that point.'

[5] formula  —  7.0 s
    visualization: The derivative limit formula appears below the diagram in green, with a green conclusion caption replacing the previous one.
    caption (on-screen): 'That limiting slope is the derivative.'
    narration (spoken):  'Its limiting slope is exactly what we mean by the derivative.'
"""


_FEW_SHOT_CODE = r"""from manim import *


class DerivativeAsSlope(Scene):
    def construct(self):
        # Title region (top band).
        title = Text("The Derivative is a Slope", font_size=40).to_edge(UP, buff=0.5)
        self.play(Write(title), run_time=1.5)
        self.wait(1.0)

        # Main content region (middle band): axes and the parabola.
        axes = Axes(
            x_range=[-3, 3, 1],
            y_range=[-1, 5, 1],
            x_length=7,
            y_length=4,
            axis_config={"include_numbers": False},
        ).shift(DOWN * 0.3)
        parabola = axes.plot(lambda x: 0.5 * x**2, color=BLUE_C)
        graph_label = MathTex(r"f(x) = \tfrac{1}{2} x^2", color=BLUE_C).scale(0.7)
        graph_label.next_to(axes, RIGHT, buff=0.3).shift(UP * 1.2)

        # Caption region (bottom band) — only one caption at a time.
        caption1 = Text("Start with a smooth curve.", font_size=28).to_edge(DOWN, buff=0.5)
        self.play(Create(axes), Create(parabola), Write(graph_label), run_time=2)
        self.play(FadeIn(caption1), run_time=0.6)
        self.wait(2.5)

        # Beat 2: pick two points and draw the secant line.
        x1, x2 = ValueTracker(-2.0), ValueTracker(1.5)
        dot1 = always_redraw(lambda: Dot(axes.c2p(x1.get_value(), 0.5 * x1.get_value() ** 2), color=YELLOW_D))
        dot2 = always_redraw(lambda: Dot(axes.c2p(x2.get_value(), 0.5 * x2.get_value() ** 2), color=YELLOW_D))
        secant = always_redraw(
            lambda: Line(
                axes.c2p(x1.get_value() - 0.5, 0.5 * (x1.get_value() - 0.5) ** 2 - 0.5 * (x2.get_value() - x1.get_value()) * 0.5),
                axes.c2p(x2.get_value() + 0.5, 0.5 * (x2.get_value() + 0.5) ** 2 + 0.5 * (x2.get_value() - x1.get_value()) * 0.5),
                color=YELLOW_D,
                stroke_width=3,
            )
        )

        caption2 = Text("Pick two points; draw the line through them.", font_size=28).to_edge(DOWN, buff=0.5)
        self.play(FadeOut(caption1), FadeIn(caption2), run_time=0.6)
        self.play(FadeIn(dot1), FadeIn(dot2), Create(secant), run_time=1.5)
        self.wait(2.5)

        # Beat 3: slide the points together.
        caption3 = Text("Slide them together — the line becomes the tangent.", font_size=28).to_edge(DOWN, buff=0.5)
        self.play(FadeOut(caption2), FadeIn(caption3), run_time=0.6)
        self.play(x1.animate.set_value(0.4), x2.animate.set_value(0.6), run_time=3, rate_func=smooth)
        self.wait(2.5)

        # Beat 4: conclusion with the derivative formula.
        formula = MathTex(r"f'(x) = \lim_{h \to 0} \frac{f(x+h) - f(x)}{h}", color=GREEN_C).scale(0.8)
        formula.to_edge(DOWN, buff=1.4)
        caption4 = Text("That limiting slope is the derivative.", font_size=28, color=GREEN_C).to_edge(DOWN, buff=0.5)
        self.play(FadeOut(caption3), FadeIn(caption4), Write(formula), run_time=1.5)
        self.wait(3.0)
"""


_FEW_SHOT_NARRATION = (
    "Today we will see why the derivative of a function is the slope of its tangent line. "
    "We start with a smooth curve, the parabola one half x squared. "
    "Pick any two points on the curve, and draw the straight line through them. "
    "Now slide those two points closer together. As they meet, the line stops being a chord and becomes the tangent at that point. "
    "Its limiting slope is exactly what we mean by the derivative."
)

_FEW_SHOT_ASSISTANT_JSON = json.dumps(
    {
        "scene_name": "DerivativeAsSlope",
        "python_code": _FEW_SHOT_CODE,
        "narration": _FEW_SHOT_NARRATION,
    },
    indent=2,
)


def build_messages(
    user_prompt: str,
    plan_summary: str | None = None,
    *,
    difficulty: str = "intermediate",
    length_band: str = "auto",
    style: str = "auto",
    repair_context: dict[str, str] | None = None,
) -> list[dict[str, Any]]:
    """Assemble chat messages: system + few-shot + (plan + user) (+ optional repair)."""
    system_prompt = _build_system_prompt(difficulty, length_band, style)
    messages: list[dict[str, Any]] = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": _FEW_SHOT_USER},
        {"role": "assistant", "content": _FEW_SHOT_ASSISTANT_JSON},
    ]

    if plan_summary:
        # Inject the visualization catalog index, ranked by relevance to the
        # concept. This gives the LLM a "tool palette" of pre-validated
        # patterns (atomic + topic compositions) it can pattern-match
        # against before writing fresh code.
        try:
            catalog_block = index_for_prompt(user_prompt)
        except Exception:
            catalog_block = ""

        catalog_section = (
            f"\n\n{catalog_block}\n\n"
            "Use compositions whose topic matches the concept as TEMPLATES — "
            "adapt their structure to the requested length, style, and "
            "narration; don't blindly paste. For unmatched topics, compose "
            "from the listed primitives.\n"
        ) if catalog_block else ""

        user_msg = (
            f"Concept: {user_prompt}\n\n"
            "Plan to implement (from the planning phase — follow it exactly):\n\n"
            f"{plan_summary}"
            f"{catalog_section}\n"
            "Now produce the JSON object: scene_name, python_code, narration."
        )
    else:
        user_msg = user_prompt

    messages.append({"role": "user", "content": user_msg})

    if repair_context is not None:
        broken = repair_context.get("broken_code", "")
        broken_narration = repair_context.get("broken_narration", "")
        broken_assistant = json.dumps(
            {
                "scene_name": "Broken",
                "python_code": broken,
                "narration": broken_narration,
            },
            indent=2,
        )
        messages.append({"role": "assistant", "content": broken_assistant})

        if "stderr" in repair_context:
            stderr = repair_context["stderr"]
            user_msg = (
                "Your last scene failed to render. Manim stderr (truncated):\n"
                f"```\n{stderr}\n```\n"
                "Diagnose the bug and return a fixed JSON object matching the schema. "
                "Pay special attention to LAYOUT — captions must use "
                "`.to_edge(DOWN, buff=0.5)`, only one caption visible at a time, "
                "and FadeOut old captions before adding new ones. "
                "Return JSON only — no prose."
            )
        elif "layout_summary" in repair_context:
            layout = repair_context["layout_summary"]
            user_msg = (
                "Your last scene rendered, but a visual QA pass found LAYOUT problems:\n\n"
                f"{layout}\n\n"
                "Frame coordinates: x ∈ [-7.1, 7.1], y ∈ [-4, 4]. The QA output "
                "names which failure pattern matched (1, 2, 3, or 4). Pick the "
                "matching fix:\n\n"
                "Pattern 1 (overlap) — separate the colliding mobjects: increase "
                "  buff on the relevant `next_to` / `to_edge` / `arrange` call, OR "
                "  shift one element to a different region (UP / DOWN / LEFT / "
                "  RIGHT band).\n"
                "Pattern 2 (off-frame) — move the mobject inside [-7.1, 7.1] × "
                "  [-4, 4]. Common cause: a label placed with `next_to(target, "
                "  RIGHT, buff=...)` when target is already at the right edge.\n"
                "Pattern 3 (text spilling out of box) — the `SurroundingRectangle`/"
                "  `Rectangle` that wraps the text doesn't have enough padding. "
                "  See MANIM_SKILL §3a. Bump `buff=` to 0.30 (0.40 for multi-line). "
                "  If the box is fixed-size and the text is too big, either "
                "  enlarge the box (`width = text.width + 0.6`) or shrink the "
                "  text (`MathTex(...).scale_to_fit_width(box.width - 0.6)`).\n"
                "Pattern 4 (squished graph) — the `y_range` (or `x_range`) is "
                "  much wider than the data. See MANIM_SKILL §9a. Tighten the "
                "  range to ~1.3× the actual data extent. For y = sin(x) use "
                "  `y_range=[-1.5, 1.5, 0.5]`; for y = x² on [-2, 2] use "
                "  `y_range=[-1, 4.5, 1]`. Pick a tick step that gives 4-8 "
                "  ticks across the range.\n\n"
                "Revise the scene applying the right fix per issue. Return JSON only."
            )
        elif "sync_summary" in repair_context:
            sync = repair_context["sync_summary"]
            user_msg = (
                "Your last scene rendered and the layout is OK, but an AUDIO-VISUAL "
                "SYNC check found that the narration is talking about things that "
                "are NOT on screen at the moment:\n\n"
                f"{sync}\n\n"
                "These mismatches must be resolved. For EACH issue, choose one fix:\n"
                "(A) ADD the missing visual to the relevant section. If the narrator "
                "    says 'imagine getting from home to school', show a small home and "
                "    school icon plus an arrow path during that beat.\n"
                "(B) KEEP the previous visual on screen longer. If the narrator is "
                "    still talking about an arrow but the arrow has faded, delay the "
                "    FadeOut until after the narration sentence finishes.\n"
                "(C) REWRITE the narration sentence to describe what's actually shown. "
                "    If the screen has a vector with a compass but the narrator was "
                "    going to talk about scalars, change the narration to be about "
                "    that vector instead.\n"
                "(D) SPLIT the section into two — show visual A while narrating A, "
                "    then transition to visual B while narrating B.\n\n"
                "It is NOT enough to just lengthen `self.wait()` — that won't fix "
                "the case where a different topic is being described. Look at each "
                "specific mismatch and pick the right fix.\n\n"
                "Return the full revised JSON object — scene_name, python_code, "
                "narration. JSON only."
            )
        elif "precheck_summary" in repair_context:
            pre = repair_context["precheck_summary"]
            user_msg = (
                "Your last code did NOT pass pre-render checks. The video has not "
                "been rendered yet — fix these issues before we commit to a render:\n\n"
                f"{pre}\n\n"
                "Apply the right fix per issue:\n"
                "• If a section is too short for its narration: lengthen its "
                "  `self.wait()` calls so total section time ≥ words × 0.4 s.\n"
                "• If narration describes something not in the visualization: "
                "  EITHER add the missing visual to the section, OR rewrite the "
                "  narration sentence to match what's drawn, OR move the sentence "
                "  to a section whose visualization matches it.\n"
                "• Match numerical values (if narration says vector (3,4), the "
                "  code must place a vector at (3,4), not (3,2)).\n\n"
                "Return the full revised JSON: scene_name, python_code, narration. "
                "JSON only."
            )
        else:
            user_msg = (
                "Your last attempt had a problem. Please revise and return a fixed "
                "JSON object matching the schema. JSON only."
            )

        messages.append({"role": "user", "content": user_msg})
    return messages
