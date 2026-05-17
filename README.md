# InteliBoard AI

Generate **3Blue1Brown-style explainer videos** from a natural-language prompt.
Type *"explain how a derivative works"* and get back a short Manim animation
with synchronized on-screen text labels and (optionally) a natural-sounding
voice narration.

Powered by a **two-stage LLM pipeline** (planning → code-gen) with three
vision-LLM QA stages: layout overlap detection, audio-visual sync verification,
and repair loops that send feedback back to the code-gen LLM until it converges.

Powered by:
- **[Claude Sonnet 4.6](https://openrouter.ai/anthropic/claude-sonnet-4.6)** via OpenRouter for planning, code generation, and repair (default — strong Manim output); **[Gemini 2.5 Pro](https://openrouter.ai/google/gemini-2.5-pro)** for vision QA. Override with `INTELIBOARD_MODEL=deepseek/deepseek-v3.2` for a cheaper run.
- **[Manim Community Edition](https://docs.manim.community)** v0.20.1 for rendering
- Two skill guides injected into the system prompts:
  - **[PLANNING_SKILL.md](inteliboard/PLANNING_SKILL.md)** — pedagogy (Mayer's principles, Cognitive Load Theory, CPA scaffolding), brainstorming framework, visualization techniques, style archetypes, difficulty calibration
  - **[MANIM_SKILL.md](inteliboard/MANIM_SKILL.md)** — Manim layout, region partitioning, canvas-clearing patterns, animation pacing
- **[Microsoft Edge TTS](https://github.com/rany2/edge-tts)** (free, no key, ~100 natural voices) with word-level timestamps for sync verification
- **[Gemini 2.5 Flash Lite](https://openrouter.ai/google/gemini-2.5-flash-lite)** as a vision-LLM that audits both layout (no text overlap) and audio-visual sync (right thing on screen at the right moment)
- **Gradio** for an optional web UI

---

## Quick start

### 1. Install system dependencies (macOS)

```bash
brew install ffmpeg cairo pango pkg-config libffi
```

### 2. (Optional) Install BasicTeX for math equations

Required only if you want `MathTex` (Pythagorean theorem, Euler's identity,
anything with rendered formulas):

```bash
brew install --cask basictex
eval "$(/usr/libexec/path_helper)"

sudo tlmgr update --self
sudo tlmgr install standalone preview doublestroke ms setspace rsfs \
    relsize ragged2e fundus-calligra microtype wasysym physics dvisvgm \
    jknapltx wasy cm-super
```

The first `MathTex` render takes 60–90s while LaTeX builds its package cache;
subsequent runs are 15–30s at `-qm`. Skip this step if you only want
geometry/shape animations.

### 3. Set up the Python environment

```bash
cd "InteliBoard AI"
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 4. Add your API key

Copy `.env.example` to `.env` and fill in your OpenRouter API key (get one at
[openrouter.ai/keys](https://openrouter.ai/keys)):

```bash
cp .env.example .env
# Edit .env and set OPENROUTER_API_KEY=sk-or-v1-...
```

### 5. Generate your first video

```bash
python main.py "explain the Pythagorean theorem"
```

The rendered video lands in `output/`.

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
| `--length {auto,short,medium,long}` | `auto` | `short`=15-30s, `medium`=30-60s, `long`=60-120s. Hard cap is 2 minutes. |
| `--style {auto,technical,storytelling,socratic,example-driven,visual-first,historical}` | `auto` | Explanation archetype |
| `--no-planning` | off | Skip the planning phase (faster + cheaper, lower quality) |
| `--quality {l,m,h}` | `m` | l=480p15, m=720p30, h=1080p60 |
| `--model` | `$INTELIBOARD_MODEL` or `anthropic/claude-sonnet-4.6` | Used for both planning and code-gen |
| `--max-retries` | `3` | Repair attempts on render / layout / sync failure |
| `--output-dir` | `output` | Where the `.mp4`, `.py`, and `.plan.json` land |
| `--no-open` | off | Skip auto-launching QuickTime |
| `--narrate` | off | Add a TTS voiceover and mux onto the video |
| `--voice` | `en-US-AndrewNeural` | Any Edge TTS voice ID. List with `python -m edge_tts --list-voices` |
| `--no-strict-layout` | off | Disable the vision-LLM overlap check |
| `--no-strict-sync` | off | Disable the post-render audio-visual sync check |
| `--no-strict-precheck` | off | Disable pre-render static + semantic checks |
| `--precheck-model` | `google/gemini-2.5-flash-lite` | Model used for the pre-render semantic review |
| `--vision-model` | `google/gemini-2.5-flash-lite` | Vision model used by both QA stages |

The rendered video lands at `output/<SceneName>.mp4` and the source Manim code
at `output/<SceneName>.py` (useful for tweaking by hand).

### Web UI (Gradio)

```bash
python web.py
```

InteliBoard ships with a lightweight Gradio interface for users who prefer
clicking over the CLI. It opens at `http://localhost:7860` — paste your
concept, pick quality and style settings, optionally enable narration, then
click **Generate**. The rendered video appears inline once it's done, with
the same files saved to `output/` as the CLI.

---

## Visualization catalog

`visualization_db/` contains 40 pre-validated Manim snippets used as templates
during code generation.

| Category | Count | Examples |
|---|---|---|
| **Primitives** | 21 | `circle`, `axes`, `mathtex`, `number-plane`, `brace` |
| **Animations** | 7 | `transform-matching-tex`, `lagged-start`, `value-tracker` |
| **Compositions** | 12 | `pythagorean-squares`, `unit-circle-sine`, `taylor-series`, `gradient-descent`, `bayes-grid` |

Each entry includes a runnable `code.py`, a `description.md` with metadata
(id, keywords, primitives, when-to-use), and a rendered `render.mp4` you can
preview in QuickTime.

Rebuild the catalog after editing entries:

```bash
python -m inteliboard.viz_catalog --build    # regenerate catalog.json + README.md
python -m inteliboard.viz_catalog --render   # render every code.py to render.mp4
```

---

## Troubleshooting

**`! LaTeX Error: File 'standalone.cls' not found`**
Missing LaTeX packages. Run the `tlmgr install` command from Quick start step 2.

**`Render failed after all retries.`**
The LLM produced uncompilable Manim code 4 times in a row. Common causes:
- Deprecated API (try `--model moonshotai/kimi-k2-thinking`)
- Missing LaTeX packages (install BasicTeX)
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

---

## License

MIT — see [LICENSE](LICENSE).
