"""Per-section video adjustment + per-section audio mux + final concat.

This is the second half of two-way audio-video sync. The first half is
synthesizing per-section audio and feeding the durations into code-gen
(see tts.synthesize_per_section + planning.summarize_plan_for_codegen).

This module takes:
  • per-section rendered MP4s (from manim --save_sections)
  • per-section MP3s (from synthesize_per_section)
and produces a single muxed MP4 where each section's video matches its
audio length precisely, eliminating drift across the full video.

Adjustment rules per section:
  • If video is shorter than audio: pad video with `tpad=stop_mode=clone`
    holding the last frame.
  • If video is longer than audio: trim video to audio length (`-t`).
  • If audio is empty (visual-only section): keep video as-is, mux silence.

Sections without narration get silent muxing so their video plays with no
audio. Concat is done via ffmpeg's concat demuxer for stream-copy speed
(re-encodes only when necessary).
"""

from __future__ import annotations

import shutil
import subprocess
import tempfile
from pathlib import Path

from .tts import _ffprobe_duration


def _require_ffmpeg() -> None:
    if not shutil.which("ffmpeg"):
        raise RuntimeError("ffmpeg not found on PATH. Install with: brew install ffmpeg")


def _silence_mp3(out_path: Path, duration_s: float) -> Path:
    """Create a silent mp3 of the given duration."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg", "-y",
        "-f", "lavfi",
        "-i", f"anullsrc=r=44100:cl=stereo",
        "-t", f"{max(duration_s, 0.05):.3f}",
        "-c:a", "libmp3lame", "-b:a", "192k",
        "-loglevel", "error",
        str(out_path),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"ffmpeg silence generation failed:\n{proc.stderr}")
    return out_path


def _adjust_and_mux_section(
    video_in: Path,
    audio_in: Path | None,
    out_path: Path,
    target_duration_s: float,
    tolerance_s: float = 0.08,
) -> Path:
    """Pad/trim `video_in` to `target_duration_s`, then mux `audio_in` onto it.

    `audio_in` may be None or point to silence; we still produce a muxed
    output with an audio track so concat works (uniform stream layout).
    """
    out_path.parent.mkdir(parents=True, exist_ok=True)
    v_dur = _ffprobe_duration(video_in)
    drift = target_duration_s - v_dur

    cmd = ["ffmpeg", "-y", "-i", str(video_in)]
    if audio_in is not None:
        cmd += ["-i", str(audio_in)]

    # Build video filter: pad if short, trim if long, leave alone if within tol.
    if drift > tolerance_s:
        # Pad: clone last frame for `drift` extra seconds.
        vfilter = f"tpad=stop_mode=clone:stop_duration={drift:.3f}"
        cmd += ["-filter_complex", f"[0:v]{vfilter}[v]", "-map", "[v]"]
    elif drift < -tolerance_s:
        # Trim to target.
        cmd += ["-t", f"{target_duration_s:.3f}", "-map", "0:v"]
    else:
        cmd += ["-map", "0:v"]

    if audio_in is not None:
        cmd += ["-map", "1:a"]

    cmd += [
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k",
        "-loglevel", "error",
        str(out_path),
    ]

    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"ffmpeg per-section mux failed:\n{proc.stderr}")
    return out_path


def _concat_clips(clip_paths: list[Path], out_path: Path) -> Path:
    """ffmpeg concat demuxer — clips must share codec/format, which we ensure
    by re-encoding each section uniformly in `_adjust_and_mux_section`."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as f:
        list_path = Path(f.name)
        for p in clip_paths:
            f.write(f"file '{p.resolve()}'\n")

    cmd = [
        "ffmpeg", "-y",
        "-f", "concat",
        "-safe", "0",
        "-i", str(list_path),
        "-c", "copy",
        "-loglevel", "error",
        str(out_path),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    list_path.unlink(missing_ok=True)
    if proc.returncode != 0:
        raise RuntimeError(f"ffmpeg concat failed:\n{proc.stderr}")
    return out_path


def assemble_video(
    section_videos: list[Path],
    section_audio: list[dict],
    out_path: Path,
    work_dir: Path | None = None,
) -> Path:
    """Adjust each section's video to its audio duration, mux, concat.

    section_videos[i] is the rendered mp4 for section i.
    section_audio[i] is {"audio_path": Path|None, "duration_s": float, ...}.
    The two lists must have the same length.

    Returns the final concatenated mp4 path.
    """
    _require_ffmpeg()
    if len(section_videos) != len(section_audio):
        raise ValueError(
            f"section count mismatch: {len(section_videos)} videos vs "
            f"{len(section_audio)} audio entries"
        )

    out_path = Path(out_path)
    if work_dir is None:
        work_dir = out_path.parent / f"{out_path.stem}_sections"
    work_dir = Path(work_dir)
    work_dir.mkdir(parents=True, exist_ok=True)

    adjusted_clips: list[Path] = []
    for i, (vid, aud) in enumerate(zip(section_videos, section_audio)):
        target = float(aud.get("duration_s") or 0.0)
        audio_path = aud.get("audio_path")
        # Visual-only sections: still need a non-zero duration. Use the
        # video's natural length so the section just plays through silently.
        if target <= 0.05:
            target = _ffprobe_duration(vid)
            silent_path = work_dir / f"section_{i:02d}.silence.mp3"
            _silence_mp3(silent_path, target)
            audio_path = silent_path
        clip_out = work_dir / f"section_{i:02d}.mp4"
        _adjust_and_mux_section(vid, audio_path, clip_out, target)
        adjusted_clips.append(clip_out)

    return _concat_clips(adjusted_clips, out_path)
