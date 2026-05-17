"""Manim renderer: writes scene code to disk, invokes manim, returns result."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

# Common LaTeX install paths on macOS (BasicTeX/MacTeX) and Linux. We prepend
# these to PATH for the manim subprocess so MathTex can find latex/dvisvgm
# even when the user hasn't sourced their shell's path_helper config.
_TEX_PATHS = [
    "/Library/TeX/texbin",
    "/usr/local/texlive/2026basic/bin/universal-darwin",
    "/usr/local/texlive/2025basic/bin/universal-darwin",
    "/Library/TeX/Distributions/.DefaultTeX/Contents/Programs/texbin",
]


def _augmented_env() -> dict[str, str]:
    env = os.environ.copy()
    current_path = env.get("PATH", "")
    extras = [p for p in _TEX_PATHS if Path(p).is_dir() and p not in current_path]
    if extras:
        env["PATH"] = ":".join([*extras, current_path]) if current_path else ":".join(extras)
    return env


def has_latex() -> bool:
    """Return True if `latex` is callable on the augmented PATH.

    Manim's `MathTex` and `Tex` invoke the `latex` binary as a subprocess;
    when LaTeX isn't installed the render crashes with FileNotFoundError.
    We check at pipeline startup so the planner / coder can be told to
    avoid MathTex entirely (use Text with Unicode math glyphs instead).
    """
    env = _augmented_env()
    return shutil.which("latex", path=env.get("PATH")) is not None


@dataclass
class RenderResult:
    success: bool
    mp4_path: Path | None
    stderr: str
    stdout: str
    scene_file: Path
    # Per-section MP4 paths in the order manim emitted them. Populated only
    # when `save_sections=True` AND the scene actually called
    # `self.next_section(...)`. Empty list when sections weren't saved.
    section_mp4_paths: list[Path] | None = None


def render_scene(
    code: str,
    scene_name: str,
    output_dir: Path,
    quality: str = "m",
    media_dir: Path | None = None,
    save_sections: bool = False,
) -> RenderResult:
    """Write `code` to <output_dir>/<scene_name>.py, render with manim, copy mp4 to <output_dir>/<scene_name>.mp4.

    If `save_sections=True`, also passes `--save_sections` so each
    `self.next_section()`-bounded chunk lands in its own mp4 under
    `<media_dir>/videos/<scene_name>/<resolution>/sections/`. The discovered
    section paths (in chronological order) are returned via
    `RenderResult.section_mp4_paths`.
    """
    output_dir = Path(output_dir).resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    if media_dir is None:
        # CRITICAL: nest media INSIDE the output_dir so parallel renders
        # (e.g., best-of-N candidates sharing the parent OUTPUT_DIR)
        # never collide on the same Manim media tree. Pre-2026-05 default
        # used `output_dir.parent / "media"`, which silently dropped one
        # of two candidates when both wrote the same scene_name.
        media_dir = output_dir / ".manim_media"
    media_dir = Path(media_dir).resolve()

    scene_file = output_dir / f"{scene_name}.py"
    scene_file.write_text(code)

    timeout_s = 900 if quality == "h" else 300
    cmd = [
        sys.executable,
        "-m",
        "manim",
        f"-q{quality}",
        "--media_dir",
        str(media_dir),
        str(scene_file),
        scene_name,
    ]
    if save_sections:
        cmd.insert(-2, "--save_sections")

    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout_s,
            env=_augmented_env(),
        )
    except subprocess.TimeoutExpired as e:
        return RenderResult(
            success=False,
            mp4_path=None,
            stderr=f"manim timed out after {timeout_s}s\n{e.stderr or ''}",
            stdout=e.stdout or "",
            scene_file=scene_file,
        )

    stdout = proc.stdout
    stderr = _truncate(proc.stderr, 2000)

    if proc.returncode != 0:
        return RenderResult(
            success=False,
            mp4_path=None,
            stderr=stderr,
            stdout=stdout,
            scene_file=scene_file,
        )

    matches = list(media_dir.glob(f"videos/{scene_name}/*/{scene_name}.mp4"))
    if not matches:
        return RenderResult(
            success=False,
            mp4_path=None,
            stderr=f"{stderr}\n(manim exited 0 but no mp4 found under {media_dir}/videos/{scene_name}/)",
            stdout=stdout,
            scene_file=scene_file,
        )

    rendered = max(matches, key=lambda p: p.stat().st_mtime)
    final_path = output_dir / f"{scene_name}.mp4"
    shutil.copy2(rendered, final_path)

    section_paths: list[Path] | None = None
    if save_sections:
        # manim names sections like <SceneName>_<idx>_<section_name>.mp4
        # under .../sections/. Sort by mtime to preserve render order.
        resolution_dir = rendered.parent
        sec_dir = resolution_dir / "sections"
        if sec_dir.is_dir():
            sec_files = sorted(sec_dir.glob(f"{scene_name}_*.mp4"), key=lambda p: p.stat().st_mtime)
            if sec_files:
                section_paths = sec_files

    return RenderResult(
        success=True,
        mp4_path=final_path,
        stderr=stderr,
        stdout=stdout,
        scene_file=scene_file,
        section_mp4_paths=section_paths,
    )


def _truncate(text: str, max_chars: int) -> str:
    if len(text) <= max_chars:
        return text
    return "...[truncated]...\n" + text[-max_chars:]
