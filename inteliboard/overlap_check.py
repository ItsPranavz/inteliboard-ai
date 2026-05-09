"""Vision-LLM-based layout QA: detect text overlapping diagrams in a rendered MP4."""

from __future__ import annotations

import base64
import json
import re
import shutil
import subprocess
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from openai import OpenAI

# Cheap, fast, vision-capable model for layout QA. Override per call if you
# want to swap to a more conservative reviewer (e.g., anthropic/claude-haiku-4.5).
DEFAULT_VISION_MODEL = "google/gemini-2.5-flash-lite"

# Hard cap on how many frames we sample per video. A 10-minute video has too
# many frames to check sequentially; we'd rather sample 20 evenly than 240.
MAX_FRAMES = 20

# How many vision calls to dispatch concurrently. OpenRouter handles bursts
# fine at this level; bigger bursts risk 429s.
DEFAULT_CONCURRENCY = 8

_OVERLAP_SCHEMA = {
    "name": "manim_overlap_check",
    "strict": True,
    "schema": {
        "type": "object",
        "additionalProperties": False,
        "required": ["has_overlap", "severity", "description", "confidence"],
        "properties": {
            "has_overlap": {"type": "boolean"},
            "severity": {"type": "string", "enum": ["none", "minor", "major"]},
            "description": {"type": "string"},
            "confidence": {"type": "number", "minimum": 0.0, "maximum": 1.0},
        },
    },
}


_QA_PROMPT = """\
You are a layout QA reviewer for Manim explainer videos (3Blue1Brown style:
dark background, sans-serif text labels, geometric mobjects).

Examine this single video frame and return JSON only.

═════════════════════════════════════════════════════════════════════════
Failure patterns to flag (any of these counts as a layout problem):
═════════════════════════════════════════════════════════════════════════

1. **Overlap.** A text caption / label / equation visually OBSCURES a
   diagram, axis, curve, or another piece of text such that one element
   is partially unreadable because the other is on top of it.

2. **Off-frame cropping.** A mobject runs past the visible frame edge so
   part of it is cut off. Always major.

3. **Text spilling out of its box.** Text, label, or equation extends
   PAST the edge of an enclosing rectangle / square / cell that is
   clearly meant to contain it. The container box looks like a panel,
   card, table cell, or "highlight box" surrounding the text. If the
   text crosses the box's stroke line, it's a padding bug.

4. **Squished graph.** A function plot occupies less than ~30 % of the
   axes' on-screen height (or width) — so the curve looks nearly flat
   against one axis while most of the plotting area is empty. The
   `y_range` is too wide for the data being plotted. Same applies if
   the data is squashed against the top or one side.

═════════════════════════════════════════════════════════════════════════
What does NOT count
═════════════════════════════════════════════════════════════════════════
• Proximity ≠ overlap. Text near a shape with a small visible gap is fine.
• Anti-aliasing halos and minor stroke shadows do NOT count.
• Empty/transitional frames (blank dark canvas, or just a title) →
  has_overlap=false.
• A graph that legitimately uses most of the axes (curve clearly fills the
  plotting area) is NOT squished.

═════════════════════════════════════════════════════════════════════════
Severity & confidence
═════════════════════════════════════════════════════════════════════════
• "none"  — frame is clean
• "minor" — slight issue (e.g. text just touches the box edge), still readable
• "major" — text cut off, runs off frame, spills out of box, or graph
  visibly squished into a tiny strip

• 0.9+ if you are clearly certain
• 0.7-0.89 if it is a close call
• <0.7 if you are not sure (we will skip these)

In `description`, name which failure pattern matched (1, 2, 3, or 4) and
quote the specific element (e.g. "the caption 'mass × velocity' extends
past the right edge of its yellow box").

Return JSON only:
{"has_overlap": bool, "severity": "none"|"minor"|"major", "description": str, "confidence": float}
"""


@dataclass
class FrameVerdict:
    frame: Path
    has_overlap: bool
    severity: str
    description: str
    confidence: float


@dataclass
class OverlapReport:
    clean: bool
    verdicts: list[FrameVerdict] = field(default_factory=list)
    summary: str = ""

    def major_problems(self) -> list[FrameVerdict]:
        return [
            v for v in self.verdicts
            if v.has_overlap and v.severity == "major" and v.confidence >= 0.8
        ]


def _ffprobe_duration(path: Path) -> float:
    proc = subprocess.run(
        [
            "ffprobe", "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1",
            str(path),
        ],
        capture_output=True, text=True,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"ffprobe failed on {path}: {proc.stderr}")
    return float(proc.stdout.strip())


def extract_frames(
    mp4_path: Path,
    output_dir: Path,
    max_frames: int = MAX_FRAMES,
) -> list[Path]:
    """Extract up to `max_frames` evenly-spaced frames from `mp4_path`.

    For a 30s video that's a frame every ~1.5s (20 frames). For a 10-min
    video that's a frame every ~30s (still 20 frames). Bounds the QA cost
    regardless of video length.
    """
    if not shutil.which("ffmpeg"):
        raise RuntimeError("ffmpeg not found on PATH. Install with: brew install ffmpeg")

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    duration = _ffprobe_duration(mp4_path)
    if duration <= 0:
        return []

    # We want max_frames samples evenly distributed; fps = max_frames / duration.
    # ffmpeg's `fps` filter is rounded to whole frames per second internally,
    # but for `select` / `thumbnail` filters we get cleaner results.
    n = min(max_frames, max(2, int(duration / 2.0)))  # ≥ 2, ~1 frame per 2s, capped
    fps = n / duration

    pattern = output_dir / "frame_%03d.png"
    cmd = [
        "ffmpeg",
        "-y",
        "-i", str(mp4_path),
        "-vf", f"fps={fps:.4f}",
        "-loglevel", "error",
        str(pattern),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"ffmpeg frame extraction failed:\n{proc.stderr}")
    frames = sorted(output_dir.glob("frame_*.png"))
    # Defensive: if ffmpeg overshot, trim. If undershot, accept what we got.
    return frames[:max_frames]


def _check_one_frame(
    client: OpenAI,
    model: str,
    frame_path: Path,
    timeout: float = 30.0,
) -> FrameVerdict:
    image_b64 = base64.standard_b64encode(frame_path.read_bytes()).decode("utf-8")
    messages: list[dict[str, Any]] = [
        {
            "role": "user",
            "content": [
                {"type": "text", "text": _QA_PROMPT},
                {
                    "type": "image_url",
                    "image_url": {"url": f"data:image/png;base64,{image_b64}"},
                },
            ],
        }
    ]

    try:
        resp = client.chat.completions.create(
            model=model,
            messages=messages,
            response_format={"type": "json_schema", "json_schema": _OVERLAP_SCHEMA},
            temperature=0.0,
            timeout=timeout,
            max_tokens=300,
        )
    except Exception:
        resp = client.chat.completions.create(
            model=model,
            messages=messages,
            response_format={"type": "json_object"},
            temperature=0.0,
            timeout=timeout,
            max_tokens=300,
        )

    text = (resp.choices[0].message.content or "").strip()
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text, flags=re.IGNORECASE).strip()
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        return FrameVerdict(
            frame=frame_path,
            has_overlap=False,
            severity="none",
            description=f"unparseable verdict: {text[:120]}",
            confidence=0.0,
        )

    return FrameVerdict(
        frame=frame_path,
        has_overlap=bool(data.get("has_overlap", False)),
        severity=str(data.get("severity", "none")),
        description=str(data.get("description", "")),
        confidence=float(data.get("confidence", 0.0)),
    )


def check_video(
    client: OpenAI,
    mp4_path: Path,
    *,
    model: str = DEFAULT_VISION_MODEL,
    work_dir: Path | None = None,
    max_frames: int = MAX_FRAMES,
    concurrency: int = DEFAULT_CONCURRENCY,
) -> OverlapReport:
    """Sample frames from `mp4_path` and check each for layout overlap.

    Vision calls run concurrently (up to `concurrency` in flight) so a
    10-minute video's QA finishes in ~30s instead of ~4 min sequential.

    Returns an OverlapReport. `clean` is True iff no frame has a confident
    "major" overlap verdict.
    """
    mp4_path = Path(mp4_path)
    if work_dir is None:
        work_dir = mp4_path.parent / f".{mp4_path.stem}_qa_frames"

    frames = extract_frames(mp4_path, work_dir, max_frames=max_frames)
    if not frames:
        return OverlapReport(clean=True, summary="no frames extracted")

    verdicts: list[FrameVerdict] = [None] * len(frames)  # type: ignore[list-item]
    with ThreadPoolExecutor(max_workers=concurrency) as pool:
        futures = {
            pool.submit(_check_one_frame, client, model, f): i
            for i, f in enumerate(frames)
        }
        for fut in as_completed(futures):
            idx = futures[fut]
            verdicts[idx] = fut.result()

    majors = [
        v for v in verdicts
        if v.has_overlap and v.severity == "major" and v.confidence >= 0.8
    ]
    if not majors:
        return OverlapReport(
            clean=True,
            verdicts=verdicts,
            summary=f"{len(frames)} frames checked, no major overlaps",
        )

    descriptions = "; ".join(
        f"{v.frame.name}: {v.description}" for v in majors[:3]
    )
    return OverlapReport(
        clean=False,
        verdicts=verdicts,
        summary=f"{len(majors)} of {len(frames)} frames have major overlaps. {descriptions}",
    )
