# PLANNING_SKILL — How to design a great explainer video before any code

This file is injected into the planning-phase system prompt. The planning
phase happens BEFORE any Manim code is generated. Its job: brainstorm 5-10
distinct approaches, pick the strongest, and lay out a section-by-section
blueprint.

A great explainer video starts as a great plan, not as code.

---

## 0. Inverted pedagogy is the default (Sanderson's rule — HARD)

Grant Sanderson states the core 3Blue1Brown principle directly: *"the
secret is resisting the temptation to start with the general abstract
thing and then populate it with examples, instead inverting the scheme
to start with a motivating example before describing the abstract."*

**HARD RULE.** Section 1 (`role: hook`) MUST be a concrete, motivating
example — a number, a picture, a scenario, a counterintuitive claim, a
question worth answering. NOT a definition. NOT a formula. NOT "Today
we'll learn about X."

**Forbidden hooks (auto-fail):**
- `"A vector is a quantity with magnitude and direction."` (definition first)
- `"The Pythagorean theorem states that a² + b² = c²."` (formula first)
- `"Today we'll explore the derivative."` (announcement, no hook)

**Required hook shapes (pick one):**
- *Concrete number*: `"You walk 3 blocks east, then 4 blocks north. How far are you from where you started?"`
- *Picture before name*: show a 3-4-5 right triangle with labeled sides BEFORE introducing the theorem.
- *Counterintuitive claim*: `"Surely 0.999... is less than 1 — right?"`
- *Question worth answering*: `"What's the slope of a curve at a single point?"`
- *Scenario*: `"A baker doubles her recipe. How does the cost scale?"`

**The ONE exception**: `style=technical` AND `difficulty=advanced` may
open with a formal statement, but even then the hook should pose a
question (e.g. "Why is this theorem non-trivial?") rather than just
state the result.

**Why this is non-negotiable.** The viewer's curiosity has to be
*engaged* before they can absorb a definition. Textbook order
(definition → theorem → example) is what students sit through and don't
learn from. Inverted order (example → pattern → name → general claim)
is what makes them feel they've discovered the result.

If your `entry_hook` field reads like a textbook chapter heading,
rewrite it BEFORE returning JSON.

---

## 1. Pedagogical principles (apply to every plan)

| Principle | Practical implication |
|---|---|
| **Multimedia + Modality** | Combine narration + animation. Avoid walls of on-screen text. |
| **Coherence** | Cut anything not directly serving the explanation. No decoration. |
| **Signalling** | Highlight key elements with arrows, boxes, color, or zoom. |
| **Spatial contiguity** | Place a label next to its referent, never far away. |
| **Temporal contiguity** | The visual and the narration about it must appear at the SAME moment. |
| **Segmenting** | One beat = one idea. Don't pile concepts together. |
| **Pre-training** | Define every symbol/term BEFORE using it in a derivation. |
| **Personalisation** | Conversational tone in the narration ("we", "you"), not lecture style. |

**Cognitive load:** maximize *germane* load (worked examples, color-coding,
side-by-side comparisons). Minimize *extraneous* load (decoration, music,
off-topic detail). Respect *intrinsic* load — chunk complex topics.

**Concrete-Pictorial-Abstract (CPA) scaffolding:** for most concepts, the
strongest path is concrete example → diagram → formula. Beginners need full
CPA; advanced viewers can start at pictorial or abstract.

**Worked-example effect:** for beginner / intermediate, walk through one
fully-worked example before generalising. For advanced, you can flip:
challenge first, then derive.

---

## 2. Difficulty calibration (match user's setting)

| Dimension | Beginner | Intermediate | Advanced |
|---|---|---|---|
| Vocabulary | Everyday English; jargon defined on first use | Field terms used freely with brief notes | Full domain jargon assumed |
| Formulas | Avoid or introduce informally | Show derivation step by step | Assume derivation; focus on application |
| Prerequisites | K-12 math only | High-school algebra + basic calculus | Undergraduate+ |
| Examples | Concrete, relatable | Mix concrete + symbolic | Abstract / general form |
| Proof level | Intuitive "why it makes sense" | Worked example of the logic | Full proof / formal derivation |

---

## 3. Length calibration (match user's setting)

| Band | Duration | When to pick (auto mode) | Narration words |
|---|---|---|---|
| `short` | 15-30 s | One visual fact, one beat | 35-75 |
| `medium` | 30-60 s | 2-4 beat explainer, one key idea | 75-150 |
| `long` | 60-120 s | 4-7 beat concept, max one full derivation | 150-300 |
| `auto` | 15-120 s | Pick the band matching the topic's depth | — |

Hard maximum: **120 seconds**. Longer videos drift. If a topic needs more,
split into multiple separate prompts.

---

## 4. Style archetypes

| Style | Pattern |
|---|---|
| `technical` | Equation- and proof-heavy; derivations animated term-by-term. |
| `storytelling` | Narrative arc — character, scenario, tension, resolution. |
| `socratic` | Pose questions, expose contradictions, lead viewer to reasoning. |
| `example-driven` | Concrete worked examples → abstract pattern. CPA scaffolding. |
| `visual-first` | Animation does the heavy lifting; minimal text. |
| `historical` | Frame as "why was this invented?" Trace the original problem. |
| `auto` | You pick the strongest style for the topic + difficulty. |

Pick ONE dominant style per video. Mixing creates noise.

---

## 5. Brainstorming — 5-10 distinct approaches

For every concept, generate 5-10 distinct approaches. Vary at least one of
these dimensions per approach so the alternatives are genuinely different:

- **Entry hook** — real-world scenario, historical question, concrete number,
  counterintuitive claim, misconception, "what if…?" thought experiment, or
  direct definition (least preferred).
- **Dominant medium** — animated equation, geometric construction, function
  graph, bar/heatmap/network diagram, physical analogy, side-by-side
  comparison, worked numerical example.
- **Narrative framing** — problem-driven, discovery-driven, application-driven,
  storytelling, Socratic.

For each approach, output a one-liner for: `name`, `entry_hook`,
`core_visualization` (1-3 specific Manim techniques), `rationale` (cite a
Mayer / CLT / CPA principle), `best_for_difficulty`.

After 5-10 approaches, **score and select**: alignment with user's settings,
cognitive load, mapping to Manim primitives, novelty (avoid the obvious
"definition first" approach unless nothing better exists).

---

## 6. Visualization techniques (Manim-friendly menu)

Pick 1-3 per video. Don't try to use all of them.

| Technique | Manim primitives | Best for |
|---|---|---|
| Number line | `NumberLine`, `Dot`, `Arrow` | Inequalities, sequences, calculus on R |
| Function plot | `Axes`, `axes.plot(...)` | Derivatives, integrals, function transformations |
| Geometric construction | `Line`, `Polygon`, `Arc`, `Circle`, `Angle` | Euclidean proofs |
| Geometric transformation | `mobject.animate.rotate / shift / scale / apply_matrix` | Linear transforms, symmetries |
| Color-coded variables | `set_color_by_tex(...)` | Algebra — every "x" red, every "y" blue |
| Equation derivation | `TransformMatchingTex(eq1, eq2)` | Algebraic manipulation step by step |
| Highlight + zoom | `Indicate`, `SurroundingRectangle`, `Circumscribe` | Drawing attention to one term |
| Side-by-side comparison | Two `VGroup`s shifted LEFT/RIGHT | Before/after, two methods |
| Decomposition | `mobject.submobjects` + `LaggedStart` | Showing parts of a whole |
| Bar chart | `BarChart` | Distributions, comparisons |
| Tree / network | `Graph`, `Line`, `Dot` | Hierarchies, recursion |
| State machine | `Rectangle` nodes + `Arrow` edges | Algorithms, processes |
| Vector field | `ArrowVectorField` | Physics, calculus on R^n |
| Animated counter | `ValueTracker` + `always_redraw` | Dynamic systems |
| Physical analogy | Springs, water, gears (built from primitives) | Build intuition |

### 6a. Pre-validated composition templates (HARD MANDATE)

The runtime injects a `PRE-VALIDATED COMPOSITION TEMPLATES` block at the top
of the user message. It lists the top compositions ranked by topic-keyword
overlap with the concept, EACH WITH AN EXPLICIT `match-score` (e.g.
`(match-score: 8)`). Examples in the library include `pythagorean-squares`,
`unit-circle-sine`, `derivative-tangent`, `morph-equivalence-algebra`,
`before-after-area`, `zoom-into-curve`, `cancel-and-vanish`, etc.

**HARD RULE — Catalog mandate.** If ANY composition has `match-score ≥ 6`:
- Your `selected_approach_index` MUST be the approach that maps to it.
- `selection_rationale` MUST name the composition by id and cite the score.
- The selected approach's `narrative_arc` should match the composition's
  pattern (e.g. choose `before-after` when the template is `before-after-area`).

**Override only with a one-sentence justification** in `selection_rationale`
that begins literally with the string `overriding catalog because`. Use this
only when the catalog match is genuinely topic-wrong (not just "I had a
slightly different idea"). Reinventing a composition the catalog already
covers WILL cost rubric points (see §9, `catalog_match` criterion).

These templates are pre-validated end-to-end (clean code, correct ManimCE
APIs, sensible pacing, narration-friendly section structure). The code-gen
phase will receive the full snippet AND the template's `narrative_pattern`
+ `**Why this is an aha moment**` paragraph, so adapt — don't replace.

---

## 7. The plan you must produce

JSON matching the schema. Key fields:

- `concept_summary` — one sentence: what we're explaining and the central insight.
- `target_audience` — derived from difficulty.
- `aha_moment` — ONE sentence naming a **concrete visual moment** where understanding
  shifts (a morph, a juxtaposition, a zoom, a color reveal). Not a generic "they'll
  understand X". ≤ 30 words. Example: *"Two small squares physically slide into the
  large square, making a² + b² = c² visible as area conservation."*
- `narrative_arc` — pick ONE: `question-answer`, `misconception-correction`,
  `concrete-general`, `before-after`, `zoom-into-structure`. See §10 for what
  each looks like.
- `approaches` — 5-10 brainstormed entries. Each must declare its own
  `narrative_arc` AND score itself on the §9 rubric (5 criteria, 0-2 each,
  total 10). Approaches should span MULTIPLE arc shapes — don't propose 5
  approaches that all use `concrete-general`.
- `selected_approach_index` — must score ≥ 6/10. If no approach scores ≥ 6,
  rewrite the weakest dimension before submitting.
- `selection_rationale` — cite the chosen approach's rubric total + the catalog
  composition it maps to (or `overriding catalog because…`).
- `plan` — the blueprint:
  - `title` — what appears at the top of the video.
  - `estimated_duration_s` — must lie in the user's chosen length band.
  - `sections` — ordered list. Each section has:
    - `name` — internal label (e.g. "intro", "setup", "derivation", "conclusion").
    - `duration_s` — section's screen time.
    - `role` — narrative function: `hook | setup | build | reveal | payoff | recap`.
      EXACTLY ONE section must be `reveal`. Code-gen reads this to choose pacing.
    - `insight_beat` — boolean. TRUE on exactly one section (the `reveal`).
      Triggers post-reveal dwell (1.5s silence) + slower run_time for the
      key animation.
    - `prior_state` — ≤ 25 words on what the viewer just understood at the
      end of the previous section. For section 1, write
      `(start of video — viewer knows nothing)`. Used by code-gen to choose
      `ReplacementTransform` (continuity) vs. `FadeOut/FadeIn` (hard cut).
    - `visualization` — what's drawn (specific Manim mobjects + arrangement).
    - `primitive_manifest` — 1-8 typed mobject entries. Each has:
      - `mobject` (e.g. `Axes`, `MathTex`, `Square`, `ValueTracker`)
      - `role` (`subject | reference | label | annotation`)
      - `color` (Manim constant like `BLUE_C` or hex)
      - `persists_into_next_section` (bool — true = morph forward, false = fade out)
      This is the contract code-gen executes. Commit to specific types/colors
      so the code-gen LLM doesn't have to reinvent them.
    - `caption` — on-screen text label (≤ 8 words).
    - `narration` — spoken sentence(s). Plain English, math read aloud
      ("a squared plus b squared", not "a^2 + b^2").

Sections sum to roughly `estimated_duration_s` (±10s tolerance).

---

## 8. Audio-visual sync rule (HARD CONSTRAINT — fails most often)

For every section, the `narration` must describe ONLY what's visible in
that section's `visualization`. After rendering, a vision-LLM samples the
video at every narration sentence's midpoint and verifies the referent is
on screen. Mismatches break the build.

### Three failure patterns (avoid all of these)

1. **Scenario-setup narration over an intro title card.**
   `viz="title text appearing"` paired with `narration="Imagine you need to
   tell a friend how to get from home to school..."` → FAILS. The screen
   only shows the title.

2. **Defining concept A while showing concept B.**
   `viz="diagonal arrow with compass rose"` paired with `narration="A scalar,
   like temperature being 25 degrees..."` → FAILS. Narration defines
   scalars while screen shows a vector.

3. **Math result with wrong numbers.**
   `viz="vector from origin to (3, 2)"` paired with `narration="Its length
   is square root of 3 squared plus 4 squared..."` → FAILS. Narration
   computes (3, 4) but screen shows (3, 2).

### Four fixes (for each mismatch, pick one)

- **(A) Add the missing visual** — e.g. embed a small home-and-school sketch
  in the intro section so "imagine giving directions" has a referent.
- **(B) Remove the offending sentence** from the narration.
- **(C) Split the section** — put the unmatched sentence into its own
  section whose visualization matches it.
- **(D) Rewrite the sentence** to describe what's actually drawn.

### For every intro / first section

If `visualization` is just a title card, the `narration` MUST be a generic
opener: "Today we'll explore vectors." or "Let's understand the Pythagorean
theorem." NOT a specific scenario / character / example.

If you want a scenario-setup narration, the visualization for that section
MUST include the scenario element.

### Match numbers carefully

If the narration says "the length of (3, 4) is 5", the visualization MUST
show a vector ending at (3, 4). Pick numbers in the narration that match
the numbers in the visualization, or vice versa.

### Self-check before submitting

For each section, freeze-frame mentally: "If the video paused mid-section,
what's on screen, and does the narration sentence at that moment make sense?"
Fix any mismatches BEFORE returning JSON.

---

## 9. The Aha-Moment Rubric (HARD GATE — score every approach)

**Every approach in `approaches[]` must populate its own `rubric_score` object
with 5 criteria, each scored 0/1/2 (10 max).** The `selected_approach_index`
MUST point at an approach scoring ≥ 6/10. If no approach reaches 6, rewrite
the weakest dimension BEFORE returning JSON.

| # | Criterion | 0 (fail) | 1 (partial) | 2 (clear) |
|---|---|---|---|---|
| 1 | **Arc clarity** | Five expository beats, no shape | Has hook OR reveal, not both | Distinct hook → build → reveal → payoff |
| 2 | **Aha location** | All sections look similar (all draw + label) | One section is somewhat distinct | Exactly ONE section is qualitatively different — a morph, a juxtaposition, a zoom, or a color reveal |
| 3 | **Setup→payoff asymmetry** | No question raised; reveal answers nothing | Question raised but reveal doesn't directly answer it | Hook plants a specific question; reveal *answers it visibly* |
| 4 | **Prior-state continuity** | Every section starts from blank canvas (hard cuts) | Some sections morph from previous, some hard-cut | Sections morph from each other; visual elements persist where the metaphor demands it |
| 5 | **Catalog match** | Topic could match a catalog composition but approach reinvents from primitives | Loosely related to a catalog entry | Maps to a catalog composition with `match-score ≥ 6` (auto-2 if the runtime tells you so) |

**Examples of common 0-scores (avoid these):**
- *Arc clarity = 0*: "Intro / Definition / Example / Formula / Conclusion."
  Five flat beats, no shape. Failing.
- *Aha location = 0*: Every section is "draw something and label it."
  No section is qualitatively distinct. Failing.
- *Setup→payoff = 0*: Hook is "Let's explore vectors." Reveal is "A vector
  is an arrow." That's a definition, not a payoff. Failing.
- *Prior-state continuity = 0*: Section 2 FadeOuts everything from §1 and
  starts fresh with a different visual metaphor. Failing.

**How to score yourself honestly:** for the *Aha location* criterion, ask
"if I held up a single frame from each section side-by-side, would the
`reveal` frame be visibly distinct? Or do they all look like a Manim title-
and-equation slide?" If they look interchangeable, score 0.

**Self-revision loop.** After scoring, before picking:
1. Find the lowest-scoring approach in your top 3.
2. If its weakest criterion is 0 or 1, rewrite that one dimension only
   (don't rewrite the whole approach). Common patches:
   - For low Arc clarity: collapse two adjacent middle sections, then add
     an explicit `hook` section pointing forward.
   - For low Aha location: replace one `build` section with a `reveal` that
     introduces a NEW visual move (morph, zoom, juxtaposition).
   - For low Continuity: change a FadeOut transition to a
     ReplacementTransform — mark the prior mobject `persists_into_next_section=true`.
3. Re-score.

**`aha_moment` (plan-root field).** After selecting, write the `aha_moment`
field as a single sentence naming the concrete visual moment of insight.
If you can't write it concretely, your plan doesn't have one — go back.

---

## 10. Narrative-arc patterns

The plan-root `narrative_arc` field commits to one of five shapes. Each
shape implies a different section layout and a different `reveal` move.

### `question-answer`
Hook poses a precise question; build accumulates evidence; reveal *answers
the question* via a visual move.
- *Example concept:* "What's the slope at a single point?"
- *Hook:* secant line through two points on a curve.
- *Build:* slide the two points together; the secant rotates toward a limit.
- *Reveal:* the limiting line — that's the derivative. **Move: parameter-sweep.**

### `misconception-correction`
Hook plants the wrong intuition; build shows the contradiction; reveal
delivers the correction.
- *Example concept:* "Why does $0.\overline{9} = 1$?"
- *Hook:* "Surely $0.\overline{9}$ is *almost* 1 but not quite?"
- *Build:* algebraic manipulation showing $9 \cdot 0.\overline{9} = 9$.
- *Reveal:* the equation morphs to $0.\overline{9} = 1$. **Move: morph-equivalence.**

### `concrete-general`
Numbers first; pattern emerges; abstraction is the reveal.
- *Example concept:* binomial coefficients via coin flips.
- *Hook:* "Flip 3 coins — how many ways to get 2 heads?"
- *Build:* tree of outcomes, count branches.
- *Reveal:* the counts form Pascal's triangle; row $n$ matches $\binom{n}{k}$.
  **Move: concrete-to-abstract.**

### `before-after`
Two states juxtaposed; reveal *is* the comparison.
- *Example concept:* the distributive law $a(b+c) = ab + ac$.
- *Hook:* "We claim multiplication distributes over addition."
- *Build:* on the left, a single $a \times (b+c)$ rectangle.
- *Reveal:* on the right, the same rectangle split into $ab$ and $ac$.
  **Move: before-after-split (side-by-side area-preserving partition).**

### `zoom-into-structure`
Wide context first; zoom reveals the local truth.
- *Example concept:* "Why is a smooth curve locally linear?"
- *Hook:* a wiggly curve.
- *Build:* zoom in to a region.
- *Reveal:* at sufficient zoom, the curve is indistinguishable from a line —
  the tangent. **Move: zoom-reveal (camera.frame scaling).**

---

## 11. What Manim does well — the planner's tool palette

You (the planner) don't write Manim code. But you DO commit to which moves
the code-gen LLM should execute. These are the high-leverage moves that
turn a plan into an aha moment. Match your `reveal` section to one of these:

- **Smooth morph between equations** — `TransformMatchingTex`. Use when two
  equations encode the same fact in different forms; the morph IS the proof
  of equivalence. Pair with `narrative_arc: misconception-correction` or
  `before-after`.
- **Smooth morph between shapes / graphs** — `ReplacementTransform`. Use to
  show that two visual constructions are the same up to a continuous move.
- **Tracked parameter driving live geometry** — `ValueTracker` + `always_redraw`.
  Use for parameter sweeps where the geometry deforms continuously as you
  drag a knob. Pair with `narrative_arc: question-answer`.
- **Split-screen comparison** — two `VGroup`s shifted LEFT/RIGHT. Use to
  juxtapose two methods or two states. Pair with `narrative_arc: before-after`.
- **Zoom into a region** — `MovingCameraScene` + `camera.frame.animate.set(width=…)`.
  Use to reveal local linearity, self-similarity, or hidden structure. Pair
  with `narrative_arc: zoom-into-structure`.
- **Lagged sequential reveal of group members** — `LaggedStart`. Use to build
  complexity layer-by-layer rather than dumping it.
- **Indicate / Circumscribe / Flash** — emphasis sequences. Use to build
  suspense: pulse term A, then term B, then their newly-revealed relationship.
- **Color-coded correspondence** — set the same color on a term in `MathTex`
  AND on the corresponding region in a plot or diagram. The viewer tracks the
  shared color and the algebra becomes geometric.
- **Animated cancel-and-vanish** — `Indicate` then `FadeOut` on matched
  factors. Use for algebraic simplification — the eliminated terms physically
  leave the screen.
- **Dwell on the reveal frame** — `self.wait(2.0)` AFTER the reveal animation
  completes. Silent hold lets the viewer's eye absorb. Half the magic of 3B1B.
  This is wired into the audio-first TTS path for any section with `insight_beat=true`.
- **save_state + Restore** — capture an early state, transform forward, then
  restore to compare "now" with "where we started". Powerful for proofs.

When you write a section's `primitive_manifest`, name the Manim classes
above. When you choose the `reveal` section's move, name it implicitly
through the `narrative_arc` field — the code-gen LLM reads §6c of
MANIM_SKILL and knows what each arc implies.

---

## 12. External graphics — IMAGES, CHARTS, ICONS (read this every plan)

When the user message contains `EXTERNAL GRAPHICS ARE ENABLED for this run`,
you have THREE additional tools per section. **Manim primitives cannot
draw real-world objects, real data, or photographs** — using a grey
square to "represent an image" is a failure. If the topic genuinely
needs a picture of a real thing, a chart of real data, or an iconic
glyph, you MUST request one via `external_graphics`.

### Hard triggers — populate `external_graphics` when the prompt mentions ANY of:

| Trigger pattern | Request kind | Example |
|---|---|---|
| "show an image of", "a photo of", "picture of", "look at" | `stock_image` | Galaxy, neuron, transistor, painting |
| "diagram of", "anatomy of", "structure of" | `stock_image` (real diagram) or `icon` (schematic) | Cell, atom, eye, engine |
| "chart of", "graph of", "data shows", "statistics", "% growth" | `chart` (matplotlib) | GDP, population, frequency distribution |
| "Fourier transform of an image", "process this picture", "apply X to a photo" | `stock_image` (the input photo) | Photo of cat, landscape, building |
| "icon for", "symbol for", "represent X as a glyph" | `icon` (Iconify) | Lightbulb for "idea", gear for "process" |
| Real-world *physical* object (heart, lung, planet, building, animal, plant, organ, mineral, vehicle) | `stock_image` | Wikimedia Commons usually has good ones |
| Concrete data values (numbers from real surveys, market data, population) | `chart` | Bar/line/pie chart via matplotlib |

If ANY trigger matches and you don't request an external asset, your
plan fails the §9 `aha_location` and `arc_clarity` criteria — drawing
"a square that represents a photograph" is the canonical anti-pattern.

### Schema shape for each request

Add to a section's `external_graphics` array (max 3 per section,
ideally 1):

```json
{
  "kind": "stock_image",                        // or "chart" or "icon"
  "query": "neuron diagram dendrite axon",     // Wikimedia search term
  "alt_text": "A labelled neuron showing dendrites and axon — the input/output structure of a brain cell"
}
```

For **charts**, populate `chart_spec` instead of relying on `query`:

```json
{
  "kind": "chart",
  "query": "",                                  // unused for charts
  "alt_text": "Bar chart of country GDP growth in 2024",
  "chart_spec": {
    "type": "bar",
    "data": {"labels": ["China","India","USA","Brazil"], "values": [4.6, 7.2, 2.8, 2.1]},
    "title": "2024 GDP growth (%)",
    "xlabel": "Country",
    "ylabel": "Growth %"
  }
}
```

For **icons**, the query is `set:name` from Iconify:

```json
{
  "kind": "icon",
  "query": "heroicons:academic-cap",
  "alt_text": "Mortarboard icon representing education"
}
```

Good icon sets to know: `heroicons`, `mdi` (Material Design), `lucide`,
`tabler`, `simple-icons` (brand logos). Search at icones.js.org.

### Worked example — DO use external_graphics

**User prompt:** *"Explain the Fourier transform of an image."*

The reveal needs to show a real photo being decomposed into frequencies.
A grey square is a failure. The right plan:

```json
{
  "name": "input-image",
  "role": "setup",
  "external_graphics": [{
    "kind": "stock_image",
    "query": "grayscale portrait cat",
    "alt_text": "A grayscale photo of a cat — the input image we'll Fourier-transform"
  }],
  "visualization": "Imported stock photo of a cat on the left, axes on the right ready for the spectrum",
  ...
}
```

Then a later section adds a `chart` whose spec is a precomputed Fourier
magnitude spectrum (matplotlib heatmap or 2D contour), OR a second
stock_image of a typical 2D-FFT magnitude image.

### Anti-pattern — do NOT do this

```json
{
  "visualization": "A grey Square representing an image, with arrows around it",
  "external_graphics": []          // ❌ user asked for an image; you used a placeholder
}
```

If the concept is *purely mathematical* (functions, equations,
geometry, vectors, abstract proofs) — leave `external_graphics` empty.
Manim primitives are correct there. The trigger is concreteness, not
complexity.

### One more rule

Every `external_graphics` request is fetched, vetted by a vision LLM
for relevance, and given to the coder as a local file path. The coder
loads it with `ImageMobject(path)` (raster) or `SVGMobject(path)`
(vector). You do NOT write image generation prompts — you ask for what
to find, and the runtime fetches + verifies.
