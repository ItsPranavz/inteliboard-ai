"""Orchestration: plan → per-section TTS → code-gen → PRE-RENDER CHECKS → render-with-sections → per-section mux + concat.

Two-way audio-video sync (the main fix here):
  1. Plan produces section narrations.
  2. We synthesize TTS per section FIRST, measuring actual durations.
  3. Those durations are fed into the code-gen prompt as HARD targets.
  4. Code-gen emits Manim code with `self.next_section(name=...)` markers.
  5. Renderer uses `--save_sections` so each section becomes its own MP4.
  6. Per-section: pad/trim video to match audio length, then mux.
  7. Concat all sections into the final muxed video.

Pre-render checks (static + semantic) still catch most issues cheaply.
Final post-render layout QA runs as ground-truth verification.
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from .llm import generate_scene, make_client, resolve_model
from .overlap_check import DEFAULT_VISION_MODEL, check_video
from .planning import (
    DEFAULT_PLANNING_MODEL,
    DEFAULT_REPAIR_MODEL,
    Difficulty,
    Length,
    Style,
    make_plan,
    save_plan,
    summarize_plan_for_codegen,
)
from .precheck import (
    DEFAULT_PRECHECK_MODEL,
    PrecheckReport,
    format_for_repair,
    semantic_check,
    static_check,
)
from .prompts import build_messages
from .renderer import render_scene
from .section_mux import assemble_video
from .sync_check import check_sync
from .tts import (
    DEFAULT_VOICE,
    align_sentences,
    mux_audio,
    synthesize,
    synthesize_per_section,
    synthesize_with_timestamps,
)

# How many pre-render fix iterations we allow per render attempt. Each iter
# is one code-gen call + one cheap semantic-check call (~$0.006, ~5s).
MAX_PRE_RENDER_ITERS = 2


class RenderFailedError(RuntimeError):
    """Raised when every retry has been exhausted without a successful render."""

    def __init__(self, stderr: str, scene_file: Path):
        super().__init__(
            f"Render failed after all retries. Last broken file: {scene_file}\n"
            f"--- stderr (last 500 chars) ---\n{stderr[-500:]}"
        )
        self.stderr = stderr
        self.scene_file = scene_file


def _run_prechecks(
    client,
    code: str,
    narration: str,
    plan_obj: dict | None,
    precheck_model: str,
    section_audio_durations: list[float] | None = None,
) -> tuple[PrecheckReport, PrecheckReport]:
    """Run static + semantic prechecks. Cheap, fast, no render.

    `section_audio_durations` (when provided) enables per-section sync
    verification: each section's code duration is compared against its
    measured TTS audio length, and `self.next_section()` markers are
    counted to ensure the renderer can slice the video correctly.
    """
    static_report = static_check(code, narration, plan_obj, section_audio_durations)
    semantic_report = semantic_check(
        client, code, plan_obj, narration, model=precheck_model
    )
    return static_report, semantic_report


def run_pipeline(
    user_prompt: str,
    *,
    model: str | None = None,
    planning_model: str | None = None,
    repair_model: str | None = None,
    precheck_model: str | None = None,
    quality: str = "m",
    max_retries: int = 3,
    output_dir: Path | str = "output",
    narrate: bool = False,
    voice: str = DEFAULT_VOICE,
    strict_layout: bool = True,
    strict_sync: bool = True,
    strict_precheck: bool = True,
    vision_model: str = DEFAULT_VISION_MODEL,
    difficulty: Difficulty = "intermediate",
    length: Length = "auto",
    style: Style = "auto",
    skip_planning: bool = False,
    extra_context: str = "",
) -> Path:
    """End-to-end pipeline with pre-render checks to minimise expensive re-renders.

    Stages per render attempt:
      1. (First attempt only) PLANNING — brainstorm + pick approach.
      2. CODE-GEN — initial code/narration from cheap model.
      3. PRE-RENDER CHECK LOOP (cheap, up to MAX_PRE_RENDER_ITERS):
         - static_check (AST: scene-duration vs narration words)
         - semantic_check (cheap text-LLM: narration vs visualization)
         - if either fails, repair and re-codegen, up to the cap.
      4. RENDER ∥ TTS — slowest stage; only run after prechecks pass.
      5. POST-RENDER LAYOUT QA (parallel vision calls) — ground truth.
      6. POST-RENDER SYNC QA (parallel vision calls) — ground truth.
      7. MUX audio onto video (if narrate).

    A render only runs once pre-checks pass (or budget is exhausted). This
    is the biggest unforced cost saver — most issues are caught upstream.
    """
    client = make_client()
    chosen_codegen = resolve_model(model)
    chosen_planning = resolve_model(planning_model) if planning_model else (
        DEFAULT_PLANNING_MODEL if model is None else chosen_codegen
    )
    chosen_repair = repair_model or DEFAULT_REPAIR_MODEL
    chosen_precheck = precheck_model or DEFAULT_PRECHECK_MODEL

    out_dir = Path(output_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    plan_obj: dict | None = None
    plan_summary: str | None = None
    section_audio: list[dict] = []
    section_audio_durations: list[float] | None = None
    if not skip_planning:
        print(
            f"[plan] Brainstorming with {chosen_planning} "
            f"(difficulty={difficulty}, length={length}, style={style})...",
            flush=True,
        )
        plan_obj = make_plan(
            client,
            chosen_planning,
            user_prompt,
            difficulty=difficulty,
            length=length,
            style=style,
            extra_context=extra_context,
        )
        chosen_idx = plan_obj.get("selected_approach_index", 0)
        approaches = plan_obj.get("approaches", [])
        chosen_name = (
            approaches[chosen_idx].get("name", f"#{chosen_idx}")
            if 0 <= chosen_idx < len(approaches) else f"#{chosen_idx}"
        )
        target = plan_obj.get("plan", {}).get("estimated_duration_s", 0)
        print(
            f"[plan] {len(approaches)} approaches, picked "
            f"{chosen_idx + 1}/{len(approaches)}: {chosen_name!r} "
            f"({target:.0f}s planner estimate)",
            flush=True,
        )

        # ---- AUDIO-FIRST SYNC: synthesize per-section narration NOW so we
        # know exact target durations before code-gen. ----
        if narrate:
            sections = plan_obj.get("plan", {}).get("sections", [])
            section_narrations = [s.get("narration", "") for s in sections]
            print(
                f"[tts] Synthesizing {len(section_narrations)} section(s) "
                f"with {voice} to measure target durations...",
                flush=True,
            )
            section_audio = synthesize_per_section(
                section_narrations,
                output_dir=out_dir / "audio_sections",
                base_name=plan_obj.get("plan", {}).get("title", "scene")
                .replace(" ", "_")
                .lower() or "scene",
                voice=voice,
            )
            section_audio_durations = [a["duration_s"] for a in section_audio]
            total_audio = sum(section_audio_durations)
            print(
                f"[tts] section durations: "
                f"{[f'{d:.1f}s' for d in section_audio_durations]} "
                f"(total {total_audio:.1f}s)",
                flush=True,
            )

        plan_summary = summarize_plan_for_codegen(plan_obj, section_audio_durations)

    messages = build_messages(
        user_prompt,
        plan_summary=plan_summary,
        difficulty=difficulty,
        length_band=length,
        style=style,
    )
    total_attempts = max_retries + 1

    final_mp4: Path | None = None
    last_scene: dict[str, str] | None = None
    plan_path: Path | None = None
    audio_path: Path | None = None
    word_times: list[dict[str, float]] = []

    for attempt in range(1, total_attempts + 1):
        # First attempt uses the cheap code-gen model. Retries escalate to
        # the repair model since it's stronger at iterative fixes.
        active_model = chosen_codegen if attempt == 1 else chosen_repair
        print(f"[{attempt}/{total_attempts}] Code-gen with {active_model}...", flush=True)
        scene = generate_scene(client, active_model, messages)
        last_scene = scene
        scene_name = scene["scene_name"]
        code = scene["python_code"]
        narration_text = scene.get("narration", "").strip()

        if plan_obj is not None and plan_path is None:
            plan_path = out_dir / f"{scene_name}.plan.json"
            save_plan(plan_obj, plan_path)
            print(f"  saved plan → {plan_path}", flush=True)

        # ---- Pre-render check loop (cheap iterations, no render) ----
        if strict_precheck:
            for pre_iter in range(MAX_PRE_RENDER_ITERS + 1):
                print(
                    f"  [pre-check {pre_iter + 1}/{MAX_PRE_RENDER_ITERS + 1}] "
                    f"static + semantic via {chosen_precheck}...",
                    flush=True,
                )
                static_report, semantic_report = _run_prechecks(
                    client, code, narration_text, plan_obj, chosen_precheck,
                    section_audio_durations=section_audio_durations,
                )
                static_ok = static_report.clean
                semantic_ok = semantic_report.clean
                if static_ok and semantic_ok:
                    print(
                        f"  pre-check OK: static={static_report.summary}; "
                        f"semantic={semantic_report.summary}",
                        flush=True,
                    )
                    break
                # Bail when budget runs out — render anyway and let post-render handle it.
                if pre_iter == MAX_PRE_RENDER_ITERS:
                    print(
                        f"  pre-check budget exhausted; rendering with known issues "
                        f"(static={static_report.summary}; semantic={semantic_report.summary})",
                        flush=True,
                    )
                    break
                # Repair via repair model — its strength helps converge faster.
                feedback = format_for_repair(static_report, semantic_report)
                print(f"  pre-check issues; escalating to {chosen_repair} for fix:\n  {feedback}", flush=True)
                messages_for_pre = build_messages(
                    user_prompt,
                    plan_summary=plan_summary,
                    difficulty=difficulty,
                    length_band=length,
                    style=style,
                    repair_context={
                        "broken_code": code,
                        "broken_narration": narration_text,
                        "precheck_summary": feedback,
                    },
                )
                scene = generate_scene(client, chosen_repair, messages_for_pre)
                last_scene = scene
                scene_name = scene["scene_name"]
                code = scene["python_code"]
                narration_text = scene.get("narration", "").strip()

        # ---- Render (with --save_sections when narrating) ----
        # When narrating, audio was already synthesized per-section above
        # (audio-first), so we just need to render with section boundaries.
        # When not narrating we still pass save_sections to preserve a
        # uniform code path; sections are simply concatenated as-is later.
        save_sections = narrate and bool(section_audio)
        print(
            f"[{attempt}/{total_attempts}] Rendering {scene_name} (quality={quality}, "
            f"save_sections={save_sections})...",
            flush=True,
        )
        result = render_scene(
            code, scene_name, out_dir, quality, save_sections=save_sections,
        )
        # word_times kept for backward-compat with post-render sync_check.
        # Not used for muxing anymore — per-section audio is already synthesized.
        word_times: list[dict[str, float]] = []
        audio_path: Path | None = None
        if narrate and section_audio:
            # Resynthesize the FULL narration once for word-boundary timestamps,
            # used by post-render sync QA. Per-section files remain authoritative
            # for muxing.
            full_audio = out_dir / f"{scene_name}.full_narration.mp3"
            try:
                _, word_times = synthesize_with_timestamps(
                    narration_text, full_audio, voice,
                )
                audio_path = full_audio
            except Exception as e:
                print(f"  full-narration timestamp synth failed ({e}); skipping post-sync QA.", flush=True)

        if not result.success:
            if attempt == total_attempts:
                raise RenderFailedError(result.stderr, result.scene_file)
            print(
                f"[{attempt}/{total_attempts}] Render failed; "
                f"escalating to {chosen_repair} for repair...",
                flush=True,
            )
            messages = build_messages(
                user_prompt,
                plan_summary=plan_summary,
                difficulty=difficulty,
                length_band=length,
                style=style,
                repair_context={
                    "broken_code": code,
                    "broken_narration": narration_text,
                    "stderr": result.stderr,
                },
            )
            continue

        # ---- Post-render layout QA (final ground truth) ----
        if strict_layout:
            print(f"[{attempt}/{total_attempts}] Layout QA via {vision_model}...", flush=True)
            try:
                layout_report = check_video(client, result.mp4_path, model=vision_model)
            except Exception as e:
                print(f"  layout QA errored ({e}); accepting render.", flush=True)
                final_mp4 = result.mp4_path
                break

            if not layout_report.clean:
                if attempt == total_attempts:
                    print(
                        f"  layout still has issues after {total_attempts} attempts: "
                        f"{layout_report.summary}\n  accepting render anyway.",
                        flush=True,
                    )
                    final_mp4 = result.mp4_path
                    break
                print(f"  overlap: {layout_report.summary}", flush=True)
                messages = build_messages(
                    user_prompt,
                    plan_summary=plan_summary,
                    difficulty=difficulty,
                    length_band=length,
                    style=style,
                    repair_context={
                        "broken_code": code,
                        "broken_narration": narration_text,
                        "layout_summary": layout_report.summary,
                    },
                )
                continue
            print(f"  layout OK: {layout_report.summary}", flush=True)

        # ---- Post-render sync QA ----
        if narrate and strict_sync and word_times and narration_text:
            sentences = align_sentences(narration_text, word_times)
            print(
                f"[{attempt}/{total_attempts}] Sync QA over {len(sentences)} sentences...",
                flush=True,
            )
            try:
                sync_report = check_sync(
                    client, result.mp4_path, sentences, model=vision_model,
                )
            except Exception as e:
                print(f"  sync QA errored ({e}); accepting render.", flush=True)
                final_mp4 = result.mp4_path
                break

            if not sync_report.clean:
                if attempt == total_attempts:
                    print(
                        f"  sync still off after {total_attempts} attempts: "
                        f"{sync_report.summary}\n  accepting render anyway.",
                        flush=True,
                    )
                    final_mp4 = result.mp4_path
                    break
                print(f"  sync issues: {sync_report.summary}", flush=True)
                messages = build_messages(
                    user_prompt,
                    plan_summary=plan_summary,
                    difficulty=difficulty,
                    length_band=length,
                    style=style,
                    repair_context={
                        "broken_code": code,
                        "broken_narration": narration_text,
                        "sync_summary": sync_report.summary,
                    },
                )
                continue
            print(f"  sync OK: {sync_report.summary}", flush=True)

        final_mp4 = result.mp4_path
        break

    assert final_mp4 is not None
    assert last_scene is not None

    if narrate:
        narration_text = last_scene.get("narration", "").strip()
        if not narration_text:
            print("Narration requested but LLM returned empty narration; skipping audio.", flush=True)
            return final_mp4

        # ---- Per-section assembly path (audio-first, two-way sync) ----
        section_videos = result.section_mp4_paths or []
        if section_audio and section_videos and len(section_videos) == len(section_audio):
            print(
                f"Per-section assembly: {len(section_videos)} video sections "
                f"× {len(section_audio)} audio sections...",
                flush=True,
            )
            narrated_path = final_mp4.with_name(f"{final_mp4.stem}_narrated.mp4")
            try:
                assemble_video(
                    section_videos,
                    section_audio,
                    out_path=narrated_path,
                    work_dir=out_dir / f"{final_mp4.stem}_section_work",
                )
                print(f"Done (section-synced): {narrated_path}", flush=True)
                return narrated_path
            except Exception as e:
                print(
                    f"Per-section assembly failed ({e}); falling back to global mux.",
                    flush=True,
                )

        # ---- Fallback: single-track mux (older behavior) ----
        if section_audio and len(section_videos) != len(section_audio):
            print(
                f"⚠ section count mismatch (videos={len(section_videos)}, "
                f"audio={len(section_audio)}). Did the LLM emit `self.next_section()` "
                f"between every section? Falling back to global mux.",
                flush=True,
            )
        if audio_path is None or not audio_path.exists():
            audio_path = final_mp4.with_suffix(".narration.mp3")
            print(f"Synthesizing narration ({voice})...", flush=True)
            synthesize(narration_text, audio_path, voice=voice)
        print("Muxing audio onto video (global)...", flush=True)
        narrated_path = final_mp4.with_name(f"{final_mp4.stem}_narrated.mp4")
        mux_audio(final_mp4, audio_path, narrated_path)
        print(f"Done: {narrated_path}", flush=True)
        return narrated_path

    print(f"Done: {final_mp4}", flush=True)
    return final_mp4
