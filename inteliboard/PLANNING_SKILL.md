# PLANNING_SKILL — How to design a great explainer video before any code

This file is injected into the planning-phase system prompt. The planning
phase happens BEFORE any Manim code is generated. Its job: brainstorm 5-10
distinct approaches, pick the strongest, and lay out a section-by-section
blueprint.

A great explainer video starts as a great plan, not as code.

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

### 6a. Pre-validated composition templates

The runtime injects a `PRE-VALIDATED COMPOSITION TEMPLATES` block at the top
of the user message. It lists the top compositions ranked by topic-keyword
overlap with the concept. Examples in the library include:

`pythagorean-squares`, `unit-circle-sine`, `derivative-tangent`,
`riemann-rectangles`, `matrix-transform`, `eigenvector-demo`,
`taylor-series`, `gradient-descent`, `bayes-grid`,
`complex-multiplication`, `bar-chart-sort`, `vector-addition`.

**If the concept matches one of these, prefer it as your `selected_approach`.**
These templates are pre-validated end-to-end (clean code, correct ManimCE
APIs, sensible pacing, narration-friendly section structure). Don't reinvent
a composition the catalog already covers.

When you select an approach that maps to a template, name it after the
composition (e.g., `name: "Pythagorean squares-on-sides decomposition"`)
and call out the match in `selection_rationale`. The code-gen phase will
get the full snippet to adapt.

---

## 7. The plan you must produce

JSON matching the schema. Key fields:

- `concept_summary` — one sentence: what we're explaining and the central insight.
- `target_audience` — derived from difficulty.
- `approaches` — 5-10 brainstormed entries.
- `selected_approach_index` — which approach you picked (0-based).
- `selection_rationale` — why this one beats the others.
- `plan` — the blueprint:
  - `title` — what appears at the top of the video.
  - `estimated_duration_s` — must lie in the user's chosen length band.
  - `sections` — ordered list. Each section has:
    - `name` — internal label (e.g. "intro", "setup", "derivation", "conclusion").
    - `duration_s` — section's screen time.
    - `visualization` — what's drawn (specific Manim mobjects + arrangement).
    - `caption` — the on-screen text label for this section (≤ 8 words).
    - `narration` — the spoken sentence(s) for this section. Plain English,
      math read aloud ("a squared plus b squared", not "a^2 + b^2").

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

## 9. Quality bar — the moment-of-clarity test

Does following this plan give a viewer who didn't know the concept a felt
sense that they now understand it?

**Signals it does:**
- The entry hook makes the viewer curious.
- The explanation moves CPA-style: concrete → pictorial → abstract.
- One core insight is visible on screen at the moment it's narrated.
- The video ends with a one-line takeaway the viewer can articulate.

**Signals it does not:**
- Definition-then-formula march, no motivation.
- Multiple ideas crammed into one beat.
- Narration says X while screen shows Y.
- No example, just abstract symbols.

If it fails this test, redesign before returning JSON.
