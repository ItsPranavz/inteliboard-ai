"""End-to-end pipeline: prompt → plan → TTS → code-gen+precheck → render → QA → mux.

Lean, single-pass orchestration. Earlier versions had four overlapping
post-render QA loops, three planning-retry loops, a self-critique pass,
and six repair-prompt branches. Research (`RESEARCH_NOTES_V2.md`) and
the April-2026 ManimAgent paper showed:

  • Text-LLM "predict what vision will flag" precheck was redundant with
    post-render vision QA. Dropped.
  • Self-critique on plans wasn't validated by any benchmark. Dropped.
  • Narrative-integrity check overlapped with the per-section semantic
    check. Dropped.
  • Vision feedback (attaching the rendered failing frames to the repair
    prompt) is THE single highest-leverage repair signal. Kept and
    consolidated through `qa.run_visual_qa`.

Stage layout:

  1. PLAN          — `make_plan` once (no retries; first attempt is good
                     enough for >95% of prompts per Manimator paper).
  2. GRAPHICS      — fetch external assets (matplotlib / Wikimedia /
                     Iconify / Pollinations) when `enable_graphics=True`
                     AND the planner populated `external_graphics`.
  3. TTS           — per-section narration synth (audio-first) with
                     1.5 s silent dwell appended to `insight_beat`
                     sections.
  4. CODE-GEN LOOP — for up to `max_retries` attempts:
       a. `generate_scene` (initial model on attempt 1, repair model after)
       b. `patch_implicit_latex` (auto-fix MathTex/include_numbers/Title)
       c. `static_check` (deterministic AST: duration, latex, cleanup,
          dwell, 3D promise, layout)
       d. If static fails, repair with the diagnosis. Up to
          `MAX_PRE_RENDER_ITERS` text-only repair iterations.
       e. Render via Manim subprocess.
       f. `run_visual_qa` (unified overlap + sync + semantic with
          frame-attached repair).
       g. If QA passes → ship; otherwise repair with frames and re-render.
  5. MUX           — per-section assembly if narrate, else single-track.
"""

from __future__ import annotations

from pathlib import Path

from .graphics import format_assets_for_codegen, produce_assets_for_plan
from .llm import generate_scene, make_client, resolve_model
from .overlap_check import DEFAULT_VISION_MODEL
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
    format_for_repair,
    patch_implicit_latex,
    static_check,
)
from .prompts import build_messages
from .qa import run_visual_qa
from .renderer import has_latex, render_scene
from .section_mux import assemble_video
from .tts import (
    DEFAULT_VOICE,
    mux_audio,
    synthesize,
    synthesize_per_section,
    synthesize_with_timestamps,
)


# ─── Iteration budgets ──────────────────────────────────────────────────
# Tuned to keep the worst-case cost per render under ~$0.40 with default
# models. Bumping these is rarely worth it — research shows that >2
# repair iterations have rapidly diminishing returns.

# How many text-only repair iterations to spend BEFORE the first render
# (cheap; static-check + repair model only). 1 — under the higher-end
# default models (Claude Sonnet 4.6) each pre-render repair is ~$0.10,
# so one extra pass is worth it but two would blow the per-render budget.
MAX_PRE_RENDER_ITERS = 1

# How many post-render repair cycles to allow per render attempt. Each
# is one full code-gen + render + QA loop. The outer `max_retries`
# parameter caps the same thing from the caller's side — we just floor
# at 2 here regardless. Set conservatively to fit under the $0.50/run
# ceiling with the Sonnet 4.6 default.
DEFAULT_MAX_RETRIES = 2


# Trigger phrases that REQUIRE the planner to populate external_graphics
# when `enable_graphics=True`. Kept terse; PLANNING_SKILL §12 has the
# canonical table. Used only to STRENGTHEN the planner directive — there
# is no longer a separate retry loop for graphics compliance (rolled
# into the semantic check pattern 10).
_GRAPHICS_TRIGGER_PHRASES: list[str] = [
    "image of", "an image", "photo of", "picture of", "illustration of",
    "infographic", "diagram of", "anatomy of", "structure of",
    "labelled diagram", "labeled diagram", "schematic of",
    "chart of", "graph of", "bar chart", "line chart", "pie chart",
    "statistics", "distribution of", "histogram",
    "neuron", "synapse", "transistor", "heart", "brain", "lung",
    "galaxy", "planet", "solar system", "atom diagram", "dna",
    "virus", "bacteria", "engine", "molecule diagram",
    "icon for", "symbol for",
    "fourier transform of an image", "fourier of a photo",
]


def _detect_graphics_triggers(user_prompt: str) -> list[str]:
    low = (user_prompt or "").lower()
    found: list[str] = []
    seen: set[str] = set()
    for trig in _GRAPHICS_TRIGGER_PHRASES:
        if trig in low and trig not in seen:
            found.append(trig)
            seen.add(trig)
    return found


class RenderFailedError(RuntimeError):
    """Raised when every retry is exhausted without a successful render."""

    def __init__(self, stderr: str, scene_file: Path):
        super().__init__(
            f"Render failed after all retries. Last broken file: {scene_file}\n"
            f"--- stderr (last 500 chars) ---\n{stderr[-500:]}"
        )
        self.stderr = stderr
        self.scene_file = scene_file


# ─── Helpers ────────────────────────────────────────────────────────────


def _build_planner_extra(
    extra_context: str,
    *,
    latex_available: bool,
    enable_graphics: bool,
    user_prompt: str,
) -> str:
    """Prepend environment + graphics directives to the planner's extra_context."""
    parts: list[str] = []
    if extra_context:
        parts.append(extra_context)
    if not latex_available:
        parts.append(
            "ENVIRONMENT: `latex` is NOT INSTALLED. Manim cannot render MathTex / Tex — "
            "they will crash. Every `primitive_manifest` mobject that would normally be "
            "MathTex should be Text (Pango Unicode: a² + b², ∫₀¹, sin²θ, π, Σ, →). "
            "Avoid TransformMatchingTex — use ReplacementTransform on Text objects."
        )
    if enable_graphics:
        triggers = _detect_graphics_triggers(user_prompt)
        if triggers:
            parts.append(
                "EXTERNAL GRAPHICS ARE ENABLED.\n‼️ MANDATORY — the user's prompt "
                f"contains explicit graphics trigger(s): {', '.join(repr(t) for t in triggers)}. "
                "You MUST populate `external_graphics` on at least one section "
                "(see PLANNING_SKILL §12). Drawing a grey square as a stand-in "
                "for an image / photo / diagram is a rejection-worthy failure."
            )
        else:
            parts.append(
                "EXTERNAL GRAPHICS ARE ENABLED.\n"
                "**Default-ON policy** — you SHOULD populate `external_graphics` "
                "on at least one section unless every section is purely "
                "mathematical-abstract (axes + curves + symbols only).\n\n"
                "Concrete prompts to populate `external_graphics`:\n"
                " • **`chart`** — when a section mentions data, statistics, a "
                "   distribution, comparison, or shows numeric values "
                "   (use `kind=chart` with a `chart_spec`).\n"
                " • **`stock_image`** — when narration names ANY concrete "
                "   real-world entity (a country, an animal, an organ, a "
                "   landmark, a product, a person, a planet, an instrument, "
                "   a vehicle, a food, a logo, a historical figure...). "
                "   Don't make the viewer imagine — show.\n"
                " • **`icon`** — when a section needs a recognisable diagrammatic "
                "   symbol (an arrow, a checkmark, a cog, a brain, a heart — "
                "   anything Iconify has). Use `query='set:name'` like "
                "   `heroicons:academic-cap` or `mdi:atom`.\n\n"
                "Skipping `external_graphics` entirely is ONLY appropriate "
                "for pure-math derivations (algebra manipulation, geometric "
                "proofs, abstract calculus). Even there, an icon or chart "
                "often helps. The vision LLM vets every fetched asset, so "
                "an irrelevant request is automatically dropped — there is "
                "no downside to requesting one."
            )
    return "\n\n".join(parts)


def _autopatch_code(code: str, scene: dict, latex_available: bool, *, log_prefix: str = "  ") -> str:
    """Apply implicit-LaTeX autopatch when latex isn't installed. Returns the patched code."""
    if latex_available:
        return code
    patched, applied = patch_implicit_latex(code)
    if applied:
        print(
            f"{log_prefix}[env] auto-patched {len(applied)} implicit-LaTeX construct(s): "
            + applied[0]
            + (f" (+{len(applied) - 1} more)" if len(applied) > 1 else ""),
            flush=True,
        )
        scene["python_code"] = patched
    return patched


# ─── Entry point ────────────────────────────────────────────────────────


def run_pipeline(
    user_prompt: str,
    *,
    model: str | None = None,
    planning_model: str | None = None,
    repair_model: str | None = None,
    precheck_model: str | None = None,
    quality: str = "m",
    max_retries: int = DEFAULT_MAX_RETRIES,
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
    self_critique: bool = False,  # back-compat: ignored (research did not validate)
    enable_graphics: bool = False,
    extra_context: str = "",
) -> Path:
    """End-to-end pipeline. Returns the path to the final MP4 (narrated if `narrate=True`)."""
    del self_critique  # no longer used; accepted for back-compat

    client = make_client()
    chosen_codegen = resolve_model(model)
    chosen_planning = resolve_model(planning_model) if planning_model else (
        DEFAULT_PLANNING_MODEL if model is None else chosen_codegen
    )
    chosen_repair = repair_model or DEFAULT_REPAIR_MODEL
    chosen_precheck = precheck_model or DEFAULT_PRECHECK_MODEL

    out_dir = Path(output_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    latex_available = has_latex()
    if not latex_available:
        print(
            "[env] latex not found — MathTex/Tex disabled for this run.",
            flush=True,
        )

    planner_extra = _build_planner_extra(
        extra_context,
        latex_available=latex_available,
        enable_graphics=enable_graphics,
        user_prompt=user_prompt,
    )

    # ─── PLAN ───
    plan_obj: dict | None = None
    plan_summary: str | None = None
    if not skip_planning:
        print(
            f"[plan] {chosen_planning} (difficulty={difficulty}, length={length}, style={style})...",
            flush=True,
        )
        plan_obj = make_plan(
            client, chosen_planning, user_prompt,
            difficulty=difficulty, length=length, style=style,
            extra_context=planner_extra,
        )
        approaches = plan_obj.get("approaches", [])
        chosen_idx = plan_obj.get("selected_approach_index", 0)
        chosen_name = (
            approaches[chosen_idx].get("name", f"#{chosen_idx}")
            if 0 <= chosen_idx < len(approaches) else f"#{chosen_idx}"
        )
        target = plan_obj.get("plan", {}).get("estimated_duration_s", 0)
        print(
            f"[plan] picked {chosen_idx + 1}/{len(approaches)}: {chosen_name!r} "
            f"({target:.0f}s target)",
            flush=True,
        )

    # ─── GRAPHICS ───
    graphics_block = ""
    if enable_graphics and plan_obj is not None:
        n_requested = sum(
            len(s.get("external_graphics") or [])
            for s in plan_obj.get("plan", {}).get("sections", [])
        )
        if n_requested > 0:
            print(f"[graphics] Producing {n_requested} external asset(s)...", flush=True)
            assets = produce_assets_for_plan(
                client, plan_obj,
                out_dir=out_dir / "_assets" / out_dir.name,
                vet=True, vet_model=chosen_precheck,
            )
            graphics_block = format_assets_for_codegen(assets)
            rejected = n_requested - len(assets)
            print(
                f"[graphics] {len(assets)} accepted"
                + (f", {rejected} rejected" if rejected else "")
                + ".",
                flush=True,
            )
        else:
            # enable_graphics was on but the planner returned zero
            # external_graphics requests. Surface this loudly — most of
            # the time it means the prompt is genuinely abstract-math
            # and Manim primitives are the right tool; sometimes it's
            # the planner being lazy and the user wanted images.
            print(
                "[graphics] enable_graphics=True but the planner requested "
                "no external assets. Pure-Manim render. If you expected "
                "images, rephrase the prompt to mention a concrete entity "
                "(e.g. 'show an image of a neuron' / 'plot a bar chart of "
                "GDP') or enable best-of-N so a sibling candidate may try.",
                flush=True,
            )
    elif not enable_graphics:
        print(
            "[graphics] disabled — set `enable_graphics=True` to allow "
            "matplotlib charts / Wikimedia images / Iconify icons.",
            flush=True,
        )

    # ─── TTS (audio-first) ───
    section_audio: list[dict] = []
    section_audio_durations: list[float] | None = None
    if narrate and plan_obj is not None:
        sections = plan_obj.get("plan", {}).get("sections", [])
        section_narrations = [s.get("narration", "") for s in sections]
        insight_flags = [bool(s.get("insight_beat", False)) for s in sections]
        print(
            f"[tts] Synthesizing {len(section_narrations)} section(s) with {voice}"
            + (f" ({sum(insight_flags)} insight-beat dwell)" if sum(insight_flags) else "")
            + "...",
            flush=True,
        )
        base_name = (
            plan_obj.get("plan", {}).get("title", "scene")
            .replace(" ", "_").lower() or "scene"
        )
        section_audio = synthesize_per_section(
            section_narrations,
            output_dir=out_dir / "audio_sections",
            base_name=base_name,
            voice=voice,
            insight_beat_flags=insight_flags,
        )
        section_audio_durations = [a["duration_s"] for a in section_audio]
        print(
            f"[tts] section durations: "
            f"{[f'{d:.1f}s' for d in section_audio_durations]} "
            f"(total {sum(section_audio_durations):.1f}s)",
            flush=True,
        )

    if plan_obj is not None:
        plan_summary = summarize_plan_for_codegen(plan_obj, section_audio_durations)

    # ─── CODE-GEN + RENDER + QA LOOP ───
    messages = build_messages(
        user_prompt,
        plan_summary=plan_summary,
        difficulty=difficulty, length_band=length, style=style,
        graphics_block=graphics_block,
        has_latex=latex_available,
    )
    total_attempts = max(1, max_retries) + 1

    final_mp4: Path | None = None
    last_scene: dict[str, str] | None = None
    plan_path: Path | None = None
    audio_path: Path | None = None
    word_times: list[dict[str, float]] = []
    qa_passing_indices: set[int] = set()

    for attempt in range(1, total_attempts + 1):
        active_model = chosen_codegen if attempt == 1 else chosen_repair
        print(f"[{attempt}/{total_attempts}] Code-gen with {active_model}...", flush=True)
        scene = generate_scene(client, active_model, messages)
        last_scene = scene
        scene_name = scene["scene_name"]
        code = _autopatch_code(scene["python_code"], scene, latex_available)
        narration_text = scene.get("narration", "").strip()

        if plan_obj is not None and plan_path is None:
            plan_path = out_dir / f"{scene_name}.plan.json"
            save_plan(plan_obj, plan_path)
            print(f"  saved plan → {plan_path}", flush=True)

        # ── Pre-render static check loop (cheap; no LLM unless we repair) ──
        if strict_precheck:
            for pre_iter in range(MAX_PRE_RENDER_ITERS + 1):
                report = static_check(
                    code, narration_text, plan_obj,
                    section_audio_durations=section_audio_durations,
                    has_latex=latex_available,
                )
                if report.clean:
                    print(
                        f"  [pre-check {pre_iter + 1}/{MAX_PRE_RENDER_ITERS + 1}] ✓ "
                        + report.summary,
                        flush=True,
                    )
                    break
                if pre_iter == MAX_PRE_RENDER_ITERS:
                    print(
                        f"  [pre-check] budget exhausted; rendering with issues: "
                        + report.summary,
                        flush=True,
                    )
                    break
                feedback = format_for_repair(report)
                print(
                    f"  [pre-check {pre_iter + 1}] issues, repairing via "
                    f"{chosen_repair}:\n  {feedback}",
                    flush=True,
                )
                messages_for_pre = build_messages(
                    user_prompt,
                    plan_summary=plan_summary,
                    difficulty=difficulty, length_band=length, style=style,
                    graphics_block=graphics_block, has_latex=latex_available,
                    repair_context={
                        "broken_code": code,
                        "broken_narration": narration_text,
                        "precheck_summary": feedback,
                    },
                )
                scene = generate_scene(client, chosen_repair, messages_for_pre)
                last_scene = scene
                scene_name = scene["scene_name"]
                code = _autopatch_code(scene["python_code"], scene, latex_available, log_prefix="    ")
                narration_text = scene.get("narration", "").strip()

        # ── Render ──
        save_sections = narrate and bool(section_audio)
        print(
            f"[{attempt}/{total_attempts}] Rendering {scene_name} (quality={quality}, "
            f"save_sections={save_sections})...",
            flush=True,
        )
        result = render_scene(code, scene_name, out_dir, quality, save_sections=save_sections)

        # Word-boundary timestamps for the post-render sync check.
        word_times = []
        audio_path = None
        if narrate and section_audio:
            full_audio = out_dir / f"{scene_name}.full_narration.mp3"
            try:
                _, word_times = synthesize_with_timestamps(narration_text, full_audio, voice)
                audio_path = full_audio
            except Exception as e:
                print(f"  full-narration timestamp synth failed ({e}); skipping sync QA.", flush=True)

        if not result.success:
            if attempt == total_attempts:
                raise RenderFailedError(result.stderr, result.scene_file)
            print(
                f"[{attempt}/{total_attempts}] Render failed; "
                f"escalating to {chosen_repair}...",
                flush=True,
            )
            messages = build_messages(
                user_prompt,
                plan_summary=plan_summary,
                difficulty=difficulty, length_band=length, style=style,
                graphics_block=graphics_block, has_latex=latex_available,
                repair_context={
                    "broken_code": code,
                    "broken_narration": narration_text,
                    "stderr": result.stderr,
                },
            )
            continue

        # ── Unified post-render visual QA ──
        print(
            f"[{attempt}/{total_attempts}] Visual QA via {vision_model} "
            "(overlap + sync + semantic, in parallel)...",
            flush=True,
        )
        qa = run_visual_qa(
            client, result.mp4_path,
            plan_obj=plan_obj,
            narration=narration_text,
            word_times=word_times,
            section_mp4s=result.section_mp4_paths,
            model=vision_model,
            skip_section_indices=qa_passing_indices,
            enable_overlap=strict_layout,
            enable_sync=narrate and strict_sync and bool(word_times),
            enable_semantic=strict_sync and plan_obj is not None,
        )
        qa_passing_indices |= qa.passing_section_indices
        print(f"  [qa] {qa.summary}", flush=True)

        if qa.clean:
            final_mp4 = result.mp4_path
            break

        if attempt == total_attempts:
            print(
                f"  [qa] still failing after {total_attempts} attempts — "
                "accepting render anyway.",
                flush=True,
            )
            final_mp4 = result.mp4_path
            break

        # Repair with frames attached. This is the highest-leverage signal
        # (per ManimAgent — visual reward 0.8× weighting vs 0.2× text).
        # `failing_section_indices` tells the LLM which §-section blocks
        # to rewrite; every other section MUST stay verbatim. Big cost
        # win: smaller diff, cached prefix stays valid, less drift on
        # passing sections.
        failing_sections_label = ""
        if qa.failing_section_indices:
            failing_sections_label = ", ".join(
                f"§{i + 1}" for i in sorted(qa.failing_section_indices)
            )
        messages = build_messages(
            user_prompt,
            plan_summary=plan_summary,
            difficulty=difficulty, length_band=length, style=style,
            graphics_block=graphics_block, has_latex=latex_available,
            repair_context={
                "broken_code": code,
                "broken_narration": narration_text,
                "qa_issues": qa.repair_text,
                "failing_sections_label": failing_sections_label,
            },
            repair_frames=qa.repair_frames,
        )
        # continue with next attempt

    assert final_mp4 is not None
    assert last_scene is not None

    # ─── MUX ───
    if narrate:
        narration_text = last_scene.get("narration", "").strip()
        if not narration_text:
            print("Narration requested but empty; skipping audio.", flush=True)
            return final_mp4

        section_videos = result.section_mp4_paths or []
        if section_audio and section_videos and len(section_videos) == len(section_audio):
            print(
                f"Per-section assembly: {len(section_videos)} video × "
                f"{len(section_audio)} audio sections...",
                flush=True,
            )
            narrated_path = final_mp4.with_name(f"{final_mp4.stem}_narrated.mp4")
            try:
                assemble_video(
                    section_videos, section_audio,
                    out_path=narrated_path,
                    work_dir=out_dir / f"{final_mp4.stem}_section_work",
                )
                print(f"Done: {narrated_path}", flush=True)
                return narrated_path
            except Exception as e:
                print(f"Per-section mux failed ({e}); falling back to global.", flush=True)

        # Single-track fallback.
        if audio_path is None or not audio_path.exists():
            audio_path = final_mp4.with_suffix(".narration.mp3")
            print(f"Synthesizing narration ({voice})...", flush=True)
            synthesize(narration_text, audio_path, voice=voice)
        narrated_path = final_mp4.with_name(f"{final_mp4.stem}_narrated.mp4")
        mux_audio(final_mp4, audio_path, narrated_path)
        print(f"Done: {narrated_path}", flush=True)
        return narrated_path

    print(f"Done: {final_mp4}", flush=True)
    return final_mp4
