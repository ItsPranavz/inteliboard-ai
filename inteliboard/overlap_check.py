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

import os

from openai import OpenAI

from ._call import build_extra_body
from ._image_util import encode_for_vision

# Vision-capable model for layout / sync / semantic QA. Default is
# `google/gemini-2.5-flash` — modest-tier vision that catches the
# common bugs (squished graphs, off-frame mobjects, dot-off-curve,
# narration drift) at ~$0.001/frame instead of Pro's ~$0.005/frame.
# For higher-fidelity runs, set INTELIBOARD_VISION_MODEL=google/gemini-2.5-pro.
DEFAULT_VISION_MODEL = os.environ.get(
    "INTELIBOARD_VISION_MODEL", "google/gemini-2.5-flash"
)

# Hard cap on how many frames we sample per video. 28 ≈ 1 frame per 2 s
# on a 60 s video — enough density to catch the squished-graph /
# stacked-titles / dot-off-curve bugs without running up Flash cost on
# near-duplicate frames. At ~$0.001/frame on Flash that's ~$0.03 / QA pass.
MAX_FRAMES = 28

# How many vision calls to dispatch concurrently. OpenRouter handles bursts
# fine at this level; bigger bursts risk 429s.
DEFAULT_CONCURRENCY = 8

# Confidence threshold above which a `severity=major` verdict is treated
# as a real overlap. 0.6 — the previous 0.7 was missing real overlaps
# where the vision LLM was honest about being not-quite-certain. Pro is
# also better calibrated than Flash, so a 0.6 from Pro is more reliable
# than a 0.7 from Flash was.
MAJOR_CONFIDENCE_THRESHOLD = 0.6

# Any single minor issue is enough to flag the video — overlap repair is
# cheap relative to letting a broken render ship. Previously we needed 2+
# minors before escalating to a repair pass.
MINOR_ACCUMULATION_THRESHOLD = 1

_OVERLAP_SCHEMA = {
    "name": "manim_overlap_check",
    "strict": True,
    "schema": {
        "type": "object",
        "additionalProperties": False,
        "required": [
            "has_overlap", "severity", "pattern", "elements",
            "fix_hint", "confidence",
        ],
        "properties": {
            "has_overlap": {"type": "boolean"},
            "severity": {"type": "string", "enum": ["none", "minor", "major"]},
            "pattern": {
                "type": "string",
                "enum": [
                    "none", "text_over_diagram", "text_over_text",
                    "off_frame", "spilling_box", "squished_graph",
                    "dot_off_curve", "line_misses_target",
                    "detached_label", "stacked_titles",
                ],
                "description": "Which of the named failure patterns matched. 'none' iff has_overlap=false.",
            },
            "elements": {
                "type": "string",
                "description": (
                    "Name the two (or more) mobjects involved and where on the "
                    "frame (top/middle/bottom + left/center/right). Example: "
                    "'caption \"mass × velocity\" (bottom-center) overlaps "
                    "the x-axis label \"t\" of the velocity-vs-time chart "
                    "(bottom-left)'. Be specific — this is the repair signal."
                ),
            },
            "fix_hint": {
                "type": "string",
                "description": (
                    "ONE actionable sentence telling the coder exactly how to "
                    "fix it. Example: 'Move caption with .to_edge(DOWN, "
                    "buff=0.6) and shorten to ≤ 6 words, or place it before "
                    "the chart appears.' Empty when has_overlap=false."
                ),
            },
            "confidence": {
                "type": "number",
                "description": "0.0-1.0. ≥0.85 = certain; 0.6-0.85 = leaning; <0.6 = unsure.",
            },
        },
    },
}


_QA_PROMPT = """\
You are a strict layout QA reviewer for Manim explainer videos
(3Blue1Brown style: dark background, sans-serif labels, geometric mobjects).

Examine this single frame. Be AGGRESSIVE — when in doubt, flag it.
Letting an overlap or scaling bug ship looks worse than a false-positive
repair pass.

PATTERNS (any one → has_overlap=true):

1. text_over_diagram — a label/equation/caption visually sits ON TOP of a
   curve, axis, polygon, or chart such that part of either is obscured.
2. text_over_text — two pieces of text occupy the same screen region
   (e.g., a title and a caption stacked at the same y-coordinate).
3. off_frame — any mobject extends past the visible frame edge.
4. spilling_box — text extends past the stroke of its enclosing rect/box.
5. squished_graph — **HIGH-PRIORITY BUG** — the plotted curve / data
   occupies less than ~40 % of the axes' usable height OR width, so the
   curve looks nearly flat against one axis while most of the plotting
   area is empty. Concrete tells:
     • The y-axis ticks go to a large number (100, 1000, 10000) but the
       curve hugs the bottom 1-2 ticks.
     • The y-axis ticks go to 1.0 but the curve only reaches 0.1.
     • The curve looks like a near-horizontal line because its
       y-variation is dwarfed by the axis range.
     • Bar heights are all so small they look identical.
   This is "axis range mismatch with plotted data" and is a REPAIR-WORTHY
   bug — set has_overlap=true, severity=major, pattern=squished_graph.
   In `fix_hint`, name the specific narrower y_range needed (e.g.
   "tighten y_range to [0, 1, 0.25] so the 0.40→0.70 delta sweep fills
   the plot area").
6. dot_off_curve — a Dot that should sit ON a curve/line/axis is visibly
   OFF it (coder used absolute coords instead of axes.c2p).
7. line_misses_target — tangent/chord/arrow tip does not actually touch
   the curve/vertex/region it's supposed to indicate.
8. detached_label — a label clearly meant to identify a mobject floats
   somewhere else on the frame.
9. stacked_titles — two title-style texts visible at once (a section
   title still on screen as the next title comes in).

NOT a problem:
• Adjacent elements with a small visible gap (proximity ≠ overlap).
• Empty/transitional frames (blank canvas, single title card) → has_overlap=false.
• A graph that legitimately fills its axes — NOT squished.
• Anti-aliasing halos or stroke shadows.

Severity:
• minor — readable but visually messy (e.g., text just touches a box edge).
• major — readable content is obscured, off-frame, or wildly squished.

Confidence:
• 0.85+ when you are clearly certain.
• 0.6-0.84 when it is a close call but you are leaning toward a problem.
• < 0.6 when you are guessing — return has_overlap=false.

`elements` must NAME the offenders and their screen position
(top/middle/bottom + left/center/right). `fix_hint` must be ONE concrete
Manim instruction the coder can act on (e.g. ".to_edge(DOWN, buff=0.6)"
or ".scale(0.7)" or "use axes.c2p(x, y) for the Dot position").

Return JSON only.
"""


@dataclass
class FrameVerdict:
    frame: Path
    has_overlap: bool
    severity: str
    description: str
    confidence: float
    pattern: str = "none"
    elements: str = ""
    fix_hint: str = ""


@dataclass
class OverlapReport:
    clean: bool
    verdicts: list[FrameVerdict] = field(default_factory=list)
    summary: str = ""

    def major_problems(self) -> list[FrameVerdict]:
        majors = [
            v for v in self.verdicts
            if v.has_overlap and v.severity == "major"
            and v.confidence >= MAJOR_CONFIDENCE_THRESHOLD
        ]
        # Any confident-enough minor counts — overlap repair is cheap, and
        # the previous "need 2+ minors" gate was letting real bugs slip.
        minors = [
            v for v in self.verdicts
            if v.has_overlap and v.severity == "minor"
            and v.confidence >= MAJOR_CONFIDENCE_THRESHOLD
        ]
        if len(minors) >= MINOR_ACCUMULATION_THRESHOLD:
            majors = majors + minors
        return majors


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
    image_url = encode_for_vision(frame_path)
    messages: list[dict[str, Any]] = [
        {
            "role": "user",
            "content": [
                {"type": "text", "text": _QA_PROMPT},
                {"type": "image_url", "image_url": {"url": image_url}},
            ],
        }
    ]

    extra_body = build_extra_body(model)
    try:
        resp = client.chat.completions.create(
            model=model,
            messages=messages,
            response_format={"type": "json_schema", "json_schema": _OVERLAP_SCHEMA},
            temperature=0.0,
            timeout=timeout,
            max_tokens=600,
            extra_body=extra_body,
        )
    except Exception:
        resp = client.chat.completions.create(
            model=model,
            messages=messages,
            response_format={"type": "json_object"},
            temperature=0.0,
            timeout=timeout,
            max_tokens=600,
            extra_body=extra_body,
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

    elements = str(data.get("elements", "")).strip()
    fix_hint = str(data.get("fix_hint", "")).strip()
    pattern = str(data.get("pattern", "none")).strip()
    description = elements
    if fix_hint:
        description = f"{elements} — fix: {fix_hint}" if elements else fix_hint
    if pattern and pattern != "none":
        description = f"[{pattern}] {description}".strip()
    return FrameVerdict(
        frame=frame_path,
        has_overlap=bool(data.get("has_overlap", False)),
        severity=str(data.get("severity", "none")),
        description=description or "(no detail)",
        confidence=float(data.get("confidence", 0.0)),
        pattern=pattern,
        elements=elements,
        fix_hint=fix_hint,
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

    # Use the report's own .major_problems() — it already applies the
    # confidence + minor-accumulation rules.
    rep = OverlapReport(clean=True, verdicts=verdicts)
    majors = rep.major_problems()
    if not majors:
        rep.summary = f"{len(frames)} frames checked, no overlaps"
        return rep

    descriptions = "; ".join(
        f"{v.frame.name}: {v.description}" for v in majors[:3]
    )
    rep.clean = False
    rep.summary = (
        f"{len(majors)} of {len(frames)} frames flagged. {descriptions}"
    )
    return rep
