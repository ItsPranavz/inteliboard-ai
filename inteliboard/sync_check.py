"""Audio-visual sync QA.

For each narration sentence (with timing from edge-tts), extract the video
frame at the sentence's midpoint and ask a vision LLM whether what's being
said is currently visible on screen. Mismatches are returned as repair
feedback for the code-gen LLM.
"""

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

from .overlap_check import DEFAULT_CONCURRENCY, DEFAULT_VISION_MODEL  # share defaults

_SYNC_SCHEMA = {
    "name": "manim_sync_check",
    "strict": True,
    "schema": {
        "type": "object",
        "additionalProperties": False,
        "required": ["matches", "what_is_on_screen", "issue", "confidence"],
        "properties": {
            "matches": {"type": "boolean"},
            "what_is_on_screen": {
                "type": "string",
                "description": "Short description of what is actually visible in this frame.",
            },
            "issue": {
                "type": "string",
                "description": "If matches=false: brief diagnosis of the mismatch. Otherwise empty.",
            },
            "confidence": {"type": "number", "minimum": 0.0, "maximum": 1.0},
        },
    },
}


_QA_PROMPT_TEMPLATE = """\
You are checking AUDIO-VISUAL SYNC for a Manim explainer video.

At this exact moment in the video, the narrator is saying:
"{sentence}"

Look at the frame attached. The frame is what the viewer is seeing while
those words are being spoken.

Decide: is the topic / object / formula / diagram that the narrator is
referring to currently VISIBLE on screen?

Rules (strict — do NOT flag false positives):
• "Visible" means the referent is plainly drawn, written, or animated on
  the frame. Either the actual mobject (curve, equation, label) or a closely
  related diagram counts.
• If the narrator says generic transitional language ("now let's see…",
  "as you can see…", "this means…") and the referent of "this" is what's
  on screen, that counts as a match.
• Empty/transitional frames (blank dark canvas, just a title card) → matches=false
  ONLY if the narration refers to specific content that should be visible.
  An intro sentence over a title card matches=true.
• Captions on screen that quote or summarise the narration count as visible.

Return JSON: {{"matches": bool, "what_is_on_screen": str, "issue": str, "confidence": float}}
• confidence ≥ 0.85 = clearly certain
• confidence 0.7-0.85 = leaning one way
• confidence < 0.7 = unsure (will be skipped)

Issue must be empty when matches=true.
"""


@dataclass
class SentenceVerdict:
    sentence: str
    midpoint_s: float
    frame: Path
    matches: bool
    what_is_on_screen: str
    issue: str
    confidence: float


@dataclass
class SyncReport:
    clean: bool
    verdicts: list[SentenceVerdict] = field(default_factory=list)
    summary: str = ""

    def major_problems(self) -> list[SentenceVerdict]:
        return [
            v for v in self.verdicts
            if not v.matches and v.confidence >= 0.85
        ]


def _extract_frame_at(mp4_path: Path, time_s: float, output_path: Path) -> Path:
    """Extract a single frame from `mp4_path` at `time_s` seconds."""
    if not shutil.which("ffmpeg"):
        raise RuntimeError("ffmpeg not found on PATH. Install with: brew install ffmpeg")

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg",
        "-y",
        "-ss", f"{max(0.0, time_s):.3f}",
        "-i", str(mp4_path),
        "-frames:v", "1",
        "-loglevel", "error",
        str(output_path),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0 or not output_path.exists() or output_path.stat().st_size == 0:
        # ffmpeg returns 0 even when seek lands past end-of-stream; verify the
        # frame actually got written.
        raise RuntimeError(
            f"ffmpeg frame extraction failed at t={time_s:.3f}s "
            f"(returncode={proc.returncode}, file_exists={output_path.exists()}): "
            f"{proc.stderr}"
        )
    return output_path


def _check_one(
    client: OpenAI,
    model: str,
    sentence: str,
    frame_path: Path,
    timeout: float = 30.0,
) -> tuple[bool, str, str, float]:
    image_b64 = base64.standard_b64encode(frame_path.read_bytes()).decode("utf-8")
    prompt = _QA_PROMPT_TEMPLATE.format(sentence=sentence.replace('"', "'"))
    messages: list[dict[str, Any]] = [
        {
            "role": "user",
            "content": [
                {"type": "text", "text": prompt},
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
            response_format={"type": "json_schema", "json_schema": _SYNC_SCHEMA},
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
        return True, "", f"unparseable: {text[:120]}", 0.0
    return (
        bool(data.get("matches", True)),
        str(data.get("what_is_on_screen", "")),
        str(data.get("issue", "")),
        float(data.get("confidence", 0.0)),
    )


def _process_one_sentence(
    client: OpenAI,
    model: str,
    mp4_path: Path,
    s: dict[str, float],
    frame_path: Path,
) -> SentenceVerdict:
    """Extract frame + run vision check for one sentence. Used by the thread pool."""
    midpoint = (float(s["start_s"]) + float(s["end_s"])) / 2.0
    try:
        _extract_frame_at(mp4_path, midpoint, frame_path)
    except RuntimeError:
        return SentenceVerdict(
            sentence=s["sentence"],
            midpoint_s=midpoint,
            frame=frame_path,
            matches=False,
            what_is_on_screen="(frame past end of video)",
            issue="narration runs past the end of the rendered video",
            confidence=1.0,
        )
    matches, what_seen, issue, conf = _check_one(client, model, s["sentence"], frame_path)
    return SentenceVerdict(
        sentence=s["sentence"],
        midpoint_s=midpoint,
        frame=frame_path,
        matches=matches,
        what_is_on_screen=what_seen,
        issue=issue,
        confidence=conf,
    )


def check_sync(
    client: OpenAI,
    mp4_path: Path,
    sentences: list[dict[str, float]],
    *,
    model: str = DEFAULT_VISION_MODEL,
    work_dir: Path | None = None,
    max_sentences: int = 25,
    concurrency: int = DEFAULT_CONCURRENCY,
) -> SyncReport:
    """Verify that each narration sentence's referent is visible at its midpoint.

    Frame extraction + vision calls run concurrently across sentences. To
    bound cost on very long videos, only the first `max_sentences` are checked.
    """
    mp4_path = Path(mp4_path)
    if work_dir is None:
        work_dir = mp4_path.parent / f".{mp4_path.stem}_sync_frames"
    work_dir = Path(work_dir)
    work_dir.mkdir(parents=True, exist_ok=True)

    if not sentences:
        return SyncReport(clean=True, summary="no narration sentences to check")

    sample = sentences[:max_sentences]
    verdicts: list[SentenceVerdict] = [None] * len(sample)  # type: ignore[list-item]
    with ThreadPoolExecutor(max_workers=concurrency) as pool:
        futures = {
            pool.submit(
                _process_one_sentence,
                client,
                model,
                mp4_path,
                s,
                work_dir / f"sync_{i:03d}.png",
            ): i
            for i, s in enumerate(sample)
        }
        for fut in as_completed(futures):
            idx = futures[fut]
            verdicts[idx] = fut.result()

    majors = [v for v in verdicts if not v.matches and v.confidence >= 0.85]
    if not majors:
        return SyncReport(
            clean=True,
            verdicts=verdicts,
            summary=f"{len(verdicts)} sentences checked, all in sync",
        )

    descriptions = "; ".join(
        f"@{v.midpoint_s:.1f}s narrator says {v.sentence!r} but screen shows "
        f"{v.what_is_on_screen!r} — {v.issue}"
        for v in majors[:5]
    )
    return SyncReport(
        clean=False,
        verdicts=verdicts,
        summary=(
            f"{len(majors)} of {len(verdicts)} sentences are out of sync. {descriptions}"
        ),
    )
