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
    narrative_pattern: str = "foundational"  # see PATTERN_VOCAB below
    pedagogical_role: str = "primitive"      # see ROLE_VOCAB below
    aha_paragraph: str = ""       # the "Why this is an aha moment" block (compositions only)


# Vocabulary used in description.md frontmatter `narrative_pattern` field.
# Surface this to the LLM so it can pattern-match across topics.
PATTERN_VOCAB = [
    "morph-equivalence",
    "before-after-split",
    "concrete-to-abstract",
    "parameter-sweep",
    "lagged-decomposition",
    "zoom-reveal",
    "term-to-region-correspondence",
    "cancel-vanish",
    "indicate-sequence",
    "layer-by-layer",
    "foundational",  # primitives don't model a narrative move on their own
]

ROLE_VOCAB = ["intro", "derivation", "example", "proof", "comparison", "conclusion", "primitive"]

# Hand-curated synonym map for retrieval. Topic word -> alternates.
# Used in _score_entry: a synonym hit scores +2 (same as a narrative-pattern
# hit but less than a literal substring match). Deliberately conservative —
# only obvious aliases, no LLM-driven expansion.
SYNONYMS: dict[str, list[str]] = {
    "derivative":     ["slope", "rate", "tangent", "instantaneous", "rate of change"],
    "integral":       ["area", "accumulation", "antiderivative", "definite integral"],
    "limit":          ["approach", "tends to", "convergence", "infinitesimal"],
    "matrix":         ["linear transformation", "rotation", "scaling", "shear"],
    "vector":         ["arrow", "displacement", "direction"],
    "eigenvector":    ["fixed direction", "invariant axis", "eigenvalue"],
    "probability":    ["chance", "likelihood", "odds", "bayes"],
    "series":         ["taylor", "approximation", "polynomial", "expansion"],
    "function":       ["plot", "graph", "curve"],
    "trigonometry":   ["sine", "cosine", "tangent", "unit circle", "sin", "cos"],
    "pythagorean":    ["right triangle", "a squared b squared", "hypotenuse"],
    "distributive":   ["expand", "factor", "multiply out"],
    "fraction":       ["ratio", "rational", "division"],
    "logarithm":      ["log", "exponential inverse"],
    "exponential":    ["growth", "compound", "e to the"],
    "sequence":       ["recursion", "iteration", "step"],
    "geometry":       ["shape", "polygon", "angle", "construction"],
    "complex":        ["imaginary", "real part", "argand", "argand plane"],
    "graph":          ["network", "node", "edge", "tree"],
    "sort":           ["sorting", "ordering", "bubble sort", "comparison"],
    "fourier":        ["harmonic", "wave", "frequency", "sinusoid"],
    "gradient":       ["descent", "optimization", "minimum", "convex"],
    "calculus":       ["derivative", "integral", "differentiation", "integration"],
    "linear algebra": ["vector", "matrix", "basis", "span", "eigenvector"],
    "statistics":     ["distribution", "probability", "mean", "variance"],
    "binomial":       ["pascal", "combinations", "choose"],
    "induction":      ["recursion", "base case", "inductive step"],
    "geometry proof": ["euclid", "construction", "axiom"],
}


_FRONTMATTER_RE = re.compile(r"^---\s*\n(.*?)\n---\s*\n(.*)$", re.DOTALL)
# Snippet block starts after a "**Snippet for prompt injection**" marker.
_SNIPPET_RE = re.compile(
    r"\*\*Snippet for prompt injection\*\*[^`]*```(?:python)?\n(.*?)```",
    re.DOTALL,
)
_WHEN_RE = re.compile(r"\*\*When to use[^*]*\*\*:\s*(.+?)(?=\n\n|\n\*\*|\Z)", re.DOTALL)
# "Why this is an aha moment" paragraph (compositions only — used by code-gen).
_AHA_RE = re.compile(
    r"\*\*Why this is an aha moment\*\*\s*\n+(.+?)(?=\n\n|\n\*\*|\n---|\Z)",
    re.DOTALL,
)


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


def _extract_aha_paragraph(body: str) -> str:
    m = _AHA_RE.search(body)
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
        aha = _extract_aha_paragraph(body)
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
            narrative_pattern=str(meta.get("narrative_pattern", "foundational")),
            pedagogical_role=str(meta.get("pedagogical_role", "primitive")),
            aha_paragraph=aha,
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
    """Topic-keyword + synonym + narrative-pattern overlap score.

    Backwards-compatible signature: still returns an int. The breakdown
    (keyword/synonym/pattern) is available via `_score_entry_breakdown`.
    """
    return _score_entry_breakdown(e, user_prompt)["total"]


def _score_entry_breakdown(e: CatalogEntry, user_prompt: str) -> dict[str, int]:
    """Three-tier scoring with deterministic synonym + narrative-pattern bonuses.

    Returns a dict: {keyword, synonym, pattern, total}. Used by the catalog
    block formatters to surface the breakdown to the LLM so it can see
    *why* an entry was ranked where it was — and so the §9 rubric
    `catalog_match` criterion has a concrete signal to read.
    """
    prompt_lower = user_prompt.lower()
    prompt_tokens = set(re.findall(r"[a-z0-9']+", prompt_lower))

    # ---- Tier 1: keyword overlap (existing behavior) ----
    keyword_score = 0
    for kw in e.topic_keywords:
        if kw.lower() in prompt_lower:
            keyword_score += 3
        else:
            kw_tokens = set(re.findall(r"[a-z0-9']+", kw.lower()))
            if kw_tokens & prompt_tokens:
                keyword_score += 1

    # ---- Tier 2: synonym expansion ----
    # If a keyword maps to a synonym group and any synonym appears in the
    # prompt, give +2. Also check the reverse direction: if the prompt
    # contains a synonym whose canonical term appears in the entry's keywords.
    synonym_score = 0
    seen_pairs: set[tuple[str, str]] = set()
    for canonical, synonyms in SYNONYMS.items():
        canon_in_kws = any(canonical in kw.lower() for kw in e.topic_keywords)
        canon_in_prompt = canonical in prompt_lower
        for syn in synonyms:
            syn_in_prompt = syn in prompt_lower
            syn_in_kws = any(syn in kw.lower() for kw in e.topic_keywords)
            # Either: prompt has synonym + entry has canonical, or vice versa.
            if (canon_in_kws and syn_in_prompt) or (canon_in_prompt and syn_in_kws):
                pair = (canonical, syn)
                if pair not in seen_pairs:
                    synonym_score += 2
                    seen_pairs.add(pair)

    # ---- Tier 3: narrative-pattern + pedagogical-role hits ----
    # If the prompt mentions the pattern or role name explicitly, that's a
    # strong signal the planner intended this kind of move. +2 per hit.
    pattern_score = 0
    if e.narrative_pattern != "foundational":
        if e.narrative_pattern.replace("-", " ") in prompt_lower:
            pattern_score += 2
        # Also accept individual pattern words: "morph" matches morph-equivalence.
        for token in e.narrative_pattern.split("-"):
            if len(token) >= 4 and token in prompt_lower:
                pattern_score += 1
                break
    if e.pedagogical_role != "primitive" and e.pedagogical_role in prompt_lower:
        pattern_score += 1

    return {
        "keyword": keyword_score,
        "synonym": synonym_score,
        "pattern": pattern_score,
        "total": keyword_score + synonym_score + pattern_score,
    }


def compositions_index_for_planning(user_prompt: str, *, top_k: int = 6) -> str:
    """Slim catalog block for the PLANNING prompt.

    Lists only top-K compositions ranked by 3-tier score (keyword + synonym
    + narrative-pattern) with `user_prompt`. Each entry shows id, name,
    narrative_pattern, pedagogical_role, when_to_use, and the explicit
    match-score breakdown — NO code snippets (planning doesn't need them;
    the code-gen phase will see the full snippets when it picks an approach).

    The match-score breakdown is the signal the §9 rubric `catalog_match`
    criterion reads. If any composition shows `match-score: N` with N ≥ 6,
    the planner is mandated (per PLANNING_SKILL §6a) to map onto it.
    """
    entries = scan_catalog()
    scored = [
        (e, _score_entry_breakdown(e, user_prompt))
        for e in entries if e.category == "composition"
    ]
    # Sort by total descending; secondary by id for stability.
    scored.sort(key=lambda pair: (-pair[1]["total"], pair[0].id))
    scored = scored[:top_k]
    if not scored:
        return ""

    lines = [
        "PRE-VALIDATED COMPOSITION TEMPLATES — ranked by overlap with the concept.",
        "Each entry shows its match-score breakdown (keyword + synonym + pattern).",
        "If any entry scores ≥ 6, the §6a MANDATE applies — your selected_approach",
        "MUST map to it unless `selection_rationale` begins 'overriding catalog because…'.",
        "",
    ]
    for e, sb in scored:
        kws = ", ".join(e.topic_keywords[:5])
        score_line = (
            f"(match-score: {sb['total']} "
            f"[keyword={sb['keyword']}, synonym={sb['synonym']}, pattern={sb['pattern']}])"
        )
        lines.append(f"• {e.id}: {e.name} {score_line}")
        lines.append(
            f"    narrative_pattern: {e.narrative_pattern}; "
            f"pedagogical_role: {e.pedagogical_role}"
        )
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

    Includes ALL primitive + animation entries (name + keywords + narrative
    pattern tag), and the top-K compositions ranked by 3-tier score with
    `user_prompt`. Composition entries include their snippet AND their
    `**Why this is an aha moment**` paragraph — the latter is what tells the
    coder which beat in the snippet *is* the source of the aha so they
    preserve it when adapting.

    Lower-ranked compositions get a one-line "skipped because…" annotation
    explaining why they weren't the top match.
    """
    entries = scan_catalog()
    primitives = [e for e in entries if e.category == "primitive"][:max_primitives]
    animations = [e for e in entries if e.category == "animation"][:max_animations]
    comp_scored = [
        (e, _score_entry_breakdown(e, user_prompt))
        for e in entries if e.category == "composition"
    ]
    comp_scored.sort(key=lambda pair: (-pair[1]["total"], pair[0].id))
    compositions = comp_scored[:max_compositions]
    top_pattern = compositions[0][0].narrative_pattern if compositions else ""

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
            tags = f"[{e.narrative_pattern}]" if e.narrative_pattern != "foundational" else ""
            line = f"  • {e.id}: {e.name} {tags}".rstrip()
            if kws:
                line += f" — keywords: {kws}"
            lines.append(line)
        lines.append("")

    if compositions:
        lines.append(
            f"TOPIC COMPOSITIONS — top {len(compositions)} ranked by 3-tier score "
            "(keyword + synonym + narrative-pattern)."
        )
        lines.append(
            "If the top match has score ≥ 6, USE its pattern as the structural "
            "backbone of your Scene. Preserve the reveal beat — that's what makes "
            "the template aha-worthy. Adapt run_times, colors, and dimensions to "
            "the requested length/style; do NOT swap the narrative move."
        )
        lines.append("")
        for rank, (e, sb) in enumerate(compositions):
            score_str = (
                f"score: {sb['total']} "
                f"[keyword={sb['keyword']}, synonym={sb['synonym']}, pattern={sb['pattern']}]"
            )
            lines.append(f"--- [#{rank+1}] {e.id}: {e.name} ({score_str}) ---")
            lines.append(
                f"narrative_pattern: {e.narrative_pattern}; "
                f"pedagogical_role: {e.pedagogical_role}"
            )
            if rank == 0 and sb["total"] >= 6:
                lines.append(
                    "★ TOP MATCH (score ≥ 6). Use this composition's reveal beat. "
                    f"When you adapt this template, preserve the [{e.narrative_pattern}] "
                    "beat — it is the source of the aha."
                )
            elif rank > 0 and top_pattern and e.narrative_pattern != top_pattern:
                lines.append(
                    f"skipped: narrative_pattern is {e.narrative_pattern} but the top match's "
                    f"pattern is {top_pattern}."
                )
            if e.aha_paragraph:
                lines.append(f"Why this is an aha moment: {e.aha_paragraph}")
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
