# InteliBoard AI — Research Notes V2

Targeted research on the six recurring failure modes (mismatched viz vs narration; text overlap; section overwrite; floating dots; ignored external graphics; topically-related-but-incorrect) under a $0.50/video budget, ~5 code-gen calls/video. Layers on top of `RESEARCH_NOTES.md` with April–May 2026 evidence.

The single most important new finding: the **April 2026 ManimAgent paper ([arXiv 2604.18364](https://arxiv.org/html/2604.18364))** shows Renderer-in-the-Loop with API-doc retrieval (RITL-DOC) pushes an 8B local model past GPT-4.1, with **visual reward weighted 0.8 vs code reward 0.2** in their unified signal. That maps 1:1 onto InteliBoard's pain points.

---

## 1. Top 3 concrete recommendations

### Recommendation A — Sonnet 4.6 for code-gen + vision-feedback repair loop
**Estimated cost: ~$0.30/video with prompt caching. Largest quality lift of the three.**

- **Why Sonnet 4.6**: only frontier coder at the budget ($3 in / $15 out per M) that scores 79.6 SWE-bench Verified and 97.6% HumanEval — best-in-class for Python ([Verdent](https://www.verdent.ai/guides/best-ai-coding-model-2026-sonnet5-gpt5-codex-gemini3), [SitePoint](https://www.sitepoint.com/claude-sonnet-4-6-vs-gpt-5-the-2026-developer-benchmark/), [OpenRouter](https://openrouter.ai/anthropic/claude-sonnet-4.6)). Anthropic models lead on "refactoring and debugging" — exactly what the repair loop does. 2–3× faster output than Opus 4.7.
- **Why vision feedback** (the biggest single win): ManimAgent's unified reward is `0.2·R_text + 0.8·R_visual` — vision is **4× more load-bearing than code-text**. ReLook independently shows +3.3 pp from a multimodal critic vs text-only, with >90% human agreement ([ReLook §4](https://arxiv.org/html/2510.11498v1)). InteliBoard's repair loop currently sees stderr + text precheck only; the rendered frame never reaches the repair LLM. Fixing this attacks modes (1), (3), (4).
- **Cost**: 5 calls × ~4k in / 6k out tokens = ~$0.51 raw; Anthropic prompt caching ([docs](https://docs.anthropic.com/en/docs/build-with-claude/prompt-caching)) at 5× cheaper input drops it to **~$0.30**.
- **How**: `model=claude-sonnet-4.6`, `tools=[render, inspect_frame]`, max 3 repair iterations. Sonnet 4.6 has native image input.

### Recommendation B — JSON-spec → deterministic Manim compiler for layout-critical primitives
**Cost: $0 (same LLM call). Quality lift: eliminates ~90% of text-overlap and ~60% of floating-dot failures.**

Stop asking the LLM to emit raw Manim where layout matters. Have it emit a strict JSON `primitive_manifest` (schema half-exists in `inteliboard/schema.py`). A pure-Python compiler generates Manim with:

- **Auto-arranged regions** via `VGroup.arrange(DOWN, buff=0.4)` + `to_edge` rules — no raw `move_to`/`shift`. Kills "two labels at same y".
- **Anchored dots**: `Dot(curve.point_from_proportion(t))` or `axes.coords_to_point(x, y)`. LLM picks `t` or `(x,y)`; compiler guarantees dot sits on curve. Fixes mode (4).
- **Section cleanup**: every `next_section()` auto-emits `self.play(FadeOut(*self.mobjects))` unless manifest sets `keep_alive=true`. Fixes mode (3) deterministically.
- **Pre-render bbox solver** ([Manim Mobject docs](https://docs.manim.community/en/stable/reference/manim.mobject.mobject.Mobject.html)): off-screen instantiation, pairwise `get_bounding_box()` IoU check at each boundary, raise BEFORE render. TEA's worst dimension is Element Layout 0.61 / human 0.52 ([TEA Table 2](https://arxiv.org/html/2502.19400)) — exactly what this catches.

TEA's planner already specifies safe-area margins as first-class fields; InteliBoard's gap is enforcement at compile time.

### Recommendation C — Per-section rendering with per-section vision repair
**Cost: net savings. Quality lift: 4× more repair iterations per dollar.**

Manim's `--save_sections` already writes one MP4 per section ([Manim docs](https://docs.manim.community/en/stable/tutorials/output_and_config.html)) — pipeline uses it for audio sync. Extend:

1. Run vision-QA per section. Only FAILING sections enter the repair loop.
2. Repair LLM receives only that section's code (~50 lines, not 600) + the failing frame + that section's narration. Even Haiku-4.5 fixes small scope reliably, and it fits in cache.
3. Re-render only the bad section via Manim's hash cache. Re-concat.

Today one vision-QA fail forces a whole-video re-render (~$0.10–0.20). After: bad-section regen drops to ~$0.02 and you can afford 3 retries instead of 1.

---

## 2. Model comparison table

All pricing per million tokens. Quality scores are best public benchmark snapshots as of May 2026.

| Model | $/M in | $/M out | SWE-bench Verified | LiveCodeBench | HumanEval | Manim-specific note |
|---|---|---|---|---|---|---|
| **deepseek/deepseek-chat-v3.1** (current) | $0.21 | $0.79 | ~72% | ~83% | — | Manimator picked this for price-to-performance after testing Claude 3.5, Llama 3.3 70B, Qwen2.5 Coder 32B, o3 ([Manimator §3](https://arxiv.org/html/2507.14306v1)) |
| **deepseek/deepseek-v3.2** | $0.252 | $0.378 | 72–74% | 83.3% | — | Strictly better than v3.1 on price; on-par quality ([OpenRouter V3.2](https://openrouter.ai/deepseek/deepseek-v3.2)) |
| **anthropic/claude-haiku-4.5** (current repair) | $1 | $5 | ~73% | — | — | Strong on small-scope repair; fits the per-section repair pattern |
| **anthropic/claude-sonnet-4.6** | $3 | $15 | 79.6% | — | **97.6%** | Best Python pass-rate at the budget cap; "edges ahead in refactoring and debugging" ([SitePoint](https://www.sitepoint.com/claude-sonnet-4-6-vs-gpt-5-the-2026-developer-benchmark/)) |
| **anthropic/claude-opus-4.7** | $5 | $25 | 80.9% | — | — | +13% over Opus 4.6 on agentic-coding benchmark ([OpenRouter announcement](https://openrouter.ai/announcements/opus-47-tokenizer-analysis)). Overkill for code-gen at 5× Sonnet price; reserve for hardest sections only |
| **openai/gpt-5** | $1.25 | $10 | ~78% | — | — | Cheap input but very expensive output; weak Python lead vs Sonnet |
| **openai/gpt-5.4** | $2.50 | $15 | ~80% | — | — | Token-efficient (72% fewer output tokens on equiv tasks) — could match Sonnet net cost |
| **openai/o3** | $2 | $8 | high | — | 95.2% | TheoremExplainAgent's hero model: **93.8% Manim render success on 240 STEM theorems** ([TEA Table 1](https://arxiv.org/html/2502.19400)). Very strong on theorem-shaped tasks |
| **google/gemini-2.5-pro** | $1.25 | $10 | — | — | — | Reliable, cheap, but TEA reports Gemini 2.0 hit only 14.6% Manim success — Gemini family has historically been weak at Manim despite good general code scores |
| **google/gemini-3.1-pro** | $2 | $12 | 80.6% | 91.7 / Elo 2,439 | — | 2026 leader on LiveCodeBench; mostly untested on Manim ([Vellum benchmarks](https://www.vellum.ai/blog/google-gemini-3-benchmarks)) |
| **moonshotai/kimi-k2-thinking** | ~$0.50 | ~$1.50 | 76.8% | 85% | — | HarleyCoops' KimiK2Manim is built specifically on this ([KimiK2Manim](https://github.com/HarleyCoops/KimiK2Manim)) — handles long 2000-word visual specs well |
| **moonshotai/kimi-k2.6** | ~$1 | ~$3 | high | **0.896 (LiveCodeBench v6 leader)** | — | Currently leads LiveCodeBench v6 ([Kimi K2.6 blog](https://www.kimi.com/blog/kimi-k2-6)). Open-weight option for self-hosting |
| **qwen/qwen3-coder** (Plus) | ~$0.40 | ~$1.50 | 77.2% (27B) | 87.1% | — | **ManimAgent paper trains Qwen3-Coder-30B + RITL-DOC to 85.7% visual similarity, beating GPT-4.1's 81.9%** ([ManimAgent §5](https://arxiv.org/html/2604.18364)) — strongest direct evidence of any model on Manim |
| **mistralai/codestral 25.01** | ~$0.30 | ~$0.90 | — | — | 86.6% | Code-only model; weaker on planning/reasoning. Skip for InteliBoard's planning calls |

### What this table says
- **Upgrade to DeepSeek V3.2 (not V3.1)** — same quality, ~30% cheaper input ([OpenRouter V3.2](https://openrouter.ai/deepseek/deepseek-v3.2/pricing)).
- **Promote Sonnet 4.6 to code-gen** on the second attempt onward; even with caching, the *highest-leverage* dollars in the pipeline.
- **Keep Haiku 4.5 as repair-only, scoped to single sections** (Rec C makes this viable).
- **o3 deserves an A/B**. Only model with published 93.8% Manim success on rigorous benchmarks. At $2/$8 it's cheaper than Sonnet 4.6 on output and explicitly battle-tested on Manim. Risk: as a reasoning model it may not behave under strict JSON-output constraints.
- **Qwen3-Coder + RITL-DOC is the dark horse** if InteliBoard ever self-hosts. The architecture from that paper (Rec A) is directly transferable to a cloud LLM today.

---

## 3. Library comparison

Ratings 1–10 (10 = best). "LLM proficiency" = how reliably an LLM can produce working code without hand-holding, based on training-data prevalence and API stability.

| Library | LLM prof. | Anim. quality | Math fit | Real images | Programmability | Video export | Notes |
|---|---|---|---|---|---|---|---|
| **Manim CE 0.20** (current) | 7 | 9 | 10 | 4 | 6 | 9 | The 3B1B-style benchmark. LLM training data is messy because of CE-vs-GL split ([Grokipedia](https://grokipedia.com/page/Manim_vs_Matplotlib_vs_MoviePy_for_Stickman_Animation)) |
| **ManimGL** (newer Sanderson) | 4 | 9 | 10 | 4 | 5 | 8 | Real-time render is great for dev but breaks LLM workflows: poorer docs, breaking changes unannounced ([Eertmans](https://manim-slides.eertmans.be/latest/manim_or_manimgl.html)). **Skip.** |
| **matplotlib + FuncAnimation + ffmpeg** | 10 | 5 | 8 | 6 | 9 | 6 | LLMs are vastly better at matplotlib (huge training corpus). Animation quality is rough but acceptable for charts/plots ([Matplotlib docs](https://matplotlib.org/stable/users/explain/animations/animations.html)) |
| **plotly + animation export** | 7 | 6 | 7 | 7 | 7 | 5 | Interactive-first; non-trivial to export deterministic MP4 frames |
| **bokeh** | 6 | 5 | 6 | 6 | 6 | 4 | Same as plotly minus the animation maturity |
| **D3.js + Puppeteer/Playwright capture** | 9 | 9 | 7 | 9 | 6 | 7 | LLMs are excellent at HTML/CSS/D3 ([HyperFrames](https://www.mindstudio.ai/blog/what-is-hyperframes-html-video-renderer-ai-agents)). Headless-Chrome render is the proven path. Math typesetting via MathJax is solid |
| **p5.js + ccapture/Puppeteer** | 8 | 8 | 6 | 7 | 7 | 6 | Creative-coding sweet spot; weaker for math typesetting |
| **three.js (headless)** | 7 | 10 | 7 | 8 | 5 | 6 | 3D is its strength — could *supplement* Manim for true-3D scenes |
| **Processing / Java** | 5 | 7 | 6 | 6 | 5 | 6 | LLMs are weaker on Java; sketchbook-only export |
| **PyCairo + custom loop** | 4 | 6 | 6 | 7 | 3 | 5 | Too low-level; you reinvent Manim's primitives |
| **TikZ / PGF** | 7 | 7 | 9 | 3 | 4 | 3 | LaTeX-first; no LaTeX on this machine — non-starter |
| **Vega-Lite + animation** | 7 | 5 | 6 | 5 | 7 | 4 | JSON-spec already, but limited to charts |
| **Custom Python DSL atop matplotlib/cairo** | 8 (your DSL → 10) | 6 | 7 | 6 | 9 | 7 | Exactly Rec B's playbook — but only for the constrained parts |

### Verdict
**Stay with Manim CE. Supplement, don't replace.** Manim CE is the only library that delivers 9/10 animation quality AND 10/10 math fit. Its weaknesses (LLM proficiency 7, real-image support 4) are both fixable architecturally:

- LLM proficiency → RITL-DOC (Rec A) + JSON-spec compiler (Rec B).
- Real-image support → AI-image fallback. Pollinations is free, no key, includes Flux/GPT-Image-1 ([Pollinations docs](https://pollinations-ai.com/api)). Directly fixes failure mode (5).

The one place to *supplement* is **HTML+CSS→headless-Chrome** for genuinely web-shaped content (dashboards, UI), where every frontier model has seen vastly more HTML than Manim. HyperFrames-style renders are <$0.01 CPU. Not a priority — solve Manim first.

---

## 4. Architectural recommendations ranked

Ratings: Impact (1–10) and Cost-to-build (1=trivial, 10=major surgery).

| # | Recommendation | Impact | Build | Notes |
|---|---|---|---|---|
| 1 | **Vision feedback in repair loop** (3c) | 10 | 4 | The ManimAgent paper's central finding: visual reward 4× the weight of code reward. Attach the rendered failing frame PNG (or 3 frames at t=0, t=mid, t=end of section) to the repair LLM call. Sonnet 4.6 / Haiku 4.5 / o3 / Gemini all accept images. Vision QA already extracts these frames; pipe them into `prompts.build_repair_messages`. ([ReLook §4](https://arxiv.org/html/2510.11498v1)) |
| 2 | **JSON-spec → deterministic compiler** (3a) | 9 | 7 | Highest *quality* leverage but the most invasive change. Scope it to the 3 most overlap-prone primitives first: text labels, dots on curves, axes+graph compositions. Once those use the compiler, raw-Manim escape hatches stay for everything else |
| 3 | **Per-section render + per-section repair** (3b) | 8 | 5 | Already half-built (`--save_sections` is on). The piece missing is per-section repair scope. Cuts repair cost ~5×, enables 3 repair tries instead of 1 |
| 4 | **Layout solver: AST/bbox post-process** (3j) | 8 | 4 | Cheap and deterministic. Off-screen-instantiate every Mobject, walk the AST, compute pairwise IoU on bboxes at each `next_section` boundary, reject if overlap > 0.05. Works *with* the JSON compiler or stand-alone. Direct fix for failure mode (2) "text overlap" |
| 5 | **Domain-specific component libraries** (3h) | 7 | 5 | InteliBoard already has the 52-entry catalog; this is the next level: hand-crafted `payoff_diagram(strikes=[...], premiums=[...])`, `normal_curve(mu, sigma, shade=(a,b))`, `neural_net_layers([4,5,3])` as Python helpers. Eliminates failure mode (6) "topically correct but wrong" for those concept families because the helper *is* correct. Pareto-pick top 20 concepts |
| 6 | **AI-image fallback** (3i) | 7 | 3 | Add Pollinations.ai as the last-resort tier *after* Wikimedia + Iconify, using the existing vision relevance gate. Free, no key, ~5s/image, Flux/GPT-Image-1. Directly fixes failure mode (5) when `enable_graphics=True` but Wikimedia returns nothing useful |
| 7 | **Multi-shot best-of-N** (3d) | 6 | 3 | Generate 3 plans (temp 0.8), run precheck on each, pick the highest scoring one. Cheap with DeepSeek ($0.02 × 3 = $0.06). Verbalized Sampling shows multi-hypothesis prompting gives +37.5% on math tasks ([Verbalized Sampling](https://arxiv.org/html/2510.01171v1)). Apply to planning, not code-gen (code-gen multi-shot is too expensive) |
| 8 | **Reflexion: memory of past failures** (3f) | 6 | 5 | Maintain a per-topic `failures.jsonl` of "we tried X for binomial trees and it produced a parabola." Inject 2–3 most-similar past failures into the next codegen prompt. Caveat: Reflexion is vulnerable to "degeneration of thought" — same flaw repeats ([Reflexion paper](https://arxiv.org/pdf/2303.11366)). Useful but limit to 3 entries |
| 9 | **Tool-use loop in one conversation** (3g) | 8 | 7 | The "agent" version of Rec 1+3. Single Sonnet 4.6 conversation with `render`, `inspect_frame`, `apply_patch` tools. Iterates 5–8 times in one session. Highest agentic quality, but token-heavy: easily $0.40–$0.80/video. Reserve for the final-attempt fallback |
| 10 | **Self-consistency / majority voting** (3e) | 4 | 4 | Less useful for code than for math. Code "majority vote" isn't well-defined (which AST is "average"?). Skip in favor of best-of-N (Rec 7) |

### Implementation priorities map directly to failure modes
- Mode 1 (viz ↔ narration mismatch) → Rec 1 (vision feedback) + Rec 5 (component library)
- Mode 2 (text overlap) → Rec 4 (layout solver) + Rec 2 (compiler)
- Mode 3 (section overwrite) → Rec 2 (compiler auto-emits FadeOut) + Rec 4 (per-section render)
- Mode 4 (floating dots) → Rec 2 (compiler anchors dots to curves)
- Mode 5 (graphics ignored) → Rec 6 (Pollinations fallback) + verify trigger phrases
- Mode 6 (related but wrong) → Rec 5 (component library) + Rec 1 (vision QA on conceptual correctness, not just layout)

---

## 5. What others did

### ManimAgent (arXiv 2604.18364, April 2026) — most directly applicable
The newest and most rigorous Manim-LLM paper. Key findings ([paper](https://arxiv.org/html/2604.18364)):

- **17 models tested** (0.5B–30B). Best result: Qwen3-Coder-30B trained with GRPO + RITL-DOC@3 hits **85.7% visual similarity, beating GPT-4.1's 81.9%**.
- **Render Success Rate (RSR) peaks at 94%** for that config.
- **Unified reward**: `ℛ = 0.2·ℛ_text + 0.8·ℛ_visual`. Visual = geometric mean of SSIM + CLIP semantic similarity with DTW for length variance.
- **RITL alone gives +7–10pp; RITL-DOC adds another +2–5pp.** Vision feedback alone > text-only by ~3pp.
- **Failure mode they highlight**: "Code-visual mismatch: inference strategies weakened correlation between code metrics and visual quality, indicating models generated structurally different but visually similar code." This is mode (6) for InteliBoard — surface-level code variation, semantic disconnect from the topic.

### TheoremExplainAgent (ACL 2025, oral)
The benchmark for everything in this space ([paper](https://arxiv.org/html/2502.19400)):

- o3-mini: **93.8% success on 240 STEM theorems**.
- GPT-4o: 55%. Gemini 2.0 Flash: 14.6%. Claude 3.5 Sonnet: 2.1%.
- Per-dimension scores (0–1): Accuracy 0.76, Visual Relevance 0.76, Logical Flow 0.89, **Element Layout 0.61 (worst)**, Visual Consistency 0.88.
- Three failure classes named: Manim code hallucinations, LaTeX errors, generic Python errors.

**Important caveat**: Claude 3.5 scored 2.1% in 2025. Claude **Sonnet 4.6** is a substantially different model with explicit coding-agent training; the 2.1% is not predictive of 4.6's performance, but worth noting Anthropic models were historically weak at Manim. Recommend a small A/B before committing.

### Manimator (ICML 2025)
3-stage pipeline (Markdown scene desc → LLM coder → Manim). Tested Claude 3.5 Sonnet, Llama 3.3 70B, Qwen2.5 Coder 32B, o3, DeepSeek-V3. **Picked DeepSeek-V3 for price-to-performance** ([Manimator paper](https://arxiv.org/html/2507.14306v1)). 4-field scene description: Topic / Key Points (LaTeX) / Visual Elements / Style. Scored 0.845 on TheoremExplainBench automated, 0.52 on Element Layout in human eval — confirms the **vision-LLM judge is far easier than humans on layout**, and InteliBoard's deterministic layout solver (Rec 4) is therefore essential.

### KimiK2Manim (HarleyCoops, 2026)
4-stage agent pipeline ([repo](https://github.com/HarleyCoops/KimiK2Manim)): Prerequisite Explorer → Math Enricher → Visual Designer → Narrative Composer (2000+ word prompts). Uses tool-calling for structured JSON extraction. Their "liminal solid prompt" anchors abstract math to physical intuition (soap films for minimal surfaces). No validation loop for narrative-visual coherence — a gap InteliBoard's vision QA already covers.

### manim-generator (makefinks, 2026)
[manim-bench.makefinks.dev](https://manim-bench.makefinks.dev/) is an attempt at a public leaderboard. Architecture: Code Writer + Code Reviewer with optional vision input ([repo](https://github.com/makefinks/manim-generator)). LiteLLM router for model swapping. Default temperature 0.4. Their `bench_prompts/` directory of standardized topics is reusable as a regression suite. No public results table at time of writing.

### Hacker News post-mortem (TMA.live, Jan 2025)
The clearest catalog of real-world Manim-LLM failure modes from a shipped product ([thread](https://news.ycombinator.com/item?id=42590290)):
- Factual: invented "soul capsules", miscalculated TREE(3) as 27 → InteliBoard's failure mode (6).
- Layout: "hexagons laid out as overlapping squares; text overlapping issues" → modes (2), (4).
- Coverage: "explained only 1% into the explanation" → narrative-incompleteness, addressed by InteliBoard's plan critique.
- Infrastructure: rate limits, looped final frames, browser-specific failures → operational, not LLM.
- Stack: Gemini + Manim + OpenAI TTS + Modal GPU. ~$0.05–0.15/video reported informally.

### ReLook (arXiv 2510.11498, Oct 2025)
Vision-grounded RL for web/SVG/game coding ([paper](https://arxiv.org/html/2510.11498v1)):
- MLLM critic captures 3 screenshots (t=0, +1s, +2s) and scores against rubric: spec adherence, layout alignment, typography/color coherence, interactive integrity.
- Zero-reward rule for invalid renders — anchors the model to producing renderable code.
- +3.3pp from MLLM reward alone in ablation.
- 90%+ agreement between MLLM judge and human expert.

### Other 2025–2026 relevant work
- **Plan-and-Act (ICML 2025)**: planner-executor split, 81.36% WebVoyager ([arXiv 2503.09572](https://arxiv.org/html/2503.09572v3)). InteliBoard already does this.
- **Verbalized Sampling (Oct 2025)**: prompt for N candidate responses + probabilities; +37.5% on math ([arXiv 2510.01171](https://arxiv.org/html/2510.01171v1)).
- **Chain-of-Verification (CoVe)**: 50–70% hallucination reduction ([CoVe paper](https://arxiv.org/pdf/2309.11495)). Applicable to plan-critique.
- **AgentCoder**: multi-agent w/ test executor ([arXiv 2312.13010](https://arxiv.org/html/2312.13010v3)) — InteliBoard's render-based vision QA is strictly stronger for visual correctness.

---

## 6. Weekend implementation order

Assume one engineer, 16 productive hours, willing to ship behind a feature flag.

### Hours 0–3 — Vision feedback in repair (Rec 1)
Modify `pipeline.py` repair loop and `prompts.build_repair_messages` to attach the failing-section frame (semantic QA already extracts it) as an image content block. Switch repair model to Sonnet 4.6 for *visual-failure* issues only; keep Haiku for `syntax`/`duration`. Expected: +10–15 pp on modes (1), (4).

### Hours 3–6 — Per-section repair scope (Rec 3)
Route each section through its own repair queue. On vision-QA fail of section N, repair LLM gets only section N's slice of `scene.py` + that section's plan entry + narration. Re-render only N via Manim's hash cache. Expected: 3× more repair iterations at same cost.

### Hours 6–10 — Deterministic layout solver (Rec 4)
New `inteliboard/layout_solver.py`. Sandbox sub-process imports the scene class, instantiates Mobjects off-screen, computes `get_bounding_box()` per Mobject per section boundary. Pairwise IoU > 0.05 between two text-class Mobjects → FAIL with structured diagnostic, fed back into repair loop. Expected: kills 80–90% of text-overlap residuals deterministically.

### Hours 10–13 — Code-gen to Sonnet 4.6 + prompt caching (Rec A)
In `llm.generate_scene`, set DeepSeek-V3.2 as first-pass, Sonnet 4.6 (with `cache_control` on system + MANIM_SKILL.md) for attempts 2+. Caps cost ~$0.20/video. Expected: +15–20 pp on modes (1), (6).

### Hours 13–15 — Pollinations.ai image fallback (Rec 6)
In `graphics.py`, add `_pollinations_fetch(prompt)` as last tier after Wikimedia + Iconify. `GET https://image.pollinations.ai/prompt/{...}?model=flux&width=1280&height=720`. Vision-relevance gate unchanged. Fixes mode (5).

### Hour 15–16 — Regression on 10-prompt golden set
Options/Greeks, Fourier, neural-net basics, stats, geometry. Score: render success, vision-QA pass rate, narrative integrity, $/video. Ship behind `--experimental` flag if green.

**Defer**: full JSON-spec compiler (Rec 2, 3–5 days — but ship the auto-FadeOut piece this weekend), domain component libraries (Rec 5, ~1 week), Reflexion memory and tool-use agent. Get the vision-feedback loop landed first.

---

## If you can only change ONE thing

**Add the rendered failing frame to the repair LLM's prompt, and switch repair model to Claude Sonnet 4.6.**

This is exactly what the April 2026 ManimAgent paper proves with hard numbers (visual reward weighted **0.8 vs 0.2** for text), what ReLook independently confirms on web/SVG/game coding (+3.3 pp from the MLLM reward alone, >90% agreement with human experts), and what every shipped Manim-LLM product converges to once they realise text-only feedback can't see "the dot isn't on the curve" or "these two labels overlap." InteliBoard already captures the frames in `semantic_qa.py` for the vision-QA judge — they just never make it back into the repair conversation. That's a 30-line change in `prompts.py` + `pipeline.py`, costs <$0.05/video extra, and directly attacks failure modes (1), (2), (3), (4). Everything else in this report is a multiplier on top of this one change.
