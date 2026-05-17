# InteliBoard AI — Research Notes

Exhaustive web research on best practices for the LLM-driven educational-video generation pipeline. Goal: improve "aha moment" quality without changing the LLM (DeepSeek Chat V3.1). All findings are mapped to InteliBoard's existing files in `inteliboard/` and `visualization_db/`.

This report is grounded in:
- the TheoremExplainAgent (TEA) paper (ACL 2025) and TheoremExplainBench,
- the Manimator paper (ICML 2025),
- Grant Sanderson's talks/interviews and the academic taxonomy of dynamic visualization,
- Mayer's multimedia learning canon and cognitive load theory,
- Reflexion / Self-Refine / Plan-and-Solve / Self-Consistency / Chain-of-Verification,
- the CEDAR retrieval-prompt paper,
- hybrid BM25+dense retrieval literature,
- Manim Community Edition's documented deprecations and known LLM failure modes,
- recent Hacker News post-mortems from people who shipped Manim-LLM products.

---

## 1. LLM-generated Manim / animation code

### Key findings
- **TheoremExplainAgent (TEA, Ku et al., ACL 2025)** is the most rigorous prior art. Its architecture is a two-agent loop: a *planner* that produces a hierarchical StoryPlan (scene title 2–5 words, scene purpose with explicit linkage to previous scene, scene description, *and an explicit spatial layout with safe-area margins*), followed by a *coder* that renders that plan into Manim. The o3-mini configuration hits 93.8% success on 240 STEM theorems. Their analysis isolates three modal failure classes: (a) **Manim code hallucinations** (nonexistent functions/properties — the most common bug), (b) **LaTeX rendering errors**, and (c) **generic coding errors** (missing imports, undefined variables). They also report that *agentic planning* is essential: agentless one-shot generation maxed out at ~20s videos, while agent-based plans pushed past 10 minutes. Importantly, they note **"RAG yielded inconsistent results — retrieved documentation was often too generic or misaligned"**, which is a warning for naive retrieval. [TheoremExplainAgent (arXiv 2502.19400)](https://arxiv.org/abs/2502.19400)
- **Manimator (ICML 2025, Madhwal et al.)** is the closest open-source analogue to InteliBoard: 3-stage pipeline (structured Markdown scene description → code-focused LLM → Manim render). They tested Claude 3.5 Sonnet, Llama 3.3 70B, o3, and **landed on DeepSeek-V3** as the best price-to-performance for clean executable Manim — directly validating InteliBoard's backbone choice. Their scene description format has 4 fields: *Topic, Key Points (with LaTeX), Visual Elements, Style*. They hit 0.845 overall on TheoremExplainBench but scored only 0.52 on Element Layout in *human* eval (vs 0.853 automated), suggesting **the vision-LLM judge is far easier than humans on layout quality**. [Manimator (arXiv 2507.14306)](https://arxiv.org/abs/2507.14306)
- **adithya-s-k/manim_skill** (MIT, already cited in InteliBoard's MANIM_SKILL.md) is the skill-driven approach Claude/Anthropic recommends. Its repository organizes patterns into `manimce-best-practices/` and `manimgl-best-practices/`, each with a SKILL.md and a `rules/` directory of per-topic mini-guides. Every example is auto-tested. [adithya-s-k/manim_skill (GitHub)](https://github.com/adithya-s-k/manim_skill)
- **Hacker News Show-HN post-mortem (January 2025)** of a "3blue1brown-style explainer" generator surfaces real failure modes: *layout overlap* hard to auto-detect, *videos cutting off prematurely* (48s instead of full length), *LLM unfamiliarity with Manim syntax*, and a recurring complaint that explanations are "superficial and often wrong or misleading" — i.e. surface-level correctness without conceptual depth. The author's stack was Gemini/Claude → Manim → OpenAI TTS → Modal GPU rendering. [Show HN discussion](https://news.ycombinator.com/item?id=42590290)
- **Vivek Karmarkar's Medium essay** (sharp critique of LLM Manim) makes the key pedagogical point: most LLM-Manim systems teach **"Phase 2 (technical Manim)"** but skip **"Phase 1 (conceptual: identifying the aha-moment, chunking, discovery arcs)"**. He concretely names three pedagogical primitives we need to operationalise: **atomic reveal patterns**, **conceptual chunking strategies**, and **discovery arc templates** (problem → failed attempt → insight → resolution). [Your AI Knows Manim. It Still Doesn't Know What Makes a Proof Elegant.](https://medium.com/@vivek-karmarkar/your-ai-knows-manim-it-still-doesnt-know-what-makes-a-proof-elegant-2fa0a6e66a13)
- Other open-source benchmarks worth knowing about: **ManimGenie** (LangChain + Azure OpenAI, focused on chat UX), **Math-To-Manim by HarleyCoops** (6-agent Gemini "swarm"), **Open-Models-AI/manim-agent**, **rohitg00/manim-video-generator**. None of these solve the aha-moment problem; they're all "natural language → Manim code." [Math-To-Manim](https://github.com/HarleyCoops/Math-To-Manim) · [ManimGenie](https://github.com/zecloud/manimgenie) · [manim-agent](https://github.com/Open-Models-AI/manim-agent)

### Patterns worth adopting
- **TEA's explicit safe-area & spatial-layout planner field.** Their planner doesn't just say "two columns" — it specifies safe-area margins and minimum spacing constraints as first-class plan fields, which the coder then validates. InteliBoard's PLAN_SCHEMA has `visualization` and `caption` but no machine-readable layout constraints — we could add a `layout_hints` sub-object (`regions_used: ["top","center","bottom-caption"]`, `forbidden_zones: ["right-2u"]`).
- **Manimator's 4-field scene description (Topic / Key Points / Visual Elements / Style)**. InteliBoard's section already covers most of this (`visualization`, `caption`, `narration`); adding an explicit `key_points` list of takeaways would make narrative density explicit and is cheap to enforce.
- **manim_skill's auto-tested examples**. InteliBoard already has `visualization_db/_research/` with primitives and compositions. Doubling down on this and *rendering every composition during CI* (which the `viz_catalog.py --render` command supports) is the single biggest defence against the "Manim code hallucination" failure class TEA documents.

### How it maps to InteliBoard pain points
- The "code hallucination" failure class TEA identifies is **already** the dominant tail-risk in InteliBoard. The 3-stage precheck (static AST + cheap semantic + post-render vision) defends against it, but the most decisive fix is *retrieval of validated snippets* (which is what `viz_catalog.py` does for compositions). The opportunity: also retrieve **primitive-level** snippets with a per-section call, not just composition-level (today only compositions get snippet injection).

---

## 2. 3Blue1Brown pedagogy and animation principles

### Key findings
- **Inverted pedagogy is the core 3B1B trick.** Grant Sanderson, in his Lex Fridman interviews and the Manning livevideo course: *"the secret is resisting the temptation to start with the general abstract thing and then populate it with examples, instead inverting the scheme to start with a motivating example before describing the abstract."* This is the antithesis of textbook order and is the most important style rule for "aha moments." [Lex Fridman #118](https://lexfridman.com/grant-sanderson-2/) · [Manning livevideo](https://www.manning.com/livevideo/3blue1brown-neural-networks)
- **Deliberate motion, no decoration.** Sanderson's stated rule: *"every movement should be deliberate with an identifiable purpose, and each visual and movement should communicate the same point the narration is, so they reinforce one another rather than competing for attention."* This is the visceral version of Mayer's Coherence + Temporal Contiguity principles.
- **Calm pacing, not firehose.** Sanderson explicitly chose a *"calm, measured speaking style rather than a rapid firehose of facts, letting each idea sink in as the imagery unfolds."*
- **Inquiry framing.** Sanderson calls his style *"inventing math"* — the viewer is invited to feel they're discovering the result, not memorizing it. *"While interactive tools can be valuable, most users prefer guided experiences that tell a story."*
- **A 2025 academic taxonomy** of didactic roles in animated math videos (Teaching Mathematics & its Applications) studied 3B1B's corpus and isolated 7 didactic roles, of which the highest-leverage ones for insight are: **Connect Objects (CO)** (e.g., link a formula to a graph), **(Co)vary Objects (CoV)**, **Dynamic Process Visualization (DPV)** (steps of a procedure), and **Generalization (G)** (similar pattern across cases). Their interview with Sanderson highlights *continuous variation* as the single most distinctively-3B1B technique: *"having one move to the other is the simplest possible way of really highlighting the logical connection."* [Taxonomy of didactic roles (Oxford Academic)](https://academic.oup.com/teamat/article/44/1/47/7681993)
- **Restraint.** Sanderson, in the same study: *"the information of a function doesn't require steps in between"* — i.e. don't animate just because you can. Static is fine when motion adds nothing.

### Patterns worth adopting
- **Inverted-pedagogy as a hard rule in PLANNING_SKILL.md.** Currently the file mentions CPA (concrete-pictorial-abstract) and worked-example effect, but it doesn't *force* the planner to lead with a concrete example. A new "rule 0" forbidding `definition-first` openings (unless `style=technical` AND `difficulty=advanced`) would push more plans toward the 3B1B shape.
- **Continuous-variation as the preferred CoV pattern.** Operationalise: when the planner picks `(Co)vary Objects`, default to `ValueTracker` + `always_redraw` instead of `FadeOut/FadeIn`. This is one of InteliBoard's existing patterns; we just need to *force* it in the right contexts.
- **"One core insight on screen at the moment it's narrated"** — already in PLANNING_SKILL §9 but only as a soft signal. Promote it to a *required* freeze-frame self-check (one structured-output field per section).

### How it maps to InteliBoard pain points
- The current few-shot example (`_FEW_SHOT_USER` in prompts.py, derivative-as-slope) does follow inverted pedagogy. But many user-supplied concepts produce flat plans because the planner has 5–10 approaches to brainstorm and isn't forced to score them on "inverted pedagogy fit". Adding an explicit `narrative_arc` field to the schema fixes this.

---

## 3. Educational video pedagogy research

### Key findings
- **Mayer's principles (2014 + 2024 re-estimates)** still hold. Two are dominant for explainer videos: **Temporal Contiguity** (effect size d=1.22 in 9/9 experiments — narration + matching visual must be simultaneous, not sequential), and **Signaling** (d=0.41, 24/28 experiments — cues like arrows/colour/zoom that highlight structure). InteliBoard's PLANNING_SKILL.md already lists both; the operational gap is *enforcement*. [Cambridge handbook chapter on extraneous-processing principles](https://www.cambridge.org/core/books/abs/cambridge-handbook-of-multimedia-learning/principles-for-reducing-extraneous-processing-in-multimedia-learning-coherence-signaling-redundancy-spatial-contiguity-and-temporal-contiguity-principles/CD5B7AE1279A9AB81F8EEBB53DBEC86E)
- **Cognitive Load Theory (Sweller, Kirschner, Clark)** strongly favours **direct guided instruction with worked examples over discovery learning for novices.** The "worked-example effect" — show one fully-solved problem before generalising — is the single best-evidenced CLT mechanic. The *expertise reversal effect* says: for `advanced` users, you can flip this. [Putting Students on the Path to Learning](https://www.aft.org/sites/default/files/Clark.pdf)
- **Segmenting principle** (segmenting/pausing/temporal cueing within a video): pausing between meaningful units gives the learner time to process. Both *user-paced* and *system-paced* pauses help, with system-paced often better for retention. A 2-second wait after a key reveal is *not* dead air; it's where the insight lands. [Pauses in educational videos (ScienceDirect)](https://www.sciencedirect.com/science/article/abs/pii/S0747563218300207)
- **Signaling research** (specifically attention-cueing meta-analyses) shows retention effect g+=0.53 and transfer g+=0.33. Colour-coded arrows, surrounding rectangles, and luminance contrast all work — but cueing *too many* things diffuses attention. *Critically: visible attention to a cued region does not guarantee comprehension* — you still need the narration to do its job in the moment. [Towards a Framework for Attention Cueing](https://link.springer.com/article/10.1007/s10648-009-9098-7)
- **Effective Educational Videos (CBE Life Sciences Education)** is a heavily-cited practical synthesis: keep videos *short* (sub-6 min), use *conversational* (not formal) tone, deliver content with high *information density* but *low extraneous detail*, and *match visual and audio modalities so they don't compete*. [Effective Educational Videos](https://www.lifescied.org/doi/10.1187/cbe.16-03-0125)

### Patterns worth adopting
- **Worked-example slot in every plan for beginner/intermediate.** Currently the schema has `sections` but no semantic role label per section. Adding a per-section enum `role: hook | setup | worked_example | generalisation | recap` makes the worked-example effect *visible to a checker*.
- **System-paced pauses are already there** as `self.wait()` calls. The opportunity: enforce a *minimum 1.5 s post-reveal wait* on sections whose role is `worked_example` or `aha_reveal` — a static check, no LLM cost.
- **Attention cueing as a forced beat.** The MANIM_SKILL already lists Indicate/Circumscribe; add a "signalling required" flag per section whose role is `aha_reveal`.

### How it maps to InteliBoard pain points
- The precheck system today only validates audio-vs-video duration sync and narration-vs-viz overlap; it has no concept of *pedagogical role* per section. Promoting `role` to a schema field opens the door to role-based checks (worked-example must have setup-then-derivation-then-conclusion sub-beats; aha_reveal must have a dwell ≥ 1.5s).

---

## 4. Retrieval-augmented few-shot prompting for code generation

### Key findings
- **CEDAR (Nashid, Sintaha, Mesbah — ICSE 2023)** is the seminal RAG-for-code paper. It retrieves similar code demonstrations by **embedding** or **frequency analysis** of the task description, then inserts them as few-shot examples. On test-assertion generation it gets 76% exact-match (333% better than fine-tuned baselines!) with only a handful of demonstrations. The decisive trick: rank by similarity to the **exact task description**, not by static topic tags. [CEDAR (ICSE 2023 PDF)](https://people.ece.ubc.ca/amesbah/resources/papers/cedar-icse23.pdf)
- **Hybrid BM25 + dense retrieval** consistently beats either alone. Standard finding: hybrid improves nDCG@10 from 43.42 (BM25 alone) to 52.59 (BM25 + dense), with Reciprocal Rank Fusion as the safest combiner. Pure dense misses rare keywords; pure sparse misses paraphrase. For an LLM-Manim catalog where *terms like "eigenvector" or "Riemann"* are crucial, BM25 alone gets you 80% of the way, but adding a sentence-embedding pass on top reliably wins. [Hybrid retrieval (arXiv 2502.20245)](https://arxiv.org/html/2502.20245v1)
- **"On Selecting Few-Shot Examples for LLM-based Code"** (arXiv 2510.27675, 2025) confirms: example *similarity* to the task is the single largest selection axis. *Diversity* among shots matters less than relevance.
- **PERC (Plan-As-Query)** retrieves by the *plan* of the task, not the surface description. Translated to InteliBoard: don't retrieve compositions by user_prompt keywords — retrieve by the *planner's selected approach* keywords (which are richer and more disambiguated). [PERC (arXiv 2412.12447)](https://arxiv.org/html/2412.12447)
- **DeepSeek-V3 prompting** loves structure (Markdown headers, bullet points, XML tags) and benefits from a "Plan → Execute → Verify" framework natively. Few-shot examples help; spec-then-code prompts help more. Caveat: V3.1 has documented instruction-following regressions (it sometimes re-emits the entire file when you ask for just a diff) — InteliBoard's full-file output is fine. [DeepSeek prompt engineering](https://passhulk.com/blog/deepseek-prompt-engineering-guide-master-r1-v3-models-2025/)

### Patterns worth adopting
- **Retrieve on the planner's chosen approach, not on the raw user prompt.** The user might ask "what's the derivative" but the planner has just decided "tangent-line slide". Retrieval keyed on `approaches[selected_approach_index]` text yields more on-target compositions.
- **Hybrid BM25 + sentence-embedding retrieval** in `viz_catalog._score_entry`. Today the scoring is pure lexical overlap (keyword `in` user prompt). Adding even a cheap sentence-transformer (`all-MiniLM-L6-v2`, on-disk, 90 MB) over the `topic_keywords + name + when_to_use` text would close the obvious gap on synonyms.
- **Retrieve per-section, not per-scene.** Today catalog injection happens once at the top of the user message. Doing a second, finer retrieval per section name (e.g. "secant line" → `derivative-tangent` primitive snippet) gives the coder local guidance for *each* part of the scene.
- **Reciprocal Rank Fusion** is the safest fuser; it's ~10 lines of Python.

### How it maps to InteliBoard pain points
- `viz_catalog._score_entry` (lines 205–217) is the most surgical place to plug in a hybrid retriever; the rest of the pipeline already handles "give the LLM these top-K snippets". The TEA paper's warning about RAG inconsistency is real, but their version of RAG retrieved *generic Manim docs* — InteliBoard retrieves *concept-matched compositions*, which is the right level of abstraction.

---

## 5. Multi-stage LLM pipelines with quality gates

### Key findings
- **Self-Refine (Madaan et al., NeurIPS 2023)**: one LLM as generator → same LLM as critic → same LLM as refiner. ~20% preference improvement on 7 tasks. The trick is the *structure* of the feedback: numeric scores per dimension + targeted text feedback, not free-form prose. [Self-Refine (arXiv 2303.17651)](https://arxiv.org/abs/2303.17651)
- **Reflexion (Shinn et al., NeurIPS 2023)** layers a *reflective text memory* between attempts: actor → evaluator (numeric/binary) → self-reflection (textual). +11% absolute on HumanEval. The actor is a *separate role* from the reflector, even if the underlying LLM is the same. [Reflexion (NeurIPS 2023)](https://proceedings.neurips.cc/paper_files/paper/2023/file/1b44b878bb782e6954cd888628510e90-Paper-Conference.pdf)
- **Plan-and-Solve / Plan-and-Solve+** (Wang et al., ACL 2023): replacing "Let's think step by step" with "Let's first understand the problem and devise a plan to solve the problem" closes most of the gap between zero-shot CoT and 8-shot CoT. The PS+ variant adds explicit calculation discipline. [Plan-and-Solve (arXiv 2305.04091)](https://arxiv.org/abs/2305.04091)
- **Chain-of-Verification (Dhuliawala, ACL Findings 2024)**: draft → plan verification questions → answer each question *independently* → revise. The independence step is essential — answering verification questions inside the same chain just produces sycophantic self-confirmation. [Chain-of-Verification (arXiv 2309.11495)](https://arxiv.org/abs/2309.11495)
- **Self-Consistency (Wang et al., 2022)**: sample N reasoning chains, take the majority answer. Huge wins on math reasoning (GSM8K +17.9%). For open-ended outputs like code, *Universal Self-Consistency* uses the LLM itself to pick the most consistent among N candidates — cheaper than rubric scoring. [Self-Consistency (arXiv 2203.11171)](https://arxiv.org/abs/2203.11171)
- **Tree of Thoughts (Yao, NeurIPS 2023)**: explicit tree search over reasoning steps with value-based pruning. Game of 24 went 4% → 74% with GPT-4. Overkill for InteliBoard's depth-1 plan-then-code shape, but the *value-function evaluator* idea (score a plan before committing) is directly applicable. [Tree of Thoughts (arXiv 2305.10601)](https://arxiv.org/abs/2305.10601)
- **TICK / STICK (TICKing All the Boxes)** generates an **instruction-specific checklist** before scoring an output; checklist alignment with human prefs jumps from 46.4 → 52.2%. Self-TICK then uses the checklist to drive refinement and Best-of-N selection. [TICK (arXiv 2410.03608)](https://arxiv.org/html/2410.03608v1)
- **Constitutional AI** (Anthropic): same model writes a critique against an explicit principle list, then revises. Temperature split 0.7 for generation / 0.2 for critique. The principles do *most* of the work — vague principles = vague critique. [Constitutional AI (arXiv 2212.08073)](https://arxiv.org/abs/2212.08073)

### Patterns worth adopting
- **Plan-critique-refine on the *plan* itself**, before code-gen. Today InteliBoard does plan once, then code-gen, then precheck loop. Adding a single "critique the plan" pass with a Mayer/CLT checklist would catch shallow plans before they cost a code-gen + precheck cycle.
- **Targeted, scored feedback** (Self-Refine style) instead of free-form repair text. The current `format_for_repair` in `precheck.py` returns prose; structuring it as `{issue_type, severity, fix_pattern_id, line_hint}` would let the next iteration apply specific patches.
- **Chain-of-Verification on the narration-vs-viz axis.** Today the semantic check sends one big prompt asking for all mismatches. CoVe-style: generate a per-section *verification question* ("does §3's visualization actually show a tangent line at x=0.5?"), answer each independently, only flag if any answer is "no". Mitigates sycophancy.
- **N-best plan generation with LLM-as-judge selection.** Currently the planner is asked for 5–10 approaches and selects one in the same turn. Lifting selection to a second call ("here are 5 plans; which one best satisfies <checklist>?") is the cleanest application of Universal Self-Consistency.

### How it maps to InteliBoard pain points
- The repair loop in `pipeline.py` (lines 270–283 for precheck, 339–370 for layout, 374–411 for sync) is already a Reflexion shape — separate models for generate vs. repair, with prior attempt as memory. The opportunity: make the *evaluator* outputs more structured (numeric per-dimension scores) so the repair can target.

---

## 6. Structured-output schemas for creative tasks

### Key findings
- **JSON Schema strict mode for OpenAI / OpenRouter** is the most reliable enforcement. Companies have reported "90%+ reduction in API parsing errors" after migrating. InteliBoard already uses `strict: true` on `PLAN_SCHEMA` and `MANIM_SCENE_SCHEMA` — this is best-practice. [Structured outputs (PromptLayer)](https://blog.promptlayer.com/how-json-schema-works-for-structured-outputs-and-tool-integration/)
- **Spec-driven prompting** (Github's spec-kit, mosofsky/spec-then-code) is the discipline of writing the full spec — fields, types, constraints, *examples of correct output* — before the LLM ever generates. The empirical finding: lean user requests + heavy system spec + light post-linting beats verbose user prompts. [github/spec-kit](https://github.com/github/spec-kit/blob/main/spec-driven.md)
- **Scene specifications in creative writing** (the ACM Theatre Co-Writing study) found the highest-impact field is *beat* — a one-paragraph summary of what changes in that scene. InteliBoard's `narration` field per section serves this purpose, but no field forces "what *changes* between this section and the next" — i.e., what the *transition* delivers. [Co-Writing Screenplays (ACM)](https://dl.acm.org/doi/fullHtml/10.1145/3544548.3581225)
- **Hierarchical schemas with semantic-role enums** are the right level of structure for narrative pipelines. The TEA planner's `scene_title (2-5 words)` enum is unusual — most schemas forget length constraints in JSON Schema (it supports `maxLength` and `pattern`). [TEA](https://arxiv.org/abs/2502.19400)

### Patterns worth adopting
- **Per-section `role` enum**: `hook | setup | worked_example | aha_reveal | generalisation | recap`. Each role has an associated minimum-dwell or signalling requirement (see §3).
- **Per-section `key_insight` string** (≤15 words). Forces the planner to name the single takeaway of each section. The semantic check can then look for this insight in the narration text.
- **Plan-level `narrative_arc` enum**: `problem_first | discovery | proof | derivation | comparison | history_of_idea`. Pixar-style "story spine" overkill is fine — even one enum changes the planner's output shape.
- **Plan-level `aha_moment_anchor` string**: which section index is the climax. Forces the planner to *pick* one. Useful for downstream checks (does the anchor section have signalling cues? is the dwell ≥ 1.5s?).

### How it maps to InteliBoard pain points
- `schema.py` is the surgical site. Each new required field forces the planning LLM to do more thinking *before* code-gen even starts, which is precisely the conceptual phase Vivek Karmarkar's essay says is missing.

---

## 7. Manim-specific best practices

### Key findings
- **Most common LLM Manim hallucinations** (from TEA + HN post-mortems + GH issues):
  - `ShowCreation` (long deprecated, renamed `Create`) [ShowCreation deprecation issue](https://github.com/ManimCommunity/manim/issues/1112)
  - `get_graph`, `get_implicit_curve`, `get_derivative_graph`, `get_line_graph`, `get_parametric_curve` — all removed in v0.14, use `Axes.plot(...)` variants [v0.14 changelog](https://docs.manim.community/en/stable/changelog/0.14.0-changelog.html)
  - `OldTex`, `OldTexText`, `TexMobject`, `TextMobject` — manimgl-only or deprecated; use `MathTex` / `Tex` / `Text`
  - `add_fixed_in_frame_mobjects` + `TransformMatchingTex` mixing in `ThreeDScene` is a documented glitch [GH issue #4085](https://github.com/ManimCommunity/manim/issues/4085)
  - `TransformMatchingTex` with `fade_transform_mismatches=True` when there are no mismatches throws [GH issue #2845](https://github.com/ManimCommunity/manim/issues/2845)
  - `camera.frame` (manimgl) vs `MovingCamera.frame` (manimce, requires `MovingCameraScene`)
  - `apply_matrix` is for `NumberPlane`; `apply_function` is the manimce equivalent of manimgl's `ApplyPointwiseFunction`
- **TransformMatchingTex best practice**: use the double-brace syntax `MathTex(r"{{ a^2 }} + {{ b^2 }} = {{ c^2 }}")` so each chunk is its own submobject; pass `path_arc` for rotation-feel; use `key_map={"^2": r"\sqrt"}` for explicit renames. [Manim TransformMatchingTex docs](https://docs.manim.community/en/stable/reference/manim.animation.transform_matching_parts.TransformMatchingTex.html)
- **ValueTracker** is the keystone of all continuous-variation animations: declare once, drive with `.animate.set_value(...)`, attach updaters via `always_redraw` or `add_updater`. Wrong: building `MathTex` inside an updater every frame — that creates new Manim objects 60×/s and triggers timeouts (InteliBoard's catalog renderer already times out at 180s on this pattern, see `viz_catalog.py:401`).
- **save_state / restore** is the right idiom for reversible animations: `mob.save_state(); ...; self.play(Restore(mob))`.
- **`next_section(name=...)`** is the section marker InteliBoard already requires; it works with `--save_sections` and gives one MP4 per section for muxing.
- **Camera zoom** for "zoom-into-structure" insight reveals: `MovingCameraScene` (cheaper) or `ZoomedScene` (full mini-display). Both support `ValueTracker` integration.

### Patterns worth adopting
- **Add a deprecated-API check** to `precheck.py:static_check` — a small string match for `ShowCreation`, `get_graph(`, `OldTex`, `TexMobject` etc. produces a free deterministic catch. Currently this only happens once it hits the renderer's stderr.
- **Add a "MathTex inside updater" lint** — `always_redraw(lambda: MathTex(...))` is the worst Manim performance footgun. Static AST check: any `MathTex(...)` or `Tex(...)` inside an `always_redraw` lambda or `add_updater` callback → MAJOR severity.
- **Promote `TransformMatchingTex` with double-brace syntax** in MANIM_SKILL.md as the canonical pattern for "algebraic morph" reveals.
- **Catalog primitive: `morph-equivalence`** — a single composition entry that demonstrates `MathTex(r"{{...}}")` + `TransformMatchingTex`, captioned "the algebraic step *is* the visual morph."

### How it maps to InteliBoard pain points
- MANIM_SKILL.md is already strong on layout; it's weaker on *which-API-for-which-effect*. A new §11 "Canonical patterns for insight reveals" would map the 3B1B techniques (next section) to specific Manim idioms.

---

## 8. Animation timing / pacing research

### Key findings
- **Effective Educational Videos (Brame, 2016)**: shorter is better; pacing should be *brisk but with deliberate pauses*; conversational tone increases engagement; aim for **information density that fills the speaking time without filling silence**.
- **Segmenting effect**: meaningful pauses between content units boost retention by giving the working-memory a chance to consolidate. A 1–2-second hold after a key reveal is *not* dead air. [Segmenting research](https://www.sciencedirect.com/science/article/abs/pii/S0747563218300207)
- **Eye-tracking on instructional animation**: signalling cues *do* reduce fixation on irrelevant areas, but increased attention to a cued region doesn't always translate into comprehension — narration timing matters as much as the visual cue. [Cueing & speed (ScienceDirect)](https://www.sciencedirect.com/science/article/abs/pii/S0747563210001470)
- **Narrative pacing wisdom from production-side video editing**: a logo reveal that lingers too long feels like dead air; flashes too fast and it looks cheap. Same rule applies to math reveals — 1.5–3 s is the sweet spot for the *aha* hold.
- **Asymmetric pacing**: first appearance of a concept should be slower than recap. The first time we see `a² + b²`, dwell on each term; the second time (after generalisation), the same equation can flash by in 0.4 s as a callback.

### Patterns worth adopting
- **Role-based minimum-dwell rule** in the static check:
  - `hook` ≥ 0.8 s wait at end
  - `setup` ≥ 1.0 s
  - `worked_example` step-end ≥ 1.5 s
  - `aha_reveal` ≥ 2.0 s
  - `recap` ≥ 0.4 s (asymmetric — faster the second time)
- **Pacing rationale in narration**: a section's narration should have *enough* words to fill its time at 150 wpm but not *too few* (silent video sections are confusing). The existing word-count check enforces the lower bound; an upper-bound check would catch "200-word section in 5 s".

### How it maps to InteliBoard pain points
- The current static check (`precheck.py`) treats all sections symmetrically. Role-aware checks are a strict refinement and require no new LLM calls — pure AST + role lookup.

---

## 9. Specific 3B1B techniques to operationalize

These are the *patterns* InteliBoard should be able to *name and force*. Each is a 3B1B signature move; each maps to a specific Manim idiom.

### A. Morph-equivalence (algebraic step = visual morph)
- **Idiom**: `TransformMatchingTex(eq1, eq2, path_arc=PI/3)`, with `eq1` and `eq2` written using `{{ ... }}` chunking so corresponding terms morph in place.
- **Where it shines**: derivations, factoring, completing-the-square, change-of-variables.
- **Catalog candidate**: `morph-equivalence-tex` composition.

### B. Before-after juxtaposition
- **Idiom**: two `VGroup`s side-by-side (one shifted `LEFT * 3`, one `RIGHT * 3`), each ≤ 5 units wide, joined by an arrow or `=`.
- **Where it shines**: showing "two methods for the same problem" (Pixar's "Until/But one day"), or "how this looked before vs after the trick."

### C. Zoom-into-structure
- **Idiom**: `MovingCameraScene` with `self.camera.frame.animate.scale(0.4).move_to(target)`. Crucial details: restore the frame with `.animate.scale(1).move_to(ORIGIN)` after the reveal.
- **Where it shines**: showing the local behaviour of a derivative (zoom in on a point on a curve), showing the corner case in a proof, revealing a detail that's invisible at the macro scale.

### D. Color-coded correspondence (term ↔ region)
- **Idiom**: `set_color_by_tex("a", BLUE_C)` on the equation, then the *same* `BLUE_C` on the triangle leg labelled "a". The colour itself becomes the binding.
- **Where it shines**: any formula whose terms have geometric meaning (Pythagorean, area = πr², F = ma).

### E. Animated cancel-and-vanish
- **Idiom**: build the equation with `{{...}}` chunking, then `self.play(FadeOut(eq[3]), FadeOut(eq[5]))` on the cancelling chunks. Optional: cross them out first with a `Line` from `get_left` to `get_right` of each chunk.
- **Where it shines**: algebraic simplification, integration by parts cancellation.

### F. Layer-by-layer build-up
- **Idiom**: `LaggedStartMap(FadeIn, group, lag_ratio=0.25)` for a flat sequence, or a `for` loop with successive `self.play(...)` calls for narrated build-up. Each layer's appearance is timed with a narration sentence.
- **Where it shines**: building up a sum (Riemann), assembling a network (transformers), introducing terms one at a time.

### G. Indicate sequences for suspense
- **Idiom**: `self.play(Indicate(mob, scale_factor=1.2, color=YELLOW))` immediately before the reveal of *why* that mob matters. Combine with `Circumscribe` for stronger emphasis.
- **Where it shines**: pointing at the term that's about to morph; flagging the variable that'll change.

### H. Continuous variation (the *most* 3B1B move)
- **Idiom**: `ValueTracker` + `always_redraw`. The visual is a function of a single tracker; the tracker animates with `.animate.set_value(...)`. Combine with `axes.c2p(...)` for graph-coord conversion.
- **Where it shines**: anything with a parameter — the slide-the-points secant→tangent, the unit-circle angle sweep, the matrix interpolation.

### I. Persistence of identity (one element stays put)
- **Idiom**: keep a title or anchor element on screen across sections; *don't* FadeOut everything between beats. The constant element gives the viewer a thread to hold onto.
- **Where it shines**: long derivations where the goal needs to remain visible.

### Patterns worth adopting
- **Encode A–I as catalog compositions** with `description.md` for each. The LLM gets snippet injection ranked by topic match, but the *pattern label* should also be retrievable. Suggested catalog entries:
  - `morph-equivalence-tex`, `before-after-juxtaposition`, `zoom-into-structure`, `color-coded-correspondence`, `cancel-and-vanish`, `layer-by-layer-buildup`, `indicate-sequence`, `continuous-variation`, `persistent-anchor`.
- **Force a `techniques_used: string[]` field on each plan section.** Enum of A–I. The semantic check can then verify "if technique D is claimed, is `set_color_by_tex` actually called?" — a cheap deterministic check.

### How it maps to InteliBoard pain points
- The current catalog is concept-centric (`pythagorean-squares`, `derivative-tangent`). Adding *technique-centric* compositions complements concept-centric ones; the planner can blend "the concept matches `derivative-tangent` AND the chosen approach uses technique H (continuous variation)" to get a richer scaffold.

---

## 10. Recent agentic-coding patterns that might apply

### Key findings
- **Reflexion as separation of concerns**: actor / evaluator / reflector are *roles*, not separate models. The "evaluator" can be a deterministic check (test pass/fail, precheck score), the "reflector" turns the evaluator's verdict into prose feedback. InteliBoard already does this implicitly. [Reflexion](https://arxiv.org/abs/2303.11366)
- **LangGraph for cyclic workflows**: useful when you need state-machine semantics (e.g. "if precheck fails twice, escalate model; if vision-QA fails three times, accept anyway"). InteliBoard's `pipeline.py` is already a hand-rolled state machine; LangGraph would mostly add observability.
- **CrewAI for role-based linear workflows**: best for "one shot through several roles." Overkill for InteliBoard's depth-3 pipeline.
- **AniMaker / Anim-Director / ViMax** (2025 SOTA for general video gen): all use the same shape — *Director* (plans story arc) + *Scene Builder/Coder* + *Reviewer/Judge*. Same architecture as TEA, just for non-Manim video. The lesson: this 3-role split is now the dominant pattern across the field. [AniMaker (arXiv 2506.10540)](https://arxiv.org/html/2506.10540v1) · [Anim-Director (arXiv 2408.09787)](https://arxiv.org/abs/2408.09787) · [ViMax (GitHub)](https://github.com/HKUDS/ViMax)
- **Spec-driven generation** (the "test-driven generation" analog for non-code): write a structured spec, generate against it, then *score* the generation against the same spec. The score becomes the reflection signal.
- **TICK-style checklists** turn vague "is this good?" into "answer 12 yes/no questions". Bumps human-LLM agreement by 5–8%. Easy to operationalise in InteliBoard: replace the unstructured `precheck` prompt with a checklist of 8–12 yes/no questions (one per Mayer principle + per 3B1B technique).

### Patterns worth adopting
- **Critic-as-separate-call** (not just a system-prompt section). Currently the precheck semantic call is a separate LLM call but uses an *implicit* failure-pattern enumeration. Promote that to an *explicit* TICK checklist returned alongside the verdict.
- **Best-of-N for plans, not scenes**. The plan is cheap (~$0.002), and a bad plan poisons everything downstream. Sampling N=3 plans and asking the planner-LLM to pick the best (Universal Self-Consistency) is the highest-leverage Best-of-N point.
- **Visual test-driven generation**: the post-render vision QA *is* a test. Promoting its rubric to a plan-time spec (e.g. "section 3 must show a tangent line at x≈0.5; verify post-render") closes the loop.

### How it maps to InteliBoard pain points
- The pipeline already has 3 roles (planner, coder, repair). The missing role is a dedicated **plan critic** that runs *before* code-gen — cheap, high-leverage.

---

## Top 10 takeaways for InteliBoard

Ranked by expected impact. Each takeaway names the technique, the source, the file/area to touch, and the expected outcome.

### 1. Add a Plan-Critique-Refine step BEFORE code-gen
- **Technique**: Self-Refine (Madaan, NeurIPS 2023) + TICK checklists. Run one cheap LLM call between `make_plan` and `summarize_plan_for_codegen` that scores the plan against a 10-item checklist (Mayer × 3B1B × inverted-pedagogy). If any "major" item fails, regenerate the plan with the critique as feedback. ([Self-Refine](https://arxiv.org/abs/2303.17651) · [TICK](https://arxiv.org/html/2410.03608v1))
- **Where to apply**: new function `critique_plan` in `inteliboard/planning.py`; wired into `pipeline.py` between line 173 (after planner prints) and line 177 (before TTS).
- **Expected impact**: catches the single largest aha-moment failure mode (*shallow plan that the coder faithfully renders*) before any expensive call. Estimated +15–25% on the human-eval rubric, ~$0.002 per call.

### 2. Promote pedagogical role to a first-class schema field
- **Technique**: spec-driven generation (Github spec-kit). Add `role: hook | setup | worked_example | aha_reveal | generalisation | recap` and `key_insight: string (≤ 15 words)` to each section in `PLAN_SCHEMA`. ([spec-kit](https://github.com/github/spec-kit/blob/main/spec-driven.md))
- **Where to apply**: `inteliboard/schema.py`. Update `PLANNING_SKILL.md` §7 to require the new fields.
- **Expected impact**: unlocks role-aware precheck rules (next two takeaways) and forces the planner to *think* about narrative roles instead of producing a flat list. Largest single schema-level lever.

### 3. Role-aware static dwell-time check
- **Technique**: cognitive-load segmenting principle + asymmetric pacing. After §2's schema change, add per-role minimum-dwell rules to `precheck.static_check`: `aha_reveal` ≥ 2.0 s post-reveal wait, `worked_example` step ≥ 1.5 s, `recap` ≥ 0.4 s. ([Segmenting research](https://www.sciencedirect.com/science/article/abs/pii/S0747563218300207))
- **Where to apply**: `inteliboard/precheck.py:static_check` (add a new pass after the section-duration check).
- **Expected impact**: every "the reveal flashed by too fast" complaint goes away. Zero LLM cost, milliseconds.

### 4. Force inverted pedagogy in PLANNING_SKILL
- **Technique**: 3B1B explicit rule (Sanderson, Lex Fridman #118). Add a "Rule 0" to PLANNING_SKILL.md forbidding definition-first openings except for `style=technical AND difficulty=advanced`; require concrete-example openers everywhere else. Add to the planner critic checklist (takeaway #1). ([Lex Fridman #118](https://lexfridman.com/grant-sanderson-2/))
- **Where to apply**: `inteliboard/PLANNING_SKILL.md` (new Rule 0 in §1).
- **Expected impact**: matches the most cited 3B1B distinctive trait. Highest-impact single rule change to existing skill files.

### 5. Per-section technique tags + technique catalog
- **Technique**: 3B1B technique catalog (A–I above). Force the planner to declare `techniques_used: string[]` per section (enum of `morph_equivalence | before_after | zoom_into_structure | color_coded_correspondence | cancel_and_vanish | layer_by_layer | indicate_sequence | continuous_variation | persistent_anchor`). Add corresponding catalog compositions to `visualization_db/compositions/`. ([Taxonomy of didactic roles](https://academic.oup.com/teamat/article/44/1/47/7681993))
- **Where to apply**: `schema.py` (new field), `visualization_db/compositions/` (9 new entries), `MANIM_SKILL.md` (new §11 mapping technique → Manim idiom).
- **Expected impact**: gives the planner a vocabulary for *how* a section creates insight, not just *what* it shows. Big mid-term lever — also feeds retrieval.

### 6. Hybrid retrieval (BM25 + sentence embedding) on catalog
- **Technique**: CEDAR (Nashid et al., ICSE 2023) + hybrid retrieval with RRF. Today `viz_catalog._score_entry` uses pure lexical overlap. Add `sentence-transformers/all-MiniLM-L6-v2` (90 MB, on-disk) to embed each entry's `topic_keywords + name + when_to_use`. At query time, compute dense + BM25 scores, fuse with RRF. Retrieve on the *planner's selected approach text*, not the raw user prompt. ([CEDAR (ICSE 2023)](https://people.ece.ubc.ca/amesbah/resources/papers/cedar-icse23.pdf) · [Hybrid retrieval](https://arxiv.org/html/2502.20245v1))
- **Where to apply**: `inteliboard/viz_catalog.py` — new function `score_entry_hybrid`. Plus a build-time embedding precompute step in the `--build` CLI.
- **Expected impact**: visible improvement on concepts whose keywords don't lexically match catalog topic tags (e.g. "second derivative" vs catalog tag "concavity"). Lower-bound: +5% retrieval recall; upper-bound: closes the "the LLM didn't know we had a template" gap.

### 7. Deterministic deprecated-API lint
- **Technique**: empirical Manim community deprecation list. Add a regex pass to `precheck.static_check` for the top 10 deprecated/misused APIs: `ShowCreation`, `get_graph(`, `get_implicit_curve`, `OldTex`, `TexMobject`, `TextMobject`, `apply_matrix` on non-NumberPlane, `camera.frame` outside MovingCameraScene/ThreeDScene, `MathTex` inside an `always_redraw` lambda, `fade_transform_mismatches=True` on TransformMatchingTex with identical args. ([Manim v0.14 changelog](https://docs.manim.community/en/stable/changelog/0.14.0-changelog.html) · [ShowCreation deprecation](https://github.com/ManimCommunity/manim/issues/1112))
- **Where to apply**: `inteliboard/precheck.py:static_check` — new `_lint_deprecated_apis(code)` function.
- **Expected impact**: cuts the "render fails after pre-check passes" tail. Zero LLM cost; bounded by how many deprecated calls today's prompt elicits.

### 8. Chain-of-Verification semantic check
- **Technique**: Chain-of-Verification (Dhuliawala, ACL Findings 2024). Replace the single semantic-check prompt with a per-section verification question loop: generate a verification Q for each section ("does §3 visualize a tangent line at x≈0.5?"), answer each in an independent call, only flag MAJOR if any answer is "no". ([CoVe (arXiv 2309.11495)](https://arxiv.org/abs/2309.11495))
- **Where to apply**: `inteliboard/precheck.py:semantic_check`. Higher-cost change (N calls per scene) — gate behind a `--strict_precheck cove` flag for users who want it.
- **Expected impact**: catches the *implicit*-narrator-says-X-but-X-isn't-drawn cases the current single-shot semantic check misses. Cost +~$0.01/scene at N=5.

### 9. Best-of-N planning with Universal Self-Consistency
- **Technique**: Self-Consistency (Wang 2022) + Universal Self-Consistency for open-ended outputs. Generate N=3 plans (temperature ≥ 0.6 — already the default), then make one extra LLM call to pick the best against the same checklist used in takeaway #1. ([Self-Consistency](https://arxiv.org/abs/2203.11171))
- **Where to apply**: `inteliboard/planning.py:make_plan` — wrap in a `make_plan_best_of_n(client, model, ..., n=3)` helper. Wire into `pipeline.py` behind a `--plan_best_of=3` flag.
- **Expected impact**: similar to #1 but for breadth, not depth. Pairs well with #1 — sample N plans, critique each, pick the best. ~$0.006/scene total at N=3.

### 10. Vision-LLM-as-judge on aha-moment quality (a new post-render axis)
- **Technique**: LLM-as-judge for creative content (Encord/Confident-AI). Currently `overlap_check.py` checks layout; `sync_check.py` checks narration alignment. Add a third pass `aha_check.py` that scores 5 frames sampled around the `aha_moment_anchor` section (from takeaway #2) against a fixed rubric: signalling present, dwell sufficient, key term highlighted, correspondence clear, motion deliberate. Surface as a scoreboard, not as a hard fail — the user sees an aha_score per render. ([LLM-as-judge guide](https://www.evidentlyai.com/llm-guide/llm-as-a-judge))
- **Where to apply**: new `inteliboard/aha_check.py` mirroring `overlap_check.py`; one call per render at the anchor frames only (cheap).
- **Expected impact**: gives the *user* a measurable quality signal without forcing rejection on subjective criteria. Builds a dataset of (concept, plan, render, aha_score) that lets future improvements be benchmarked.

---

## Honorable mentions (didn't make top 10 but worth noting)

- **Plan-and-Solve+ prefix in code-gen**: prepend "Let's first understand the section and devise a plan…" to repair prompts. Cheap, sometimes worth ~5%. ([Plan-and-Solve](https://arxiv.org/abs/2305.04091))
- **Chain-of-Draft for narration**: keep narration concise — CoD's "≤5 words per reasoning step" applies to spoken sentences too. Reduce narration verbosity by ~30%. ([Chain of Draft](https://arxiv.org/abs/2502.18600))
- **Prompt caching on the system prompt**: DeepSeek + OpenRouter both cache stable prefixes at 0.25× the cost. InteliBoard already uses `cache_control: ephemeral` for the planner system prompt; ensure same for code-gen too. ([OpenRouter prompt caching](https://openrouter.ai/docs/guides/best-practices/prompt-caching))
- **Tree-of-Thoughts on plan selection**: overkill at scale but a fun experiment for hard topics. ([ToT](https://arxiv.org/abs/2305.10601))
- **The "freeze-frame mental test"** is already in PLANNING_SKILL §8. Promote it to a required *output field* (`freeze_frame_check: string`) and the planner has to *write* the freeze-frame for each section, which is a near-free conceptual forcing function.
- **Skill-style markdown over JSON when injecting "how to" knowledge**: the manim_skill repo's MIT-licensed `.md` files are higher leverage than the same content in a JSON catalog — markdown is what the LLM was trained on. InteliBoard's MANIM_SKILL.md / PLANNING_SKILL.md split is already correct; the catalog should stay structured and feed the prompt as text.
- **A dedicated `narrative_arc` enum** at the plan level (`problem_first | discovery | proof | derivation | comparison | history_of_idea`) lets the critic verify the plan's sections match the arc. Pixar's story-spine for math.

---

## Reading list (top 12 references, ranked by direct relevance)

1. [TheoremExplainAgent (arXiv 2502.19400)](https://arxiv.org/abs/2502.19400) — the closest published prior art.
2. [Manimator (arXiv 2507.14306)](https://arxiv.org/abs/2507.14306) — validates DeepSeek-V3 as the right backbone and shows the 3-stage shape works.
3. [Vivek Karmarkar's essay on why AI Manim doesn't yet know elegance](https://medium.com/@vivek-karmarkar/your-ai-knows-manim-it-still-doesnt-know-what-makes-a-proof-elegant-2fa0a6e66a13) — sharpest critique of the field; the source of "phase 1 vs phase 2" pedagogical primitive language.
4. [Self-Refine (arXiv 2303.17651)](https://arxiv.org/abs/2303.17651) — the cleanest critique-and-revise pattern for InteliBoard's planner critic.
5. [Reflexion (arXiv 2303.11366)](https://arxiv.org/abs/2303.11366) — separation-of-concerns for the repair loop.
6. [Chain-of-Verification (arXiv 2309.11495)](https://arxiv.org/abs/2309.11495) — independent verification questions for narration-vs-viz alignment.
7. [Self-Consistency (arXiv 2203.11171)](https://arxiv.org/abs/2203.11171) — Best-of-N for plans.
8. [TICK (arXiv 2410.03608)](https://arxiv.org/html/2410.03608v1) — instruction-specific checklist scoring; the basis of takeaway #1's rubric.
9. [Plan-and-Solve (arXiv 2305.04091)](https://arxiv.org/abs/2305.04091) — minimum-viable structured reasoning prefix.
10. [CEDAR retrieval prompt selection (ICSE 2023)](https://people.ece.ubc.ca/amesbah/resources/papers/cedar-icse23.pdf) — definitive RAG-for-code paper.
11. [Mayer's Cambridge handbook chapter on extraneous processing](https://www.cambridge.org/core/books/abs/cambridge-handbook-of-multimedia-learning/principles-for-reducing-extraneous-processing-in-multimedia-learning-coherence-signaling-redundancy-spatial-contiguity-and-temporal-contiguity-principles/CD5B7AE1279A9AB81F8EEBB53DBEC86E) — the canonical reference for signalling, temporal contiguity, coherence.
12. [Taxonomy of didactic roles in animated math videos (Oxford, 2025)](https://academic.oup.com/teamat/article/44/1/47/7681993) — 3B1B-specific academic analysis; basis of the 7-role taxonomy and continuous-variation insight.

---

**End of report.**
