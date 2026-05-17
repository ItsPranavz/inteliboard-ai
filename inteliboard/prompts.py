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


_NO_LATEX_CONSTRAINT = """\

═════════════════════════════════════════════════════════════════════════
⚠️  ENVIRONMENT CONSTRAINT — LaTeX is NOT INSTALLED on this machine
═════════════════════════════════════════════════════════════════════════

`latex` (and `pdflatex`) are unavailable. This means **`MathTex` and
`Tex` WILL CRASH the render** with `FileNotFoundError: 'latex'`. You
MUST NOT use them. Anywhere in this codebase where MANIM_SKILL says to
use MathTex, you instead use `Text` (Pango) with Unicode math glyphs.

**Forbidden in this run:** `MathTex(...)`, `Tex(...)`,
`TransformMatchingTex`, `set_color_by_tex`, anything LaTeX-dependent.

**Required substitutions:**

| LaTeX intent | Use instead |
|---|---|
| `MathTex(r"a^2 + b^2 = c^2")` | `Text("a² + b² = c²", font="sans")` |
| `MathTex(r"\\sin^2 \\theta + \\cos^2 \\theta = 1")` | `Text("sin²θ + cos²θ = 1")` |
| `MathTex(r"\\int_0^1 x^2 dx")` | `Text("∫₀¹ x² dx")` |
| `MathTex(r"\\frac{d}{dx}")` | `Text("d/dx")` or `Text("dy/dx")` |
| `MathTex(r"\\lim_{x\\to 0}")` | `Text("lim (x→0)")` |
| `MathTex(r"\\sum_{i=0}^n")` | `Text("Σᵢ₌₀ⁿ")` |
| `MathTex(r"\\sqrt{x}")` | `Text("√x")` |
| `TransformMatchingTex(a, b)` | `ReplacementTransform(a, b)` on `Text` mobjects |

**Unicode math glyph cheat sheet** (these all work in `Text` via Pango):
- Operators: × ÷ ± ∓ · ≠ ≤ ≥ ≈ ≡ ∝ ∞
- Greek: α β γ δ ε ζ η θ ι κ λ μ ν ξ π ρ σ τ φ χ ψ ω Α Β Γ Δ Θ Λ Σ Φ Ω
- Calculus: ∂ ∇ ∫ ∮ ∑ ∏ ′ ″ ‴
- Set/logic: ∈ ∉ ⊂ ⊆ ∪ ∩ ∧ ∨ ¬ ∀ ∃
- Subscripts: ₀ ₁ ₂ ₃ ₄ ₅ ₆ ₇ ₈ ₉ ₐ ₑ ₕ ᵢ ⱼ ₖ ₗ ₘ ₙ ₒ ₚ ᵣ ₛ ₜ ᵤ ᵥ ₓ
- Superscripts: ⁰ ¹ ² ³ ⁴ ⁵ ⁶ ⁷ ⁸ ⁹ ⁺ ⁻ ⁼ ⁽ ⁾ ⁿ
- Fractions: ½ ⅓ ⅔ ¼ ¾ ⅕ ⅖ ⅗ ⅘ ⅙ ⅛
- Arrows: → ← ↔ ⇒ ⇐ ⇔ ↦ ↗ ↘

If a formula cannot be cleanly written with these glyphs (e.g. complex
nested fractions, integrals with multiple limits), build it from a
`VGroup` of `Text` mobjects arranged with `.arrange(...)` —
`numerator.next_to(bar, UP)`, `denominator.next_to(bar, DOWN)`, etc.

The viewer cares about clarity, not LaTeX kerning. A `Text("a² = b² + c²")`
rendered cleanly is better than a crashed render.
"""


# Short, loud preamble injected at the VERY TOP of the system prompt when
# latex isn't available. The longer constraint block goes at the bottom
# (after MANIM_SKILL) so the LLM sees the rule twice — once before reading
# the skill (priming) and once after (overriding any MathTex guidance in
# MANIM_SKILL).
_NO_LATEX_PREAMBLE = """\
═════════════════════════════════════════════════════════════════════════
⚠️  CRITICAL ENVIRONMENT CONSTRAINT — `latex` IS NOT INSTALLED
═════════════════════════════════════════════════════════════════════════

DO NOT use `MathTex`, `Tex`, `TransformMatchingTex`, or `set_color_by_tex`
anywhere in your output. Manim cannot render them — the render WILL crash
with `FileNotFoundError: 'latex'` and the run will fail.

ALSO FORBIDDEN — IMPLICIT LATEX (these silently invoke `latex`):

• `Axes(..., axis_config={"include_numbers": True})` WITHOUT
  `"label_constructor": Text` in the same dict. Tick labels render via
  MathTex by default. Always pass `"label_constructor": Text`.
• `NumberLine(include_numbers=True, ...)` without `label_constructor=Text`.
• `axes.get_axis_label("x")`, `axes.get_x_axis_label(...)`,
  `axes.get_y_axis_label(...)`, `axes.get_graph_label(curve, "...")` —
  all of these wrap the label in MathTex. Use
  `Text("x", font_size=20).next_to(axes.x_axis, DOWN, buff=0.3)` instead.
• `Title("...")` — uses Tex internally. Use
  `Text("...", font_size=36).to_edge(UP, buff=0.5)` instead.
• `axes.add_coordinates()` — same issue. Don't call it.

REQUIRED PATTERN for axes:

```python
# RIGHT — Pango Text for tick labels, no latex
axes = Axes(
    x_range=[0, 5, 1], y_range=[0, 5, 1],
    x_length=6, y_length=4,
    axis_config={
        "include_numbers": True,
        "label_constructor": Text,   # ← required
        "font_size": 18,
    },
)
# Axis labels: build with Text + next_to, never get_axis_label
x_label = Text("Stock price", font_size=20).next_to(axes.x_axis, DOWN, buff=0.3)
y_label = Text("Payoff", font_size=20).next_to(axes.y_axis, LEFT, buff=0.3).rotate(PI/2)
self.add(axes, x_label, y_label)
```

For equations, use `Text(...)` with Unicode math glyphs: a² + b² = c²,
sin²θ + cos²θ = 1, ∫₀¹ x² dx, π, θ, Σ, →, ±, etc. The full substitution
table and glyph cheat sheet is at the BOTTOM of this system prompt.

Anywhere MANIM_SKILL (below) mentions MathTex, Tex, Title, or
get_axis_label, you must mentally substitute the no-LaTeX equivalents
above. This rule WINS over MANIM_SKILL where they conflict.

═════════════════════════════════════════════════════════════════════════
"""


def _build_system_prompt(
    difficulty: str,
    length_band: str,
    style: str,
    has_latex: bool = True,
) -> str:
    parts: list[str] = []
    if not has_latex:
        # Top-of-prompt preamble — primes the LLM BEFORE it reads
        # MANIM_SKILL's MathTex guidance.
        parts.append(_NO_LATEX_PREAMBLE)
    parts.append(
        _INSTRUCTIONS_TEMPLATE.format(
            difficulty=difficulty,
            length_band=length_band,
            style=style,
        )
    )
    parts.append("")
    parts.append(_MANIM_SKILL)
    if not has_latex:
        # Detailed constraint with substitution table + glyph cheat sheet.
        parts.append(_NO_LATEX_CONSTRAINT)
    return "\n\n".join(parts)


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
    repair_frames: "list[tuple[str, str]] | None" = None,
    graphics_block: str = "",
    has_latex: bool = True,
) -> list[dict[str, Any]]:
    """Assemble chat messages: system + few-shot + (plan + user) (+ optional repair).

    `graphics_block` (when non-empty) is the pre-rendered EXTERNAL GRAPHICS
    block from `graphics.format_assets_for_codegen` — local paths the coder
    must load via ImageMobject / SVGMobject (see MANIM_SKILL §6e).

    `has_latex=False` injects a hard constraint forbidding MathTex/Tex —
    the local machine lacks `latex` and any LaTeX-using code crashes the
    renderer with FileNotFoundError.
    """
    system_prompt = _build_system_prompt(
        difficulty, length_band, style, has_latex=has_latex
    )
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

        graphics_section = (
            f"\n\n{graphics_block}\n"
        ) if graphics_block else ""

        user_msg = (
            f"Concept: {user_prompt}\n\n"
            "Plan to implement (from the planning phase — follow it exactly):\n\n"
            f"{plan_summary}"
            f"{catalog_section}"
            f"{graphics_section}\n"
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

        # ───── ONE consolidated repair branch ─────
        # Two pre-render keys (stderr, precheck_summary) plus a single
        # post-render key (qa_issues) carry every kind of feedback the
        # downstream pipeline produces. The repair LLM gets the broken
        # code + a structured diagnosis + (when available) the actual
        # rendered frames as multimodal image parts.
        if "stderr" in repair_context:
            stderr = repair_context["stderr"]
            user_msg = (
                "Your last scene FAILED TO RENDER. Manim stderr (last lines):\n"
                f"```\n{stderr[-2000:]}\n```\n\n"
                "Diagnose the bug from the traceback and return a fixed JSON "
                "object matching the schema. Common causes:\n"
                "• Wrong API: a Manim function was renamed or removed.\n"
                "• LaTeX call when `latex` is missing (use Text + Unicode).\n"
                "• Indentation / missing import / typo.\n\n"
                "Return JSON only — no prose."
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
                "• If `self.next_section(...)` is missing on a boundary: add it.\n"
                "• If the static check flagged `latex_missing`: replace MathTex/Tex "
                "  with `Text(...)` + Unicode math; for axis_config with "
                "  `include_numbers=True`, also pass `label_constructor=Text`.\n"
                "• If `missing_cleanup`: add `self.play(FadeOut(...))` on still-"
                "  visible mobjects BEFORE the next `self.next_section(...)`.\n"
                "• If `dimensional_mismatch`: either rewrite the narration to be "
                "  2D-faithful OR use `class X(ThreeDScene)` + `ThreeDAxes`.\n"
                "• If `dwell`: add `self.wait(2.0)` at the END of the reveal section.\n"
                "• If `layout`: pin titles via `.to_edge(UP, buff=0.4)` and don't "
                "  stack two mobjects at ORIGIN without FadeOut between them.\n\n"
                "Return the full revised JSON: scene_name, python_code, narration. "
                "JSON only."
            )
        elif "qa_issues" in repair_context:
            # Unified post-render repair. Each issue carries its own
            # per-finding `fix` hint from the vision LLM (overlap,
            # sync_check, semantic_qa all emit one) so we no longer need
            # a long fallback fix-table here. Frames attach below as
            # multimodal image parts — the LLM SEES the broken thing.
            qa = repair_context["qa_issues"]
            failing_label = (repair_context.get("failing_sections_label") or "").strip()
            scope_directive = ""
            if failing_label:
                scope_directive = (
                    f"⚠️ **SCOPE OF REWRITE — strict.** Only sections "
                    f"{failing_label} are failing. EVERY OTHER section "
                    f"(every block between two `self.next_section(...)` "
                    f"markers that isn't named above) MUST be returned "
                    f"BYTE-FOR-BYTE IDENTICAL to your previous attempt. "
                    f"Do NOT 'improve', refactor, or re-style passing "
                    f"sections — they already pass QA and any change "
                    f"risks breaking them. Focus all your effort on the "
                    f"failing section(s).\n\n"
                )
            user_msg = (
                "Your last scene rendered, but POST-RENDER VISUAL QA found "
                "problems. The attached frames are the actual rendered "
                "frames; compare them to the plan:\n\n"
                f"{qa}\n\n"
                f"{scope_directive}"
                "Act on each `fix:` hint above EXACTLY — don't paraphrase a "
                "named Manim construct. Captions only at "
                "`.to_edge(DOWN, buff=0.4)`, one at a time, FadeOut the "
                "previous before showing the next. Mobjects must stay "
                "inside x ∈ [-7.1, 7.1], y ∈ [-4, 4].\n\n"
                "Return the full revised JSON: scene_name, python_code, "
                "narration. JSON only."
            )
        else:
            user_msg = (
                "Your last attempt had a problem. Please revise and return a fixed "
                "JSON object matching the schema. JSON only."
            )

        # If the caller supplied frame paths (the actual rendered frames
        # the QA flagged), attach them as multimodal image parts to the
        # repair user message so the LLM SEES what it produced rather
        # than only reading a text diagnosis. Vision-equipped models
        # (Claude, Gemini, GPT-4o) handle this; text-only models ignore
        # the image parts gracefully.
        if repair_frames:
            from pathlib import Path as _Path
            from ._image_util import encode_for_vision
            content_parts: list[dict[str, Any]] = [{"type": "text", "text": user_msg}]
            for caption, path in repair_frames:
                p = _Path(path)
                if not p.is_file():
                    continue
                image_url = encode_for_vision(p)
                content_parts.append(
                    {"type": "text", "text": f"\n[Frame: {caption}]"}
                )
                content_parts.append({
                    "type": "image_url",
                    "image_url": {"url": image_url},
                })
            messages.append({"role": "user", "content": content_parts})
        else:
            messages.append({"role": "user", "content": user_msg})
    return messages
