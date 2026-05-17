"""Unified post-render visual QA.

ONE entrypoint, ONE report. Aggregates three orthogonal checks that the
pipeline previously called in three separate loops:

  1. `overlap_check.check_video`     — whole-video frame sweep for layout
     issues (text-over-diagram, off-frame, spilling, squished).
  2. `sync_check.check_sync`         — per-narration-sentence frame check
     that the spoken referent is on screen at that moment (audio-visual
     sync). Only runs when narrate=True and word_times available.
  3. `semantic_qa.check_semantic_per_section` — for each KEY section
     (insight beat, charts, external graphics, long narrations), grade
     the rendered frame(s) against the plan's stated visualization.

All three checks RUN IN PARALLEL via a thread pool. They produce per-issue
verdicts which we collect into a single `UnifiedQAReport` carrying:
  - `clean`: any major issue?
  - `repair_text`: a structured human-readable diagnosis (goes into the
    repair prompt as `repair_context["qa_issues"]`).
  - `repair_frames`: list of `(caption, path)` tuples — the actual broken
    frames, attached as multimodal image parts to the repair LLM call.
    This is the single biggest lever per the ManimAgent paper.

The pipeline uses this through `run_visual_qa(...)` once per render. If
clean → ship the video. If not clean → one consolidated repair, one
re-render, retry up to the pipeline's `max_retries`.

Cost per call (defaults, gemini-2.5-flash): ~$0.01–0.02 (one overlap pass
on ≤40 frames + sentence frames + 3 frames × ≤4 key sections). Well
under the per-video budget ceiling.
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from openai import OpenAI

from .overlap_check import DEFAULT_VISION_MODEL, check_video
from .semantic_qa import (
    SectionSemanticVerdict,
    SemanticReport,
    check_semantic_per_section,
    format_semantic_for_repair,
)
from .sync_check import check_sync


@dataclass
class UnifiedQAReport:
    """Aggregated post-render visual QA verdict."""

    clean: bool
    repair_text: str = ""
    repair_frames: list[tuple[str, str]] = field(default_factory=list)
    summary: str = ""
    # Per-source counts, so the caller can log a one-line summary.
    overlap_majors: int = 0
    sync_majors: int = 0
    semantic_fails: int = 0
    # Set of section indices that have passed the semantic check at
    # least once across iterations — used by the next iteration to skip
    # re-vetting passing sections (cost optimization).
    passing_section_indices: set[int] = field(default_factory=set)
    # Set of section indices that the semantic check explicitly flagged
    # as failing on this iteration. Surfaced to the repair prompt so it
    # can tell the LLM exactly which sections to rewrite (keeping every
    # other section verbatim cuts repair-output size and stops the model
    # from "helpfully" rewriting code that already passed).
    failing_section_indices: set[int] = field(default_factory=set)


def run_visual_qa(
    client: OpenAI,
    mp4_path: Path,
    *,
    plan_obj: dict[str, Any] | None,
    narration: str = "",
    word_times: list[dict[str, float]] | None = None,
    section_mp4s: list[Path] | None = None,
    model: str = DEFAULT_VISION_MODEL,
    skip_section_indices: set[int] | None = None,
    enable_overlap: bool = True,
    enable_sync: bool = True,
    enable_semantic: bool = True,
) -> UnifiedQAReport:
    """Run the three vision-QA passes in parallel and aggregate the result.

    Args:
        client: OpenRouter client.
        mp4_path: rendered video.
        plan_obj: planning output (None disables semantic check).
        narration: full concatenated narration; only used for sync check.
        word_times: per-word timestamps from edge-tts; only used for sync.
        section_mp4s: per-section MP4 paths from manim --save_sections;
            used by the semantic check to extract per-section frames.
        model: vision model id (default `google/gemini-2.5-flash`).
        skip_section_indices: section indices to skip in the semantic
            check (sections that already passed on an earlier iteration).
        enable_overlap / enable_sync / enable_semantic: pipeline flags.
            Disabling lets the user trade cost for speed.

    Any individual check that errors is treated as "skipped" — never blocks
    the pipeline. The pipeline's outer retry loop already handles re-runs.
    """
    mp4_path = Path(mp4_path)
    skip = set(skip_section_indices or [])

    overlap_rep = None
    sync_rep = None
    semantic_rep: SemanticReport | None = None

    def _overlap() -> Any:
        if not enable_overlap:
            return None
        try:
            return check_video(client, mp4_path, model=model)
        except Exception:
            return None

    def _sync() -> Any:
        if not (enable_sync and narration and word_times):
            return None
        # align_sentences is a light dependency from tts; import here to
        # avoid circular imports at module load.
        from .tts import align_sentences
        sentences = align_sentences(narration, word_times)
        if not sentences:
            return None
        try:
            return check_sync(client, mp4_path, sentences, model=model)
        except Exception:
            return None

    def _semantic() -> SemanticReport | None:
        if not (enable_semantic and plan_obj is not None):
            return None
        try:
            return check_semantic_per_section(
                client,
                plan_obj,
                section_mp4s,
                mp4_path,
                model=model,
                skip_section_indices=skip,
            )
        except Exception:
            return None

    # Run all three concurrently — they each spawn their own internal
    # ThreadPoolExecutor, but they don't share state so coarse-grained
    # parallelism is safe and saves real wall-clock time.
    with ThreadPoolExecutor(max_workers=3) as pool:
        f_overlap = pool.submit(_overlap)
        f_sync = pool.submit(_sync)
        f_semantic = pool.submit(_semantic)
        overlap_rep = f_overlap.result()
        sync_rep = f_sync.result()
        semantic_rep = f_semantic.result()

    # ─── Aggregate ───────────────────────────────────────────────────
    diagnosis_lines: list[str] = []
    frames: list[tuple[str, str]] = []
    summary_bits: list[str] = []
    overlap_majors_n = 0
    sync_majors_n = 0
    semantic_fails_n = 0
    passing_idx: set[int] = set()

    if overlap_rep is not None:
        majors = overlap_rep.major_problems()
        overlap_majors_n = len(majors)
        summary_bits.append(
            f"overlap={'clean' if overlap_rep.clean else f'{len(majors)} flagged'}"
        )
        if not overlap_rep.clean and majors:
            # Compact, structured bullet list rather than a comma-blob.
            lines = ["[overlap] frames flagged:"]
            for v in majors[:4]:
                bit = f"  • {v.pattern}: {v.elements or v.description}"
                if v.fix_hint:
                    bit += f"\n    fix: {v.fix_hint}"
                lines.append(bit)
            diagnosis_lines.append("\n".join(lines))
            for v in majors[:3]:
                caption = f"OVERLAP [{v.pattern}] {v.elements or v.description}"[:300]
                if v.fix_hint:
                    caption += f" → {v.fix_hint}"[:120]
                frames.append((caption, str(v.frame)))
    else:
        summary_bits.append("overlap=skipped")

    if sync_rep is not None:
        majors = sync_rep.major_problems()
        sync_majors_n = len(majors)
        summary_bits.append(
            f"sync={'clean' if sync_rep.clean else f'{len(majors)} of {len(sync_rep.verdicts)} sentences off'}"
        )
        if not sync_rep.clean and majors:
            lines = ["[sync] sentences whose referent isn't visible:"]
            for v in majors[:4]:
                bit = (
                    f"  • @{v.midpoint_s:.1f}s: narrator said {v.sentence!r}\n"
                    f"    expected: {v.expected_referent or '(unspecified)'}\n"
                    f"    on screen: {v.what_is_on_screen}"
                )
                if v.fix_hint:
                    bit += f"\n    fix: {v.fix_hint}"
                lines.append(bit)
            diagnosis_lines.append("\n".join(lines))
            for v in majors[:3]:
                caption = (
                    f"SYNC @{v.midpoint_s:.1f}s narrator: {v.sentence[:60]!r}; "
                    f"expected {v.expected_referent[:40]!r}"
                )[:300]
                if v.fix_hint:
                    caption += f" → {v.fix_hint}"[:120]
                frames.append((caption, str(v.frame)))
    else:
        summary_bits.append("sync=skipped")

    failing_idx: set[int] = set()
    if semantic_rep is not None:
        fails = semantic_rep.failing_key_sections()
        semantic_fails_n = len(fails)
        passing_idx = semantic_rep.passing_section_indices()
        failing_idx = {v.section_idx for v in fails}
        summary_bits.append(
            f"semantic={'clean' if semantic_rep.clean else f'{len(fails)} key-section fails'}"
        )
        if fails:
            diagnosis_lines.append(
                "[semantic per-section]\n" + format_semantic_for_repair(semantic_rep)
            )
            for v in fails[:3]:
                frames.append((
                    f"§{v.section_idx + 1} {v.section_name} (score {v.score}/10): "
                    f"{v.diagnosis[:120]}",
                    str(v.frame_path),
                ))
    else:
        summary_bits.append("semantic=skipped")

    clean = (overlap_majors_n + sync_majors_n + semantic_fails_n) == 0
    summary = "; ".join(summary_bits)
    repair_text = "\n\n".join(diagnosis_lines) if diagnosis_lines else ""

    return UnifiedQAReport(
        clean=clean,
        repair_text=repair_text,
        repair_frames=frames,
        summary=summary,
        overlap_majors=overlap_majors_n,
        sync_majors=sync_majors_n,
        semantic_fails=semantic_fails_n,
        passing_section_indices=passing_idx,
        failing_section_indices=failing_idx,
    )
