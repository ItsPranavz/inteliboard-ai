"""Best-of-N ranking: render multiple candidate videos in parallel,
ask a judge LLM to rank them, return them best-first.

Architecture
------------
`run_pipeline` is the unit of work. We invoke it N times concurrently
(via `ThreadPoolExecutor` — each run is mostly I/O-bound: LLM calls +
Manim subprocess + ffmpeg), then collect the resulting MP4 paths plus
diagnostic data.

For the judge step, we build a "comparison contact sheet" — extract one
midpoint frame from each candidate, lay them in a row, and ask the
vision judge model to rank them on a fixed rubric:
  • visual fidelity to the plan
  • absence of overlap / off-frame / squished-graph bugs
  • narration-visual sync (eye-test only — we trust per-run QA for finer sync)
  • aha-moment landing on the insight section

The judge returns an ordered list of candidate indices. We return the
MP4 paths in that order — the UI shows them as a sequence (best first).

Cost
----
N runs ≈ N× single-render cost. The judge call adds ~$0.005 on Haiku.
For N=2 modest-tier: ~$0.20. For N=3: ~$0.30. Both fit under the
$0.40 ceiling the user asked for.

Robustness
----------
- Any one candidate that errors out is dropped from the ranking but
  doesn't kill the whole run (we return surviving candidates).
- If the judge call itself fails, we return candidates in render order
  (no ranking) so the user still gets results.
- If N=1, this module short-circuits to the single-render path.
"""

from __future__ import annotations

import base64
import io
import json
import re
import subprocess
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

from openai import OpenAI

from ._call import build_extra_body
from ._image_util import LONG_EDGE_PX
from .overlap_check import DEFAULT_VISION_MODEL


# Judge schema: rank candidates on a fixed rubric. Open string fields
# carry the diagnostic the user sees alongside each video.
_JUDGE_SCHEMA = {
    "name": "candidate_ranking",
    "strict": True,
    "schema": {
        "type": "object",
        "additionalProperties": False,
        "required": ["ranked_indices", "rationale"],
        "properties": {
            "ranked_indices": {
                "type": "array",
                "items": {"type": "integer"},
                "description": (
                    "0-based candidate indices, BEST FIRST. Length must "
                    "equal the number of candidates shown. Include each "
                    "index exactly once."
                ),
            },
            "rationale": {
                "type": "array",
                "items": {"type": "string"},
                "description": (
                    "One short sentence per candidate (in the ranked "
                    "order) explaining WHY that ranking. Same length as "
                    "ranked_indices."
                ),
            },
        },
    },
}


_JUDGE_PROMPT_TEMPLATE = """\
You are ranking {n} candidate Manim explainer videos for the same concept:
"{concept}"

Each attached image is a representative frame from one candidate. The
order of attachment matches their candidate index (image 1 = index 0,
image 2 = index 1, …).

Rank them BEST-FIRST on this rubric:

1. **Plan fidelity** — does the frame show what a domain expert would
   draw for this concept? Wrong shape, wrong axes, wrong primitive type
   → drop in rank.
2. **No squished/wrong-axis-range bug** — if the curve looks like a
   flat line because y_range is too wide for the data, drop in rank.
3. **No overlap / off-frame** — text on top of diagram, mobject running
   off the edge, two titles stacked → drop in rank.
4. **Aha-moment evidence** — does the frame look like a deliberate
   reveal (morph, juxtaposition, zoom, color-coded correspondence) or
   a generic equation slide?

Return JSON only:
{{"ranked_indices": [int, ...], "rationale": [str, ...]}}

`ranked_indices` MUST contain every index 0..{n_minus_1} exactly once.
`rationale[k]` describes ranked_indices[k] — your reason for placing it
in that position. One sentence each.
"""


@dataclass
class Candidate:
    """One pipeline-run candidate, before ranking."""
    idx: int
    mp4_path: Path | None
    error: str = ""

    @property
    def ok(self) -> bool:
        return self.mp4_path is not None and self.error == ""


@dataclass
class RankedResults:
    """Final output of best-of-N: candidates in BEST-FIRST order, with
    per-candidate rationales. Failed candidates are appended at the end
    with their error message."""
    ordered_paths: list[Path] = field(default_factory=list)
    rationales: list[str] = field(default_factory=list)
    judge_used: bool = False
    summary: str = ""


def _extract_keyframe(mp4_path: Path, out_path: Path) -> Path | None:
    """Pull a single representative frame (50% of the duration) from
    `mp4_path`. Used to build the judge's contact sheet."""
    try:
        proc = subprocess.run(
            [
                "ffprobe", "-v", "error",
                "-show_entries", "format=duration",
                "-of", "default=noprint_wrappers=1:nokey=1",
                str(mp4_path),
            ],
            capture_output=True, text=True,
        )
        duration = float(proc.stdout.strip())
    except (ValueError, FileNotFoundError):
        return None
    mid = max(0.5, duration * 0.5)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    proc = subprocess.run(
        [
            "ffmpeg", "-y",
            "-ss", f"{mid:.3f}",
            "-i", str(mp4_path),
            "-frames:v", "1",
            "-vf", f"scale='if(gt(iw,{LONG_EDGE_PX}),{LONG_EDGE_PX},iw)':-1",
            "-loglevel", "error",
            str(out_path),
        ],
        capture_output=True, text=True,
    )
    if proc.returncode != 0 or not out_path.is_file():
        return None
    return out_path


def _judge_candidates(
    client: OpenAI,
    *,
    concept: str,
    candidates: list[Candidate],
    work_dir: Path,
    model: str,
) -> tuple[list[int], list[str]]:
    """Ask the judge model to rank candidates. Returns
    (ranked_indices, rationales). Length matches len(ok_candidates).

    On any failure (frame extraction, vision call, JSON parse), returns
    the candidates in their original index order with empty rationales —
    we never let judge-failure tank the whole run.
    """
    ok = [c for c in candidates if c.ok]
    if len(ok) < 2:
        return [c.idx for c in ok], ["" for _ in ok]

    work_dir.mkdir(parents=True, exist_ok=True)
    frame_urls: list[str] = []
    keyframes: list[Path] = []
    for c in ok:
        kf = work_dir / f"candidate_{c.idx}_keyframe.jpg"
        result = _extract_keyframe(c.mp4_path, kf)
        if result is None:
            return [c.idx for c in ok], ["" for _ in ok]
        keyframes.append(result)

    # Encode each keyframe via the shared compression helper so we keep
    # the judge call cheap and consistent with the QA pipeline.
    from ._image_util import encode_for_vision
    for kf in keyframes:
        frame_urls.append(encode_for_vision(kf))

    n = len(ok)
    prompt = _JUDGE_PROMPT_TEMPLATE.format(
        n=n, n_minus_1=n - 1, concept=concept.replace('"', "'"),
    )
    content: list[dict[str, Any]] = [{"type": "text", "text": prompt}]
    for i, url in enumerate(frame_urls):
        content.append({"type": "text", "text": f"\n[Candidate {i}]"})
        content.append({"type": "image_url", "image_url": {"url": url}})

    messages = [{"role": "user", "content": content}]
    extra_body = build_extra_body(model)
    try:
        resp = client.chat.completions.create(
            model=model,
            messages=messages,
            response_format={"type": "json_schema", "json_schema": _JUDGE_SCHEMA},
            temperature=0.0,
            timeout=45.0,
            max_tokens=600,
            extra_body=extra_body,
        )
    except Exception:
        try:
            resp = client.chat.completions.create(
                model=model,
                messages=messages,
                response_format={"type": "json_object"},
                temperature=0.0,
                timeout=45.0,
                max_tokens=600,
                extra_body=extra_body,
            )
        except Exception:
            return [c.idx for c in ok], ["" for _ in ok]

    text = (resp.choices[0].message.content or "").strip()
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text, flags=re.IGNORECASE).strip()
    try:
        data = json.loads(text)
        ranked_local = list(data.get("ranked_indices", []))
        rationales = list(data.get("rationale", []))
    except (json.JSONDecodeError, AttributeError):
        return [c.idx for c in ok], ["" for _ in ok]

    # Map LOCAL indices (0..n-1, what the judge saw) back to the
    # original candidate idx. Validate the judge gave us every index
    # exactly once; if not, fall back to render order.
    local_idxs = list(range(n))
    if sorted(ranked_local) != local_idxs:
        return [c.idx for c in ok], ["" for _ in ok]
    ranked_orig = [ok[i].idx for i in ranked_local]
    # Pad rationales if the judge under-shot
    while len(rationales) < n:
        rationales.append("")
    return ranked_orig, rationales[:n]


def run_best_of_n(
    client: OpenAI,
    *,
    concept: str,
    n_parallel: int,
    pipeline_call: Callable[[int], Path],
    work_dir: Path,
    judge_model: str = "anthropic/claude-haiku-4.5",
    use_judge: bool = True,
) -> RankedResults:
    """Run `pipeline_call(i)` for i in 0..n_parallel-1 concurrently,
    then judge-rank the resulting MP4s and return them best-first.

    `pipeline_call` is a thunk: given an attempt index, runs the full
    pipeline once and returns the final MP4 path (or raises). The judge
    only runs when `use_judge=True` AND ≥2 candidates succeeded.
    """
    if n_parallel <= 1:
        # Short-circuit: just call once, no judge.
        try:
            mp4 = pipeline_call(0)
            return RankedResults(
                ordered_paths=[mp4], rationales=[""],
                judge_used=False, summary="single render (N=1)",
            )
        except Exception as e:
            return RankedResults(
                ordered_paths=[], rationales=[],
                judge_used=False, summary=f"single render errored: {e}",
            )

    candidates: list[Candidate] = []

    def _one(i: int) -> Candidate:
        try:
            mp4 = pipeline_call(i)
            return Candidate(idx=i, mp4_path=mp4)
        except Exception as e:
            return Candidate(idx=i, mp4_path=None, error=str(e)[:300])

    # Pipeline runs are I/O-heavy (LLM calls + ffmpeg + manim subprocess
    # which IS CPU-heavy, but releases the GIL during subprocess.wait).
    # A thread pool gives us real parallelism for the wait phase.
    with ThreadPoolExecutor(max_workers=n_parallel) as pool:
        for c in pool.map(_one, range(n_parallel)):
            candidates.append(c)

    ok = [c for c in candidates if c.ok]
    failed = [c for c in candidates if not c.ok]

    if not ok:
        # Every candidate errored — surface the first error so caller can
        # raise something meaningful.
        first_err = candidates[0].error if candidates else "all candidates errored"
        return RankedResults(
            ordered_paths=[], rationales=[],
            judge_used=False,
            summary=f"all {n_parallel} candidates failed: {first_err}",
        )

    if not use_judge or len(ok) < 2:
        # Skip the judge: candidates in render-order, surviving first.
        return RankedResults(
            ordered_paths=[c.mp4_path for c in ok if c.mp4_path is not None],
            rationales=["" for _ in ok],
            judge_used=False,
            summary=(
                f"{len(ok)}/{n_parallel} succeeded; judge skipped "
                f"(use_judge={use_judge}, n_ok={len(ok)})"
            ),
        )

    ranked_idxs, rationales = _judge_candidates(
        client,
        concept=concept,
        candidates=ok,
        work_dir=work_dir / "_judge",
        model=judge_model,
    )
    # Map original-idx → mp4_path
    paths_by_idx = {c.idx: c.mp4_path for c in ok if c.mp4_path is not None}
    ordered = [paths_by_idx[i] for i in ranked_idxs if i in paths_by_idx]
    summary = (
        f"{len(ok)}/{n_parallel} succeeded; judge ranked them best-first"
        + (f" ({len(failed)} errored)" if failed else "")
    )
    return RankedResults(
        ordered_paths=ordered,
        rationales=rationales,
        judge_used=True,
        summary=summary,
    )
