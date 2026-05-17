"""External-graphics toolkit for the agent.

Three skills the planner can request per section:

1. **Matplotlib charts** — `generate_chart(spec, out_path)` accepts a small
   JSON spec ({type, data, title, xlabel, ylabel}) and writes a transparent
   PNG. Use when the section needs a real data plot (bar / line / pie /
   scatter / histogram) that Manim is awkward at.

2. **Wikimedia Commons stock images** — `fetch_wikimedia_image(query)` hits
   the public MediaWiki API (no key needed), picks the top thumbnail-able
   match, downloads it. Royalty-free, attributable images for "show me a
   photo of a galaxy / a transistor / a heart".

3. **Iconify SVG icons** — `fetch_iconify_svg(name)` downloads a named SVG
   from the public Iconify CDN (heroicons, mdi, lucide, ...). Use for
   crisp, scalable diagrammatic glyphs.

Every fetched/generated asset is OPTIONALLY gated by
`vet_image_for_relevance(client, path, context)` — one Gemini Flash Lite
vision call that decides whether the image actually depicts what the
section's narration is about. Irrelevant assets are rejected.

The pipeline serves these assets to code-gen as LOCAL FILE PATHS — the
coder then does `ImageMobject("path.png")` or `SVGMobject("path.svg")`
in the rendered scene. Manim handles both natively.

Everything here is OPT-IN (controlled by `--graphics` / `enable_graphics`).
With the flag off, none of these functions are called.
"""

from __future__ import annotations

import base64
import io
import json
import re
import urllib.parse
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

from ._call import build_extra_body
from ._image_util import encode_bytes_for_vision, encode_for_vision

# Matplotlib import is local to the chart function so importing this
# module is cheap even when --graphics is off.

# A cheap text+vision model for the relevance gate. Same as precheck default.
DEFAULT_VET_MODEL = "google/gemini-2.5-flash-lite"

# User-Agent for Wikimedia + Iconify. Wikimedia REQUIRES a UA per their
# policy; Iconify recommends it.
_USER_AGENT = "InteliBoardAI/0.1 (https://github.com/ItsPranavz/inteliboard-ai)"


@dataclass
class GraphicsAsset:
    """A produced asset ready for Manim to ImageMobject / SVGMobject."""
    kind: Literal["chart", "stock_image", "icon"]
    path: Path
    query_or_spec: str         # the original request (for logging / repair)
    relevant: bool = True       # vision-gate verdict (True if not gated)
    relevance_note: str = ""    # the vision model's explanation
    license_note: str = ""      # attribution string (Wikimedia gives one)


# ---------------------------------------------------------------------------
# 1. Matplotlib chart generation
# ---------------------------------------------------------------------------


_VALID_CHART_TYPES = {"bar", "line", "pie", "scatter", "histogram"}


def generate_chart(spec: dict[str, Any], out_path: Path) -> Path | None:
    """Render a matplotlib chart from a small JSON spec, return its PNG path.

    spec keys:
      - `type`: "bar" | "line" | "pie" | "scatter" | "histogram"
      - `data`: shape depends on type:
        * bar / line / scatter:  {"x": [...], "y": [...]} OR
                                  {"labels": [...], "values": [...]}
        * pie:                    {"labels": [...], "values": [...]}
        * histogram:              {"values": [...], "bins": int (optional)}
      - `title`, `xlabel`, `ylabel`: optional strings
      - `transparent_bg`: bool (default True) — Manim prefers transparent PNGs

    Returns None on any failure (bad spec, matplotlib import error).
    """
    try:
        import matplotlib
        matplotlib.use("Agg")  # headless backend, no display required
        import matplotlib.pyplot as plt
    except ImportError:
        return None

    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    chart_type = str(spec.get("type", "")).lower()
    if chart_type not in _VALID_CHART_TYPES:
        return None
    data = spec.get("data") or {}
    title = spec.get("title", "")
    xlabel = spec.get("xlabel", "")
    ylabel = spec.get("ylabel", "")
    transparent = bool(spec.get("transparent_bg", True))

    fig, ax = plt.subplots(figsize=(8, 5), dpi=150)

    try:
        if chart_type == "bar":
            xs = data.get("x") or data.get("labels") or []
            ys = data.get("y") or data.get("values") or []
            ax.bar(xs, ys, color="#2563eb")
        elif chart_type == "line":
            xs = data.get("x") or list(range(len(data.get("y", []))))
            ys = data.get("y") or data.get("values") or []
            ax.plot(xs, ys, color="#2563eb", linewidth=2.5, marker="o")
        elif chart_type == "scatter":
            xs = data.get("x") or []
            ys = data.get("y") or []
            ax.scatter(xs, ys, color="#2563eb", s=50, alpha=0.7)
        elif chart_type == "pie":
            labels = data.get("labels") or []
            values = data.get("values") or []
            ax.pie(values, labels=labels, autopct="%1.1f%%", startangle=90)
            ax.set_aspect("equal")
        elif chart_type == "histogram":
            values = data.get("values") or []
            bins = int(data.get("bins", 10))
            ax.hist(values, bins=bins, color="#2563eb", edgecolor="white")
    except Exception:
        plt.close(fig)
        return None

    if title:
        ax.set_title(title, fontsize=14, fontweight="bold")
    if xlabel and chart_type != "pie":
        ax.set_xlabel(xlabel, fontsize=12)
    if ylabel and chart_type != "pie":
        ax.set_ylabel(ylabel, fontsize=12)
    if chart_type != "pie":
        ax.grid(True, alpha=0.3)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)

    fig.tight_layout()
    try:
        fig.savefig(str(out_path), transparent=transparent, dpi=150)
    finally:
        plt.close(fig)

    if not out_path.is_file() or out_path.stat().st_size == 0:
        return None
    return out_path


# ---------------------------------------------------------------------------
# 2. Wikimedia Commons stock-image search
# ---------------------------------------------------------------------------


_WIKIMEDIA_API = "https://commons.wikimedia.org/w/api.php"
_WIKIMEDIA_TIMEOUT = 15.0


def _wiki_request(params: dict) -> dict | None:
    url = _WIKIMEDIA_API + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": _USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=_WIKIMEDIA_TIMEOUT) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except (urllib.error.URLError, json.JSONDecodeError, TimeoutError, OSError):
        return None


def fetch_wikimedia_image(
    query: str,
    out_path: Path,
    *,
    thumb_width: int = 1024,
    max_size_bytes: int = 5_000_000,
) -> tuple[Path, str] | None:
    """Search Wikimedia Commons for `query`, download the top relevant image.

    Returns (path, attribution_string) on success, None on any failure.
    Filters to JPG / PNG / SVG files small enough to be useful as a Manim
    asset. The attribution_string is the file's title + page URL — should
    be surfaced in video credits or saved alongside the asset for reuse.
    """
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    # Step 1: search filenames matching the query, limited to images.
    search_params = {
        "action": "query",
        "format": "json",
        "list": "search",
        "srsearch": query,
        "srnamespace": "6",   # File: namespace
        "srlimit": "10",
        "srprop": "size",
    }
    search = _wiki_request(search_params)
    if not search or "query" not in search:
        return None

    candidates = []
    for r in search["query"].get("search", []):
        title = r.get("title", "")
        # Only image filetypes; skip audio / video / pdf.
        if not re.search(r"\.(jpe?g|png|svg)$", title, re.IGNORECASE):
            continue
        candidates.append(title)
    if not candidates:
        return None

    # Step 2: ask for thumbnail URLs for those candidates.
    info_params = {
        "action": "query",
        "format": "json",
        "titles": "|".join(candidates[:5]),
        "prop": "imageinfo",
        "iiprop": "url|size|mime|extmetadata",
        "iiurlwidth": str(thumb_width),
    }
    info = _wiki_request(info_params)
    if not info or "query" not in info:
        return None

    pages = info["query"].get("pages", {})
    chosen_title = None
    chosen_url = None
    chosen_attr = None
    for _, page in pages.items():
        ii_list = page.get("imageinfo") or []
        if not ii_list:
            continue
        ii = ii_list[0]
        size = ii.get("size", 0) or 0
        if size and size > max_size_bytes:
            continue
        thumb = ii.get("thumburl") or ii.get("url")
        if not thumb:
            continue
        # Prefer the first usable hit.
        chosen_title = page.get("title", "")
        chosen_url = thumb
        meta = ii.get("extmetadata") or {}
        lic = (meta.get("LicenseShortName") or {}).get("value", "?")
        author = (meta.get("Artist") or {}).get("value", "")
        # Strip HTML tags from the metadata strings.
        author = re.sub(r"<[^>]+>", "", author or "").strip()
        chosen_attr = f"{chosen_title} ({lic}) - {author}".strip(" -")
        break

    if not chosen_url:
        return None

    # Step 3: download the chosen file.
    suffix = Path(urllib.parse.urlparse(chosen_url).path).suffix.lower() or ".jpg"
    if suffix not in (".jpg", ".jpeg", ".png", ".svg"):
        suffix = ".png"
    final = out_path.with_suffix(suffix)
    try:
        req = urllib.request.Request(chosen_url, headers={"User-Agent": _USER_AGENT})
        with urllib.request.urlopen(req, timeout=_WIKIMEDIA_TIMEOUT) as resp:
            data = resp.read()
    except (urllib.error.URLError, TimeoutError, OSError):
        return None
    if not data or len(data) > max_size_bytes:
        return None
    final.write_bytes(data)
    return final, (chosen_attr or chosen_title or "Wikimedia Commons")


# ---------------------------------------------------------------------------
# 2b. Pollinations.ai — free AI image generation (no API key required)
# ---------------------------------------------------------------------------


_POLLINATIONS_API = "https://image.pollinations.ai/prompt"
_POLLINATIONS_TIMEOUT = 30.0


def fetch_pollinations_image(
    query: str,
    out_path: Path,
    *,
    width: int = 1024,
    height: int = 768,
    seed: int | None = None,
    nologo: bool = True,
) -> Path | None:
    """Free AI image generation via the public Pollinations.ai endpoint.

    Use as a FALLBACK when `fetch_wikimedia_image` returns nothing usable
    (e.g. the topic is too abstract for Wikipedia to have a real photo).
    No API key, no rate limit on small volume, returns a fresh AI-generated
    illustration for any prompt.

    The image is stylized rather than photographic — best for "depict the
    idea of X" rather than "show a real X". Always pair with the vision
    relevance gate to reject unusable results.

    Returns (path, attribution_string) on success or None.
    """
    out_path = Path(out_path).with_suffix(".jpg")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    # Encode the prompt as a path component. Pollinations builds the URL
    # as `https://image.pollinations.ai/prompt/<URL-encoded prompt>?w=...&h=...`.
    encoded = urllib.parse.quote(query.strip()[:500], safe="")
    qs: dict[str, str] = {"width": str(width), "height": str(height)}
    if seed is not None:
        qs["seed"] = str(seed)
    if nologo:
        qs["nologo"] = "true"
    url = f"{_POLLINATIONS_API}/{encoded}?{urllib.parse.urlencode(qs)}"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": _USER_AGENT})
        with urllib.request.urlopen(req, timeout=_POLLINATIONS_TIMEOUT) as resp:
            data = resp.read()
    except (urllib.error.URLError, TimeoutError, OSError):
        return None
    if not data or len(data) < 1024:
        return None
    out_path.write_bytes(data)
    return out_path


# ---------------------------------------------------------------------------
# 3. Iconify SVG icon fetch
# ---------------------------------------------------------------------------


_ICONIFY_API = "https://api.iconify.design"


def fetch_iconify_svg(
    name: str,
    out_path: Path,
    *,
    color: str | None = None,
) -> Path | None:
    """Download an Iconify SVG icon. `name` is `set:name`, e.g.
    `heroicons:academic-cap`, `mdi:atom`, `lucide:bar-chart-3`.

    Returns the SVG path or None.
    """
    if ":" not in name:
        return None
    icon_set, icon_name = name.split(":", 1)
    icon_set = icon_set.strip()
    icon_name = icon_name.strip()
    if not icon_set or not icon_name:
        return None
    url = f"{_ICONIFY_API}/{icon_set}/{icon_name}.svg"
    if color:
        # Iconify accepts a `color` query param (CSS color or 6-hex).
        url += "?color=" + urllib.parse.quote(color)

    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path = out_path.with_suffix(".svg")
    try:
        req = urllib.request.Request(url, headers={"User-Agent": _USER_AGENT})
        with urllib.request.urlopen(req, timeout=10.0) as resp:
            data = resp.read()
    except (urllib.error.URLError, TimeoutError, OSError):
        return None
    if not data or not data.lstrip().startswith(b"<svg"):
        # Iconify returns 404 page or JSON error if the icon doesn't exist.
        return None
    out_path.write_bytes(data)
    return out_path


# ---------------------------------------------------------------------------
# 4. Vision relevance gate
# ---------------------------------------------------------------------------


_RELEVANCE_SCHEMA = {
    "name": "image_relevance",
    "strict": True,
    "schema": {
        "type": "object",
        "additionalProperties": False,
        "required": ["relevant", "reason", "confidence"],
        "properties": {
            "relevant": {"type": "boolean"},
            "reason": {"type": "string"},
            "confidence": {"type": "number", "description": "0.0-1.0."},
        },
    },
}

_RELEVANCE_PROMPT_TEMPLATE = """\
You are vetting an image for use in an explainer video.

The video section will use this image to illustrate the following:
{context}

Look at the attached image. Decide: does it ACTUALLY depict the thing
being explained, in a way that an audience member would recognize?

Pass if:
• The image clearly shows the subject (a galaxy, a transistor, a heart).
• The image is a diagram, photo, or illustration of the subject.
• The image is a chart that would make sense in this context.

Fail if:
• The image is unrelated (search returned wrong topic).
• The image is too abstract/decorative to communicate the subject.
• The image contains content that would confuse rather than illuminate
  (wrong topic, wrong era, wrong scale, wrong taxonomy).
• The image is text-heavy in a foreign language or has watermarks /
  branding that intrudes on the video.

Return JSON: {{"relevant": bool, "reason": str, "confidence": float}}.
confidence ≥ 0.8 means clearly certain. < 0.6 means treat as borderline
(caller will accept rather than block on a borderline verdict).
"""


def vet_image_for_relevance(
    client,
    image_path: Path,
    context: str,
    *,
    model: str = DEFAULT_VET_MODEL,
    timeout: float = 30.0,
) -> tuple[bool, str, float]:
    """Vision-LLM relevance gate. Returns (relevant, reason, confidence).

    On any failure, returns (True, "vet skipped: <reason>", 0.0) — never
    blocks the pipeline. SVG files are converted to a rasterized form for
    the vision API; if that conversion fails we just pass-through.
    """
    image_path = Path(image_path)
    if not image_path.is_file():
        return True, "vet skipped: file missing", 0.0

    suffix = image_path.suffix.lower()
    if suffix == ".svg":
        # Try to rasterize via cairosvg if installed; otherwise skip the gate.
        try:
            import cairosvg  # type: ignore
            png_bytes = cairosvg.svg2png(
                bytestring=image_path.read_bytes(),
                output_width=800,
            )
        except (ImportError, Exception):
            return True, "vet skipped: svg rasterization unavailable", 0.0
        image_url = encode_bytes_for_vision(png_bytes)
    else:
        try:
            image_url = encode_for_vision(image_path)
        except OSError:
            return True, "vet skipped: read error", 0.0

    prompt = _RELEVANCE_PROMPT_TEMPLATE.format(context=context.replace('"', "'"))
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
            response_format={"type": "json_schema", "json_schema": _RELEVANCE_SCHEMA},
            temperature=0.0,
            timeout=timeout,
            max_tokens=400,
            extra_body=extra_body,
        )
    except Exception:
        try:
            resp = client.chat.completions.create(
                model=model,
                messages=messages,
                response_format={"type": "json_object"},
                temperature=0.0,
                timeout=timeout,
                max_tokens=400,
                extra_body=extra_body,
            )
        except Exception as e:
            return True, f"vet skipped: {e}", 0.0

    text = (resp.choices[0].message.content or "").strip()
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text, flags=re.IGNORECASE).strip()
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        return True, f"vet unparseable: {text[:120]}", 0.0

    relevant = bool(data.get("relevant", True))
    reason = str(data.get("reason", "")).strip()
    conf = float(data.get("confidence", 0.0) or 0.0)

    # Borderline: accept rather than block.
    if not relevant and conf < 0.6:
        return True, f"borderline (conf={conf:.2f}): {reason}", conf
    return relevant, reason, conf


# ---------------------------------------------------------------------------
# 5. High-level dispatcher
# ---------------------------------------------------------------------------


def produce_asset(
    client,
    request: dict[str, Any],
    out_dir: Path,
    *,
    section_idx: int,
    context_for_vet: str = "",
    vet: bool = True,
    vet_model: str = DEFAULT_VET_MODEL,
) -> GraphicsAsset | None:
    """Dispatch on `request["kind"]` and produce a single asset.

    request schema:
      {"kind": "chart" | "stock_image" | "icon",
       "spec": dict (charts only),
       "query": str (images / icons),
       "alt_text": str (used for vision-gate context, optional)}
    """
    kind = str(request.get("kind", "")).lower()
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    if kind == "chart":
        spec = request.get("spec") or {}
        out_path = out_dir / f"section_{section_idx:02d}_chart.png"
        path = generate_chart(spec, out_path)
        if path is None:
            return None
        # Charts don't need vision-gating — we just made them.
        return GraphicsAsset(
            kind="chart",
            path=path,
            query_or_spec=json.dumps(spec, ensure_ascii=False)[:200],
        )

    if kind == "stock_image":
        query = str(request.get("query", "")).strip()
        if not query:
            return None
        out_path = out_dir / f"section_{section_idx:02d}_stock"
        res = fetch_wikimedia_image(query, out_path)
        if res is None:
            # Wikimedia had no usable match → fall back to Pollinations.ai
            # which generates a fresh AI illustration for any prompt with
            # no API key required. The vision relevance gate below still
            # vets whether it's usable for the section.
            ai_query = (request.get("alt_text") or query)
            fallback_path = fetch_pollinations_image(
                ai_query, out_dir / f"section_{section_idx:02d}_ai",
                width=1024, height=768,
            )
            if fallback_path is None:
                return None
            path = fallback_path
            attribution = f"AI-generated via Pollinations.ai for query {ai_query!r}"
        else:
            path, attribution = res
        relevant, reason, conf = True, "", 0.0
        if vet:
            ctx = (request.get("alt_text") or query) + ". " + context_for_vet
            relevant, reason, conf = vet_image_for_relevance(
                client, path, ctx, model=vet_model
            )
            if not relevant:
                # Delete the rejected file so it can't be accidentally used.
                try:
                    path.unlink()
                except OSError:
                    pass
                return None
        return GraphicsAsset(
            kind="stock_image",
            path=path,
            query_or_spec=query,
            relevant=relevant,
            relevance_note=reason,
            license_note=attribution,
        )

    if kind == "icon":
        name = str(request.get("query", "")).strip()
        if not name:
            return None
        out_path = out_dir / f"section_{section_idx:02d}_icon"
        path = fetch_iconify_svg(
            name, out_path, color=request.get("color") or None,
        )
        if path is None:
            return None
        # Icons are deterministic vector glyphs — name-based. Skip vet by
        # default (it's wasteful) unless caller passes vet=True explicitly
        # AND we have cairosvg available.
        if vet:
            ctx = (request.get("alt_text") or name) + ". " + context_for_vet
            relevant, reason, conf = vet_image_for_relevance(
                client, path, ctx, model=vet_model
            )
            if not relevant:
                try:
                    path.unlink()
                except OSError:
                    pass
                return None
            return GraphicsAsset(
                kind="icon", path=path, query_or_spec=name,
                relevance_note=reason,
            )
        return GraphicsAsset(kind="icon", path=path, query_or_spec=name)

    return None


def produce_assets_for_plan(
    client,
    plan_obj: dict[str, Any],
    out_dir: Path,
    *,
    vet: bool = True,
    vet_model: str = DEFAULT_VET_MODEL,
) -> list[GraphicsAsset]:
    """Walk every section's `external_graphics` list, produce each asset.

    Returns a flat list of successfully-produced GraphicsAsset objects.
    Failures are silently dropped — the coder will see only what worked.
    """
    plan_sections = plan_obj.get("plan", {}).get("sections", []) or []
    assets: list[GraphicsAsset] = []
    for i, section in enumerate(plan_sections):
        requests = section.get("external_graphics") or []
        if not requests:
            continue
        # Context for the vision gate: narration + visualization tell us
        # what this section is "really about".
        ctx = (
            (section.get("narration") or "")
            + " | "
            + (section.get("visualization") or "")
        )[:600]
        for req in requests:
            try:
                asset = produce_asset(
                    client,
                    req,
                    out_dir,
                    section_idx=i,
                    context_for_vet=ctx,
                    vet=vet,
                    vet_model=vet_model,
                )
            except Exception:
                asset = None
            if asset is not None:
                # Tag the asset with its section index so the renderer
                # knows which section it belongs to.
                setattr(asset, "section_idx", i)
                assets.append(asset)
    return assets


def format_assets_for_codegen(assets: list[GraphicsAsset]) -> str:
    """Render the asset list as a prompt block for the code-gen LLM.

    Output:
        EXTERNAL GRAPHICS — pre-fetched assets you MUST use:
          §1 chart   path="output/_assets/.../section_00_chart.png"
              spec: {"type":"bar","data":...}
              load with: ImageMobject("...").scale_to_fit_width(6)
          §3 stock   path="..."
              query: "neuron"  (Wikimedia: "Neuron Diagram.svg (CC BY-SA)")
              load with: ImageMobject(...) — or SVGMobject for .svg files
          ...
    """
    if not assets:
        return ""
    lines = [
        "EXTERNAL GRAPHICS — pre-fetched and pre-vetted assets the planner",
        "requested. Use these EXACT local paths in the rendered scene. For",
        "`.png` / `.jpg` use `ImageMobject(path)`; for `.svg` use `SVGMobject(path)`.",
        "Resize via `.scale_to_fit_width(...)` or `.scale_to_fit_height(...)`",
        "to keep within the frame's 14×8 unit canvas (see MANIM_SKILL §6e).",
        "",
    ]
    for a in assets:
        sec = getattr(a, "section_idx", "?")
        sec_label = f"§{sec + 1 if isinstance(sec, int) else sec}"
        loader = (
            "SVGMobject" if a.path.suffix.lower() == ".svg" else "ImageMobject"
        )
        lines.append(
            f"  {sec_label} {a.kind:11s} path=\"{a.path}\"  load via: {loader}(\"{a.path}\")"
        )
        if a.query_or_spec:
            lines.append(f"      request: {a.query_or_spec[:120]}")
        if a.license_note:
            lines.append(f"      license: {a.license_note}")
        if a.relevance_note:
            lines.append(f"      vet note: {a.relevance_note}")
    return "\n".join(lines)
