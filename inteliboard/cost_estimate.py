"""Approximate per-render cost estimator.

Used by the UI to show "≈ $X.YZ" before the user kicks off a render.
The numbers are CALIBRATED from observed token usage over recent runs
(plan ≈ 4-6k in / 3-4k out; code-gen ≈ 30k in / 4-6k out with cache hit
on the static prefix; QA ≈ ~1k in per frame, ~150 out).

Pricing table is OpenRouter's published per-million-token rates as of
May 2026. Update when providers change pricing; calls failing because
of stale pricing only mis-estimate, never break the run.

The estimator is intentionally conservative — quotes the UPPER end of
plausible cost, including one full repair cycle, so the user is never
surprised by an overage.
"""

from __future__ import annotations

from dataclasses import dataclass


# Per-million-token pricing in USD. (input, output) per 1M tokens.
# Source: openrouter.ai/models as of 2026-05.
PRICING_USD_PER_1M: dict[str, tuple[float, float]] = {
    # DeepSeek
    "deepseek/deepseek-v3.2":         (0.25, 0.38),
    "deepseek/deepseek-chat-v3.1":    (0.21, 0.79),
    # Anthropic Claude
    "anthropic/claude-haiku-4.5":     (1.00, 5.00),
    "anthropic/claude-sonnet-4.6":    (3.00, 15.00),
    "anthropic/claude-opus-4.7":      (5.00, 25.00),
    # Google Gemini
    "google/gemini-2.5-flash-lite":   (0.10, 0.40),
    "google/gemini-2.5-flash":        (0.30, 2.50),
    "google/gemini-2.5-pro":          (1.25, 10.00),
    "google/gemini-3.1-pro":          (2.00, 12.00),
    # OpenAI
    "openai/gpt-5":                   (1.25, 10.00),
    "openai/gpt-5.4":                 (2.50, 15.00),
    "openai/o3":                      (2.00, 8.00),
    # Moonshot
    "moonshotai/kimi-k2-thinking":    (0.50, 1.50),
    "moonshotai/kimi-k2.6":           (1.00, 3.00),
}

# Conservative default when a model isn't in the table — assume it's
# priced like Sonnet so we don't UNDER-quote.
_FALLBACK = (3.00, 15.00)


# Typical per-stage token counts observed in production runs.
# Tuned so the estimator's worst case lands within ~10-15% of actual
# spend on the recommended modest tier.
_TOKENS = {
    # plan call: prompt + skill injection + answers context
    "plan_in": 5000,
    "plan_out": 3500,
    # code-gen: cache HIT on static prefix saves ~80% of input cost
    "codegen_in_cold": 30000,
    "codegen_in_cached": 6000,
    "codegen_out": 5000,
    # repair: similar shape but smaller output (targeted slice)
    "repair_in_cached": 7000,
    "repair_out": 3500,
    # vision (per call: 1 frame ≈ 800 tokens after JPEG compression)
    "vision_in_per_call": 1000,
    "vision_out_per_call": 200,
    # judge model: composite of N=3 contact sheets
    "judge_in": 3500,
    "judge_out": 400,
}


def _price(model: str) -> tuple[float, float]:
    return PRICING_USD_PER_1M.get(model, _FALLBACK)


def _call_cost(model: str, tok_in: int, tok_out: int) -> float:
    p_in, p_out = _price(model)
    return (tok_in / 1_000_000.0) * p_in + (tok_out / 1_000_000.0) * p_out


@dataclass(frozen=True)
class CostBreakdown:
    plan: float
    codegen: float
    repair: float
    vision: float
    judge: float
    total_clean: float       # 1 plan + 1 code-gen + 1 QA pass
    total_with_repair: float # + 1 repair + 1 re-render + 1 re-QA

    def short(self) -> str:
        return f"≈ ${self.total_with_repair:.2f}"


def estimate(
    *,
    codegen_model: str,
    planning_model: str,
    repair_model: str,
    vision_model: str,
    narrate: bool = True,
    enable_graphics: bool = False,
    skip_planning: bool = False,
    quality: str = "m",
    n_parallel: int = 1,
    max_retries: int = 2,
    strict_sync: bool = True,
    strict_layout: bool = True,
    use_judge: bool = False,
    enable_keyframe_check: bool = False,
) -> CostBreakdown:
    """Return a conservative per-render cost estimate."""
    # ── Plan ─────────────────────────────────────────────────────────
    plan = 0.0
    if not skip_planning:
        plan = _call_cost(
            planning_model, _TOKENS["plan_in"], _TOKENS["plan_out"],
        )

    # ── Code-gen ────────────────────────────────────────────────────
    # First attempt pays the COLD prompt-cache cost. Subsequent N-1
    # attempts share the cached prefix → much cheaper input.
    codegen = _call_cost(
        codegen_model,
        _TOKENS["codegen_in_cold"], _TOKENS["codegen_out"],
    )
    if n_parallel > 1:
        codegen += (n_parallel - 1) * _call_cost(
            codegen_model,
            _TOKENS["codegen_in_cached"], _TOKENS["codegen_out"],
        )

    # ── Vision QA ──────────────────────────────────────────────────
    # Approximate frame counts per pass: 28 overlap + 18 sync + 8 semantic
    n_overlap = 28 if strict_layout else 0
    n_sync = 18 if (strict_sync and narrate) else 0
    n_semantic = 8 if strict_sync else 0
    vision_calls = (n_overlap + n_sync + n_semantic) * n_parallel
    vision = vision_calls * _call_cost(
        vision_model,
        _TOKENS["vision_in_per_call"], _TOKENS["vision_out_per_call"],
    )
    if enable_keyframe_check:
        # One extra vision call per insight section, pre-render
        vision += n_parallel * _call_cost(
            vision_model,
            _TOKENS["vision_in_per_call"], _TOKENS["vision_out_per_call"],
        )

    # ── Repair (conservative: assume 1 retry happens) ──────────────
    # Caller passes max_retries; we charge for 1 repair iteration as
    # the most-likely worst case. Repair is multimodal (frames attached).
    repair_iters = 1 if max_retries >= 1 else 0
    repair = repair_iters * (
        _call_cost(repair_model, _TOKENS["repair_in_cached"], _TOKENS["repair_out"])
        + n_overlap * _call_cost(
            vision_model,
            _TOKENS["vision_in_per_call"], _TOKENS["vision_out_per_call"],
        )
    )

    # ── Judge (best-of-N ranking, only when use_judge=True) ────────
    judge = 0.0
    if use_judge and n_parallel >= 2:
        judge = _call_cost(
            repair_model,  # Haiku-class is plenty for ranking
            _TOKENS["judge_in"], _TOKENS["judge_out"],
        )

    total_clean = plan + codegen + vision + judge
    total_with_repair = total_clean + repair

    return CostBreakdown(
        plan=plan, codegen=codegen, repair=repair, vision=vision,
        judge=judge,
        total_clean=total_clean, total_with_repair=total_with_repair,
    )


def format_for_ui(b: CostBreakdown, *, n_parallel: int = 1) -> str:
    """One-line cost label for the UI."""
    return f"**≈ ${b.total_with_repair:.2f} per render**"
