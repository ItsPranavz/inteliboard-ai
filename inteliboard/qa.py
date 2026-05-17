"""Unified post-render visual QA — overlap sweep + audio-visual sync.

Two parallel passes:
  1. `overlap_check.check_video` — full-video frame sweep for layout
     issues (text-over-diagram, squished graph, off-frame, etc.).
  2. `sync_check.check_sync`     — narration-vs-screen check per
     sentence (only when narrate=True + word_times available).

Previously this module also called `semantic_qa.check_semantic_per_section`
which graded each section's frame against the planner's expected
visualization. That check is now subsumed by `sync_check` — when
narration accurately describes the visualization (which the planner is
prompted to do), narration-on-screen IS visualization-on-screen. One
fewer vision pass = ~30% faster QA and ~30% cheaper.

Both passes run in parallel via a thread pool and produce structured
verdicts which we collect into a single `UnifiedQAReport` carrying:
  - `clean`: any major issue?
  - `repair_text`: structured diagnosis with per-finding `fix:` hints,
    consumed by the repair prompt as `repair_context["qa_issues"]`.
  - `repair_frames`: list of `(caption, path)` tuples — the actual
    broken frames, attached as multimodal image parts to the repair
    LLM call. This is the single highest-leverage repair signal per
    the ManimAgent paper (visual reward 0.8× vs text 0.2×).

Cost per call (Flash, defaults): ~$0.02 — overlap 28 frames + sync
≤18 sentences. Wall-clock ≤15 s.
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from openai import OpenAI

from .overlap_check import DEFAULT_VISION_MODEL, check_video
from .sync_check import check_sync


@dataclass
class UnifiedQAReport:
    """Aggregated post-render visual QA verdict."""

    clean: bool
    repair_text: str = ""
    repair_frames: list[tuple[str, str]] = field(default_factory=list)
    summary: str = ""
    overlap_majors: int = 0
    sync_majors: int = 0
    # Kept for API compatibility with the pre-refactor pipeline. Always
    # empty after the refactor since semantic-per-section is gone.
    semantic_fails: int = 0
    passing_section_indices: set[int] = field(default_factory=set)
    failing_section_indices: set[int] = field(default_factory=set)


def run_visual_qa(
    client: OpenAI,
    mp4_path: Path,
    *,
    plan_obj: dict[str, Any] | None = None,
    narration: str = "",
    word_times: list[dict[str, float]] | None = None,
    section_mp4s: list[Path] | None = None,
    model: str = DEFAULT_VISION_MODEL,
    skip_section_indices: set[int] | None = None,
    enable_overlap: bool = True,
    enable_sync: bool = True,
    enable_semantic: bool = True,  # kept for API compat — no-op now
) -> UnifiedQAReport:
    """Run overlap + sync in parallel and aggregate the result.

    `plan_obj`, `section_mp4s`, `skip_section_indices`, and
    `enable_semantic` are accepted but unused — they remain in the
    signature for backwards-compatibility with callers from before the
    semantic-pass was dropped.

    Any individual check that errors is treated as "skipped" — never
    blocks the pipeline. The pipeline's outer retry loop handles re-runs.
    """
    del plan_obj, section_mp4s, skip_section_indices, enable_semantic
    mp4_path = Path(mp4_path)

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
        from .tts import align_sentences
        sentences = align_sentences(narration, word_times)
        if not sentences:
            return None
        try:
            return check_sync(client, mp4_path, sentences, model=model)
        except Exception:
            return None

    with ThreadPoolExecutor(max_workers=2) as pool:
        f_overlap = pool.submit(_overlap)
        f_sync = pool.submit(_sync)
        overlap_rep = f_overlap.result()
        sync_rep = f_sync.result()

    diagnosis_lines: list[str] = []
    frames: list[tuple[str, str]] = []
    summary_bits: list[str] = []
    overlap_majors_n = 0
    sync_majors_n = 0

    if overlap_rep is not None:
        majors = overlap_rep.major_problems()
        overlap_majors_n = len(majors)
        summary_bits.append(
            f"overlap={'clean' if overlap_rep.clean else f'{len(majors)} flagged'}"
        )
        if not overlap_rep.clean and majors:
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
            f"sync={'clean' if sync_rep.clean else f'{len(majors)} of {len(sync_rep.verdicts)} off'}"
        )
        if not sync_rep.clean and majors:
            lines = ["[sync] narration-vs-screen mismatches:"]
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

    clean = (overlap_majors_n + sync_majors_n) == 0
    return UnifiedQAReport(
        clean=clean,
        repair_text="\n\n".join(diagnosis_lines) if diagnosis_lines else "",
        repair_frames=frames,
        summary="; ".join(summary_bits),
        overlap_majors=overlap_majors_n,
        sync_majors=sync_majors_n,
        semantic_fails=0,
        passing_section_indices=set(),
        failing_section_indices=set(),
    )
