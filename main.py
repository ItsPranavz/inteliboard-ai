"""CLI entry point for InteliBoard AI."""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

from inteliboard import RenderFailedError, run_pipeline
from inteliboard.llm import make_client, resolve_model
from inteliboard.overlap_check import DEFAULT_VISION_MODEL
from inteliboard.planning import DEFAULT_PLANNING_MODEL, DEFAULT_REPAIR_MODEL
from inteliboard.precheck import DEFAULT_PRECHECK_MODEL
from inteliboard.questions import format_answers, make_questions, prompt_user_in_terminal
from inteliboard.tts import DEFAULT_VOICE


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="inteliboard",
        description="Generate a 3Blue1Brown-style explainer video from a concept prompt.",
    )
    parser.add_argument(
        "prompt",
        help='The concept to explain, e.g. "explain the Pythagorean theorem".',
    )
    parser.add_argument("--quality", choices=["l", "m", "h"], default="l",
                        help="Render quality: l=480p15 (default, fast ~30s), "
                             "m=720p30, h=1080p60.")
    parser.add_argument("--model", default=None,
                        help="Code-gen model. Defaults to $INTELIBOARD_MODEL or deepseek/deepseek-v3.2.")
    parser.add_argument("--planning-model", default=None,
                        help=f"Planning-phase model (default {DEFAULT_PLANNING_MODEL}, cheap + structured).")
    parser.add_argument("--repair-model", default=None,
                        help=f"Model used on retry attempts (default {DEFAULT_REPAIR_MODEL}, "
                             "stronger at iterative repair so retries actually fix things).")
    parser.add_argument("--max-retries", type=int, default=2,
                        help="Repair attempts on render / layout / sync failure (default 3).")
    parser.add_argument("--output-dir", default="output",
                        help="Where the .mp4, .py, and .plan.json land (default ./output).")
    parser.add_argument("--no-open", action="store_true",
                        help="Don't auto-open the resulting video in QuickTime.")

    # Pedagogy toggles
    parser.add_argument(
        "--difficulty",
        choices=["beginner", "intermediate", "advanced"],
        default="intermediate",
        help="Target audience difficulty level (default intermediate).",
    )
    parser.add_argument(
        "--length",
        choices=["auto", "short", "medium", "long"],
        default="auto",
        help=(
            "Length band: auto (LLM decides), short (<2 min), medium (2-5 min), "
            "long (5-10 min). Default auto."
        ),
    )
    parser.add_argument(
        "--style",
        choices=[
            "auto", "technical", "storytelling", "socratic",
            "example-driven", "visual-first", "historical",
        ],
        default="auto",
        help="Explanation style (default auto — LLM picks).",
    )
    parser.add_argument(
        "--no-planning",
        dest="skip_planning",
        action="store_true",
        help="Skip the planning phase and go straight to code-gen (faster, lower quality).",
    )
    parser.add_argument(
        "--self-critique",
        action="store_true",
        help="After initial planning, run one extra DeepSeek pass where the "
             "planner re-scores its own plan on the §9 rubric and revises the "
             "single weakest dimension. Adds ~$0.002 per run. Recommended for "
             "advanced topics or when initial rubric_score < 8/10.",
    )
    parser.add_argument(
        "--graphics",
        dest="enable_graphics",
        action="store_true",
        help="Enable EXTERNAL GRAPHICS — the planner may request "
             "matplotlib charts, Wikimedia Commons stock images, or Iconify "
             "SVG icons per section. Each fetched image is vetted by the "
             "vision LLM for relevance before being passed to code-gen "
             "(ImageMobject / SVGMobject). Off by default — most math topics "
             "are best with pure Manim primitives.",
    )
    parser.add_argument(
        "--questions",
        action="store_true",
        help="Before planning, ask 4-5 clarifying questions interactively. "
             "Each has multiple-choice options or free-text — answers focus the explanation.",
    )

    # Narration
    parser.add_argument("--narrate", action="store_true",
                        help="Add a TTS voiceover (free, via Microsoft Edge TTS) and mux onto the video.")
    parser.add_argument("--voice", default=DEFAULT_VOICE,
                        help=f"TTS voice ID (default {DEFAULT_VOICE}). "
                             "List voices with `python -m edge_tts --list-voices | grep en-`.")

    # QA toggles
    parser.add_argument(
        "--no-strict-layout",
        dest="strict_layout",
        action="store_false",
        default=True,
        help="Disable the post-render vision-LLM overlap check.",
    )
    parser.add_argument(
        "--no-strict-sync",
        dest="strict_sync",
        action="store_false",
        default=True,
        help="Disable the post-render audio-visual sync check (only relevant with --narrate).",
    )
    parser.add_argument(
        "--no-strict-precheck",
        dest="strict_precheck",
        action="store_false",
        default=True,
        help="Disable pre-render static + semantic checks (saves API cost; "
             "more likely to need expensive post-render retries).",
    )
    parser.add_argument(
        "--precheck-model",
        default=None,
        help=f"Model used for the semantic pre-render review (default {DEFAULT_PRECHECK_MODEL}, "
             "cheap text-only).",
    )
    parser.add_argument(
        "--vision-model",
        default=DEFAULT_VISION_MODEL,
        help=f"Vision model for layout / sync QA (default {DEFAULT_VISION_MODEL}).",
    )

    args = parser.parse_args()

    extra_context = ""
    if args.questions and not args.skip_planning:
        try:
            client = make_client()
            q_model = args.planning_model or DEFAULT_PLANNING_MODEL
            print(f"Generating clarifying questions via {q_model}...")
            questions = make_questions(
                client,
                resolve_model(q_model),
                args.prompt,
                difficulty=args.difficulty,
                length=args.length,
                style=args.style,
            )
            answers = prompt_user_in_terminal(questions)
            extra_context = format_answers(answers)
            if extra_context:
                print(f"Captured {sum(1 for line in extra_context.splitlines() if line.strip().startswith('A:'))} answer(s).")
        except Exception as e:
            print(f"Q&A step skipped due to error: {e}", file=sys.stderr)

    try:
        mp4_path = run_pipeline(
            args.prompt,
            model=args.model,
            planning_model=args.planning_model,
            repair_model=args.repair_model,
            precheck_model=args.precheck_model,
            quality=args.quality,
            max_retries=args.max_retries,
            output_dir=Path(args.output_dir),
            narrate=args.narrate,
            voice=args.voice,
            strict_layout=args.strict_layout,
            strict_sync=args.strict_sync,
            strict_precheck=args.strict_precheck,
            vision_model=args.vision_model,
            difficulty=args.difficulty,
            length=args.length,
            style=args.style,
            skip_planning=args.skip_planning,
            self_critique=args.self_critique,
            enable_graphics=args.enable_graphics,
            extra_context=extra_context,
        )
    except RenderFailedError as e:
        print(f"\nRender failed: {e}", file=sys.stderr)
        return 1

    print(f"\nVideo: {mp4_path}")

    if not args.no_open and sys.platform == "darwin":
        subprocess.run(["open", str(mp4_path)], check=False)

    return 0


if __name__ == "__main__":
    sys.exit(main())
