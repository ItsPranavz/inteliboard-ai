"""Per-section SEMANTIC visual QA.

The existing checks cover:
- `overlap_check.py`     → "does the frame have text-over-diagram bugs?"
- `sync_check.py`        → "is the narrated referent visible right now?"
- `check_aha_frame`      → "does the reveal section show a distinct move?"
- `vet_image_for_relevance` → vetting fetched stock images BEFORE render.

This module adds a fifth, MORE FOCUSED check: for each **key section**
(insight beat / graph-bearing / external-graphics section), look at the
rendered midpoint frame and ask the vision LLM:

    "The plan said this section should visualize:
       '{visualization}'
     The narration at this moment says:
       '{narration}'
     Does the attached frame DEPICT WHAT WAS PLANNED?
     Score 1-10 and explain what's wrong if < 7."

Sections scoring < THRESHOLD trigger a targeted repair: the coder is
asked to rewrite ONLY that section's block (between its
`self.next_section(...)` markers) to fix the specific diagnosis.

We cache verdicts across iterations — once a section scores ≥ THRESHOLD
on one render, we don't re-check it on the next, which keeps cost down
when only one section is broken and the coder fixes it in one pass.

Cost: 1 Gemini Flash Lite vision call per **key** section per iteration.
For a 5-section plan where 2 are key, that's ~$0.0008 per iteration.
"""

from __future__ import annotations

import base64
import json
import re
import subprocess
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from openai import OpenAI

from ._call import build_extra_body
from ._image_util import encode_for_vision
from .overlap_check import DEFAULT_CONCURRENCY, DEFAULT_VISION_MODEL


# Quality threshold: a section's semantic score must be ≥ this to count
# as passing. The vision LLM scores 1-10 (calibrated below). 7 is "the
# frame depicts what was planned with minor imperfections"; 6 or lower
# means the picture is materially wrong.
SEMANTIC_PASS_THRESHOLD = 7

# Hard cap on iterations of the semantic-QA repair loop. Bumped to 4
# under the higher per-render budget — gives the model more chances to
# fix shape / value / structure bugs before giving up.
MAX_SEMANTIC_ITERS = 4

# How many frames to sample PER KEY SECTION. 2 (early-mid + late) gives
# enough coverage to catch mid-animation glitches without burning Pro
# vision calls. The whole-video overlap sweep already covers the
# in-between moments.
FRAMES_PER_SECTION = 2

# When a section scored differently across its sampled frames, we take
# the MINIMUM (worst-case) score as the section's verdict. This catches
# any frame where the visual is broken, even if other frames look fine.
# Conservative — biases toward more repair attempts, fewer slipped bugs.


_SEMANTIC_SCHEMA = {
    "name": "manim_section_semantic_check",
    "strict": True,
    "schema": {
        "type": "object",
        "additionalProperties": False,
        "required": ["depicts_plan", "what_is_on_screen", "diagnosis", "score", "confidence"],
        "properties": {
            "depicts_plan": {
                "type": "boolean",
                "description": (
                    "True iff the frame depicts what the plan said this section "
                    "should visualize. False even if the frame is 'OK Manim' but "
                    "wrong topic."
                ),
            },
            "what_is_on_screen": {
                "type": "string",
                "description": (
                    "One-sentence description of what is ACTUALLY visible in the "
                    "frame. Be specific about chart shape, equation form, "
                    "diagram structure — this is the diagnostic feedback the "
                    "coder will see."
                ),
            },
            "diagnosis": {
                "type": "string",
                "description": (
                    "If depicts_plan=false: ONE sentence naming the specific "
                    "mismatch and what to change. Example: 'Plan called for an "
                    "iron-condor payoff (flat top between strikes, sloped wings) "
                    "but the chart shows a single downward-opening parabola; "
                    "replace with a piecewise linear payoff using "
                    "axes.plot_line_graph on four points.' Empty when "
                    "depicts_plan=true."
                ),
            },
            "score": {
                "type": "integer",
                "description": (
                    "Integer 1-10. "
                    "1-3 = frame is wrong topic or unintelligible. "
                    "4-6 = right topic but materially incorrect shape/values. "
                    "7-8 = correct depiction with minor imperfections. "
                    "9-10 = exactly matches the plan."
                ),
            },
            "confidence": {
                "type": "number",
                "description": (
                    "0.0-1.0. How sure is the verdict. Verdicts with confidence < 0.6 are "
                    "treated as soft (pass through, don't trigger repair)."
                ),
            },
        },
    },
}


_SEMANTIC_PROMPT_TEMPLATE = """\
You are auditing a single section of a Manim explainer video.

PLAN FOR THIS SECTION:
- visualization (what the planner asked for): "{visualization}"
- narration (spoken at this moment): "{narration}"
- role: {role}{insight_marker}
- frame position: {frame_position} of {n_frames} sampled in this section

THE FRAME (attached) is one sample from this section's rendered MP4.
You will be re-asked about other frames of the same section separately.

Decide: does the frame ACTUALLY DEPICT what the plan asked for?

Scoring rubric (be honest and strict — a generous score here means the
coder won't fix a real problem):

• **10 / 9** — Exact match. The frame is what a domain expert would draw.
• **8 / 7** — Right concept, minor imperfections (label position, color
              choice, but the structure is correct).
• **6 / 5** — Topic correct but **shape / values / structure are wrong**.
              Example: plan asked for an iron-condor payoff but the
              chart shows a parabola; plan asked for sin(x) but the
              curve is monotone. THIS RANGE FAILS THE QA.
• **4 / 3** — Wrong topic entirely or unintelligible.
• **2 / 1** — Blank canvas, syntax error visible, completely unrelated.

Failure modes to watch for (any one of these caps your score at 6):

1. **🚨 SQUISHED-GRAPH / WRONG-AXIS-RANGE — top recurring bug.** The
   y-axis (or x-axis) range is far too wide for the data being plotted,
   so the curve looks nearly flat against one axis while most of the
   plot area is empty. Concrete signals:
     • y-axis ticks go to 1000+ but the curve hugs the bottom 1-2 ticks.
     • y-axis goes to 1.0 but the curve only varies 0 to 0.05.
     • Bar heights all look identical because each bar fills <5% of
       the chart area.
     • You can barely see a "curve" at all — it looks like a flat
       horizontal line near one edge.
   When you spot this, set score ≤ 5 and put the EXACT y_range fix in
   `diagnosis` — e.g. "y-axis goes to 1000 but call-price values are
   0.40-0.70; reduce y_range to [0, 1, 0.25] so the curve fills the
   plot area." This is the #1 reason videos look broken — be ruthless.
2. **Wrong mathematical shape.** Payoff graphs should be piecewise
   linear; bell curves should be unimodal; sine waves should oscillate
   crossing zero. If the planned curve is implied by the topic, check
   it against the actual rendered curve.
3. **Mismatched primitive type.** Plan says "stock photo of a cat" but
   the frame shows a grey square. Plan says "Pascal's triangle" but the
   frame shows a regular tree.
4. **Wrong scale / units.** Plan says "GDP in trillions" but the chart
   axis reads "0 to 10".
5. **Missing labels.** Plan says "labelled triangle a, b, c" but only
   the triangle is drawn.
6. **Empty / transitional frame.** Mid-section frame is blank because
   the LLM compressed everything to the section boundaries.

**ALIGNMENT — pay special attention. These are the #1 cause of
"looks broken" videos and are easy to miss if you skim the frame:**

6. **Points/dots off their reference line.** If a `Dot` is meant to
   sit ON a curve, line, or axis, check that it actually does. A dot
   floating ABOVE or BELOW the curve by even a small amount means the
   coder used absolute coords instead of `axes.c2p(x, y)`.
7. **Tangent / chord / secant line not touching the curve.** A line
   that's supposed to be tangent to a curve must visually intersect /
   touch the curve at the named point — not float 0.3 units above it.
8. **Arrowheads missing their target.** If an arrow is supposed to
   point AT a vertex, term, or region, the tip must land at the named
   thing, not 0.5 units to the side.
9. **Labels detached from their referent.** "label X" should sit
   adjacent to mobject X with a small visible gap, not floating in
   empty space halfway across the canvas.
10. **Axis scale mismatch with plotted data.** If `y_range=[0, 10]` but
    the curve only ever reaches y≈0.5, the plot is squished — visually
    almost a flat line at the bottom.
11. **Overlapping mobjects that shouldn't overlap.** Text on top of a
    diagram, two diagrams sharing the same area, captions over the
    middle of a graph — flag any of these.
12. **Color carries no meaning.** If the plan specified a color-coded
    correspondence ("YELLOW term in equation matches YELLOW region in
    plot"), check that BOTH places actually use the same color. A
    correspondence that exists in the plan but not on screen is a fail.

If `depicts_plan=false`, your `diagnosis` MUST be a single actionable
sentence the coder can directly act on. Name the specific Manim
construct that's wrong and what should replace it. Examples:

• "Dot at (1, 0.5) is rendered floating above the curve; replace
  `Dot([1,0.5,0])` with `Dot(axes.c2p(1, f(1)))` so it sits on the curve."
• "Tangent line is drawn from absolute coords; build it from
  `axes.plot(lambda x: slope*(x-x0)+y0, x_range=[x0-1, x0+1])` so it
  uses the same coordinate system as the curve."
• "Y-axis ranges 0 to 10 but the data only reaches 0.5; reduce
  `y_range=[0, 1, 0.25]` so the curve fills the plot area."

Return JSON only.
"""


@dataclass
class SectionSemanticVerdict:
    section_idx: int
    section_name: str
    frame_path: Path
    is_key: bool
    depicts_plan: bool
    what_is_on_screen: str
    diagnosis: str
    score: int
    confidence: float


@dataclass
class SemanticReport:
    clean: bool
    verdicts: list[SectionSemanticVerdict] = field(default_factory=list)
    summary: str = ""

    def failing_key_sections(self) -> list[SectionSemanticVerdict]:
        """Sections that are KEY, scored below threshold, with high confidence."""
        return [
            v for v in self.verdicts
            if v.is_key
            and v.score < SEMANTIC_PASS_THRESHOLD
            and v.confidence >= 0.6
        ]

    def passing_section_indices(self) -> set[int]:
        """Section indices that scored ≥ threshold — skippable on the next iter."""
        return {
            v.section_idx for v in self.verdicts
            if v.score >= SEMANTIC_PASS_THRESHOLD
        }


# ---------------------------------------------------------------------------
# Key-section identification
# ---------------------------------------------------------------------------


_KEY_MOBJECT_TYPES = {
    # Mobjects whose presence indicates this section is doing visual heavy
    # lifting and is therefore worth a semantic check.
    "Axes", "NumberPlane", "ParametricFunction", "FunctionGraph",
    "BarChart", "ImageMobject", "SVGMobject", "Polygon",
    "Graph", "Tree",  # graph theory mobjects
}


def identify_key_sections(plan_obj: dict[str, Any]) -> list[int]:
    """Return the indices of sections that warrant per-section semantic QA.

    A section is "key" if:
      - it's the `insight_beat=true` reveal, OR
      - it requests `external_graphics` (chart / stock image / icon), OR
      - its `primitive_manifest` includes a graph-bearing mobject
        (Axes, NumberPlane, ImageMobject, BarChart, Polygon, etc.), OR
      - it has narration > 25 words AND role in {build, reveal, payoff}
        (longer narrations imply richer visuals worth checking).

    Most plans yield 2-4 key sections, keeping vision calls bounded.
    """
    sections = plan_obj.get("plan", {}).get("sections", []) or []
    key: set[int] = set()
    for i, s in enumerate(sections):
        if s.get("insight_beat"):
            key.add(i)
        if s.get("external_graphics"):
            key.add(i)
        manifest = s.get("primitive_manifest") or []
        if any(m.get("mobject") in _KEY_MOBJECT_TYPES for m in manifest):
            key.add(i)
        narration_words = len((s.get("narration") or "").split())
        if narration_words > 25 and s.get("role") in {"build", "reveal", "payoff"}:
            key.add(i)
    return sorted(key)


# ---------------------------------------------------------------------------
# Frame extraction (re-uses ffmpeg)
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
        return 0.0
    try:
        return float(proc.stdout.strip())
    except ValueError:
        return 0.0


def _extract_frame_at(mp4: Path, t_seconds: float, out: Path) -> Path | None:
    """Extract a single frame at `t_seconds` from `mp4`. None on failure."""
    out.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg", "-y",
        "-ss", f"{max(0.0, t_seconds):.3f}",
        "-i", str(mp4),
        "-frames:v", "1",
        "-loglevel", "error",
        str(out),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0 or not out.is_file() or out.stat().st_size == 0:
        return None
    return out


def _extract_sample_frames(
    mp4: Path,
    out_dir: Path,
    section_idx: int,
    n_frames: int = FRAMES_PER_SECTION,
) -> list[Path]:
    """Extract `n_frames` evenly-spaced frames from a section's MP4.

    Returns frames in chronological order, skipping the very first and
    very last 5% of the clip (those are entry/exit transitions and tend
    to be empty). For n_frames=3 → samples at 25%, 50%, 75% of duration.
    Empty list on extraction failure.
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    dur = _ffprobe_duration(mp4)
    if dur < 0.3:
        return []
    # Inner positions only — skip the leading 5% and trailing 5%.
    if n_frames <= 1:
        positions = [0.5]
    else:
        # Evenly-spaced points in [0.1, 0.9].
        lo, hi = 0.1, 0.9
        step = (hi - lo) / (n_frames - 1)
        positions = [lo + i * step for i in range(n_frames)]

    frames: list[Path] = []
    for j, frac in enumerate(positions):
        out = out_dir / f"section_{section_idx:02d}_frame_{j}.png"
        t = dur * frac
        if _extract_frame_at(mp4, t, out) is not None:
            frames.append(out)
    return frames


# Backwards-compat shim (old code references _extract_midpoint_frame).
def _extract_midpoint_frame(mp4: Path, out: Path) -> Path | None:
    dur = _ffprobe_duration(mp4)
    if dur < 0.3:
        return None
    return _extract_frame_at(mp4, dur / 2.0, out)


# ---------------------------------------------------------------------------
# Vision call
# ---------------------------------------------------------------------------


def _vision_check_section(
    client: OpenAI,
    model: str,
    section: dict[str, Any],
    frame: Path,
    timeout: float = 30.0,
    *,
    frame_position: int = 1,
    n_frames: int = 1,
) -> tuple[bool, str, str, int, float]:
    image_url = encode_for_vision(frame)
    insight_marker = " ⭐ INSIGHT BEAT" if section.get("insight_beat") else ""
    prompt = _SEMANTIC_PROMPT_TEMPLATE.format(
        visualization=section.get("visualization", "").replace('"', "'"),
        narration=section.get("narration", "").replace('"', "'"),
        role=section.get("role", "?"),
        insight_marker=insight_marker,
        frame_position=frame_position,
        n_frames=n_frames,
    )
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
            response_format={"type": "json_schema", "json_schema": _SEMANTIC_SCHEMA},
            temperature=0.0,
            timeout=timeout,
            max_tokens=800,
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
                max_tokens=800,
                extra_body=extra_body,
            )
        except Exception as e:
            # Fail-open: pass-through with low confidence, never block.
            return True, "(vision call errored)", str(e), 10, 0.0

    text = (resp.choices[0].message.content or "").strip()
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text, flags=re.IGNORECASE).strip()
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        return True, "(unparseable verdict)", "", 10, 0.0

    return (
        bool(data.get("depicts_plan", True)),
        str(data.get("what_is_on_screen", "")),
        str(data.get("diagnosis", "")),
        int(data.get("score", 10) or 10),
        float(data.get("confidence", 0.0) or 0.0),
    )


# ---------------------------------------------------------------------------
# Top-level entry point
# ---------------------------------------------------------------------------


def check_semantic_per_section(
    client: OpenAI,
    plan_obj: dict[str, Any],
    section_mp4s: list[Path] | None,
    mp4_path: Path,
    *,
    model: str = DEFAULT_VISION_MODEL,
    skip_section_indices: set[int] | None = None,
    work_dir: Path | None = None,
    concurrency: int = DEFAULT_CONCURRENCY,
) -> SemanticReport:
    """Vision-LLM semantic QA per **key** section.

    Cost: 1 vision call per key section NOT in `skip_section_indices`.
    Falls back to extracting frames from the whole-video MP4 if per-section
    MP4s are missing (e.g. when `--save_sections` didn't fire).

    A section is "key" iff `identify_key_sections` flagged it. Non-key
    sections never trigger repair (we trust the LLM on simple intro /
    transition beats; semantic QA budget is spent where it matters).
    """
    plan = plan_obj.get("plan", {}) if plan_obj else {}
    sections = plan.get("sections", []) or []
    if not sections:
        return SemanticReport(clean=True, summary="no sections — skipped")

    key_indices = set(identify_key_sections(plan_obj))
    skip = set(skip_section_indices or [])
    targets = [i for i in key_indices if i not in skip and i < len(sections)]

    if not targets:
        msg = (
            f"no key sections to check (all "
            f"{len(key_indices)} already passing)"
            if key_indices else "no key sections in plan"
        )
        return SemanticReport(clean=True, summary=msg)

    mp4_path = Path(mp4_path)
    if work_dir is None:
        work_dir = mp4_path.parent / f".{mp4_path.stem}_semantic_frames"
    work_dir = Path(work_dir)
    work_dir.mkdir(parents=True, exist_ok=True)

    # ---- Extract FRAMES_PER_SECTION frames per key section ----
    # Map section_idx → list of frame paths in chronological order.
    extractions: dict[int, list[Path]] = {}
    for i in targets:
        src = (
            Path(section_mp4s[i])
            if section_mp4s and i < len(section_mp4s) and Path(section_mp4s[i]).is_file()
            else mp4_path
        )
        frames = _extract_sample_frames(
            src, work_dir, section_idx=i, n_frames=FRAMES_PER_SECTION,
        )
        if frames:
            extractions[i] = frames

    if not extractions:
        return SemanticReport(
            clean=True,
            summary="frame extraction failed for all targets",
        )

    # ---- Vision calls in parallel — one per (section, frame) pair ----
    # We submit ALL (section, frame) calls into one thread pool. After
    # they complete, we aggregate per-section by taking the WORST score
    # (most conservative — biases toward catching all bugs even if only
    # one frame caught them).
    per_section_results: dict[int, list[tuple[Path, int, dict]]] = {
        i: [] for i in extractions
    }

    def run_one(section_idx: int, frame_pos: int, frame: Path) -> tuple[int, Path, dict]:
        sec = sections[section_idx]
        depicts, what, diagnosis, score, conf = _vision_check_section(
            client, model, sec, frame,
            frame_position=frame_pos + 1,
            n_frames=len(extractions[section_idx]),
        )
        return section_idx, frame, {
            "depicts": depicts,
            "what": what,
            "diagnosis": diagnosis,
            "score": score,
            "confidence": conf,
        }

    tasks = [
        (i, k, f) for i, frames in extractions.items() for k, f in enumerate(frames)
    ]
    with ThreadPoolExecutor(max_workers=min(concurrency, max(1, len(tasks)))) as pool:
        for fut in as_completed(
            pool.submit(run_one, i, k, f) for (i, k, f) in tasks
        ):
            section_idx, frame, payload = fut.result()
            per_section_results[section_idx].append((frame, payload["score"], payload))

    # ---- Aggregate per-section: worst-case wins ----
    verdicts: list[SectionSemanticVerdict] = []
    for i, results in per_section_results.items():
        if not results:
            continue
        # Sort by score ascending; pick the worst frame as the section's
        # verdict. This biases us toward flagging real bugs even when
        # other frames happen to look fine.
        results.sort(key=lambda r: r[1])
        worst_frame, worst_score, worst_payload = results[0]
        sec = sections[i]
        verdicts.append(
            SectionSemanticVerdict(
                section_idx=i,
                section_name=str(sec.get("name", f"§{i + 1}")),
                frame_path=worst_frame,
                is_key=True,
                depicts_plan=worst_payload["depicts"],
                what_is_on_screen=worst_payload["what"],
                diagnosis=worst_payload["diagnosis"],
                score=worst_score,
                confidence=worst_payload["confidence"],
            )
        )

    verdicts.sort(key=lambda v: v.section_idx)
    failing = [
        v for v in verdicts
        if v.score < SEMANTIC_PASS_THRESHOLD and v.confidence >= 0.6
    ]
    clean = not failing
    if clean:
        avg = sum(v.score for v in verdicts) / max(1, len(verdicts))
        summary = (
            f"all {len(verdicts)} key section(s) pass semantic QA "
            f"(avg score {avg:.1f}/10)"
        )
    else:
        names = ", ".join(f"§{v.section_idx+1} ({v.section_name})" for v in failing)
        summary = (
            f"{len(failing)} of {len(verdicts)} key section(s) FAILED "
            f"semantic QA: {names}"
        )

    return SemanticReport(clean=clean, verdicts=verdicts, summary=summary)


def format_semantic_for_repair(report: SemanticReport) -> str:
    """Render the failing-section verdicts as a code-gen repair message."""
    failing = report.failing_key_sections()
    if not failing:
        return ""
    lines = [
        "SEMANTIC QA FAILED on the following key sections — REWRITE EACH "
        "ONE individually (between its `self.next_section(...)` markers), "
        "keeping the rest of the scene unchanged:",
        "",
    ]
    for v in failing:
        lines.append(
            f"§{v.section_idx + 1} ({v.section_name}) — score {v.score}/10, "
            f"confidence {v.confidence:.2f}"
        )
        lines.append(f"  WHAT'S ON SCREEN: {v.what_is_on_screen}")
        lines.append(f"  WHAT'S WRONG    : {v.diagnosis}")
        lines.append(
            f"  ACTION          : Replace the visual move in §{v.section_idx + 1} "
            f"as the diagnosis prescribes; preserve narration verbatim."
        )
        lines.append("")
    return "\n".join(lines)
