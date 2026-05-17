"""Gradio web UI for InteliBoard AI.

Two-button flow:
  • LEFT  "Create Video"  — runs question generation only.
  • RIGHT "Generate Video" — sits at the bottom of the questions panel,
                              triggers the actual pipeline.

State machine (controls which button is interactive):
  idle               → left enabled,        right hidden
  generating-q       → left disabled,       right hidden
  questions-ready    → left disabled,       right enabled
  rendering          → left disabled,       right disabled
  done               → left enabled (reset), right hidden

Radios start UNselected (`value=None`) so there's no implicit "(skip)"
default; an unanswered question is just skipped. The right button is
always clickable once questions appear, so users who want to skip
everything can click straight through.

Loader policy: a single in-panel status banner. Gradio's progress overlay
is suppressed (`show_progress="hidden"`) so it never stacks on top of
our banner.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Literal

import gradio as gr
import uvicorn
from dotenv import load_dotenv
from fastapi import FastAPI
from pydantic import BaseModel, Field

from inteliboard import RenderFailedError, run_best_of_n, run_pipeline
from inteliboard.cost_estimate import estimate as cost_estimate, format_for_ui as cost_format
from inteliboard.llm import make_client, resolve_model
from inteliboard.overlap_check import DEFAULT_VISION_MODEL
from inteliboard.planning import DEFAULT_PLANNING_MODEL, DEFAULT_REPAIR_MODEL
from inteliboard.precheck import DEFAULT_PRECHECK_MODEL
from inteliboard.questions import format_answers, make_questions
from inteliboard.tts import DEFAULT_VOICE


# ───────────────────────── API request/response schemas ─────────────────────
# Pydantic models drive both runtime validation AND the auto-generated
# OpenAPI / Swagger docs at /docs. Every field has a real description and
# a real type — no `Any`, no "1st Api component".


class GetQuestionsRequest(BaseModel):
    """Step 1 input: the concept to ask clarifying questions about."""

    concept: str = Field(
        ...,
        description="The concept to explain. Required, must be non-empty.",
        examples=["Explain the Pythagorean theorem"],
    )
    difficulty: Literal["beginner", "intermediate", "advanced"] = Field(
        "intermediate",
        description="Target audience difficulty. Shapes the planner's "
        "vocabulary, formula complexity, and worked-example depth.",
    )
    length: Literal["auto", "short", "medium", "long"] = Field(
        "auto",
        description="Video length band: short=15-30s, medium=30-60s, "
        "long=60-120s. `auto` lets the planner pick.",
    )
    style: Literal[
        "auto", "technical", "storytelling", "socratic",
        "example-driven", "visual-first", "historical",
    ] = Field(
        "auto",
        description="Explanation archetype that biases the planner's narrative arc.",
    )
    planning_model: str = Field(
        "",
        description="Override the planner model (OpenRouter id). "
        "Empty string → server default (`deepseek/deepseek-v3.2`).",
    )


class QuestionItem(BaseModel):
    """One clarifying question returned by `/api/get_questions`."""

    index: int = Field(..., description="0-based position in the questions list.")
    text: str = Field(..., description="The question to display to the user.")
    options: list[str] = Field(
        default_factory=list,
        description="Multi-choice options. Empty list means free-text only.",
    )
    field: str = Field(
        ...,
        description="The EXACT field name to use for this answer in step 2: "
        "`response_1`, `response_2`, etc. Use this to wire UI → API correctly.",
    )


class GetQuestionsResponse(BaseModel):
    """Step 1 output: clarifying questions + the fixed slot count."""

    concept: str = Field(..., description="Echoes the request's `concept`.")
    max_responses: int = Field(
        5,
        description="Always 5. The step-2 schema has exactly 5 `response_N` slots; "
        "any unused slot should be sent as an empty string.",
    )
    question_count: int = Field(
        ...,
        description="How many questions actually came back (can be < `max_responses`).",
    )
    questions: list[QuestionItem] = Field(
        default_factory=list,
        description="Questions to render. Order matches `index`.",
    )
    error: str | None = Field(
        None,
        description="Non-null on failure (concept empty, planner errored, etc).",
    )


class RenderVideoRequest(BaseModel):
    """Step 2 input: concept + the (up to 5) clarifying answers + settings."""

    concept: str = Field(
        ...,
        description="The concept to explain — should match what you passed to "
        "`/api/get_questions` (or any new concept if you skipped step 1).",
        examples=["Explain the Pythagorean theorem"],
    )
    response_1: str = Field(
        "",
        description="Answer to `questions[0]` from step 1. Pass the option label "
        "(for multi-choice) or any free-text. Empty string = skip.",
    )
    response_2: str = Field("", description="Answer to `questions[1]`. Empty = skip.")
    response_3: str = Field("", description="Answer to `questions[2]`. Empty = skip.")
    response_4: str = Field("", description="Answer to `questions[3]`. Empty = skip.")
    response_5: str = Field("", description="Answer to `questions[4]`. Empty = skip.")

    difficulty: Literal["beginner", "intermediate", "advanced"] = Field(
        "intermediate", description="Audience difficulty (see step 1).",
    )
    length: Literal["auto", "short", "medium", "long"] = Field(
        "auto", description="Target length band (see step 1).",
    )
    style: Literal[
        "auto", "technical", "storytelling", "socratic",
        "example-driven", "visual-first", "historical",
    ] = Field("auto", description="Explanation archetype (see step 1).")
    quality: Literal["l", "m", "h"] = Field(
        "m",
        description="Render quality: l=480p15 / m=720p30 / h=1080p60. "
        "Higher = slower + larger files.",
    )
    narrate: bool = Field(
        True,
        description="Synthesize TTS voiceover and mux it onto the video.",
    )
    voice: str = Field(
        DEFAULT_VOICE,
        description="Microsoft Edge TTS voice id. List with "
        "`python -m edge_tts --list-voices`.",
    )
    self_critique: bool = Field(
        False,
        description="One extra DeepSeek pass that re-scores its own plan and "
        "revises the weakest rubric dimension. Adds ~$0.002.",
    )
    enable_graphics: bool = Field(
        False,
        description="Allow planner to request matplotlib charts, Wikimedia "
        "stock images, or Iconify SVG icons per section. Each fetched asset is "
        "vetted by the vision LLM before code-gen sees the path.",
    )
    strict_layout: bool = Field(
        True, description="Run post-render vision-LLM overlap check.",
    )
    strict_sync: bool = Field(
        True,
        description="Run audio-visual sync + insight-frame + per-section semantic QA.",
    )
    strict_precheck: bool = Field(
        True, description="Run pre-render static + semantic checks.",
    )
    skip_planning: bool = Field(
        False,
        description="Skip the planning phase entirely. Much faster, much lower quality.",
    )
    max_retries: int = Field(
        3, ge=0, le=8,
        description="Total render attempts before giving up.",
    )
    model: str = Field(
        "",
        description="Override code-gen model. Empty → `deepseek/deepseek-v3.2`.",
    )
    planning_model: str = Field("", description="Override planner model. Empty → default.")
    repair_model: str = Field(
        "",
        description="Override the repair model. Empty → `anthropic/claude-haiku-4.5`.",
    )
    vision_model: str = Field(
        "",
        description=(
            "Override the vision-QA model (overlap / sync / per-section "
            "semantic checks). Must be a multimodal model. Empty → "
            "`google/gemini-2.5-flash`."
        ),
    )
    precheck_model: str = Field(
        "",
        description=(
            "Override the asset-vetting model (used only when "
            "`enable_graphics=true` to vet fetched stock images). Empty → "
            "`google/gemini-2.5-flash`."
        ),
    )


class RenderVideoResponse(BaseModel):
    """Step 2 output: paths to the produced artifacts."""

    ok: bool = Field(..., description="True on success, False on any pipeline failure.")
    mp4_path: str | None = Field(
        None,
        description="Absolute path to the final MP4 on the server's filesystem. "
        "Null on failure.",
    )
    scene_path: str | None = Field(
        None,
        description="Absolute path to the generated `<SceneName>.py` source file.",
    )
    plan_path: str | None = Field(
        None,
        description="Absolute path to the structured plan JSON (planning phase output).",
    )
    narrated: bool = Field(
        False,
        description="True iff a TTS voiceover was successfully muxed onto the video.",
    )
    error: str | None = Field(
        None,
        description="Diagnostic message on failure (null when `ok=true`).",
    )

load_dotenv()
# Mirror the package default. INTELIBOARD_MODEL takes precedence if set.
DEFAULT_MODEL = os.environ.get("INTELIBOARD_MODEL", "deepseek/deepseek-v3.2")
OUTPUT_DIR = Path(__file__).parent / "output"

VOICE_CHOICES = [
    "en-US-AndrewNeural",       # friendly explainer male
    "en-US-AriaNeural",         # warm conversational female
    "en-US-GuyNeural",           # calm neutral male
    "en-US-AvaNeural",           # bright young female
    "en-US-ChristopherNeural",   # confident male
    "en-GB-RyanNeural",          # UK male, professorial
    "en-GB-SoniaNeural",         # UK female
    "en-AU-NatashaNeural",       # AU female
]
DIFFICULTY_CHOICES = ["beginner", "intermediate", "advanced"]
LENGTH_CHOICES = ["auto", "short", "medium", "long"]
STYLE_CHOICES = [
    "auto", "technical", "storytelling", "socratic",
    "example-driven", "visual-first", "historical",
]

NUM_Q_SLOTS = 5

# Maximum number of best-of-N candidate videos we render in parallel.
# The Advanced-settings slider has max=4; we pre-create one
# `gr.Video` widget for each so the UI can surface ranked candidates
# without recreating components at runtime.
MAX_N_PARALLEL = 4

_CSS = """
/* Status banner + questions panel — strip ALL Gradio chrome (background,
   border, shadow) from the wrapper AND every descendant container so the
   text sits directly on the page background. Form controls (radio,
   textbox) inside the questions panel keep their own native chrome. */
#inteliboard-status,
#inteliboard-status > *,
#inteliboard-status .prose,
#inteliboard-status .gradio-markdown,
#inteliboard-status .gradio-markdown > *,
.inteliboard-questions,
.inteliboard-questions > *,
.inteliboard-questions > .block,
.inteliboard-questions > .form,
.inteliboard-questions .gradio-markdown,
.inteliboard-questions .gradio-markdown > *,
.inteliboard-questions .prose {
    background: transparent !important;
    background-color: transparent !important;
    border: none !important;
    box-shadow: none !important;
}
#inteliboard-status { padding: 4px 0; margin-bottom: 12px; }
#inteliboard-status .prose { margin: 0 !important; }
#inteliboard-status h3 { margin: 0 0 6px 0; font-size: 1.05em; }

/* Questions panel — proper padding inside the box and breathing room
   between the "Refine the brief" heading, its descriptive paragraph,
   and the first question. */
.inteliboard-questions {
    padding: 18px 22px 22px 22px !important;
    gap: 14px;
}
.inteliboard-questions > * {
    margin-left: 0 !important;
    margin-right: 0 !important;
}
.inteliboard-questions .gradio-markdown p { margin: 6px 0 !important; }
.inteliboard-questions .gradio-markdown h3,
.inteliboard-questions .gradio-markdown h4 {
    /* The "Refine the brief" heading — give it space below. */
    margin: 0 0 12px 0 !important;
}
.inteliboard-questions > .gradio-markdown:nth-of-type(2) {
    /* The descriptive paragraph that follows the heading — give it
       extra space before the first question block. */
    margin-bottom: 14px !important;
}

/* Each question slot is wrapped in a `.ib-question-block` Group.
   Internal padding (top + left especially) so the question text and
   its widgets don't hug the corner; vertical spacing between adjacent
   blocks via the adjacent-sibling selector. Transparent so the panel
   keeps its single visual surface. */
.ib-question-block {
    background: transparent !important;
    border: none !important;
    box-shadow: none !important;
    padding: 14px 0 0 12px !important;
}
.ib-question-block + .ib-question-block {
    margin-top: 22px !important;
}
.ib-question-block > * + * { margin-top: 8px !important; }
/* Pad the question MARKDOWN text specifically — this is the "Q1. ..."
   line. Push it down a touch from the block's top edge for breathing
   room before the radio options below. */
.ib-question-block > .gradio-markdown {
    padding: 4px 4px 8px 4px !important;
    margin: 0 !important;
}

/* Generated-explainer Video — lives at the TOP of the right column.
   When hidden, takes no space. When visible, sits flush at the top so
   it aligns with the prompt textbox on the left. */
#ib-output-video {
    margin: 0 0 14px 0 !important;
    padding: 0 !important;
    align-self: flex-start !important;
    flex-grow: 0 !important;
}
#ib-output-video > .wrap,
#ib-output-video > div {
    margin-top: 0 !important;
    padding-top: 0 !important;
}
#inteliboard-status { flex-grow: 0 !important; }

/* Rotating loader used inside the status banner during the long render.
   The spinner itself is a single ring with an accent-colored top arc that
   rotates. The label has three trailing dots animated via ::after so the
   user sees liveness even when the terminal is the only place real
   progress is being printed. */
.ib-spinner {
    width: 32px; height: 32px;
    margin: 12px auto;
    border-radius: 50%;
    border: 3px solid var(--border-color-primary, #d0d0d0);
    border-top-color: var(--color-accent, #2563eb);
    animation: ib-spin 0.85s linear infinite;
}
@keyframes ib-spin { to { transform: rotate(360deg); } }
.ib-spinner-row {
    display: flex; flex-direction: column; align-items: center;
    padding: 20px 0;
}
.ib-spinner-label {
    margin-top: 10px;
    font-size: 0.95em;
    opacity: 0.8;
    letter-spacing: 0.02em;
    /* Subtle pulse on the label so even the text looks alive. */
    animation: ib-label-pulse 1.6s ease-in-out infinite;
}
.ib-spinner-label::after {
    /* Animated three-dot ellipsis appended to the label text. */
    display: inline-block;
    width: 1.4em;
    text-align: left;
    content: "";
    animation: ib-dots 1.4s steps(4, end) infinite;
}
@keyframes ib-dots {
    0%   { content: ""; }
    25%  { content: "."; }
    50%  { content: ".."; }
    75%  { content: "..."; }
    100% { content: ""; }
}
@keyframes ib-label-pulse {
    0%, 100% { opacity: 0.65; }
    50%      { opacity: 1.0; }
}

/* Accordion chevron — Gradio's Soft theme shows the icon at a diagonal
   angle in the closed state. Force it to a clean right-pointing chevron
   when closed, rotating 90° down when open. Multiple selectors cover
   Gradio v4/v5/v6 accordion DOM variations. */
.label-wrap > .icon,
button.label-wrap > .icon,
.gradio-accordion .label-wrap > .icon,
.gradio-accordion button.label-wrap > .icon,
details > summary .icon,
details > summary svg {
    transform: rotate(0deg) !important;
    transition: transform 0.2s ease !important;
}
.label-wrap.open > .icon,
button.label-wrap.open > .icon,
.gradio-accordion .label-wrap.open > .icon,
.gradio-accordion button.label-wrap.open > .icon,
details[open] > summary .icon,
details[open] > summary svg {
    transform: rotate(90deg) !important;
}
"""


def _collect_answers(questions, qa_values):
    """Build the {q,a} list from interleaved (radio, text) values.

    A radio left at None and an empty textbox both mean "no answer";
    those questions are simply skipped.
    """
    answers = []
    for i, q in enumerate(questions[:NUM_Q_SLOTS]):
        radio_val = qa_values[i * 2]
        text_val = qa_values[i * 2 + 1]
        if text_val and text_val.strip():
            answers.append({"q": q["text"], "a": text_val.strip()})
        elif radio_val:
            answers.append({"q": q["text"], "a": radio_val})
    return answers


def _status_html(headline: str, body: str) -> str:
    return f"### {headline}\n{body}"


def _status_error(headline: str, detail: str) -> str:
    return f"### {headline}\n```\n{detail}\n```"


def _status_spinner(label: str = "Rendering…") -> str:
    """A pure-CSS rotating loader, rendered through Gradio's Markdown HTML."""
    return (
        f'<div class="ib-spinner-row">'
        f'<div class="ib-spinner"></div>'
        f'<div class="ib-spinner-label">{label}</div>'
        f"</div>"
    )


with gr.Blocks(title="InteliBoard AI") as demo:
    questions_state = gr.State([])

    gr.Markdown(
        """
        # InteliBoard AI
        Turn any math, physics, or chemistry concept into a 3Blue1Brown-style explainer video.
        """
    )

    with gr.Row(equal_height=False):
        # ─────────────────────── LEFT: input form ───────────────────────
        with gr.Column(scale=1, min_width=380):
            prompt = gr.Textbox(
                label="What concept should I explain?",
                placeholder="e.g., Explain the Pythagorean theorem",
                lines=3,
            )

            with gr.Row():
                difficulty = gr.Dropdown(
                    choices=DIFFICULTY_CHOICES, value="intermediate",
                    label="Difficulty",
                )
                length = gr.Dropdown(
                    choices=LENGTH_CHOICES, value="auto",
                    label="Length",
                )
                style = gr.Dropdown(
                    choices=STYLE_CHOICES, value="auto",
                    label="Style",
                )

            with gr.Row():
                quality = gr.Radio(
                    choices=["l", "m", "h"], value="l",
                    label="Quality",
                    info="l = 480p15 (fast, ~30s) · m = 720p30 · h = 1080p60",
                )

            with gr.Row():
                narrate = gr.Checkbox(
                    value=True, label="Voice narration",
                )
                voice = gr.Dropdown(
                    choices=VOICE_CHOICES, value=DEFAULT_VOICE, label="Voice",
                )

            with gr.Accordion("Advanced settings", open=False):
                model = gr.Textbox(value=DEFAULT_MODEL, label="Code-gen model")
                planning_model = gr.Textbox(
                    value=DEFAULT_PLANNING_MODEL, label="Planning model",
                )
                repair_model = gr.Textbox(
                    value=DEFAULT_REPAIR_MODEL, label="Repair model",
                )
                vision_model = gr.Textbox(
                    value=DEFAULT_VISION_MODEL, label="Vision QA model",
                )
                precheck_model = gr.Textbox(
                    value=DEFAULT_PRECHECK_MODEL, label="Asset-vetting model",
                )
                max_retries = gr.Slider(
                    minimum=0, maximum=3, value=1, step=1,
                    label="Repair retries",
                )
                n_parallel = gr.Slider(
                    minimum=1, maximum=4, value=1, step=1,
                    label="Parallel candidates (best-of-N)",
                    info="Render N independent versions in parallel and "
                         "pick the best. N=1 is the standard single-pass "
                         "render. N=2-3 trades cost for higher final quality.",
                )
                use_judge = gr.Checkbox(
                    value=True, label="Judge-rank parallel candidates",
                    info="When N≥2, a judge LLM ranks the candidates and "
                         "shows them best-first.",
                )
                with gr.Row():
                    strict_precheck = gr.Checkbox(
                        value=True, label="Pre-render checks",
                    )
                    strict_layout = gr.Checkbox(
                        value=True, label="Layout QA",
                    )
                    strict_sync = gr.Checkbox(
                        value=True, label="Sync QA",
                    )
                skip_planning = gr.Checkbox(
                    value=False, label="Skip planning phase",
                    info="Faster but lower quality. Off by default.",
                )
                self_critique = gr.Checkbox(
                    value=False, label="Self-critique pass",
                    info="One extra DeepSeek pass to revise the weakest "
                         "rubric dimension. Off by default.",
                )
                enable_graphics = gr.Checkbox(
                    value=True, label="External graphics",
                    info="Let the planner request matplotlib charts, "
                         "Wikimedia / Pollinations.ai stock images, or "
                         "Iconify SVG icons per section. Each is vetted "
                         "by the vision LLM before use. ON by default — "
                         "uncheck for pure-Manim videos.",
                )

            cost_label = gr.Markdown(
                "**≈ $0.10 per render**",
                elem_id="ib-cost-label",
            )
            create_btn = gr.Button("Create Video", variant="primary", size="lg")

        # ─────────────────────── RIGHT: feedback panel ───────────────────────
        with gr.Column(scale=1, min_width=380):
            # Video widgets live at the TOP of the right column (above
            # status / questions) so when rendering finishes the
            # explainer sits at the very top of the right side, level
            # with the prompt textbox on the left. With best-of-N=K we
            # render up to K candidates and surface them as a stack of
            # video widgets, BEST FIRST. Up to MAX_N_PARALLEL widgets
            # are pre-created hidden; the on_generate handler shows the
            # ones that have a ranked path and labels them by rank.
            outputs: list[gr.Video] = []
            for _i in range(MAX_N_PARALLEL):
                _label = "Generated explainer" if _i == 0 else f"Candidate #{_i + 1}"
                outputs.append(gr.Video(
                    label=_label,
                    autoplay=False,
                    visible=False,
                    elem_id=f"ib-output-video-{_i}",
                ))
            # Alias for back-compat with the rest of this file.
            output = outputs[0]

            status_md = gr.Markdown(
                "### Ready\nFill in a concept on the left, pick your settings, and click **Create Video**.",
                elem_id="inteliboard-status",
            )

            with gr.Group(visible=False, elem_classes="inteliboard-questions") as questions_col:
                gr.Markdown("### Refine the brief")
                gr.Markdown(
                    "Pick what you want — leave the others alone if you don't care, "
                    "or just click **Generate Video** at the bottom to skip them all.",
                )
                q_widgets: list[tuple] = []
                for i in range(NUM_Q_SLOTS):
                    # Each question slot lives in its own Group so the
                    # `.ib-question-block` CSS rule can add vertical
                    # spacing between adjacent questions.
                    with gr.Group(elem_classes="ib-question-block"):
                        q_md = gr.Markdown(visible=False)
                        q_radio = gr.Radio(
                            choices=[], value=None, visible=False, label="",
                        )
                        q_text = gr.Textbox(
                            visible=False, label="…or type your own answer",
                            placeholder="(optional — overrides the radio choice)",
                        )
                    q_widgets.append((q_md, q_radio, q_text))

                generate_btn = gr.Button(
                    "Generate Video",
                    variant="primary", size="lg",
                    visible=False,
                )

    qa_io_components: list = []
    for q_md, q_radio, q_text in q_widgets:
        qa_io_components.extend([q_md, q_radio, q_text])

    qa_input_components: list = []
    for _, q_radio, q_text in q_widgets:
        qa_input_components.extend([q_radio, q_text])

    # ─────────────────────── handler 1: Create Video ───────────────────────
    # Triggered by the LEFT button. Generates clarifying questions only.
    def on_create(
        prompt_val, difficulty_val, length_val, style_val,
        planning_model_val,
    ):
        if not prompt_val or not prompt_val.strip():
            raise gr.Error("Enter a concept first, then click Create Video.")

        # Stage 1: disable button, clear panel, show status.
        yield {
            create_btn: gr.update(value="Generating questions…", interactive=False, variant="secondary"),
            generate_btn: gr.update(visible=False),
            questions_col: gr.update(visible=False),
            **{v: gr.update(visible=False, value=None) for v in outputs},
            status_md: gr.update(value=_status_html(
                "Generating clarifying questions",
                "Asking the planning model what it needs to know about this concept. "
                "Usually 5–15s.",
            ), visible=True),
            **{
                comp: gr.update(visible=False)
                for q_md, q_radio, q_text in q_widgets
                for comp in (q_md, q_radio, q_text)
            },
        }

        # Stage 2: actually fetch questions.
        try:
            client = make_client()
            model_id = (
                resolve_model(planning_model_val)
                if planning_model_val else DEFAULT_PLANNING_MODEL
            )
            questions = make_questions(
                client, model_id, prompt_val,
                difficulty=difficulty_val, length=length_val, style=style_val,
            )
        except Exception as e:
            yield {
                create_btn: gr.update(value="Create Video", interactive=True, variant="primary"),
                status_md: gr.update(value=_status_error(
                    "Couldn't generate questions",
                    f"{e}\n\nFix the issue and click Create Video again.",
                ), visible=True),
            }
            return

        # Stage 3: show questions + the right-side Generate button.
        update: dict = {
            questions_state: questions,
            create_btn: gr.update(
                value="Questions ready — answer on the right →",
                interactive=False, variant="secondary",
            ),
            status_md: gr.update(value=_status_html(
                f"{len(questions)} clarifying question(s) ready",
                "Pick options or type your own answers below — leave any of them "
                "alone to skip — then click **Generate Video** at the bottom.",
            ), visible=True),
            questions_col: gr.update(visible=True),
            generate_btn: gr.update(value="Generate Video", interactive=True, variant="primary", visible=True),
            **{v: gr.update(visible=False) for v in outputs},
        }
        for i, (q_md, q_radio, q_text) in enumerate(q_widgets):
            if i < len(questions):
                q = questions[i]
                update[q_md] = gr.update(
                    value=f"**Q{i+1}.** {q['text']}",
                    visible=True,
                )
                update[q_radio] = gr.update(
                    choices=list(q["options"]),
                    value=None,                  # no default — explicit user pick
                    visible=True,
                    label="Pick one (or leave blank to skip)",
                )
                update[q_text] = gr.update(value="", visible=True)
            else:
                update[q_md] = gr.update(visible=False)
                update[q_radio] = gr.update(visible=False)
                update[q_text] = gr.update(visible=False)
        yield update

    # ─────────────────────── handler 2: Generate Video ───────────────────────
    # Triggered by the RIGHT button (inside the questions panel). Runs the pipeline.
    def on_generate(
        questions_state_val,
        prompt_val, difficulty_val, length_val, style_val,
        quality_val, model_val, planning_model_val, repair_model_val,
        vision_model_val, precheck_model_val, max_retries_val,
        strict_precheck_val, strict_layout_val, skip_planning_val,
        narrate_val, voice_val, strict_sync_val,
        self_critique_val,
        enable_graphics_val,
        n_parallel_val, use_judge_val,
        *qa_values,
    ):
        # Stage 1: disable both buttons, hide the Refine-the-brief panel,
        # show rotating loader. (Long status text replaced by the spinner
        # — watch the terminal for live progress.)
        yield {
            create_btn: gr.update(value="Rendering…", interactive=False, variant="secondary"),
            generate_btn: gr.update(value="Rendering…", interactive=False, variant="secondary"),
            questions_col: gr.update(visible=False),
            status_md: gr.update(value=_status_spinner("Rendering"), visible=True),
            # Hide every output slot at the start of a render.
            **{v: gr.update(visible=False, value=None) for v in outputs},
        }

        answers = _collect_answers(questions_state_val or [], qa_values)
        extra_context = format_answers(answers)

        n_par = max(1, int(n_parallel_val or 1))
        # Final list of MP4 paths to surface (best-first). For N=1 it's
        # a single entry; for N>1 it's the judge-ranked candidates.
        ranked_paths: list[Path] = []
        try:
            if n_par == 1:
                mp4 = run_pipeline(
                    prompt_val,
                    model=model_val or None,
                    planning_model=planning_model_val or None,
                    repair_model=repair_model_val or None,
                    precheck_model=precheck_model_val or None,
                    vision_model=vision_model_val or DEFAULT_VISION_MODEL,
                    quality=quality_val,
                    max_retries=int(max_retries_val),
                    output_dir=OUTPUT_DIR,
                    narrate=narrate_val,
                    voice=voice_val,
                    strict_layout=strict_layout_val,
                    strict_sync=strict_sync_val,
                    strict_precheck=strict_precheck_val,
                    difficulty=difficulty_val,
                    length=length_val,
                    style=style_val,
                    skip_planning=skip_planning_val,
                    self_critique=bool(self_critique_val),
                    enable_graphics=bool(enable_graphics_val),
                    extra_context=extra_context,
                )
                ranked_paths = [mp4]
            else:
                # Best-of-N: render N candidates in parallel sub-output-dirs
                # so each gets its own scene file + media tree. Then a
                # judge ranks them and we surface them best-first.
                def _one_run(i: int) -> Path:
                    sub_dir = OUTPUT_DIR / f"candidate_{i}"
                    return run_pipeline(
                        prompt_val,
                        model=model_val or None,
                        planning_model=planning_model_val or None,
                        repair_model=repair_model_val or None,
                        precheck_model=precheck_model_val or None,
                        vision_model=vision_model_val or DEFAULT_VISION_MODEL,
                        quality=quality_val,
                        max_retries=int(max_retries_val),
                        output_dir=sub_dir,
                        narrate=narrate_val,
                        voice=voice_val,
                        strict_layout=strict_layout_val,
                        strict_sync=strict_sync_val,
                        strict_precheck=strict_precheck_val,
                        difficulty=difficulty_val,
                        length=length_val,
                        style=style_val,
                        skip_planning=skip_planning_val,
                        self_critique=bool(self_critique_val),
                        enable_graphics=bool(enable_graphics_val),
                        extra_context=extra_context,
                    )
                client = make_client()
                ranked = run_best_of_n(
                    client,
                    concept=prompt_val,
                    n_parallel=n_par,
                    pipeline_call=_one_run,
                    work_dir=OUTPUT_DIR / "_judge_work",
                    judge_model=repair_model_val or DEFAULT_REPAIR_MODEL,
                    use_judge=bool(use_judge_val),
                )
                if not ranked.ordered_paths:
                    raise RenderFailedError(
                        ranked.summary, Path("(no candidates produced)"),
                    )
                ranked_paths = list(ranked.ordered_paths)
                mp4 = ranked_paths[0]
                print(f"[best-of-N] {ranked.summary}", flush=True)
                for rk, (p, r) in enumerate(
                    zip(ranked.ordered_paths, ranked.rationales)
                ):
                    print(f"  #{rk + 1}: {p}  {r}", flush=True)
        except RenderFailedError as e:
            yield {
                create_btn: gr.update(value="Create Video", interactive=True, variant="primary"),
                generate_btn: gr.update(value="Try Again", interactive=True, variant="primary"),
                status_md: gr.update(value=_status_error("Render failed after retries", str(e)), visible=True),
                **{v: gr.update(visible=False) for v in outputs},
            }
            return
        except Exception as e:
            yield {
                create_btn: gr.update(value="Create Video", interactive=True, variant="primary"),
                generate_btn: gr.update(value="Try Again", interactive=True, variant="primary"),
                status_md: gr.update(value=_status_error("Pipeline error", str(e)), visible=True),
                **{v: gr.update(visible=False) for v in outputs},
            }
            return

        # Done. Hide questions + status panel entirely so the video stack
        # sits flush with the top of the right column. Populate each
        # output slot with the corresponding ranked candidate; leave the
        # unused slots hidden.
        final_updates: dict = {
            create_btn: gr.update(value="Create Another Video", interactive=True, variant="primary"),
            generate_btn: gr.update(visible=False),
            questions_col: gr.update(visible=False),
            status_md: gr.update(value="", visible=False),
        }
        for slot_idx, vid in enumerate(outputs):
            if slot_idx < len(ranked_paths):
                # Re-label by rank when there's more than one candidate
                # so the user can tell which is the judge's #1.
                if len(ranked_paths) > 1:
                    label = (
                        "🏆 Best of " + str(len(ranked_paths))
                        if slot_idx == 0
                        else f"Candidate #{slot_idx + 1}"
                    )
                else:
                    label = "Generated explainer"
                final_updates[vid] = gr.update(
                    value=str(ranked_paths[slot_idx]),
                    visible=True,
                    label=label,
                )
            else:
                final_updates[vid] = gr.update(visible=False, value=None)
        yield final_updates

    # ─────────────────────── live cost preview ───────────────────────
    # Recomputes whenever any cost-affecting field changes.
    def _recompute_cost(
        model_val, planning_model_val, repair_model_val, vision_model_val,
        narrate_val, enable_graphics_val, skip_planning_val,
        quality_val, max_retries_val, strict_sync_val, strict_layout_val,
        n_parallel_val, use_judge_val,
    ) -> str:
        try:
            n_parallel = int(n_parallel_val or 1)
            b = cost_estimate(
                codegen_model=model_val or DEFAULT_MODEL,
                planning_model=planning_model_val or DEFAULT_PLANNING_MODEL,
                repair_model=repair_model_val or DEFAULT_REPAIR_MODEL,
                vision_model=vision_model_val or DEFAULT_VISION_MODEL,
                narrate=bool(narrate_val),
                enable_graphics=bool(enable_graphics_val),
                skip_planning=bool(skip_planning_val),
                quality=quality_val or "m",
                n_parallel=max(1, n_parallel),
                max_retries=int(max_retries_val or 0),
                strict_sync=bool(strict_sync_val),
                strict_layout=bool(strict_layout_val),
                use_judge=bool(use_judge_val) and n_parallel >= 2,
                enable_keyframe_check=True,
            )
            return cost_format(b, n_parallel=n_parallel)
        except Exception as e:
            return f"≈ (estimate unavailable: {e})"

    _cost_inputs = [
        model, planning_model, repair_model, vision_model,
        narrate, enable_graphics, skip_planning,
        quality, max_retries, strict_sync, strict_layout,
        n_parallel, use_judge,
    ]
    for _comp in _cost_inputs:
        _comp.change(
            fn=_recompute_cost,
            inputs=_cost_inputs,
            outputs=cost_label,
            show_progress="hidden",
            api_visibility="private",
        )

    # Initialize the cost label on page-load so the user sees the
    # estimate even before touching any control.
    demo.load(
        fn=_recompute_cost,
        inputs=_cost_inputs,
        outputs=cost_label,
        show_progress="hidden",
        api_visibility="private",
    )

    # NOTE: api_name=False on both UI handlers so they don't appear in the
    # auto-generated API docs. Their signatures leak internal UI plumbing
    # (param_18, value_36 markdown, ...) which is confusing for API
    # consumers. The two intentional API endpoints are registered below
    # via gr.api(...) and have clean signatures.
    create_btn.click(
        fn=on_create,
        inputs=[prompt, difficulty, length, style, planning_model],
        outputs=[
            create_btn, generate_btn, questions_col, *outputs, status_md,
            questions_state, *qa_io_components,
        ],
        show_progress="hidden",
        api_visibility="private",
    )

    generate_btn.click(
        fn=on_generate,
        inputs=[
            questions_state,
            prompt, difficulty, length, style,
            quality, model, planning_model, repair_model,
            vision_model, precheck_model, max_retries,
            strict_precheck, strict_layout, skip_planning,
            narrate, voice, strict_sync,
            self_critique,
            enable_graphics,
            n_parallel, use_judge,
            *qa_input_components,
        ],
        outputs=[
            create_btn, generate_btn, questions_col, *outputs, status_md,
        ],
        show_progress="hidden",
        api_visibility="private",
    )

    # ──────────────────────────── Public HTTP API ────────────────────────────
    # (Inline pure-Python functions; called by the FastAPI routes registered
    # at module level below. They live here to share the lexical scope with
    # the imports above. The FastAPI mount happens AFTER `with gr.Blocks()`
    # closes.)

    def api_get_questions(
        concept: str,
        difficulty: str = "intermediate",
        length: str = "auto",
        style: str = "auto",
        planning_model: str = "",
    ) -> dict:
        """Step 1 of the two-step API. Returns clarifying questions.

        Args:
            concept: The concept to explain. Required.
            difficulty: 'beginner' | 'intermediate' | 'advanced'.
            length: 'auto' | 'short' | 'medium' | 'long'.
            style: 'auto' | 'technical' | 'storytelling' | 'socratic' |
                   'example-driven' | 'visual-first' | 'historical'.
            planning_model: OpenRouter model id (empty → default).

        Returns:
            {
              "concept": str,
              "max_responses": int,            # fixed at NUM_Q_SLOTS (5)
              "question_count": int,           # how many came back
              "questions": [
                {
                  "index": int,                # 0..max_responses-1
                  "text": str,                 # the question
                  "options": list[str],        # multi-choice; [] if free-text
                  "field": str,                # "response_1", "response_2", ...
                },
                ...
              ],
            }

        Notes:
            - Up to `max_responses=5` questions are returned. If fewer come
              back, the extra `response_N` fields in step 2 should be left
              as empty strings.
            - Costs ~$0.0005 (one DeepSeek Chat V3.1 planning call).
        """
        if not concept or not concept.strip():
            return {
                "concept": "",
                "max_responses": NUM_Q_SLOTS,
                "question_count": 0,
                "questions": [],
                "error": "concept must be a non-empty string",
            }
        client = make_client()
        q_model = planning_model or DEFAULT_PLANNING_MODEL
        try:
            qs = make_questions(
                client,
                resolve_model(q_model),
                concept,
                difficulty=difficulty,
                length=length,
                style=style,
            )
        except Exception as e:
            return {
                "concept": concept,
                "max_responses": NUM_Q_SLOTS,
                "question_count": 0,
                "questions": [],
                "error": f"question generation failed: {e}",
            }
        return {
            "concept": concept,
            "max_responses": NUM_Q_SLOTS,
            "question_count": len(qs),
            "questions": [
                {
                    "index": i,
                    "text": str(q.get("text", "")),
                    "options": list(q.get("options", []) or []),
                    "field": f"response_{i + 1}",
                }
                for i, q in enumerate(qs[:NUM_Q_SLOTS])
            ],
        }

    def api_render_video(
        concept: str,
        response_1: str = "",
        response_2: str = "",
        response_3: str = "",
        response_4: str = "",
        response_5: str = "",
        difficulty: str = "intermediate",
        length: str = "auto",
        style: str = "auto",
        quality: str = "m",
        narrate: bool = True,
        voice: str = DEFAULT_VOICE,
        self_critique: bool = False,
        enable_graphics: bool = False,
        strict_layout: bool = True,
        strict_sync: bool = True,
        strict_precheck: bool = True,
        skip_planning: bool = False,
        max_retries: int = 3,
        model: str = "",
        planning_model: str = "",
        repair_model: str = "",
        vision_model: str = "",
        precheck_model: str = "",
    ) -> dict:
        """Step 2 of the two-step API. Runs the full pipeline and returns the MP4 path.

        Args:
            concept: The concept to explain (same string as step 1). Required.
            response_1..response_5: Answers from the user. Strings only.
                - For multi-choice questions: pass the chosen option's label
                  (one of the `options` from step 1).
                - For free-text questions: pass any string.
                - Empty string ("") means "skip this question".
                The schema is fixed at 5 slots whether or not step 1 returned
                that many.
            difficulty, length, style, quality, narrate, voice,
            self_critique, enable_graphics, strict_layout, strict_sync,
            strict_precheck, skip_planning, max_retries, model,
            planning_model, repair_model: All match the CLI / UI semantics.

        Returns:
            {
              "ok": bool,
              "mp4_path": str | None,         # absolute path to the final MP4
              "scene_path": str | None,       # absolute path to the .py file
              "plan_path": str | None,        # absolute path to the .plan.json
              "narrated": bool,               # whether audio was muxed in
              "error": str | None,            # set when ok=false
            }

        Costs (approx): $0.01-0.05 per call depending on retries, narration,
        self_critique, enable_graphics, and quality.
        """
        if not concept or not concept.strip():
            return {
                "ok": False, "mp4_path": None, "scene_path": None,
                "plan_path": None, "narrated": False,
                "error": "concept must be a non-empty string",
            }

        # Pack non-empty responses as plain "Additional context" lines for
        # the planner. The fixed-slot schema is purely an API convenience;
        # internally we don't need to know which response answered which
        # question — the LLM treats them as free-text guidance.
        responses = [response_1, response_2, response_3, response_4, response_5]
        non_empty = [r.strip() for r in responses if r and r.strip()]
        extra_context = ""
        if non_empty:
            extra_context = "Additional context from the user:\n" + "\n".join(
                f"  • {r}" for r in non_empty
            )

        try:
            mp4 = run_pipeline(
                concept,
                model=model or None,
                planning_model=planning_model or None,
                repair_model=repair_model or None,
                precheck_model=precheck_model or None,
                vision_model=vision_model or DEFAULT_VISION_MODEL,
                quality=quality,
                max_retries=int(max_retries),
                output_dir=OUTPUT_DIR,
                narrate=bool(narrate),
                voice=voice,
                strict_layout=bool(strict_layout),
                strict_sync=bool(strict_sync),
                strict_precheck=bool(strict_precheck),
                difficulty=difficulty,
                length=length,
                style=style,
                skip_planning=bool(skip_planning),
                self_critique=bool(self_critique),
                enable_graphics=bool(enable_graphics),
                extra_context=extra_context,
            )
        except RenderFailedError as e:
            return {
                "ok": False, "mp4_path": None, "scene_path": None,
                "plan_path": None, "narrated": False,
                "error": f"render failed after retries: {e}",
            }
        except Exception as e:
            return {
                "ok": False, "mp4_path": None, "scene_path": None,
                "plan_path": None, "narrated": False,
                "error": f"pipeline error: {e}",
            }

        mp4_path = Path(str(mp4))
        scene_path = mp4_path.with_suffix(".py")
        plan_path = mp4_path.with_suffix(".plan.json")
        return {
            "ok": True,
            "mp4_path": str(mp4_path.resolve()),
            "scene_path": str(scene_path.resolve()) if scene_path.is_file() else None,
            "plan_path": str(plan_path.resolve()) if plan_path.is_file() else None,
            "narrated": bool(narrate) and mp4_path.name.endswith("_narrated.mp4"),
            "error": None,
        }


# ─────────────────────────── FastAPI public API ────────────────────────────
# Two POST endpoints with full Pydantic models → auto-generated OpenAPI /
# Swagger docs at /docs (and ReDoc at /redoc). Every input field and every
# return field has a real description and a real type.

api_app = FastAPI(
    title="InteliBoard AI",
    summary="HTTP API for the 3Blue1Brown-style explainer-video generator.",
    description=(
        "Two-step API:\n\n"
        "1. **`POST /api/get_questions`** — submit a concept, get up to 5 "
        "   clarifying questions back.\n"
        "2. **`POST /api/render_video`** — submit the concept again plus the "
        "   answers in fixed `response_1`..`response_5` slots; receive paths "
        "   to the rendered MP4 and the generated artifacts.\n\n"
        "All inputs use named keyword arguments. All outputs are typed dicts "
        "with documented fields — no `Any`, no positional `data` arrays.\n\n"
        "Full reference: see [API.md](https://github.com/ItsPranavz/inteliboard-ai/blob/main/API.md)."
    ),
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_tags=[{"name": "InteliBoard API", "description": "Two-step render pipeline."}],
)


@api_app.post(
    "/api/get_questions",
    response_model=GetQuestionsResponse,
    summary="Step 1 — fetch clarifying questions for a concept",
    description=(
        "Sends the concept (plus difficulty / length / style / planning model "
        "hints) to the planning LLM and returns up to 5 clarifying questions. "
        "Each question carries its index, text, multi-choice options (or an "
        "empty list for free-text), and the exact `response_N` field name to "
        "use when calling `/api/render_video`. Costs ~$0.0005 per call."
    ),
    tags=["InteliBoard API"],
)
def get_questions_route(req: GetQuestionsRequest) -> GetQuestionsResponse:
    result = api_get_questions(
        concept=req.concept,
        difficulty=req.difficulty,
        length=req.length,
        style=req.style,
        planning_model=req.planning_model,
    )
    return GetQuestionsResponse(**result)


@api_app.post(
    "/api/render_video",
    response_model=RenderVideoResponse,
    summary="Step 2 — run the full pipeline and return paths to the artifacts",
    description=(
        "Runs the planning → code-gen → render → multi-stage QA pipeline. "
        "Returns absolute paths to the produced MP4, generated `.py` scene "
        "file, and structured `.plan.json`. Typical wall-clock: 1–5 minutes. "
        "Cost: $0.02–0.05 baseline; $0.04–0.07 with `enable_graphics=true` "
        "and `self_critique=true`. Empty `response_N` slots are skipped."
    ),
    tags=["InteliBoard API"],
)
def render_video_route(req: RenderVideoRequest) -> RenderVideoResponse:
    result = api_render_video(
        concept=req.concept,
        response_1=req.response_1,
        response_2=req.response_2,
        response_3=req.response_3,
        response_4=req.response_4,
        response_5=req.response_5,
        difficulty=req.difficulty,
        length=req.length,
        style=req.style,
        quality=req.quality,
        narrate=req.narrate,
        voice=req.voice,
        self_critique=req.self_critique,
        enable_graphics=req.enable_graphics,
        strict_layout=req.strict_layout,
        strict_sync=req.strict_sync,
        strict_precheck=req.strict_precheck,
        skip_planning=req.skip_planning,
        max_retries=req.max_retries,
        model=req.model,
        planning_model=req.planning_model,
        repair_model=req.repair_model,
        vision_model=req.vision_model,
        precheck_model=req.precheck_model,
    )
    return RenderVideoResponse(**result)


# Mount Gradio inside the FastAPI app at root. Theme + CSS travel with
# the mount so the UI keeps its look.
demo.queue()
app = gr.mount_gradio_app(
    api_app, demo, path="/",
    theme=gr.themes.Soft(), css=_CSS,
)


if __name__ == "__main__":
    print("InteliBoard AI is live:")
    print("  UI:           http://127.0.0.1:7860/")
    print("  Swagger docs: http://127.0.0.1:7860/docs")
    print("  ReDoc:        http://127.0.0.1:7860/redoc")
    print("  OpenAPI JSON: http://127.0.0.1:7860/openapi.json")
    uvicorn.run(app, host="127.0.0.1", port=7860, log_level="warning")
