# InteliBoard AI

Generate **3Blue1Brown-style explainer videos** from a natural-language prompt.
Type *"explain how a derivative works"* and get back a short Manim animation
with synchronized on-screen text labels and (optionally) a natural-sounding
voice narration.

Powered by a **two-stage LLM pipeline** (planning → code-gen) with three
vision-LLM QA stages: layout overlap detection, audio-visual sync verification,
and repair loops that send feedback back to the code-gen LLM until it converges.

Powered by:
- **[DeepSeek Chat V3.1](https://openrouter.ai/deepseek/deepseek-chat-v3.1)** via OpenRouter for planning + code generation (default — cheap and fast)
- **[Manim Community Edition](https://docs.manim.community)** v0.20.1 for rendering
- Two skill guides injected into the system prompts:
  - **[PLANNING_SKILL.md](inteliboard/PLANNING_SKILL.md)** — pedagogy (Mayer's principles, Cognitive Load Theory, CPA scaffolding), brainstorming framework, visualization techniques, style archetypes, difficulty calibration
  - **[MANIM_SKILL.md](inteliboard/MANIM_SKILL.md)** — Manim layout, region partitioning, canvas-clearing patterns, animation pacing
- **[Microsoft Edge TTS](https://github.com/rany2/edge-tts)** (free, no key, ~100 natural voices) with word-level timestamps for sync verification
- **[Gemini 2.5 Flash Lite](https://openrouter.ai/google/gemini-2.5-flash-lite)** as a vision-LLM that audits both layout (no text overlap) and audio-visual sync (right thing on screen at the right moment)
- **Gradio** for an optional web UI

## The pipeline

```
prompt + difficulty + length + style
   │
   ▼
PLANNING — brainstorm 5-10 distinct approaches, pick the strongest, lay out
           sections (name, duration, visualization, caption, narration)
   │
   ▼
CODE-GEN — translate the plan into Manim code + concatenated narration text
   │
   ▼
PRE-RENDER CHECKS (cheap; loop up to 3× per render attempt)
   ├─ STATIC: AST scan estimates total scene duration; flags it as too short
   │           if narration words × 0.4 s > scene seconds. Free, milliseconds.
   ├─ SEMANTIC: cheap text-LLM (gemini-flash-lite) reads code + plan + narration
   │            and flags narration/visualization mismatches before render.
   └─ on failure: feedback to repair model, regenerate code, re-check. Pre-
                  render iterations are seconds and cents — re-renders are
                  minutes and an order of magnitude more cost.
   │
   ▼
RENDER ∥ TTS — manim subprocess and edge-tts run concurrently (independent).
                Render failure → repair via stderr feedback.
   │
   ▼
LAYOUT QA — vision-LLM scans up to 20 evenly-spaced frames in parallel for
            text-on-diagram overlap. Failure → repair via overlap description.
   │
   ▼ (if --narrate AND --strict-sync)
SYNC QA — for each narration sentence, sample the video frame at its midpoint
          (in parallel) and ask the vision-LLM "is what the narrator's saying
          visible?". Failure → repair via mismatch summary.
   │
   ▼ (if --narrate)
MUX — ffmpeg combines video + audio into the final mp4. Video is padded by
      holding the last frame if the narration is longer than the visuals.
   │
   ▼
final.mp4 + final.py + final.plan.json   (saved alongside in the output dir)
```

## Model & cost comparison

Tested on the same Pythagorean-theorem prompt, May 2026:

| Model | Cost/call | Notes |
|---|---|---|
| **`deepseek/deepseek-chat-v3.1`** (default) | **~$0.003** | Cheapest working model. JSON-schema support, no reasoning surcharge |
| `anthropic/claude-haiku-4.5` | ~$0.014 | Premium quality, supports prompt caching for repeat calls |
| `moonshotai/kimi-k2.6` | ~$0.02–0.10 | Strong, but ~3K reasoning tokens per call billed as output |
| `moonshotai/kimi-k2-thinking` | ~$0.029 | Deepest reasoning; usually overkill for animation code |
| `openai/gpt-4o-mini` | n/a | Failed: output gets truncated even at max_tokens=6000 |

Swap models with `--model deepseek/deepseek-chat-v3.1`, or set
`INTELIBOARD_MODEL` in `.env` to make it permanent.

---

## Install (macOS)

### 1. System dependencies (Homebrew)

```bash
brew install ffmpeg cairo pango pkg-config libffi
```

### 2. (Optional but recommended) BasicTeX for `MathTex`

If you want **math equations** in your videos (Pythagorean theorem, Euler's
identity, anything with `MathTex`), install BasicTeX:

```bash
brew install --cask basictex
eval "$(/usr/libexec/path_helper)"

# After BasicTeX, install the LaTeX packages Manim needs:
sudo tlmgr update --self
sudo tlmgr install standalone preview doublestroke ms setspace rsfs \
    relsize ragged2e fundus-calligra microtype wasysym physics dvisvgm \
    jknapltx wasy cm-super
```

The first `MathTex` render will take 60–90s while LaTeX builds its package
cache; subsequent runs are 15–30s at `-qm`.

**You can skip this if you only want geometry/shape animations** (no equations).

### 3. Python environment

```bash
cd "InteliBoard AI"
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 4. API key

Copy `.env.example` to `.env` and fill in your OpenRouter API key (get one at
https://openrouter.ai/keys):

```bash
cp .env.example .env
# Edit .env and set OPENROUTER_API_KEY=sk-or-v1-...
```

The default model is `deepseek/deepseek-chat-v3.1`. To use a different one,
edit `.env` or pass `--model <id>` at the CLI. See the model comparison table
above for tested options.

---

## Usage

### CLI

```bash
python main.py "explain the Pythagorean theorem"
```

Options:

| Flag | Default | Notes |
|---|---|---|
| `--difficulty {beginner,intermediate,advanced}` | `intermediate` | Beginner = visual + concept clarity, fewer formulas. Advanced = formula-heavy, fast pacing. |
| `--length {auto,short,medium,long}` | `auto` | `short`=15-30s, `medium`=30-60s, `long`=60-120s. Hard cap is 2 minutes — longer videos drift in quality. `auto` lets the LLM pick. |
| `--style {auto,technical,storytelling,socratic,example-driven,visual-first,historical}` | `auto` | Explanation archetype |
| `--no-planning` | off | Skip the planning phase (faster + cheaper, lower quality) |
| `--quality {l,m,h}` | `m` | l=480p15, m=720p30, h=1080p60 |
| `--model` | `$INTELIBOARD_MODEL` or `deepseek/deepseek-chat-v3.1` | Used for both planning and code-gen |
| `--max-retries` | `3` | Repair attempts on render / layout / sync failure |
| `--output-dir` | `output` | Where the `.mp4`, `.py`, and `.plan.json` land |
| `--no-open` | off | Skip auto-launching QuickTime |
| `--narrate` | off | Add a TTS voiceover (free, via Microsoft Edge TTS) and mux onto the video |
| `--voice` | `en-US-AndrewNeural` | Any Edge TTS voice ID. List with `python -m edge_tts --list-voices` |
| `--no-strict-layout` | off | Disable the vision-LLM overlap check |
| `--no-strict-sync` | off | Disable the post-render audio-visual sync check (only relevant with `--narrate`) |
| `--no-strict-precheck` | off | Disable pre-render static + semantic checks |
| `--precheck-model` | `google/gemini-2.5-flash-lite` | Model used for the pre-render semantic review |
| `--vision-model` | `google/gemini-2.5-flash-lite` | Vision model used by both QA stages |

The rendered video lands at `output/<SceneName>.mp4` and the source Manim code
at `output/<SceneName>.py` (useful for tweaking by hand).

### Web UI (Gradio)

```bash
python web.py
```

Opens at `http://localhost:7860`. Paste a prompt, pick quality, click Generate.

### Sample prompts

- `python main.py "draw a blue circle that morphs into a yellow square"` — pure geometry, no LaTeX needed
- `python main.py "explain the Pythagorean theorem"` — needs BasicTeX
- `python main.py "explain what a vector is" --difficulty beginner --length short --style example-driven` — short, beginner-friendly, concrete example approach
- `python main.py "explain the Fourier transform" --difficulty advanced --length long --style technical --narrate` — 5-10 min advanced derivation with voice narration and sync verification
- `python main.py "explain Bayes' theorem" --style storytelling --narrate` — narrative framing
- `python main.py "explain how DNA replication works" --difficulty intermediate --length medium --style visual-first` — multi-step visual explanation
- `python main.py "explain Euler's identity" --no-planning --no-strict-layout` — fastest / cheapest mode (skips both QA stages and the planning phase)

---

## How it works

```
prompt ──► build_messages ──► LLM (DeepSeek V3.1, JSON schema) ──► {scene_name, python_code, narration}
                                                                              │
                                                                              ▼
                                                                   renderer.py: subprocess manim
                                                                              │
                                                   ┌──────────────────────────┤
                                                   ▼                          ▼
                                           success: copy mp4         failure: send stderr back
                                           to output/<name>.mp4      to repair model, retry (max 3x)
```

| File | Purpose |
|---|---|
| `inteliboard/_call.py` | Centralized OpenRouter call (retry + headers + JSON-schema → JSON-object fallback) |
| `inteliboard/llm.py` | Code-gen LLM call + prompt-caching of the static prefix |
| `inteliboard/schema.py` | Two JSON schemas: `PLAN_SCHEMA` (planning output) + `MANIM_SCENE_SCHEMA` (code-gen output) |
| `inteliboard/planning.py` | Planning-phase LLM call with brainstorming + plan formatter |
| `inteliboard/PLANNING_SKILL.md` | Pedagogy, viz techniques, brainstorming framework, style + difficulty guidance |
| `inteliboard/prompts.py` | Code-gen system prompt + MANIM_SKILL injection + plan threading + few-shot |
| `inteliboard/MANIM_SKILL.md` | Manim layout, region partitioning, canvas-clearing, animation pacing, patterns adapted from `3b1b/videos` and `adithya-s-k/manim_skill` (MIT) |
| `inteliboard/precheck.py` | Pre-render static + semantic checks (catch issues before the slow render) |
| `inteliboard/questions.py` | Optional pre-planning Q&A: 4-5 multiple-choice questions, answers feed into planning |
| `inteliboard/renderer.py` | Subprocess wrapper around `manim`, output discovery, LaTeX PATH augmentation |
| `inteliboard/overlap_check.py` | Frame extraction + vision-LLM layout QA |
| `inteliboard/sync_check.py` | Audio-visual sync QA via vision-LLM at sentence midpoints |
| `inteliboard/tts.py` | Edge TTS synthesis (per-section + word-level timestamps) |
| `inteliboard/section_mux.py` | Per-section pad/trim + audio mux + concat (two-way audio-video sync) |
| `inteliboard/viz_catalog.py` | Scans `visualization_db/`, ranks compositions by topic overlap, injects them into the planning + code-gen prompts |
| `inteliboard/pipeline.py` | Plan → per-section TTS → code-gen → pre-render checks → render with section markers → layout/sync QA → per-section mux + concat |
| `visualization_db/` | 40 pre-validated Manim CE snippets (21 primitives, 7 animations, 12 topic compositions). Each has `code.py`, `description.md`, and a rendered `render.mp4` |
| `main.py` | CLI entry point |
| `web.py` | Gradio UI |

---

## Visualization catalog

`visualization_db/` ships with 40 pre-validated Manim snippets that serve as
templates the model pattern-matches against:

| Category | Count | Examples |
|---|---|---|
| Primitives | 21 | `circle`, `axes`, `mathtex`, `number-plane`, `surrounding-rectangle`, `brace` |
| Animations | 7 | `transform-matching-tex`, `lagged-start`, `value-tracker`, `indicate-circumscribe` |
| Compositions | 12 | `pythagorean-squares`, `unit-circle-sine`, `derivative-tangent`, `riemann-rectangles`, `matrix-transform`, `eigenvector-demo`, `taylor-series`, `gradient-descent`, `bayes-grid`, `complex-multiplication`, `bar-chart-sort`, `vector-addition` |

Every entry has a runnable `code.py`, a `description.md` with frontmatter
(id, keywords, primitives, when-to-use), and a `render.mp4` you can preview
in QuickTime to see what the technique looks like.

**How it integrates with the pipeline:**
- The PLANNING prompt receives a slim block listing the top compositions ranked
  by topic-keyword overlap with the concept. If "Pythagorean theorem" is the
  prompt, `pythagorean-squares` shows up first — the planner picks it as the
  selected approach.
- The CODE-GEN prompt receives the full catalog: every primitive, every
  animation, plus the top-K compositions with code snippets inlined. The
  model uses these as the structural backbone of the scene.

Rebuild the catalog (after editing entries):

```bash
python -m inteliboard.viz_catalog --build       # writes catalog.json + README.md
python -m inteliboard.viz_catalog --render      # renders every code.py to render.mp4
```

---

## Troubleshooting

**`! LaTeX Error: File 'standalone.cls' not found`**
You're missing LaTeX packages. Run the `tlmgr install` command from step 2.

**`Render failed after all retries.`**
The LLM produced uncompilable Manim code 4 times in a row. Common causes:
- Used a deprecated API (try `--model moonshotai/kimi-k2-thinking`)
- Missing LaTeX packages (install BasicTeX as above)
- Look at `output/<SceneName>.py` to see what was generated

**`OPENROUTER_API_KEY is not set`**
Copy `.env.example` to `.env` and fill in your key.

**`media/` directory growing unbounded**
Manim caches intermediate frames there. Safe to delete between runs:
```bash
rm -rf media/
```

**Gradio port 7860 in use**
Gradio auto-picks the next free port; check stdout for the actual URL.

**First MathTex render takes forever**
First-time BasicTeX builds its package cache (60–90s). Subsequent runs are
much faster.

---

## Performance & cost

**Tiered model strategy** (each can be overridden per call):
- **Planning model** (`--planning-model`, default `deepseek/deepseek-chat-v3.1`):
  cheap + structured, fine for brainstorming.
- **Code-gen model** (`--model`, default `deepseek/deepseek-chat-v3.1`): used
  for the first attempt at code generation.
- **Repair model** (`--repair-model`, default `anthropic/claude-haiku-4.5`):
  used **automatically on retries**. Much stronger at iterative debugging,
  so when the cheap model is stuck, we swap to one that actually fixes the
  issue instead of burning 3 retries on the same mistake.
- **Vision model** (`--vision-model`, default `google/gemini-2.5-flash-lite`):
  shared by layout QA and sync QA. Cheapest vision-capable model on OpenRouter.

**Parallelism**:
- Render and TTS run **concurrently** (both depend only on code-gen output).
  Saves ~30-60s on long videos.
- Layout QA fans out vision calls across an 8-worker thread pool. A 10-min
  video's QA finishes in ~30s instead of ~4 min sequential.
- Sync QA fans out the same way.
- Layout QA caps at **20 evenly-spaced frames** regardless of video length —
  bounds time and cost. (Override via `MAX_FRAMES` in `overlap_check.py`.)

**Cost per video** (~$0.010-0.025 with everything on):

| Stage | Approx cost |
|---|---|
| Planning (1 DeepSeek call) | $0.005 |
| Code-gen (1 DeepSeek call, first attempt) | $0.005 |
| Code-gen retries (Claude Haiku 4.5, only if needed) | $0.014 each |
| Layout QA (≤20 vision calls) | $0.001-0.002 |
| TTS (Microsoft Edge) | free |
| Sync QA (~5-25 vision calls, only with --narrate) | $0.001-0.003 |

For cost-sensitive runs: `--max-retries 0`, `--no-strict-layout`,
`--no-strict-sync`, `--no-planning`, or set `--repair-model` to a cheaper
model (at the risk of more wasted retries).

**What we tried for cost reduction:**

1. **Default model swap** — DeepSeek V3.1 is ~10× cheaper than the original
   Kimi K2.6 default and produces comparable Manim code.
2. **Prompt caching** — `cache_control: ephemeral` markers on the static
   system-prompt + few-shot prefix. Honored by Anthropic + Moonshot models;
   ignored harmlessly elsewhere. Cache hits bill at ~25% of full input price.
3. **`max_tokens=8000` cap** — bounds runaway outputs (especially relevant for
   reasoning models that can spend thousands of tokens on internal thinking).

**Why not Kimi K2.6 by default?** It's a reasoning model that emits 3000–9000
"thinking" tokens per call, billed as output at $3.50/M. Single calls landed
at $0.02–0.10 in our testing. Still available via `--model moonshotai/kimi-k2.6`.

## Optional Q&A refinement step

Before any planning happens, you can ask the LLM to generate **4-5 simple
clarifying questions** about your prompt and answer them — radio choices
plus a free-text fallback per question. Your answers feed into the
planning phase as additional context, focusing the explanation on what you
actually want.

CLI:
```bash
python main.py "explain Bayes' theorem" --questions
# It'll print questions, you answer at the prompt, then planning kicks off.
```

Web UI: click the **Refine with questions** button after entering the
concept. Five question slots appear; pick a radio option or type your own
answer for each one (skip what you don't care about). Then click **Generate
Video**.

The Q&A step asks things like:
- Which aspect / sub-topic of the concept to focus on
- What concrete example, analogy, or scenario to ground the explanation in
- Visual emphasis: formula-heavy vs diagram-heavy vs analogy
- Anything specific to include or specifically skip

It's purely optional — generation still works without answering.

## Pedagogy toggles

Three new dimensions you control:

**`--difficulty {beginner, intermediate, advanced}`** changes vocabulary,
formula density, prerequisites, examples, and pacing. Beginner scenes lean
on visual analogy and concrete examples; advanced scenes use full domain
notation and assume background knowledge. See `inteliboard/PLANNING_SKILL.md`
section 2 for the full calibration table.

**`--length {auto, short, medium, long}`** sets a target duration band:
- `short`: 15-30 s (single visual fact)
- `medium`: 30-60 s (2-4 beat explainer)
- `long`: 60-120 s (multi-step explainer, **maximum 2 minutes**)
- `auto`: the LLM picks based on the topic's actual depth

**Why 2-minute cap?** Longer videos consistently produced lower-quality
output: the LLM drifted off-topic, ran out of narration words before the
visual ended (audio cut-off), or generated narration that didn't match the
visuals. Tight bounds = coherent, focused explanations. For topics needing
more, split into multiple separate prompts.

**`--style {auto, technical, storytelling, socratic, example-driven, visual-first, historical}`**
shapes the explanation archetype. `technical` is 3Blue1Brown-style derivation.
`storytelling` builds a narrative with a character or scenario. `socratic`
poses questions and exposes contradictions. `example-driven` walks worked
examples (CPA scaffolding). `visual-first` minimises text. `historical` frames
the topic as a "why was this invented?" story. `auto` lets the planner pick.

These toggles flow into both the **planning phase** (which brainstorms
approaches matching them) and the **code-gen phase** (which generates code
matching the chosen plan).

## Planning phase (`--no-planning` to skip)

Before any code is written, the planning LLM:
1. Reads the [PLANNING_SKILL.md](inteliboard/PLANNING_SKILL.md) and the user's
   difficulty/length/style settings.
2. Brainstorms 5-10 distinct approaches by varying entry hook, dominant medium,
   narrative framing.
3. Scores them against difficulty/length/style fit, cognitive load, and
   feasibility in Manim.
4. Picks the strongest, then lays out a section-by-section plan with each
   section's duration, visualisation, on-screen caption, and narration.

The full plan (including all brainstormed alternatives) is saved to
`output/<SceneName>.plan.json` for inspection. Skip the phase with
`--no-planning` for ~half the cost and faster runs at lower quality.

## Pre-render checks (`--strict-precheck`, default ON)

The slowest stage by far is the Manim render itself (a 10-min video at `-qm`
takes 5-10 minutes). The most painful failure mode is rendering, then
finding a sync issue post-render, then re-rendering. **Pre-render checks
catch these issues before we commit to a render.**

Two checks run before each render attempt, in a bounded loop (default 3
iterations per render attempt):

**1. Static check (`inteliboard/precheck.py:static_check`)** — zero cost,
milliseconds. Parses the generated Python with `ast`, sums all
`self.play(run_time=...)` and `self.wait(...)` durations, and compares
against `narration_words × 0.4 s` (conservative 150 wpm floor). Flags any
scene that's too short for its narration with the exact deficit
("Lengthen `self.wait()` calls by ~5.6s total"). The repair LLM gets that
specific number, fixes it, and we re-check before rendering. **In testing
this catches the most common cause of audio-runs-past-video failures.**

**2. Semantic check (`inteliboard/precheck.py:semantic_check`)** — one
cheap text-LLM call (~$0.001 with Gemini Flash Lite text-only). Reads the
generated code + plan + narration and flags narration/visualization
mismatches against five known failure patterns: scenario-narration over
intro title card, defining concept A while showing concept B, numerical
disagreement, reference to undrawn elements, reference to cleared
elements. **Less reliable than the static check — false negatives can let
issues through to the final post-render vision QA.**

If either fails, the pipeline feeds the issues to the repair model, gets a
new attempt at code, and re-checks — without rendering. Each pre-render
iteration costs ~$0.005-0.010 and takes seconds, vs minutes per render.

Disable with `--no-strict-precheck`, or swap the semantic-check model with
`--precheck-model anthropic/claude-haiku-4.5` for a stricter reviewer (at
~10× the per-call cost).

## Layout quality (`--strict-layout`, default ON)

Two layers of defense against text overlap:

**Prevention** — the injected [MANIM_SKILL.md](inteliboard/MANIM_SKILL.md)
teaches the LLM about three-region layout (title=UP / content=CENTER /
caption=DOWN), explicit `buff=` parameters, VGroup-then-arrange ordering,
FadeOut-before-FadeIn when reusing regions, and frame bounds (`x ∈ [-7.1, 7.1]`,
`y ∈ [-4, 4]`).

**Detection** — after each successful render, ffmpeg extracts a frame every
2.5s. Each frame is sent to a vision LLM
(`google/gemini-2.5-flash-lite`, ~$0.0001 per frame) which returns a
strict structured JSON verdict. If any frame has a confident "major" overlap,
the description is fed back to the code-gen LLM as repair feedback and the
scene is re-rendered. Up to `--max-retries` (default 3) cycles.

Disable with `--no-strict-layout` for cost-sensitive runs (saves ~$0.001-0.002
per video).

If a complex geometric construction keeps tripping the QA loop, switch to a
stronger code-gen model: `--model anthropic/claude-haiku-4.5`.

## Voice narration (`--narrate`, default OFF)

When `--narrate` is on, the LLM produces a `narration` script alongside the
scene (always, regardless of the flag — the field is in the JSON schema).
The pipeline then:

1. Synthesizes the narration to MP3 via [Microsoft Edge TTS](https://github.com/rany2/edge-tts).
   Free, no API key, ~100 natural-sounding neural voices.
2. Captures **word-level timestamps** during synthesis for the sync-QA stage.
3. Muxes the MP3 onto the rendered MP4 with ffmpeg. If the narration is
   longer than the video, the last frame is held until the audio ends so
   the full narration plays. If the audio is shorter, the video plays to
   completion with silence at the end.

## Audio-visual sync verification (`--strict-sync`, default ON when narrating)

Even when narration is ON, naive TTS+mux can produce videos where the
narrator says "Pythagorean formula" while the formula has already faded off
the screen. The sync QA stage prevents this:

1. Edge-tts emits per-word timestamps; we align them with the LLM's
   narration text to get sentence-level time ranges.
2. For each sentence, ffmpeg extracts the video frame at the sentence's
   midpoint.
3. The vision LLM sees the frame plus *"the narrator is saying X here, is
   the topic visible on screen?"* and answers `{matches: bool, ...}`.
4. If any high-confidence mismatch is detected, the pipeline sends the
   summary back to the code-gen LLM as repair feedback — typically asking
   it to lengthen `self.wait()` so each section stays on screen long enough
   for its narration to finish, or to defer fading-out content until after
   its narration ends.

Voices to try:
```
en-US-AndrewNeural    friendly explainer male (default)
en-US-AriaNeural      warm conversational female
en-GB-RyanNeural      UK male, professorial
en-US-AvaNeural       bright young female
en-US-ChristopherNeural  reliable, news-anchor male
```
Full list: `python -m edge_tts --list-voices`.

---

## Acknowledgments

This project stands on top of, and learned from, the following:

- **[Manim Community Edition](https://github.com/ManimCommunity/manim)** (MIT) —
  the rendering engine. All animations in this project are produced by
  Manim CE v0.20.x.
- **[3Blue1Brown / Grant Sanderson — `3b1b/videos`](https://github.com/3b1b/videos)** (MIT) —
  the visual style and pedagogy this project tries to emulate. The
  visualization catalog's topic→primitive mappings (color-by-tex equation
  derivations, basis-vector grid transforms, Brace dimension labels,
  LaggedStart sequenced reveals, etc.) are extracted from patterns Grant
  uses across the `_2015`–`_2024` scene files.
- **[adithya-s-k/manim_skill](https://github.com/adithya-s-k/manim_skill)** (MIT) —
  Manim CE technique catalog used as a reference while authoring
  [`inteliboard/MANIM_SKILL.md`](inteliboard/MANIM_SKILL.md).
- **[Microsoft Edge TTS by rany2](https://github.com/rany2/edge-tts)** (LGPL-3.0) —
  free natural-voice TTS with word-level timestamps. Used as a library
  via the standard `pip install edge-tts; import edge_tts` interface.

The visualization-catalog research notes preserved under
[`visualization_db/_research/`](visualization_db/_research/) document which
patterns came from which source.

---

## License

MIT — see [LICENSE](LICENSE).

The MIT license covers the InteliBoard AI source code (this repository).
Each dependency keeps its own license: Manim CE, 3b1b/videos, and
adithya-s-k/manim_skill are MIT; OpenAI SDK and Gradio are Apache-2.0;
python-dotenv is BSD-3-Clause; edge-tts is LGPL-3.0 (used as a library via
dynamic linking, which is permitted by LGPL).
