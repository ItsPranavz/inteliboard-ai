# InteliBoard AI — HTTP API

InteliBoard exposes **two POST endpoints** for end-to-end video
generation, served by a FastAPI app at `http://localhost:7860/`:

| Endpoint | Purpose |
|---|---|
| `POST /api/get_questions` | Step 1 — fetch clarifying questions for a concept |
| `POST /api/render_video` | Step 2 — run the full render pipeline |

## Interactive docs (recommended)

The FastAPI app generates **complete, machine-readable OpenAPI docs** out
of the box. Every parameter has a real description, real type, and real
default. Every response field is named and typed.

| URL | What you get |
|---|---|
| `http://localhost:7860/docs` | Swagger UI — try-it-out forms in your browser |
| `http://localhost:7860/redoc` | ReDoc — clean print-style reference |
| `http://localhost:7860/openapi.json` | Raw OpenAPI 3.1 schema (codegen-friendly) |

**Use `/docs` as the primary source of truth.** It auto-updates with the
code. The reference below is a hand-written summary; the docs page is
canonical.

## Note on the Gradio web UI

The Gradio interface lives at `http://localhost:7860/` (root). Its
internal click handlers (`on_create`, `on_generate`) are **not part of
the public API** — they're tied to a stateful, yield-based UI flow that
isn't useful as an HTTP API. Older clients (`gradio_client`) might
auto-discover them; ignore them. Only the two FastAPI endpoints above
are supported.

---

## Overview — the two-step flow

```
┌─────────────────────────┐        ┌─────────────────────────┐
│ POST /api/get_questions │  ───►  │ POST /api/render_video  │
│                         │        │                         │
│ concept + 4 settings    │        │ concept + 5 response_N  │
│                         │        │  + 17 settings          │
│ ◄──── questions[]       │        │                         │
│       max_responses=5   │        │ ◄──── mp4_path          │
└─────────────────────────┘        └─────────────────────────┘
```

The first endpoint returns up to **5 clarifying questions** for the
given concept. You display them, collect answers, then send those
answers back as `response_1`..`response_5` in the second endpoint.

Both endpoints can be called independently:
- If you don't want clarifying questions, **skip step 1 entirely** and
  call `/api/render_video` directly with the responses left as empty
  strings. The pipeline still runs.
- If you want only the questions for analysis (without rendering),
  just call `/api/get_questions`.

---

## Endpoint 1 — `POST /api/get_questions`

**Returns clarifying questions for a concept.** One DeepSeek planning
call (~$0.0005). Always returns the same JSON shape — even on failure.

### Request

```json
{
  "concept": "Explain the Pythagorean theorem",
  "difficulty": "intermediate",
  "length": "auto",
  "style": "auto",
  "planning_model": ""
}
```

| Field | Type | Default | Notes |
|---|---|---|---|
| `concept` | string | — | **Required.** Non-empty. |
| `difficulty` | string | `"intermediate"` | One of `beginner`, `intermediate`, `advanced`. |
| `length` | string | `"auto"` | One of `auto`, `short`, `medium`, `long`. |
| `style` | string | `"auto"` | One of `auto`, `technical`, `storytelling`, `socratic`, `example-driven`, `visual-first`, `historical`. |
| `planning_model` | string | `""` | OpenRouter model id. Empty → server default (`anthropic/claude-sonnet-4.6`). |

### Response

```json
{
  "concept": "Explain the Pythagorean theorem",
  "max_responses": 5,
  "question_count": 4,
  "questions": [
    {
      "index": 0,
      "text": "Should we start with a concrete 3-4-5 triangle or a general proof?",
      "options": ["Concrete 3-4-5", "General algebraic proof", "Both"],
      "field": "response_1"
    },
    {
      "index": 1,
      "text": "Should the reveal use the area-decomposition visualization?",
      "options": ["Yes — slide the squares", "No — algebraic morph", "Either is fine"],
      "field": "response_2"
    },
    { "index": 2, "text": "...", "options": [], "field": "response_3" },
    { "index": 3, "text": "...", "options": ["A","B"], "field": "response_4" }
  ]
}
```

| Field | Type | Notes |
|---|---|---|
| `concept` | string | Echoes the request `concept`. |
| `max_responses` | int | Always **5**. The step-2 schema has exactly 5 response slots. |
| `question_count` | int | How many questions actually came back. Can be `< max_responses`. |
| `questions[].index` | int | 0-based position. Use to keep order on your side. |
| `questions[].text` | string | The question to display to the user. |
| `questions[].options` | string[] | Multi-choice options, or `[]` for free-text. |
| `questions[].field` | string | The exact field name to use in step 2 — `response_1`, `response_2`, etc. |

### Failure mode

On any error (network, model, schema), the response includes an
`"error"` string and `question_count: 0`:

```json
{
  "concept": "",
  "max_responses": 5,
  "question_count": 0,
  "questions": [],
  "error": "concept must be a non-empty string"
}
```

---

## Endpoint 2 — `POST /api/render_video`

**Runs the full pipeline and returns paths to the generated artifacts.**
Costs $0.01–0.05 per call; takes 1–5 minutes (low quality faster).

### Request

```json
{
  "concept": "Explain the Pythagorean theorem",

  "response_1": "Concrete 3-4-5",
  "response_2": "Yes — slide the squares",
  "response_3": "",
  "response_4": "",
  "response_5": "",

  "difficulty": "intermediate",
  "length": "auto",
  "style": "auto",
  "quality": "m",

  "narrate": true,
  "voice": "en-US-AndrewNeural",

  "self_critique": false,
  "enable_graphics": false,

  "strict_layout": true,
  "strict_sync": true,
  "strict_precheck": true,
  "skip_planning": false,

  "max_retries": 3,
  "model": "",
  "planning_model": "",
  "repair_model": ""
}
```

#### Required

| Field | Type | Notes |
|---|---|---|
| `concept` | string | Same concept you used in step 1 (or skipped step 1 with). |

#### Response slots (fixed schema — always 5)

| Field | Type | Default | Notes |
|---|---|---|---|
| `response_1` | string | `""` | The answer to `questions[0]` from step 1 — or any free-text guidance. |
| `response_2` | string | `""` | Answer to `questions[1]`. |
| `response_3` | string | `""` | Answer to `questions[2]`. |
| `response_4` | string | `""` | Answer to `questions[3]`. |
| `response_5` | string | `""` | Answer to `questions[4]`. |

Empty strings are skipped silently. **You do NOT need to send all 5
responses** — only fill in the ones that have user input. The pipeline
treats each non-empty response as free-text additional context for the
planner.

#### Settings

| Field | Type | Default | Notes |
|---|---|---|---|
| `difficulty` | string | `"intermediate"` | `beginner` / `intermediate` / `advanced`. |
| `length` | string | `"auto"` | `auto` / `short` (15-30s) / `medium` (30-60s) / `long` (60-120s). |
| `style` | string | `"auto"` | See step 1. |
| `quality` | string | `"m"` | `l`=480p15 / `m`=720p30 / `h`=1080p60. |
| `narrate` | bool | `true` | Synthesize TTS voiceover and mux onto video. |
| `voice` | string | `"en-US-AndrewNeural"` | Any Edge TTS voice id. |
| `self_critique` | bool | `false` | One extra DeepSeek pass to revise the weakest rubric dimension. |
| `enable_graphics` | bool | `false` | Allow matplotlib charts / Wikimedia stock images / Iconify SVG icons. |
| `strict_layout` | bool | `true` | Run post-render vision-LLM overlap check. |
| `strict_sync` | bool | `true` | Run audio-visual sync + insight-frame + per-section semantic QA. |
| `strict_precheck` | bool | `true` | Run pre-render static + semantic checks. |
| `skip_planning` | bool | `false` | Go straight to code-gen — faster but much lower quality. |
| `max_retries` | int | `3` | Total render attempts before giving up. |
| `model` | string | `""` | Override code-gen model. Empty → `anthropic/claude-sonnet-4.6`. |
| `planning_model` | string | `""` | Override planner model. |
| `repair_model` | string | `""` | Override repair model. |

### Response

```json
{
  "ok": true,
  "mp4_path": "/Users/.../output/PythagoreanTheorem_narrated.mp4",
  "scene_path": "/Users/.../output/PythagoreanTheorem.py",
  "plan_path": "/Users/.../output/PythagoreanTheorem.plan.json",
  "narrated": true,
  "error": null
}
```

On failure:

```json
{
  "ok": false,
  "mp4_path": null,
  "scene_path": null,
  "plan_path": null,
  "narrated": false,
  "error": "render failed after retries: ..."
}
```

| Field | Type | Notes |
|---|---|---|
| `ok` | bool | `true` on success. |
| `mp4_path` | string\|null | Absolute path to the final MP4. |
| `scene_path` | string\|null | Absolute path to the generated `.py` (useful for inspection / hand-edit). |
| `plan_path` | string\|null | Absolute path to the structured plan JSON. |
| `narrated` | bool | `true` iff `_narrated.mp4` was produced (i.e. `narrate=true` and TTS succeeded). |
| `error` | string\|null | Non-null on failure. |

---

## Examples

### curl (one-liner per call)

```bash
# Step 1 — fetch clarifying questions
curl -s -X POST http://localhost:7860/api/get_questions \
  -H 'Content-Type: application/json' \
  -d '{"concept":"Explain the Pythagorean theorem","difficulty":"intermediate"}' \
  | jq

# Step 2 — render the video
curl -s -X POST http://localhost:7860/api/render_video \
  -H 'Content-Type: application/json' \
  -d '{
    "concept": "Explain the Pythagorean theorem",
    "response_1": "Concrete 3-4-5",
    "response_2": "Yes — slide the squares",
    "narrate": true,
    "self_critique": true
  }' \
  | jq
```

The `Content-Type: application/json` header matters. Empty `response_N`
slots can be omitted from the JSON body (server treats missing fields
as the default `""`).

### Python (requests)

```python
import requests

BASE = "http://localhost:7860"

# Step 1
q = requests.post(
    f"{BASE}/api/get_questions",
    json={
        "concept": "Explain the Pythagorean theorem",
        "difficulty": "intermediate",
    },
    timeout=30,
).json()
print(q["question_count"], "questions back")
for item in q["questions"]:
    print(f"  {item['field']}: {item['text']}")

# Step 2
result = requests.post(
    f"{BASE}/api/render_video",
    json={
        "concept": "Explain the Pythagorean theorem",
        "response_1": "Concrete 3-4-5",
        "response_2": "Yes — slide the squares",
        "narrate": True,
        "self_critique": True,
    },
    timeout=600,
).json()

print("ok:", result["ok"])
print("mp4:", result["mp4_path"])
```

### Generating a typed client from OpenAPI

Because `/openapi.json` is a complete OpenAPI 3.1 spec, any code
generator works. Example (TypeScript):

```bash
npx -y openapi-typescript http://localhost:7860/openapi.json -o api.d.ts
```

Or Python:

```bash
pip install openapi-python-client
openapi-python-client generate --url http://localhost:7860/openapi.json
```

You then get fully-typed client functions for `getQuestions` and
`renderVideo` with autocomplete on every field.

---

## Notes on cost and timing

- **Step 1** runs one planning call. Typical: 5–15 seconds, ~$0.0005.
- **Step 2** is the full pipeline. Typical: 1–5 minutes end-to-end. Cost
  is dominated by the code-gen model (DeepSeek Chat V3.1) plus vision
  calls for QA. With defaults, expect $0.02–0.05 per video; with
  `enable_graphics=true` and `self_critique=true`, $0.04–0.07.
- The pipeline runs **per-section semantic QA** on key sections after
  the initial render. If any section's vision score is < 7/10, the
  coder rewrites only that section and we re-render once. Passing
  sections are cached so we don't pay for repeat vision calls on them.
- All vision calls use `google/gemini-2.5-flash-lite` by default — the
  cheapest tier capable enough for these checks.

## When the schema can change

`max_responses` is **guaranteed to stay at 5** until a major-version
bump. New optional fields may be added to the response payload; old
fields will not be removed without a major-version note in this file.
