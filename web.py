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

import gradio as gr
from dotenv import load_dotenv

from inteliboard import RenderFailedError, run_pipeline
from inteliboard.llm import make_client, resolve_model
from inteliboard.overlap_check import DEFAULT_VISION_MODEL
from inteliboard.planning import DEFAULT_PLANNING_MODEL, DEFAULT_REPAIR_MODEL
from inteliboard.questions import format_answers, make_questions
from inteliboard.tts import DEFAULT_VOICE

load_dotenv()
DEFAULT_MODEL = os.environ.get("INTELIBOARD_MODEL", "deepseek/deepseek-chat-v3.1")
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

_CSS = """
/* Status banner — single visual block. */
#inteliboard-status {
    background: var(--block-background-fill);
    border: 1px solid var(--border-color-primary);
    border-radius: 12px;
    padding: 14px 18px;
    margin-bottom: 12px;
}
#inteliboard-status .prose { margin: 0 !important; }
#inteliboard-status h3 { margin: 0 0 6px 0; font-size: 1.05em; }

/* Questions panel — matches the status banner so child widgets sit in
   a visible padded card. NO !important on display/visibility properties
   so Gradio's `visible=False` (which sets display:none) wins cleanly and
   the panel collapses to zero space when not in use. */
.inteliboard-questions {
    background: var(--block-background-fill);
    border: 1px solid var(--border-color-primary);
    border-radius: 12px;
    padding: 16px 20px;
    gap: 12px;
}
.inteliboard-questions > * {
    margin-left: 0 !important;
    margin-right: 0 !important;
}
.inteliboard-questions .gradio-markdown p { margin: 6px 0 !important; }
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
                    info="short ≤30s · medium ≤60s · long ≤120s",
                )
                style = gr.Dropdown(
                    choices=STYLE_CHOICES, value="auto",
                    label="Style",
                )

            with gr.Row():
                quality = gr.Radio(
                    choices=["l", "m", "h"], value="m",
                    label="Quality",
                    info="l = 480p · m = 720p · h = 1080p",
                )

            with gr.Row():
                narrate = gr.Checkbox(
                    value=True, label="Voice narration",
                )
                voice = gr.Dropdown(
                    choices=VOICE_CHOICES, value=DEFAULT_VOICE, label="Voice",
                )

            with gr.Accordion("Advanced settings", open=False):
                model = gr.Textbox(
                    value=DEFAULT_MODEL,
                    label="Code-gen model",
                    info="OpenRouter model ID — first attempt uses this.",
                )
                planning_model = gr.Textbox(
                    value=DEFAULT_PLANNING_MODEL,
                    label="Planning model",
                )
                repair_model = gr.Textbox(
                    value=DEFAULT_REPAIR_MODEL,
                    label="Repair model (used on retries)",
                )
                max_retries = gr.Slider(
                    minimum=0, maximum=5, value=3, step=1,
                    label="Repair retries",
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

            create_btn = gr.Button("Create Video", variant="primary", size="lg")

        # ─────────────────────── RIGHT: feedback panel ───────────────────────
        with gr.Column(scale=1, min_width=380):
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
                    q_md = gr.Markdown(visible=False)
                    q_radio = gr.Radio(choices=[], value=None, visible=False, label="")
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

            output = gr.Video(label="Generated explainer", autoplay=False, visible=False)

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
            output: gr.update(visible=False, value=None),
            status_md: gr.update(value=_status_html(
                "Generating clarifying questions",
                "Asking the planning model what it needs to know about this concept. "
                "Usually 5–15 seconds.",
            )),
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
                )),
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
            )),
            questions_col: gr.update(visible=True),
            generate_btn: gr.update(value="Generate Video", interactive=True, variant="primary", visible=True),
            output: gr.update(visible=False),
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
        quality_val, model_val, planning_model_val, repair_model_val, max_retries_val,
        strict_precheck_val, strict_layout_val, skip_planning_val,
        narrate_val, voice_val, strict_sync_val,
        *qa_values,
    ):
        # Stage 1: disable both buttons, show rendering status.
        yield {
            create_btn: gr.update(value="Rendering…", interactive=False, variant="secondary"),
            generate_btn: gr.update(value="Rendering…", interactive=False, variant="secondary"),
            status_md: gr.update(value=_status_html(
                "Rendering — typically 1–5 minutes",
                "Pipeline: per-section TTS → code-gen → pre-render checks → render → "
                "layout QA → per-section mux → concat. Watch the terminal for live progress.",
            )),
            output: gr.update(visible=False, value=None),
        }

        answers = _collect_answers(questions_state_val or [], qa_values)
        extra_context = format_answers(answers)

        try:
            mp4 = run_pipeline(
                prompt_val,
                model=model_val or None,
                planning_model=planning_model_val or None,
                repair_model=repair_model_val or None,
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
                extra_context=extra_context,
            )
        except RenderFailedError as e:
            yield {
                create_btn: gr.update(value="Create Video", interactive=True, variant="primary"),
                generate_btn: gr.update(value="Try Again", interactive=True, variant="primary"),
                status_md: gr.update(value=_status_error("Render failed after retries", str(e))),
                output: gr.update(visible=False),
            }
            return
        except Exception as e:
            yield {
                create_btn: gr.update(value="Create Video", interactive=True, variant="primary"),
                generate_btn: gr.update(value="Try Again", interactive=True, variant="primary"),
                status_md: gr.update(value=_status_error("Pipeline error", str(e))),
                output: gr.update(visible=False),
            }
            return

        # Done. Hide questions, show video, re-enable left button as "Create Another".
        yield {
            create_btn: gr.update(value="Create Another Video", interactive=True, variant="primary"),
            generate_btn: gr.update(visible=False),
            questions_col: gr.update(visible=False),
            status_md: gr.update(value=_status_html(
                f"Done — {Path(str(mp4)).name}",
                "The rendered video is ready below. Click **Create Another Video** to start fresh.",
            )),
            output: gr.update(value=str(mp4), visible=True),
        }

    create_btn.click(
        fn=on_create,
        inputs=[prompt, difficulty, length, style, planning_model],
        outputs=[
            create_btn, generate_btn, questions_col, output, status_md,
            questions_state, *qa_io_components,
        ],
        show_progress="hidden",
    )

    generate_btn.click(
        fn=on_generate,
        inputs=[
            questions_state,
            prompt, difficulty, length, style,
            quality, model, planning_model, repair_model, max_retries,
            strict_precheck, strict_layout, skip_planning,
            narrate, voice, strict_sync,
            *qa_input_components,
        ],
        outputs=[
            create_btn, generate_btn, questions_col, output, status_md,
        ],
        show_progress="hidden",
    )


if __name__ == "__main__":
    # queue() is required for `yield`-based streaming updates to flush correctly.
    demo.queue().launch(theme=gr.themes.Soft(), css=_CSS)
