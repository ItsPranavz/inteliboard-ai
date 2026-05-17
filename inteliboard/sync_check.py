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

from ._call import build_extra_body
from ._image_util import encode_for_vision
from .overlap_check import DEFAULT_CONCURRENCY, DEFAULT_VISION_MODEL  # share defaults

_SYNC_SCHEMA = {
    "name": "manim_sync_check",
    "strict": True,
    "schema": {
        "type": "object",
        "additionalProperties": False,
        "required": [
            "matches", "what_is_on_screen", "expected_referent",
            "issue", "fix_hint", "confidence",
        ],
        "properties": {
            "matches": {"type": "boolean"},
            "what_is_on_screen": {
                "type": "string",
                "description": (
                    "ONE concrete sentence naming what is actually visible. "
                    "Be specific about shapes, equations, axes — this is the "
                    "diagnostic the coder reads. E.g. 'A right triangle with "
                    "vertices labelled a, b, c and a hypotenuse drawn at 45°'."
                ),
            },
            "expected_referent": {
                "type": "string",
                "description": (
                    "What the narration says SHOULD be visible. Quote the "
                    "specific noun phrase or formula from the sentence. "
                    "Empty when matches=true."
                ),
            },
            "issue": {
                "type": "string",
                "description": (
                    "When matches=false: name the mismatch in plain terms. "
                    "E.g. 'narration mentions the unit circle but the frame "
                    "shows only a coordinate plane with no circle drawn'. "
                    "Empty when matches=true."
                ),
            },
            "fix_hint": {
                "type": "string",
                "description": (
                    "ONE actionable Manim instruction: either bring the "
                    "missing element on screen at this moment, or rewrite "
                    "the narration to describe what IS visible. E.g. 'Add "
                    "Circle(radius=1).set_color(WHITE) and play Create(circle) "
                    "before this sentence, or rewrite the sentence to mention "
                    "the axes instead of the unit circle.' Empty when matches=true."
                ),
            },
            "confidence": {
                "type": "number",
                "description": "0.0-1.0. ≥0.85 = certain; 0.6-0.85 = leaning; <0.6 = unsure.",
            },
        },
    },
}


_QA_PROMPT_TEMPLATE = """\
You are checking AUDIO-VISUAL SYNC for a Manim explainer video.

The narrator is currently saying:
"{sentence}"

The attached frame is what the viewer sees during these words.

Question: is the SPECIFIC referent of the sentence currently visible?

Be precise — surface-level "looks like Manim" is not enough.
• If the sentence names a specific shape/formula/diagram (e.g. "the unit
  circle", "a² + b² = c²", "the bell curve", "Pascal's triangle"), that
  EXACT thing must be drawn. A related but different shape is a mismatch.
• Generic transitions ("now let's see…", "this means…", "consider this")
  match anything reasonable.
• A title card over an intro sentence is a match.
• A blank/transitional frame during a content sentence is NOT a match.
• A caption that quotes the sentence text counts as visible.

Calibration:
• confidence ≥ 0.85 — clearly certain.
• 0.6-0.85 — leaning, mention what you'd need to be sure.
• < 0.6 — unsure; return matches=true to avoid false-positive repairs.

When matches=false, both `expected_referent` and `issue` and `fix_hint`
MUST be populated with one short sentence each.

Return JSON only.
"""


# Sync confidence threshold — was 0.85, too strict; 0.7 catches the
# narration/visual mismatches that the user actually sees in the rendered
# video without firing on borderline transitions.
SYNC_CONFIDENCE_THRESHOLD = 0.7


@dataclass
class SentenceVerdict:
    sentence: str
    midpoint_s: float
    frame: Path
    matches: bool
    what_is_on_screen: str
    issue: str
    confidence: float
    expected_referent: str = ""
    fix_hint: str = ""


@dataclass
class SyncReport:
    clean: bool
    verdicts: list[SentenceVerdict] = field(default_factory=list)
    summary: str = ""

    def major_problems(self) -> list[SentenceVerdict]:
        return [
            v for v in self.verdicts
            if not v.matches and v.confidence >= SYNC_CONFIDENCE_THRESHOLD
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
    image_url = encode_for_vision(frame_path)
    prompt = _QA_PROMPT_TEMPLATE.format(sentence=sentence.replace('"', "'"))
    messages: list[dict[str, Any]] = [
        {
            "role": "user",
            "content": [
                {"type": "text", "text": prompt},
                {"type": "image_url", "image_url": {"url": image_url}},
            ],
        }
    ]
    extra_body = build_extra_body(model)
    try:
        resp = client.chat.completions.create(
            model=model,
            messages=messages,
            response_format={"type": "json_schema", "json_schema": _SYNC_SCHEMA},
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
        return True, "", f"unparseable: {text[:120]}", 0.0, "", ""
    return (
        bool(data.get("matches", True)),
        str(data.get("what_is_on_screen", "")),
        str(data.get("issue", "")),
        float(data.get("confidence", 0.0)),
        str(data.get("expected_referent", "")),
        str(data.get("fix_hint", "")),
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
    matches, what_seen, issue, conf, expected, fix_hint = _check_one(
        client, model, s["sentence"], frame_path,
    )
    return SentenceVerdict(
        sentence=s["sentence"],
        midpoint_s=midpoint,
        frame=frame_path,
        matches=matches,
        what_is_on_screen=what_seen,
        issue=issue,
        confidence=conf,
        expected_referent=expected,
        fix_hint=fix_hint,
    )


def check_sync(
    client: OpenAI,
    mp4_path: Path,
    sentences: list[dict[str, float]],
    *,
    model: str = DEFAULT_VISION_MODEL,
    work_dir: Path | None = None,
    max_sentences: int = 18,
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

    majors = [v for v in verdicts if not v.matches and v.confidence >= SYNC_CONFIDENCE_THRESHOLD]
    if not majors:
        return SyncReport(
            clean=True,
            verdicts=verdicts,
            summary=f"{len(verdicts)} sentences checked, all in sync",
        )

    parts: list[str] = []
    for v in majors[:5]:
        bit = (
            f"@{v.midpoint_s:.1f}s narrator says {v.sentence!r}; "
            f"expected {v.expected_referent!r}; screen shows "
            f"{v.what_is_on_screen!r}"
        )
        if v.fix_hint:
            bit += f" — fix: {v.fix_hint}"
        parts.append(bit)
    descriptions = "; ".join(parts)
    return SyncReport(
        clean=False,
        verdicts=verdicts,
        summary=(
            f"{len(majors)} of {len(verdicts)} sentences are out of sync. {descriptions}"
        ),
    )

