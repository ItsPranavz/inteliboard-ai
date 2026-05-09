"""Visualization catalog: scan visualization_db/, produce catalog.json + README.

Each entry under visualization_db/{primitives,animations,compositions}/<id>/
must contain `description.md` with YAML frontmatter:

    ---
    id: <id>
    category: primitive | animation | composition
    name: <Human Name>
    topic_keywords: [k1, k2, ...]
    manim_primitives: [Class, Class, ...]
    duration_s: <float>
    ---
    # Body...

The catalog is consumed by the prompt builder so the LLM gets a compact
"tool palette" per request — usually we inject the full index and the
top-K compositions whose topic_keywords match the user's prompt.
"""

from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass, field
from pathlib import Path

_DB_ROOT = Path(__file__).resolve().parent.parent / "visualization_db"


@dataclass
class CatalogEntry:
    id: str
    category: str
    name: str
    topic_keywords: list[str] = field(default_factory=list)
    manim_primitives: list[str] = field(default_factory=list)
    duration_s: float = 0.0
    code_path: str = ""           # relative to repo root
    render_path: str | None = None  # relative to repo root (None if not yet rendered)
    snippet: str = ""             # the prompt-injection snippet (extracted from description.md)
    when_to_use: str = ""         # one-liner pulled from description body


_FRONTMATTER_RE = re.compile(r"^---\s*\n(.*?)\n---\s*\n(.*)$", re.DOTALL)
# Snippet block starts after a "**Snippet for prompt injection**" marker.
_SNIPPET_RE = re.compile(
    r"\*\*Snippet for prompt injection\*\*[^`]*```(?:python)?\n(.*?)```",
    re.DOTALL,
)
_WHEN_RE = re.compile(r"\*\*When to use[^*]*\*\*:\s*(.+?)(?=\n\n|\n\*\*|\Z)", re.DOTALL)


def _parse_frontmatter(text: str) -> tuple[dict, str]:
    """Parse simple YAML-ish frontmatter. Returns (meta_dict, body_str).

    Handles only the keys we use: id, category, name (strings),
    topic_keywords / manim_primitives (lists in [a, b] form), duration_s (number).
    """
    m = _FRONTMATTER_RE.match(text)
    if not m:
        return {}, text
    front = m.group(1)
    body = m.group(2)
    meta: dict = {}
    for line in front.splitlines():
        if ":" not in line:
            continue
        key, _, val = line.partition(":")
        key = key.strip()
        val = val.strip()
        if not key:
            continue
        # List form: [a, b, "c with spaces"]
        if val.startswith("[") and val.endswith("]"):
            inner = val[1:-1]
            items = [x.strip().strip("'\"") for x in inner.split(",")]
            meta[key] = [i for i in items if i]
        else:
            stripped = val.strip().strip("'\"")
            # Try numeric coercion for known keys.
            if key in {"duration_s"}:
                try:
                    meta[key] = float(stripped)
                except ValueError:
                    meta[key] = 0.0
            else:
                meta[key] = stripped
    return meta, body


def _extract_snippet(body: str) -> str:
    m = _SNIPPET_RE.search(body)
    if not m:
        return ""
    return m.group(1).strip()


def _extract_when_to_use(body: str) -> str:
    m = _WHEN_RE.search(body)
    if not m:
        return ""
    return m.group(1).strip().replace("\n", " ")


def _scan_dir(category_dir: Path, repo_root: Path) -> list[CatalogEntry]:
    if not category_dir.is_dir():
        return []
    entries: list[CatalogEntry] = []
    for entry_dir in sorted(category_dir.iterdir()):
        if not entry_dir.is_dir():
            continue
        desc = entry_dir / "description.md"
        code = entry_dir / "code.py"
        if not desc.is_file():
            continue
        meta, body = _parse_frontmatter(desc.read_text())
        snippet = _extract_snippet(body)
        when = _extract_when_to_use(body)
        render_mp4 = entry_dir / "render.mp4"
        ce = CatalogEntry(
            id=str(meta.get("id", entry_dir.name)),
            category=str(meta.get("category", category_dir.name.rstrip("s"))),
            name=str(meta.get("name", entry_dir.name)),
            topic_keywords=list(meta.get("topic_keywords", []) or []),
            manim_primitives=list(meta.get("manim_primitives", []) or []),
            duration_s=float(meta.get("duration_s", 0) or 0),
            code_path=str(code.relative_to(repo_root)) if code.is_file() else "",
            render_path=str(render_mp4.relative_to(repo_root)) if render_mp4.is_file() else None,
            snippet=snippet,
            when_to_use=when,
        )
        entries.append(ce)
    return entries


def scan_catalog(db_root: Path | None = None) -> list[CatalogEntry]:
    """Walk visualization_db/ and return all parsed entries."""
    db_root = Path(db_root) if db_root is not None else _DB_ROOT
    repo_root = db_root.parent
    out: list[CatalogEntry] = []
    for cat in ("primitives", "animations", "compositions"):
        out.extend(_scan_dir(db_root / cat, repo_root))
    return out


def write_catalog_json(db_root: Path | None = None, out_path: Path | None = None) -> Path:
    db_root = Path(db_root) if db_root is not None else _DB_ROOT
    out_path = out_path or (db_root / "catalog.json")
    entries = scan_catalog(db_root)
    out_path.write_text(
        json.dumps([asdict(e) for e in entries], indent=2, ensure_ascii=False)
    )
    return out_path


def write_catalog_readme(db_root: Path | None = None, out_path: Path | None = None) -> Path:
    """Render a human-readable index for the catalog."""
    db_root = Path(db_root) if db_root is not None else _DB_ROOT
    out_path = out_path or (db_root / "README.md")
    entries = scan_catalog(db_root)

    by_cat: dict[str, list[CatalogEntry]] = {"primitive": [], "animation": [], "composition": []}
    for e in entries:
        by_cat.setdefault(e.category, []).append(e)

    lines: list[str] = [
        "# Visualization Database",
        "",
        "Reusable Manim Community Edition snippets the LLM can pattern-match against.",
        "Each entry has a runnable `code.py`, a `description.md`, and (after batch rendering) a `render.mp4`.",
        "",
        f"Total entries: {len(entries)} "
        f"(primitives: {len(by_cat.get('primitive', []))}, "
        f"animations: {len(by_cat.get('animation', []))}, "
        f"compositions: {len(by_cat.get('composition', []))})",
        "",
        "Build / refresh:",
        "```bash",
        "./.venv/bin/python -m inteliboard.viz_catalog --build       # writes catalog.json + README.md",
        "./.venv/bin/python -m inteliboard.viz_catalog --render      # renders every code.py to render.mp4 (slow)",
        "```",
        "",
    ]

    for cat_name, cat_entries in by_cat.items():
        if not cat_entries:
            continue
        lines.append(f"## {cat_name.capitalize()}s")
        lines.append("")
        lines.append("| ID | Name | Keywords | Primitives | Duration | Render |")
        lines.append("|---|---|---|---|---|---|")
        for e in sorted(cat_entries, key=lambda x: x.id):
            kw = ", ".join(e.topic_keywords[:4]) + ("…" if len(e.topic_keywords) > 4 else "")
            prims = ", ".join(e.manim_primitives[:4]) + ("…" if len(e.manim_primitives) > 4 else "")
            render = "✓" if e.render_path else "—"
            lines.append(
                f"| `{e.id}` | {e.name} | {kw} | {prims} | {e.duration_s:.0f}s | {render} |"
            )
        lines.append("")
    out_path.write_text("\n".join(lines))
    return out_path


def _score_entry(e: CatalogEntry, user_prompt: str) -> int:
    """Topic-keyword overlap score between an entry and the user's concept."""
    prompt_lower = user_prompt.lower()
    prompt_tokens = set(re.findall(r"[a-z0-9']+", prompt_lower))
    s = 0
    for kw in e.topic_keywords:
        if kw.lower() in prompt_lower:
            s += 3
        else:
            kw_tokens = set(re.findall(r"[a-z0-9']+", kw.lower()))
            if kw_tokens & prompt_tokens:
                s += 1
    return s


def compositions_index_for_planning(user_prompt: str, *, top_k: int = 6) -> str:
    """Slim catalog block for the PLANNING prompt.

    Lists only top-K compositions ranked by topic-keyword overlap with
    `user_prompt`. Each entry shows id, name, keywords, when_to_use —
    NO code snippets (planning doesn't need them; the code-gen phase
    will see the full snippets when it picks an approach to implement).
    """
    entries = scan_catalog()
    compositions = sorted(
        (e for e in entries if e.category == "composition"),
        key=lambda e: -_score_entry(e, user_prompt),
    )[:top_k]
    if not compositions:
        return ""

    lines = [
        "PRE-VALIDATED COMPOSITION TEMPLATES — ranked by overlap with the concept.",
        "If one matches your topic, prefer it as the selected approach (its scene",
        "structure, primitives, and pacing are already known to render cleanly).",
        "",
    ]
    for e in compositions:
        kws = ", ".join(e.topic_keywords[:5])
        lines.append(f"• {e.id}: {e.name}")
        if e.when_to_use:
            lines.append(f"    when: {e.when_to_use}")
        if kws:
            lines.append(f"    keywords: {kws}")
    return "\n".join(lines)


def index_for_prompt(
    user_prompt: str,
    *,
    max_compositions: int = 5,
    max_primitives: int = 25,
    max_animations: int = 10,
) -> str:
    """Render a compact catalog block for injection into the code-gen prompt.

    Includes ALL primitive + animation entries (just name + keywords + a
    one-line "use for"), and the top-K compositions ranked by keyword
    overlap with `user_prompt`. Composition entries also include their
    snippet, since those are the high-leverage pattern templates.
    """
    entries = scan_catalog()
    primitives = [e for e in entries if e.category == "primitive"][:max_primitives]
    animations = [e for e in entries if e.category == "animation"][:max_animations]
    compositions = sorted(
        (e for e in entries if e.category == "composition"),
        key=lambda e: -_score_entry(e, user_prompt),
    )[:max_compositions]

    lines: list[str] = [
        "VISUALIZATION CATALOG — patterns you can pattern-match against.",
        "These are pre-validated Manim CE snippets. Use them as templates when the",
        "topic matches; otherwise compose your own from the primitives.",
        "",
    ]

    if primitives:
        lines.append("PRIMITIVES (atomic mobjects):")
        for e in primitives:
            kws = ", ".join(e.topic_keywords[:5])
            prims = ", ".join(e.manim_primitives[:4])
            line = f"  • {e.id}: {e.name} — primitives: {prims}"
            if kws:
                line += f"; keywords: {kws}"
            lines.append(line)
        lines.append("")

    if animations:
        lines.append("ANIMATION PATTERNS:")
        for e in animations:
            kws = ", ".join(e.topic_keywords[:5])
            line = f"  • {e.id}: {e.name}"
            if kws:
                line += f" — keywords: {kws}"
            lines.append(line)
        lines.append("")

    if compositions:
        lines.append(
            f"TOPIC COMPOSITIONS — top {len(compositions)} ranked by overlap with the user's concept."
        )
        lines.append(
            "If one matches the topic, USE its pattern (it's pre-validated). "
            "Don't blindly copy — adapt to the requested length and style."
        )
        lines.append("")
        for e in compositions:
            lines.append(f"--- {e.id}: {e.name} ---")
            if e.when_to_use:
                lines.append(f"When to use: {e.when_to_use}")
            if e.topic_keywords:
                lines.append(f"Keywords: {', '.join(e.topic_keywords)}")
            if e.manim_primitives:
                lines.append(f"Primitives: {', '.join(e.manim_primitives)}")
            if e.snippet:
                lines.append("Snippet:")
                lines.append("```python")
                lines.append(e.snippet)
                lines.append("```")
            lines.append("")

    return "\n".join(lines)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def _main() -> None:
    import argparse
    import shutil
    import subprocess
    import sys

    p = argparse.ArgumentParser(description="Build / render the visualization catalog.")
    p.add_argument("--build", action="store_true", help="Scan and write catalog.json + README.md")
    p.add_argument("--render", action="store_true", help="Render every code.py to render.mp4 at -ql (slow)")
    p.add_argument("--quality", default="l", choices=["l", "m", "h"], help="manim quality (l=480p15)")
    p.add_argument("--limit", type=int, default=0, help="Render at most N entries (0 = no limit)")
    p.add_argument("--filter", default="", help="Only render entries whose id contains this substring")
    p.add_argument("--force", action="store_true", help="Re-render entries that already have render.mp4")
    args = p.parse_args()

    if args.build:
        cj = write_catalog_json()
        rm = write_catalog_readme()
        print(f"Wrote {cj}")
        print(f"Wrote {rm}")

    if args.render:
        # Reuse the main renderer's PATH augmentation so LaTeX (BasicTeX in
        # /Library/TeX/texbin) is reachable from the manim subprocess.
        from .renderer import _augmented_env

        entries = scan_catalog()
        if args.filter:
            entries = [e for e in entries if args.filter in e.id]
        if args.limit:
            entries = entries[: args.limit]
        ok = 0
        bad = 0
        env = _augmented_env()
        for e in entries:
            code_path = _DB_ROOT.parent / e.code_path
            if not code_path.is_file():
                continue
            entry_dir = code_path.parent
            existing = entry_dir / "render.mp4"
            if existing.is_file() and not args.force:
                # Skip — already rendered. Use --force to regenerate.
                ok += 1
                continue
            scene_name = next(
                (
                    line.split("(")[0].split()[1]
                    for line in code_path.read_text().splitlines()
                    if line.startswith("class ")
                ),
                None,
            )
            if scene_name is None:
                print(f"⚠ no class found in {code_path}", flush=True)
                bad += 1
                continue
            print(f"[render] {e.id} ({scene_name})...", flush=True)
            cmd = [
                sys.executable, "-m", "manim",
                f"-q{args.quality}",
                "--media_dir", str(entry_dir / "_media"),
                str(code_path), scene_name,
            ]
            try:
                proc = subprocess.run(
                    cmd, capture_output=True, text=True, timeout=180, env=env,
                )
            except subprocess.TimeoutExpired:
                print(
                    f"  TIMEOUT after 180s — likely an updater that recreates "
                    f"MathTex every frame, or an infinite loop. Skipping.",
                    flush=True,
                )
                bad += 1
                continue
            if proc.returncode != 0:
                print(f"  FAILED: {proc.stderr[-400:]}", flush=True)
                bad += 1
                continue
            mp4s = list((entry_dir / "_media").glob(f"videos/{code_path.stem}/*/{scene_name}.mp4"))
            if not mp4s:
                print(f"  no mp4 produced under {entry_dir / '_media'}", flush=True)
                bad += 1
                continue
            shutil.copy2(max(mp4s, key=lambda p: p.stat().st_mtime), entry_dir / "render.mp4")
            ok += 1
            print(f"  ✓ render.mp4", flush=True)
        print(f"\nrendered {ok} / {ok + bad}", flush=True)
        # Refresh catalog.json so render_path entries pick up the new mp4s.
        write_catalog_json()
        write_catalog_readme()


if __name__ == "__main__":
    _main()
