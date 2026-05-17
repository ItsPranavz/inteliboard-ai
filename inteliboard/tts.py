"""Text-to-speech via Microsoft Edge's free TTS endpoint, plus ffmpeg muxing.

Adds word-level timestamp extraction for audio-visual sync verification.
"""

from __future__ import annotations

import asyncio
import re
import shutil
import subprocess
from pathlib import Path

import edge_tts
from edge_tts.constants import TICKS_PER_SECOND

# Default voice — pick a calm, neutral, expressive English voice.
# Browse voices: `edge-tts --list-voices`. Some good 3b1b-style options:
#   en-US-AriaNeural        warm, conversational female
#   en-US-GuyNeural         calm, neutral male
#   en-GB-RyanNeural        UK male, professorial tone
#   en-US-AvaNeural         young, bright female
#   en-US-AndrewNeural      friendly, explainer-style male
DEFAULT_VOICE = "en-US-AndrewNeural"


# ---------------------------------------------------------------------------
# Synthesis
# ---------------------------------------------------------------------------


async def _synthesize_async(
    text: str,
    output_path: Path,
    voice: str,
    rate: str,
    capture_words: bool,
) -> list[dict[str, float]]:
    word_times: list[dict[str, float]] = []
    communicate = edge_tts.Communicate(
        text,
        voice=voice,
        rate=rate,
        boundary="WordBoundary" if capture_words else "SentenceBoundary",
    )
    with output_path.open("wb") as f:
        async for chunk in communicate.stream():
            ctype = chunk.get("type")
            if ctype == "audio":
                f.write(chunk["data"])
            elif capture_words and ctype == "WordBoundary":
                start = chunk["offset"] / TICKS_PER_SECOND
                end = (chunk["offset"] + chunk["duration"]) / TICKS_PER_SECOND
                word_times.append(
                    {
                        "word": chunk["text"],
                        "start_s": float(start),
                        "end_s": float(end),
                    }
                )
    return word_times


def synthesize(
    text: str,
    output_path: Path,
    voice: str = DEFAULT_VOICE,
    rate: str = "+0%",
) -> Path:
    """Synthesize `text` to an MP3 at `output_path` (no timestamps captured)."""
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    asyncio.run(_synthesize_async(text, output_path, voice, rate, capture_words=False))
    return output_path


def synthesize_with_timestamps(
    text: str,
    output_path: Path,
    voice: str = DEFAULT_VOICE,
    rate: str = "+0%",
) -> tuple[Path, list[dict[str, float]]]:
    """Synthesize and ALSO return per-word timing for sync verification.

    Returns (mp3_path, [{"word": str, "start_s": float, "end_s": float}, ...]).
    """
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    word_times = asyncio.run(
        _synthesize_async(text, output_path, voice, rate, capture_words=True)
    )
    return output_path, word_times


def _append_silence(audio_path: Path, silence_s: float) -> None:
    """Append `silence_s` seconds of silence to an MP3 in place via ffmpeg.

    Used to extend the `insight_beat` section's audio with a silent dwell
    so the renderer holds the reveal frame after narration ends. Skips
    quietly if ffmpeg isn't available or the operation fails.
    """
    if silence_s <= 0.0:
        return
    if not shutil.which("ffmpeg"):
        return
    audio_path = Path(audio_path)
    if not audio_path.is_file():
        return
    out_tmp = audio_path.with_suffix(audio_path.suffix + ".padded")
    # Generate silence + concatenate via filter_complex. Output as mp3 to
    # preserve the original codec.
    cmd = [
        "ffmpeg", "-y",
        "-i", str(audio_path),
        "-f", "lavfi", "-t", f"{silence_s:.3f}", "-i", "anullsrc=r=24000:cl=mono",
        "-filter_complex", "[0:a][1:a]concat=n=2:v=0:a=1[a]",
        "-map", "[a]",
        "-c:a", "libmp3lame", "-b:a", "128k",
        "-loglevel", "error",
        str(out_tmp),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode == 0 and out_tmp.is_file():
        out_tmp.replace(audio_path)
    else:
        # Cleanup any leftover temp file; leave the original untouched.
        try:
            out_tmp.unlink(missing_ok=True)
        except Exception:
            pass


# Default silent dwell after the reveal narration on an insight_beat section.
# Half the magic of 3B1B is the silent hold on the reveal frame — see
# MANIM_SKILL §6c (pacing-by-role) and PLANNING_SKILL §11.
INSIGHT_BEAT_DWELL_S = 1.5


def synthesize_per_section(
    section_narrations: list[str],
    output_dir: Path,
    base_name: str,
    voice: str = DEFAULT_VOICE,
    rate: str = "+0%",
    insight_beat_flags: list[bool] | None = None,
    dwell_s: float = INSIGHT_BEAT_DWELL_S,
) -> list[dict]:
    """Synthesize each section's narration to its own mp3, return per-section info.

    Each result dict contains:
      - index: int (0-based)
      - narration: str
      - audio_path: Path
      - duration_s: float (measured via ffprobe)
      - insight_beat: bool (whether `dwell_s` of trailing silence was appended)

    Returns one entry per non-empty narration. Sections with empty narration
    are skipped (an empty visual-only section is fine).

    `insight_beat_flags` (optional): parallel list of booleans. When the
    flag at index i is True, `dwell_s` seconds of trailing silence are
    appended to that section's mp3 — the post-reveal dwell. Code-gen is
    instructed (via `summarize_plan_for_codegen`) NOT to animate during
    that dwell, so the reveal frame is held silently.
    """
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    flags = list(insight_beat_flags or [])
    while len(flags) < len(section_narrations):
        flags.append(False)

    results: list[dict] = []
    for idx, text in enumerate(section_narrations):
        text = text.strip() if text else ""
        if not text:
            results.append({
                "index": idx,
                "narration": "",
                "audio_path": None,
                "duration_s": 0.0,
                "insight_beat": False,
            })
            continue
        audio_path = output_dir / f"{base_name}.section_{idx:02d}.mp3"
        synthesize(text, audio_path, voice=voice, rate=rate)
        is_insight = bool(flags[idx])
        if is_insight and dwell_s > 0.0:
            _append_silence(audio_path, dwell_s)
        try:
            dur = _ffprobe_duration(audio_path)
        except Exception:
            dur = 0.0
        results.append({
            "index": idx,
            "narration": text,
            "audio_path": audio_path,
            "duration_s": float(dur),
            "insight_beat": is_insight,
        })
    return results


# ---------------------------------------------------------------------------
# Sentence grouping
# ---------------------------------------------------------------------------

def align_sentences(
    narration_text: str,
    word_times: list[dict[str, float]],
) -> list[dict[str, float]]:
    """Map sentences in `narration_text` to audio time ranges using `word_times`.

    edge-tts strips punctuation from WordBoundary events, so we can't infer
    sentence boundaries from the timestamps alone. We split the original
    narration on .?! using regex, then assign each sentence the start of its
    first matching word and the end of its last matching word from the
    timestamp stream (matched positionally by token order).
    """
    # Split on sentence-final punctuation followed by whitespace; keep the
    # punctuation attached to the preceding chunk.
    raw = re.split(r"(?<=[.!?])\s+", narration_text.strip())
    sentence_texts = [s.strip() for s in raw if s.strip()]

    aligned: list[dict[str, float]] = []
    word_idx = 0
    for sent in sentence_texts:
        # Number of whitespace-separated tokens in this sentence (rough match
        # against edge-tts WordBoundary count). Punctuation glued to a token
        # still counts as one token.
        sent_word_count = len(re.findall(r"\S+", sent))
        if sent_word_count == 0 or word_idx >= len(word_times):
            continue
        end_idx = min(word_idx + sent_word_count, len(word_times))
        if end_idx <= word_idx:
            continue
        aligned.append(
            {
                "sentence": sent,
                "start_s": float(word_times[word_idx]["start_s"]),
                "end_s": float(word_times[end_idx - 1]["end_s"]),
            }
        )
        word_idx = end_idx
    return aligned


# Backwards-compat alias (older code called it group_words_into_sentences).
def group_words_into_sentences(
    word_times: list[dict[str, float]],
    narration_text: str = "",
) -> list[dict[str, float]]:
    """Compatibility shim — prefer `align_sentences(narration_text, word_times)`.

    If `narration_text` is provided, this just calls `align_sentences`.
    Otherwise it returns a single "sentence" containing all words (the only
    safe behavior given that edge-tts doesn't emit punctuation).
    """
    if narration_text:
        return align_sentences(narration_text, word_times)
    if not word_times:
        return []
    return [
        {
            "sentence": " ".join(w["word"] for w in word_times),
            "start_s": float(word_times[0]["start_s"]),
            "end_s": float(word_times[-1]["end_s"]),
        }
    ]


# ---------------------------------------------------------------------------
# Muxing
# ---------------------------------------------------------------------------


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


def mux_audio(video_path: Path, audio_path: Path, output_path: Path) -> Path:
    """Combine an mp4 video with an mp3 audio track using ffmpeg.

    If the audio is longer than the video, the video is padded by holding the
    last frame so the full narration is heard. If the audio is shorter, the
    video plays to completion with silence at the end.
    """
    if not shutil.which("ffmpeg"):
        raise RuntimeError(
            "ffmpeg not found on PATH. Install with: brew install ffmpeg"
        )

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    v_dur = _ffprobe_duration(video_path)
    a_dur = _ffprobe_duration(audio_path)

    cmd = [
        "ffmpeg",
        "-y",
        "-i", str(video_path),
        "-i", str(audio_path),
    ]

    if a_dur > v_dur + 0.1:
        pad = a_dur - v_dur + 0.3
        cmd += [
            "-filter_complex",
            f"[0:v]tpad=stop_mode=clone:stop_duration={pad:.3f}[v]",
            "-map", "[v]",
            "-map", "1:a",
        ]
    else:
        cmd += [
            "-c:v", "copy",
            "-map", "0:v:0",
            "-map", "1:a:0",
        ]

    cmd += [
        "-c:a", "aac",
        "-b:a", "192k",
        "-loglevel", "error",
        str(output_path),
    ]

    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"ffmpeg muxing failed:\n{proc.stderr}")
    return output_path


def add_narration(
    video_path: Path,
    narration: str,
    output_path: Path | None = None,
    voice: str = DEFAULT_VOICE,
    rate: str = "+0%",
) -> Path:
    """End-to-end: synthesize `narration` and mux it onto `video_path`.

    Returns the path to the narrated video. The intermediate mp3 is written
    next to the video with a `.narration.mp3` suffix and kept for inspection.
    """
    video_path = Path(video_path)
    if output_path is None:
        output_path = video_path.with_name(f"{video_path.stem}_narrated.mp4")
    audio_path = video_path.with_suffix(".narration.mp3")

    synthesize(narration, audio_path, voice=voice, rate=rate)
    mux_audio(video_path, audio_path, output_path)
    return output_path
