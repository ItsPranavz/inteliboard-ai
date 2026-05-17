# InteliBoard AI — Research Notes

Consolidated research that informed the InteliBoard AI design. Sources span:

- TheoremExplainAgent (TEA, ACL 2025), Manimator (ICML 2025), and ManimAgent (arXiv 2604.18364, April 2026) — the three rigorous prior-art benchmarks for LLM-driven Manim generation.
- ReLook (arXiv 2510.11498), Self-Refine, Reflexion, Plan-and-Solve, Chain-of-Verification, Self-Consistency, TICK / Constitutional AI — the standard agentic-coding literature.
- Grant Sanderson's talks/interviews and the academic taxonomy of dynamic visualization (Oxford TEAMAT 2025).
- Mayer's multimedia learning canon and cognitive load theory.
- The CEDAR retrieval-prompt paper and hybrid BM25 + dense retrieval literature.
- Manim Community Edition's documented deprecations and known LLM failure modes.
- Hacker News post-mortems and informal cost numbers from people who shipped Manim-LLM products.

Two threads run through the document: (i) **what the research literature says works**, and (ii) **what InteliBoard specifically did about it**, with file paths.

---

## TL;DR — the highest-leverage findings

Ranked by how much they shaped the final pipeline:

1. **Vision feedback is 4× more load-bearing than text feedback.** ManimAgent's unified reward is `0.2·R_text + 0.8·R_visual`; ReLook independently shows +3.3 pp from a multimodal critic vs. text-only with >90% human agreement. **InteliBoard does this** — the post-render visual QA attaches the failing frames as image content blocks to the repair LLM call. Single highest-leverage change.
2. **Plan-then-code is the dominant pattern.** TEA, Manimator, ManimAgent, AniMaker, Anim-Director, ViMax all converge on the same three-role split: Director (plan) → Coder (Manim) → Reviewer (judge). InteliBoard mirrors this.
3. **Inverted pedagogy is the 3B1B distinctive trait.** Sanderson's stated rule: lead with a motivating example, not the abstract definition. PLANNING_SKILL.md enforces this as a hard rule.
4. **DeepSeek V3 family is the right backbone at the budget.** Manimator tested Claude 3.5 / Llama 3.3 70B / Qwen2.5 / o3 / DeepSeek-V3 and picked DeepSeek-V3 for price-to-performance. InteliBoard defaults to DeepSeek v3.2 (strictly better than v3.1 — ~30% cheaper input, on-par quality). Anthropic Haiku 4.5 is the multimodal repair model.
5. **Per-section rendering enables per-section repair.** `manim --save_sections` writes one MP4 per section. Vision QA runs per-section; only failing sections enter the repair scope. ~5× cheaper than whole-video repair.
6. **Deterministic precheck saves vision-QA budget.** AST-based catches for LaTeX-missing constructs, axis-range mismatch (the "y_range=[0, 1000] but data hits 0.5" squished-graph bug), and 3D-narration-vs-2D-code prevent rendering work that's known to fail.
7. **OpenRouter provider routing matters.** Bedrock rejects strict JSON schemas with `minItems > 1`; Azure's anti-abuse fires on bursty traffic. Anthropic models must be pinned to Anthropic-direct (with Google Vertex as the only fallback) — otherwise opaque 400s burn credits.
8. **Reasoning ("thinking") tokens eat the visible output budget.** Without `extra_body["reasoning"]["exclude"]: true`, Claude / Gemini may spend most of `max_tokens` on hidden reasoning and truncate the JSON output, producing cryptic `json.JSONDecodeError: Unterminated string`. InteliBoard disables reasoning on every call.

The rest of this document expands each of these, with citations and the file/line where InteliBoard wires it in.

---

## 1. LLM-generated Manim / animation code

### Key findings

- **TheoremExplainAgent (TEA, Ku et al., ACL 2025)** — most rigorous prior art. A two-agent loop: planner produces a hierarchical StoryPlan (scene title 2–5 words, scene purpose with explicit linkage to previous scene, scene description, and an explicit spatial layout with safe-area margins), followed by a coder that renders that plan into Manim. **o3-mini hits 93.8% success on 240 STEM theorems.** Three modal failure classes: (a) Manim code hallucinations (nonexistent functions/properties — the most common bug), (b) LaTeX rendering errors, (c) generic coding errors. Per-dimension scores: Accuracy 0.76, Visual Relevance 0.76, Logical Flow 0.89, **Element Layout 0.61 (worst)**, Visual Consistency 0.88. They report that *agentic planning is essential*: agentless one-shot generation maxed out at ~20 s videos, while agent-based plans pushed past 10 minutes. Warning: "RAG yielded inconsistent results — retrieved documentation was often too generic or misaligned." [TheoremExplainAgent (arXiv 2502.19400)](https://arxiv.org/abs/2502.19400)

- **Manimator (ICML 2025, Madhwal et al.)** — the closest open-source analogue to InteliBoard. 3-stage pipeline (structured Markdown scene description → code-focused LLM → Manim render). They tested Claude 3.5 Sonnet, Llama 3.3 70B, o3, Qwen2.5 Coder 32B, **and picked DeepSeek-V3 for price-to-performance**, directly validating InteliBoard's backbone choice. 4-field scene description (Topic / Key Points / Visual Elements / Style). 0.845 on TheoremExplainBench automated, but **only 0.52 on Element Layout in human eval (vs 0.853 automated)** — confirms the vision-LLM judge is far easier than humans on layout. [Manimator (arXiv 2507.14306)](https://arxiv.org/abs/2507.14306)

- **ManimAgent (arXiv 2604.18364, April 2026)** — the newest and most directly applicable. Renderer-in-the-Loop with API-doc retrieval (RITL-DOC). 17 models tested (0.5B–30B). Best result: **Qwen3-Coder-30B + GRPO + RITL-DOC@3 hits 85.7% visual similarity, beating GPT-4.1's 81.9%.** Render Success Rate peaks at 94%. The central finding: **unified reward is `ℛ = 0.2·R_text + 0.8·R_visual`** — visual reward weighted 4× the text reward. RITL alone: +7–10 pp; RITL-DOC adds +2–5 pp. [ManimAgent (arXiv 2604.18364)](https://arxiv.org/html/2604.18364)

- **adithya-s-k/manim_skill** (MIT) — the skill-driven approach Anthropic recommends. Repository organizes patterns into `manimce-best-practices/` and `manimgl-best-practices/`, each with a SKILL.md and a `rules/` directory. Every example auto-tested. [adithya-s-k/manim_skill](https://github.com/adithya-s-k/manim_skill)

- **Hacker News Show-HN post-mortem (Jan 2025, TMA.live)** — the clearest catalog of real-world failure modes from a shipped product. *Factual:* invented "soul capsules", miscalculated TREE(3) as 27. *Layout:* "hexagons laid out as overlapping squares; text overlapping issues." *Coverage:* "explained only 1% into the explanation." Stack: Gemini + Manim + OpenAI TTS + Modal GPU. ~$0.05–0.15/video. [Show HN discussion](https://news.ycombinator.com/item?id=42590290)

- **ReLook (arXiv 2510.11498, Oct 2025)** — vision-grounded RL for web/SVG/game coding. MLLM critic captures 3 screenshots (t=0, +1 s, +2 s) and scores against a rubric (spec adherence, layout, typography/color, interactive integrity). +3.3 pp from MLLM reward alone in ablation. 90 %+ MLLM-vs-human agreement. [ReLook](https://arxiv.org/html/2510.11498v1)

- **Vivek Karmarkar's Medium essay** — sharp pedagogical critique. Most LLM-Manim systems teach "Phase 2 (technical Manim)" but skip "Phase 1 (conceptual: identifying the aha-moment, chunking, discovery arcs)." Names three primitives we need to operationalise: **atomic reveal patterns, conceptual chunking strategies, discovery arc templates** (problem → failed attempt → insight → resolution). [Source](https://medium.com/@vivek-karmarkar/your-ai-knows-manim-it-still-doesnt-know-what-makes-a-proof-elegant-2fa0a6e66a13)

- **Other open-source attempts**: ManimGenie (LangChain + Azure OpenAI), Math-To-Manim (6-agent Gemini "swarm"), KimiK2Manim (Kimi-K2 thinking, 2000-word visual specs), manim-generator (LiteLLM router, public benchmark attempt at `manim-bench.makefinks.dev`). None solve the aha-moment problem; all are variations on "natural language → Manim code." [KimiK2Manim](https://github.com/HarleyCoops/KimiK2Manim) · [manim-generator](https://github.com/makefinks/manim-generator)

### Patterns adopted in InteliBoard

- TEA's explicit safe-area planner field → InteliBoard's PLAN_SCHEMA has `primitive_manifest` with per-mobject `role` and `persists_into_next_section` flags.
- Manimator's 4-field scene description → InteliBoard's per-section schema covers `visualization`, `caption`, `narration`, plus `key_points` enumeration via the `aha_moment` + `primitive_manifest` chain.
- ManimAgent's 0.8 visual reward → vision QA (overlap + sync) attaches the failing frames as image content blocks to the repair LLM call via `repair_context["qa_issues"]` + `repair_frames` in `prompts.py`.
- ReLook's 3-screenshot rubric → InteliBoard samples ~28 frames per video for the overlap sweep + per-sentence frames for sync.

---

## 2. 3Blue1Brown pedagogy and animation principles

### Key findings

- **Inverted pedagogy is the core 3B1B trick.** Sanderson (Lex Fridman #118, Manning livevideo): *"the secret is resisting the temptation to start with the general abstract thing and then populate it with examples, instead inverting the scheme to start with a motivating example before describing the abstract."* [Lex Fridman #118](https://lexfridman.com/grant-sanderson-2/)
- **Deliberate motion, no decoration.** *"Every movement should be deliberate with an identifiable purpose, and each visual and movement should communicate the same point the narration is."* (Mayer's Coherence + Temporal Contiguity in plain English.)
- **Calm pacing, not firehose.** Sanderson explicitly chose "a calm, measured speaking style rather than a rapid firehose of facts."
- **Inquiry framing.** Sanderson calls his style *"inventing math"* — the viewer is invited to feel they're discovering.
- **2025 Oxford TEAMAT taxonomy** of didactic roles in animated math videos isolated 7 roles. The highest-leverage for insight: **Connect Objects (CO)**, **(Co)vary Objects (CoV)**, **Dynamic Process Visualization (DPV)**, **Generalization (G)**. Their interview with Sanderson highlights *continuous variation* as the single most distinctively-3B1B technique. [Oxford TEAMAT taxonomy](https://academic.oup.com/teamat/article/44/1/47/7681993)
- **Restraint.** *"The information of a function doesn't require steps in between."* Static is fine when motion adds nothing.

### Patterns adopted in InteliBoard

- "Rule 0" forbidding definition-first openings is wired into `PLANNING_SKILL.md`.
- `narrative_arc` enum (`question-answer | misconception-correction | concrete-general | before-after | zoom-into-structure`) at the plan root forces the planner to pick a shape.
- `insight_beat: bool` on each section marks the section that delivers the central aha. Post-reveal dwell (≥ 1.5 s `self.wait()`) is enforced at code-gen time via MANIM_SKILL.md guidance.

---

## 3. Educational video pedagogy research

### Key findings

- **Mayer's principles (2014 + 2024 re-estimates).** Two dominate for explainer videos: **Temporal Contiguity** (effect size d=1.22 in 9/9 experiments — narration + visual must be simultaneous) and **Signaling** (d=0.41, 24/28 experiments — cues like arrows, color, zoom). [Cambridge handbook](https://www.cambridge.org/core/books/abs/cambridge-handbook-of-multimedia-learning/principles-for-reducing-extraneous-processing-in-multimedia-learning-coherence-signaling-redundancy-spatial-contiguity-and-temporal-contiguity-principles/CD5B7AE1279A9AB81F8EEBB53DBEC86E)
- **Cognitive Load Theory** (Sweller, Kirschner, Clark) strongly favors **direct guided instruction with worked examples over discovery learning for novices.** Worked-example effect is the single best-evidenced CLT mechanic. Expertise reversal: flip for `advanced` users. [PDF](https://www.aft.org/sites/default/files/Clark.pdf)
- **Segmenting principle.** Pausing between meaningful units gives working memory time to consolidate. A 2-second wait after a key reveal *is where the insight lands*. [Pauses research](https://www.sciencedirect.com/science/article/abs/pii/S0747563218300207)
- **Signaling research.** Retention effect g+=0.53, transfer g+=0.33. Color-coded arrows, surrounding rectangles, luminance contrast all work — but cueing too many things diffuses attention.
- **Effective Educational Videos (CBE Life Sciences, Brame 2016).** Keep videos *short* (sub-6 min), use *conversational* tone, *high information density* but *low extraneous detail*. [Paper](https://www.lifescied.org/doi/10.1187/cbe.16-03-0125)

### Patterns adopted in InteliBoard

- Per-section `role` enum (`hook | setup | build | reveal | payoff | recap`).
- Static check: narration word count × 0.4 s ≤ total scene duration — catches the "audio outlasts video" failure deterministically.
- TTS-first audio sync: each section's narration is synthesized and its real duration drives the target `self.wait()` budget for that section's animations.

---

## 4. Retrieval-augmented few-shot prompting for code generation

### Key findings

- **CEDAR (Nashid, Sintaha, Mesbah — ICSE 2023)** — the seminal RAG-for-code paper. Retrieves similar code demonstrations by embedding or frequency analysis of the task description, inserts them as few-shot examples. 76% exact-match on test-assertion generation (333% better than fine-tuned baselines). Rank by similarity to the *exact task description*, not static topic tags. [CEDAR PDF](https://people.ece.ubc.ca/amesbah/resources/papers/cedar-icse23.pdf)
- **Hybrid BM25 + dense retrieval** consistently beats either alone. nDCG@10 goes from 43.42 (BM25 alone) to 52.59 (BM25 + dense), with Reciprocal Rank Fusion as the safest combiner. Pure dense misses rare keywords; pure sparse misses paraphrase. [Hybrid retrieval (arXiv 2502.20245)](https://arxiv.org/html/2502.20245v1)
- **"On Selecting Few-Shot Examples for LLM-based Code"** confirms: example similarity to the task is the single largest selection axis; diversity matters less than relevance.
- **PERC (Plan-As-Query)** retrieves by the *plan* of the task, not the surface description. Translated: retrieve by the planner's selected approach text, not the raw user prompt. [PERC](https://arxiv.org/html/2412.12447)
- **DeepSeek V3 prompting** loves structure (Markdown, bullets, XML tags) and benefits from a "Plan → Execute → Verify" framework natively.

### Patterns adopted in InteliBoard

- The `visualization_db/` catalog has 52 entries (primitives + animations + 12 hand-authored compositions). Each entry has a `description.md` with topic keywords + a runnable `code.py`.
- `viz_catalog._score_entry` scores entries with a 30-entry synonym map (`derivative` ↔ `slope, rate, tangent, instantaneous, change`, etc.) plus narrative-pattern + pedagogical-role tags. Match-score broken down and surfaced in the planner prompt.
- Retrieval keyed on user prompt at planning time; the planner's selected approach feeds back into code-gen via the catalog block.

---

## 5. Multi-stage LLM pipelines with quality gates

### Key findings

- **Self-Refine** (Madaan et al., NeurIPS 2023): generator → critic → refiner (same LLM). ~20% preference improvement on 7 tasks. The structure of feedback matters — numeric scores per dimension + targeted text feedback, not free-form prose. [Self-Refine](https://arxiv.org/abs/2303.17651)
- **Reflexion** (Shinn et al., NeurIPS 2023): actor → evaluator (numeric/binary) → self-reflection (textual). +11% absolute on HumanEval. Actor is a *separate role* from the reflector, even if the underlying LLM is the same. [Reflexion](https://arxiv.org/abs/2303.11366)
- **Plan-and-Solve / Plan-and-Solve+** (Wang et al., ACL 2023): replacing "Let's think step by step" with "Let's first understand the problem and devise a plan" closes most of the gap between zero-shot CoT and 8-shot CoT. [Plan-and-Solve](https://arxiv.org/abs/2305.04091)
- **Chain-of-Verification** (Dhuliawala, ACL Findings 2024): draft → plan verification questions → answer each *independently* → revise. The independence step is essential. 50–70% hallucination reduction. [CoVe](https://arxiv.org/abs/2309.11495)
- **Self-Consistency** (Wang et al., 2022): sample N reasoning chains, take the majority. Universal Self-Consistency picks the most consistent among N candidates — cheaper than rubric scoring. [Self-Consistency](https://arxiv.org/abs/2203.11171)
- **TICK / STICK** (TICKing All the Boxes): generates an instruction-specific checklist before scoring; checklist alignment with human prefs jumps from 46.4 → 52.2%. [TICK](https://arxiv.org/html/2410.03608v1)
- **Constitutional AI**: same model writes a critique against an explicit principle list, then revises. Vague principles = vague critique. [Constitutional AI](https://arxiv.org/abs/2212.08073)

### Patterns adopted in InteliBoard

- Plan → static check → render → vision QA → repair. The repair LLM is a separate model (Claude Haiku 4.5, multimodal) from the code-gen model (DeepSeek v3.2). This is the Reflexion separation-of-concerns.
- Static check returns structured `PrecheckIssue(kind, severity, description)` rather than prose — the repair branch can act on specific kinds.
- Best-of-N at the candidate level: render N candidates in parallel, judge LLM ranks them from a contact-sheet. The judge runs Universal Self-Consistency on the rendered MP4s.

---

## 6. Structured-output schemas for creative tasks

### Key findings

- **JSON Schema strict mode** is the most reliable enforcement. 90 %+ reduction in API parsing errors after migration. [PromptLayer](https://blog.promptlayer.com/how-json-schema-works-for-structured-outputs-and-tool-integration/)
- **Spec-driven prompting** (Github spec-kit): lean user requests + heavy system spec + light post-linting beats verbose user prompts. [spec-kit](https://github.com/github/spec-kit/blob/main/spec-driven.md)
- **Co-Writing Screenplays (ACM)**: highest-impact field is *beat* — a one-paragraph summary of what changes in that scene. [ACM](https://dl.acm.org/doi/fullHtml/10.1145/3544548.3581225)
- **Hierarchical schemas with semantic-role enums** are the right level of structure for narrative pipelines.

### Schema portability pitfall — the OpenRouter provider lottery

JSON-Schema "strict mode" support varies across providers:

- **Amazon Bedrock** rejects `minItems > 1` / `maxItems > 1` with `output_config.format.schema: 'minItems' values other than 0 or 1 are not supported`.
- **Azure** anti-abuse fires on bursty traffic: `555420: Your resource has been blocked because we detected unusual behavior`.
- **Anthropic-direct** rejects `minimum` / `maximum` on integer properties: `For 'integer' type, properties maximum, minimum are not supported`.

**InteliBoard's fix**: strip every `minItems > 1`, `maxItems > 1`, `minimum`, `maximum` from schemas — encode constraints in the `description` field instead. Plus OpenRouter provider pinning for Anthropic models: `{"order": ["Anthropic", "Google Vertex"], "ignore": ["Amazon Bedrock", "Azure"], "allow_fallbacks": true}`. Wired in `inteliboard/_call.py:_provider_routing`.

### Reasoning-token leak

OpenRouter can enable Anthropic's "thinking" by default on some routes. Hidden reasoning tokens consume part of `max_tokens`, truncating visible JSON output mid-string → `json.JSONDecodeError: Unterminated string at column 45`. InteliBoard disables reasoning on every call:

```python
extra_body["reasoning"] = {"exclude": True, "max_tokens": 0}
```

Generic OpenRouter form; translates to `thinking: {"type": "disabled"}` for Anthropic, no-op for non-reasoning models.

---

## 7. Manim-specific best practices

### Common LLM Manim hallucinations

From TEA + HN post-mortems + Manim CE issues:

- `ShowCreation` (long deprecated, renamed `Create`) [issue](https://github.com/ManimCommunity/manim/issues/1112)
- `get_graph`, `get_implicit_curve`, `get_derivative_graph`, `get_line_graph`, `get_parametric_curve` — removed in v0.14, use `Axes.plot(...)` variants [v0.14 changelog](https://docs.manim.community/en/stable/changelog/0.14.0-changelog.html)
- `OldTex`, `OldTexText`, `TexMobject`, `TextMobject` — manimgl-only or deprecated; use `MathTex` / `Tex` / `Text`.
- `add_fixed_in_frame_mobjects` + `TransformMatchingTex` in `ThreeDScene` is a documented glitch [issue 4085](https://github.com/ManimCommunity/manim/issues/4085).
- `TransformMatchingTex` with `fade_transform_mismatches=True` and no mismatches throws [issue 2845](https://github.com/ManimCommunity/manim/issues/2845).
- `camera.frame` (manimgl) vs `MovingCamera.frame` (manimce, requires `MovingCameraScene`).

### Implicit-LaTeX gotcha

Manim invokes the `latex` binary not only for `MathTex`/`Tex`/`TransformMatchingTex` but also IMPLICITLY for:

- `Axes(... axis_config={"include_numbers": True})` — uses `MathTex` for tick labels.
- `NumberLine(include_numbers=True, ...)` — same.
- `axes.get_axis_label(...)`, `get_graph_label(...)` — wraps the label in `MathTex` by default.
- `Title(...)` — uses `Tex` internally.

On a machine without `latex` installed, every one of these crashes with `FileNotFoundError: 'latex'`. **InteliBoard's fix**: `precheck.patch_implicit_latex` auto-injects `label_constructor=Text` into `axis_config` dicts and rewrites `Title(...)` → `Text(..., font_size=36).to_edge(UP, buff=0.5)`. Deterministic AST transform; idempotent.

### Squished-graph deterministic check

The recurring "y_range=[0, 1000] but the plotted lambda only varies 0–10" bug — curve looks like a flat line at the bottom. **InteliBoard's fix**: `precheck._check_axis_range_fit` walks the AST for every `Axes(...)` assignment, finds the closest following `axes.plot(lambda x: ..., x_range=[...])`, numerically evaluates the lambda over its x_range with a sandbox `eval`, compares actual y-span to declared y-range. If fill ratio < 30% AND declared range is >2× the data range, flag MAJOR with the specific tightened range as a fix hint.

### TransformMatchingTex best practice

Use double-brace syntax `MathTex(r"{{ a^2 }} + {{ b^2 }} = {{ c^2 }}")` so each chunk is its own submobject; pass `path_arc` for rotation-feel.

### ValueTracker

Keystone of all continuous-variation animations. **Wrong**: building `MathTex` inside an updater every frame creates new Manim objects 60×/s and triggers timeouts. Static check: any `MathTex(...)` or `Tex(...)` inside an `always_redraw` lambda or `add_updater` callback would be a worth-catching footgun (not yet implemented).

---

## 8. Animation timing / pacing

### Key findings

- **Effective Educational Videos (Brame 2016)**: shorter is better; brisk but with deliberate pauses; information density that fills speaking time without filling silence.
- **Segmenting effect**: a 1–2 second hold after a key reveal *is not dead air*. [Segmenting](https://www.sciencedirect.com/science/article/abs/pii/S0747563218300207)
- **Eye-tracking on instructional animation**: signaling cues reduce fixation on irrelevant areas, but increased attention to a cued region doesn't always translate into comprehension. [Cueing & speed](https://www.sciencedirect.com/science/article/abs/pii/S0747563210001470)
- **Narrative pacing wisdom**: 1.5–3 s is the sweet spot for the *aha* hold. First appearance of a concept slower than recap (asymmetric pacing).

### Patterns adopted in InteliBoard

- Insight-beat dwell: the section flagged `insight_beat=true` gets ~1.5 s of trailing silence appended to its TTS audio so the visual frame is held.
- Section-level audio-first sync: each section's animation budget is its TTS duration (no upper bound on the wait at end of section).

---

## 9. 3B1B techniques operationalised

These map 3B1B signature moves to specific Manim idioms. Each maps to a catalog composition.

- **A. Morph-equivalence** (`TransformMatchingTex` with `{{ ... }}` chunking) — derivations, factoring, change-of-variables. Catalog: `morph-equivalence-algebra`.
- **B. Before-after juxtaposition** (two `VGroup`s side-by-side, joined by arrow or `=`) — "two methods, same answer." Catalog: `before-after-area`, `split-screen-method-compare`.
- **C. Zoom-into-structure** (`MovingCameraScene` + `camera.frame.animate.scale(0.4).move_to(target)`) — local behavior of a derivative, corner cases. Catalog: `zoom-into-curve`.
- **D. Color-coded correspondence** (`set_color_by_tex("a", BLUE_C)` matches `BLUE_C` on triangle leg "a") — Pythagorean, area = πr², F=ma. Catalog: `term-to-region-color`.
- **E. Animated cancel-and-vanish** (`FadeOut` on `{{ ... }}` chunks) — algebraic simplification. Catalog: `cancel-and-vanish`.
- **F. Layer-by-layer build-up** (`LaggedStartMap(FadeIn, group, lag_ratio=0.25)`) — Riemann sums, transformers, Fourier series. Catalog: `lagged-decomposition-sum`, `layer-by-layer-fourier`.
- **G. Indicate sequences** (`Indicate` + `Circumscribe`) — suspense before a reveal. Catalog: `indicate-sequence-proof`.
- **H. Continuous variation** (`ValueTracker` + `always_redraw`) — the *most* 3B1B move. Secant→tangent, unit-circle angle sweep, matrix interpolation. Catalog: `parameter-sweep-reveal`.
- **I. Persistence of identity** (a title or anchor element stays across sections) — long derivations. Handled by `persists_into_next_section=true` in the primitive_manifest.
- **J. Concrete → general** — count coin flips → Pascal's triangle → `binom(n,k)`. Catalog: `concrete-to-abstract-counting`.

---

## 10. Model comparison

All pricing per million tokens. Quality is best public benchmark snapshot as of May 2026.

| Model | $/M in | $/M out | SWE-bench Verified | HumanEval / LiveCodeBench | Manim-specific note |
|---|---|---|---|---|---|
| **deepseek/deepseek-v3.2** (default code-gen + plan) | $0.252 | $0.378 | 72–74% | LCB 83.3% | Strictly better than v3.1 on price; on-par quality. Manimator picked v3 over Claude 3.5 / Llama 3.3 70B / o3 |
| **anthropic/claude-haiku-4.5** (default repair, multimodal) | $1 | $5 | ~73% | — | Strong on small-scope repair; fits per-section repair pattern; accepts image inputs |
| **anthropic/claude-sonnet-4.6** (optional code-gen) | $3 | $15 | 79.6% | HumanEval 97.6% | Best Python pass-rate at the budget cap; "edges ahead in refactoring and debugging" |
| **anthropic/claude-opus-4.7** | $5 | $25 | 80.9% | — | Overkill for code-gen at 5× Sonnet; reserve for hardest sections only |
| **openai/o3** | $2 | $8 | high | HumanEval 95.2% | TEA's hero model: **93.8% Manim render success on 240 STEM theorems** |
| **google/gemini-2.5-flash** (default vision QA) | $0.30 | $2.50 | — | — | Modest-tier vision; ~$0.001/frame; catches the common bugs |
| **google/gemini-2.5-pro** (optional higher-fidelity vision) | $1.25 | $10 | — | — | ~3× Flash but better at fine-grained spatial reasoning |
| **qwen/qwen3-coder** | ~$0.40 | ~$1.50 | 77.2% (27B) | LCB 87.1% | ManimAgent paper trains Qwen3-Coder-30B + RITL-DOC to 85.7% visual similarity, beating GPT-4.1 (81.9%) |
| **moonshotai/kimi-k2.6** | ~$1 | ~$3 | high | **LCB v6 leader (0.896)** | Open-weight option for self-hosting |

### InteliBoard's defaults (May 2026)

- **Plan + code-gen**: `deepseek/deepseek-v3.2` (~$0.005 per call)
- **Repair (multimodal, on retries)**: `anthropic/claude-haiku-4.5` (~$0.03 per repair, takes the failing frame as image input)
- **Vision QA (overlap + sync)**: `google/gemini-2.5-flash` (~$0.03 per QA pass at 28 frames)
- **Asset vetting (image relevance gate)**: `google/gemini-2.5-flash-lite` (cheaper still)

Worst-case per-render cost ≈ **$0.10–0.20** with `max_retries=1` and `MAX_PRE_RENDER_ITERS=1`.

---

## 11. Library comparison

Ratings 1–10 (10 = best). LLM proficiency = how reliably an LLM produces working code without hand-holding.

| Library | LLM prof. | Anim. quality | Math fit | Real images | Notes |
|---|---|---|---|---|---|
| **Manim CE 0.20** (chosen) | 7 | 9 | 10 | 4 | The 3B1B benchmark. LLM training is messy because of CE-vs-GL split |
| **ManimGL** | 4 | 9 | 10 | 4 | Real-time render is great for dev but breaks LLM workflows: poorer docs, breaking changes unannounced. **Skip.** |
| **matplotlib + FuncAnimation + ffmpeg** | 10 | 5 | 8 | 6 | LLMs vastly better at matplotlib; animation quality rough |
| **D3.js + Puppeteer capture** | 9 | 9 | 7 | 9 | Excellent LLM proficiency; MathJax for typesetting. Use case: web-shaped content |
| **plotly / bokeh** | 7 / 6 | 6 / 5 | 7 / 6 | 7 / 6 | Interactive-first; non-trivial deterministic MP4 export |
| **three.js (headless)** | 7 | 10 | 7 | 8 | True-3D supplement; not a replacement |
| **TikZ / PGF** | 7 | 7 | 9 | 3 | LaTeX-first; non-starter on a machine without latex |

**Verdict**: Stay with Manim CE. Supplement (not replace) with external graphics — matplotlib charts via direct generation, Wikimedia/Iconify/Pollinations.ai for real images, vision-relevance gate before code-gen sees the paths.

---

## 12. Six recurring failure modes — what InteliBoard does about them

Observed in shipped Manim-LLM products (HN post-mortem + InteliBoard's own runs):

1. **Viz ↔ narration mismatch** — narrator says X, screen shows Y. → Post-render vision sync check at each sentence midpoint, with the failing frame attached to the repair prompt.
2. **Text overlap / off-frame / spilling box** — labels collide, equations run off frame. → Post-render vision overlap sweep (28 frames per video) with a structured schema: `pattern` (10 named patterns), `elements` (which mobjects + screen position), `fix_hint` (one Manim instruction). Lowered confidence threshold; aggressive flagging.
3. **Section overwrite** — new section drawn over previous without FadeOut. → Vision overlap covers this; previously a deterministic AST check (dropped in the 2026-05-18 refactor because vision sees the rendered version with ground truth).
4. **Floating dots / line not touching curve** — `Dot([1, 0.5, 0])` floats above `axes.plot(...)`. → Caught by the structured overlap pattern `dot_off_curve`; `fix_hint` tells the coder to use `axes.c2p(x, y)`.
5. **Ignored external graphics** — `enable_graphics=True` but the planner doesn't populate `external_graphics`. → Default-ON `enable_graphics`; strengthened planner directive that explicitly lists categories where each `kind` (`chart` / `stock_image` / `icon`) is appropriate. Diagnostic `[graphics]` log line distinguishes three states (disabled / enabled-but-planner-skipped / producing-N-assets).
6. **Topically correct but wrong** — surface plausibility but semantically off (e.g., bell curve labeled "uniform distribution"). → Vision sync check covers most of this; sync's `expected_referent` field forces the LLM to name what the narration SAID should be visible, then compare to what IS visible.

---

## 13. Architectural recommendations ranked

Impact (1–10), Cost-to-build (1=trivial, 10=major surgery). Updated for the post-refactor InteliBoard pipeline.

| # | Recommendation | Impact | Build | Status in InteliBoard |
|---|---|---|---|---|
| 1 | **Vision feedback in repair loop** | 10 | 4 | ✅ Done — `repair_frames` attaches the failing frames as image content blocks |
| 2 | **JSON-spec → deterministic compiler for layout-critical primitives** | 9 | 7 | ⏸ Partial — `primitive_manifest` exists in the schema; not yet a compile-time enforcer |
| 3 | **Per-section render + per-section repair** | 8 | 5 | ✅ Done — `manim --save_sections` writes per-section MP4s; QA runs per section |
| 4 | **Layout solver: AST/bbox post-process** | 8 | 4 | ⏸ Not implemented — vision overlap covers the symptoms |
| 5 | **Domain-specific component libraries** | 7 | 5 | ⏸ Catalog has 52 entries; could expand to per-concept (e.g., `payoff_diagram(strikes=[...])`) |
| 6 | **AI-image fallback** | 7 | 3 | ✅ Done — Pollinations.ai is the last tier after Wikimedia + Iconify |
| 7 | **Multi-shot best-of-N** | 6 | 3 | ✅ Done — `judge.py` ranks N parallel candidates from a contact-sheet |
| 8 | **Reflexion: memory of past failures** | 6 | 5 | ⏸ Not implemented |
| 9 | **Tool-use loop in one conversation** | 8 | 7 | ⏸ Not implemented — would compete with the current explicit-loop design |
| 10 | **Self-consistency / majority voting** | 4 | 4 | ⏸ Skipped in favor of best-of-N |

---

## 14. What others actually shipped

### ManimAgent (April 2026) — the most directly applicable
- **17 models tested** (0.5B–30B). Best: Qwen3-Coder-30B + GRPO + RITL-DOC@3 hits 85.7% visual similarity, beating GPT-4.1's 81.9%.
- Render Success Rate peaks at 94%.
- Unified reward `ℛ = 0.2·R_text + 0.8·R_visual`. RITL alone gives +7–10 pp; RITL-DOC adds +2–5 pp.
- Identifies "code-visual mismatch" — structurally different but visually similar code (InteliBoard's failure mode 6).

### TheoremExplainAgent (ACL 2025)
- o3-mini: 93.8% on 240 STEM theorems.
- GPT-4o: 55%. Gemini 2.0 Flash: 14.6%. Claude 3.5 Sonnet: 2.1% (a different model from Sonnet 4.6).
- Element Layout consistently the worst dimension (0.61).
- Three failure classes: Manim code hallucinations, LaTeX errors, generic Python errors.

### Manimator (ICML 2025)
- 3-stage pipeline (Markdown desc → LLM → Manim).
- Picked DeepSeek-V3 for price-to-performance.
- 0.845 on TEB automated, 0.52 on Element Layout in human eval.

### KimiK2Manim (HarleyCoops, 2026)
- 4-stage agent pipeline: Prerequisite Explorer → Math Enricher → Visual Designer → Narrative Composer (2000+ word prompts).
- Anchors abstract math to physical intuition (soap films for minimal surfaces).
- No validation loop for narrative-visual coherence — a gap InteliBoard's vision QA covers.

### manim-generator (makefinks)
- Code Writer + Code Reviewer with optional vision input.
- LiteLLM router for model swapping.
- Default temperature 0.4. `bench_prompts/` is reusable as a regression suite.

### Hacker News post-mortem (TMA.live, Jan 2025)
- Real-world failure modes: invented entities, miscalculated values, hexagons-as-overlapping-squares, "explained only 1% into the explanation."
- Stack: Gemini + Manim + OpenAI TTS + Modal GPU. ~$0.05–0.15/video.

### ReLook (Oct 2025)
- MLLM critic captures 3 screenshots and scores against a rubric.
- Zero-reward rule for invalid renders.
- +3.3 pp from MLLM reward alone; 90%+ MLLM-vs-human agreement.

---

## If you can only change ONE thing

**Attach the rendered failing frames to the repair LLM's prompt.**

This is what the April 2026 ManimAgent paper proves with hard numbers (visual reward weighted **0.8 vs 0.2** for text), what ReLook independently confirms on web/SVG/game coding (+3.3 pp from MLLM reward alone, >90% agreement with human experts), and what every shipped Manim-LLM product converges to once they realize text-only feedback can't see "the dot isn't on the curve" or "these two labels overlap." InteliBoard implements this end-to-end via `repair_context["qa_issues"]` + `repair_frames` in `prompts.py:build_messages`. Everything else in this document is a multiplier on top of that one change.

---

## Reading list (top 12, ranked by direct relevance to InteliBoard)

1. [ManimAgent (arXiv 2604.18364)](https://arxiv.org/html/2604.18364) — April 2026, the most directly applicable; visual-reward 0.8 finding.
2. [TheoremExplainAgent (arXiv 2502.19400)](https://arxiv.org/abs/2502.19400) — closest published prior art; 93.8% on STEM theorems.
3. [Manimator (arXiv 2507.14306)](https://arxiv.org/abs/2507.14306) — validates DeepSeek-V3 backbone and 3-stage shape.
4. [ReLook (arXiv 2510.11498)](https://arxiv.org/html/2510.11498v1) — MLLM critic +3.3 pp, 90%+ human agreement.
5. [Self-Refine (arXiv 2303.17651)](https://arxiv.org/abs/2303.17651) — cleanest critique-and-revise pattern.
6. [Reflexion (arXiv 2303.11366)](https://arxiv.org/abs/2303.11366) — separation of concerns for the repair loop.
7. [Chain-of-Verification (arXiv 2309.11495)](https://arxiv.org/abs/2309.11495) — independent verification questions.
8. [Self-Consistency (arXiv 2203.11171)](https://arxiv.org/abs/2203.11171) — Best-of-N foundations.
9. [TICK (arXiv 2410.03608)](https://arxiv.org/html/2410.03608v1) — instruction-specific checklist scoring.
10. [CEDAR retrieval (ICSE 2023)](https://people.ece.ubc.ca/amesbah/resources/papers/cedar-icse23.pdf) — definitive RAG-for-code paper.
11. [Mayer's Cambridge handbook chapter](https://www.cambridge.org/core/books/abs/cambridge-handbook-of-multimedia-learning/principles-for-reducing-extraneous-processing-in-multimedia-learning-coherence-signaling-redundancy-spatial-contiguity-and-temporal-contiguity-principles/CD5B7AE1279A9AB81F8EEBB53DBEC86E) — extraneous-processing principles.
12. [Oxford TEAMAT taxonomy (2025)](https://academic.oup.com/teamat/article/44/1/47/7681993) — 3B1B-specific academic analysis; 7-role didactic taxonomy.

---

**End of report.**
