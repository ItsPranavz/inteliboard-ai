# MANIM_SKILL — Manim Community Edition v0.20.1 patterns

This file is injected into the code-gen system prompt. It is the single
source of truth for *how* to write Manim. The planning phase decides *what*
to draw and say; this file decides *how* to draw it cleanly.

Distilled from `3b1b/videos` (Grant Sanderson's production code, manimgl —
translated to manimce here) and `adithya-s-k/manim_skill` (MIT licensed).

---

## 0a. The visualization catalog (read this first)

The runtime injects a `VISUALIZATION CATALOG` block into the user message
listing every primitive, animation, and topic composition you have. Each
entry has a topic-keyword list, a primitives list, and (for compositions
ranked highest by topic overlap) a code snippet.

**Use that block as your tool palette.** Two precedence rules:

1. **If a composition matches the topic, use its snippet as the structural
   backbone of your scene.** Adapt it to the requested length, style, and
   narration — but don't reinvent geometry the template already gets right.
   Example: for "Pythagorean theorem" the catalog gives you
   `pythagorean-squares`; lift its triangle + squares + TransformMatchingTex
   pattern, then attach the user's specific narration and timing.

2. **For everything else, compose from the listed primitives + animations.**
   Their snippets are the *correct* ManimCE syntax for each tool — no
   ManimGL APIs, no shadowed mobject names, no per-frame MathTex inside
   updaters. Pattern-match against them when in doubt about the API.

---

## 0. Frame bounds

```
Frame: 14.222 wide × 8.0 tall
x ∈ [-7.1, 7.1]    y ∈ [-4, 4]
```

Anything past these edges is invisible. Plan all geometry inside.

---

## 1. Three-region layout (HARD — overlap is the #1 visual bug)

```
┌──────────────────────────────────┐   y ≈ +3.6 to +3.9
│  TITLE BAND   to_edge(UP, buff=0.5)
├──────────────────────────────────┤   y ≈ +3.0
│
│  MAIN CONTENT (centered or two-column)
│                                              ← reserved for the active visual
├──────────────────────────────────┤   y ≈ -3.0
│  CAPTION BAND   to_edge(DOWN, buff=0.5)
└──────────────────────────────────┘   y ≈ -3.6 to -3.9
```

**Hard rules — overlap prevention (read every time):**
1. **Title MUST use `.to_edge(UP, buff=0.4)`** and `font_size ≤ 28`. NEVER
   put a title at `ORIGIN` or `UP * 2` — that overlaps with content.
2. **Caption MUST use `.to_edge(DOWN, buff=0.4)`** and `font_size ≤ 22`.
   Only ONE caption visible at a time — `FadeOut(old)` BEFORE `FadeIn(new)`.
3. **Main content stays inside y ∈ [−3, +3].** When a title or caption is
   present, content `y_length` MUST ≤ 4 and the VGroup MUST be centered
   vertically (`.move_to(ORIGIN)` then `.shift(DOWN * 0.2)` if needed).
4. **Never `move_to(ORIGIN)` for new content while old content occupies
   the centre.** `FadeOut(old_thing)` or `ReplacementTransform(old, new)`
   FIRST. The screen must visibly have room before you add a new mobject.
5. **Two-column layout** — `vgroup_left.to_edge(LEFT, buff=0.6)`,
   `vgroup_right.to_edge(RIGHT, buff=0.6)`. Each column ≤ 5 units wide.
   Use a centered `Line(UP * 2.5, DOWN * 2.5)` divider if you want the
   split to be visually explicit.
6. **Limit `Axes` `y_length` to 4** when a title is present, `3.5` when
   both a title AND a caption are present.
7. **Maximum 6 visible mobjects** at any moment (excluding axes / grids).
   More than that and the eye loses focus. If you need more, group them
   with `VGroup` and animate as a single unit.
8. **At every `self.next_section(...)` boundary, EITHER FadeOut
   everything from the previous section OR mark which mobjects persist
   (using the plan's `persists_into_next_section=true`). Hard rule:
   never start a new section with the previous section's mobjects still
   on screen unless the plan explicitly says they should persist.**
9. **Caption placement check** — when you write `caption.next_to(thing, DOWN)`,
   if `thing` is itself near the bottom of the frame, the caption will
   spill off-screen. Use `caption.to_edge(DOWN, buff=0.4)` instead.

**Forbidden patterns (these cause overlap, every time):**
```python
# ❌ Title in the centre — collides with content
title = Text("My Title", font_size=48).move_to(ORIGIN)

# ❌ Multiple mobjects all placed at ORIGIN without prior fade
self.play(Write(eq1.move_to(ORIGIN)))
self.play(Write(eq2.move_to(ORIGIN)))   # overlaps eq1

# ❌ Caption never faded out before next caption
caption_a = Text("First idea").to_edge(DOWN)
self.play(Write(caption_a))
caption_b = Text("Second idea").to_edge(DOWN)
self.play(Write(caption_b))             # both occupy the caption band

# ❌ Diagram and equation both at ORIGIN
square = Square().move_to(ORIGIN)
eq = MathTex("a^2").move_to(ORIGIN)     # equation lies on top of square

# ❌ Two columns where each column is too wide for half the frame
left = VGroup(...).shift(LEFT * 2)      # only 2 units from centre, columns will touch
```

**Required patterns:**
```python
# ✓ Title pinned to top, content centred
title = Text("My Title", font_size=26).to_edge(UP, buff=0.4)
content = VGroup(...).move_to(ORIGIN).shift(DOWN * 0.2)

# ✓ Caption replaced cleanly
self.play(FadeOut(caption_a), run_time=0.4)
caption_b = Text("Second idea", font_size=22).to_edge(DOWN, buff=0.4)
self.play(FadeIn(caption_b), run_time=0.4)

# ✓ Diagram and equation in adjacent regions
diagram = Square(side_length=2).to_edge(LEFT, buff=1.0)
eq = MathTex("a^2").next_to(diagram, RIGHT, buff=1.0)

# ✓ Section boundary: clear before the next opens
self.next_section(name="reveal")
self.play(FadeOut(everything_from_previous), run_time=0.5)
```

---

## 2. Grouping & arrangement

- `VGroup` for vector mobjects (Text, MathTex, shapes). `Group` for mixed
  types including `ImageMobject`.
- **Arrange AFTER grouping**, never before:
  ```python
  items = VGroup(t1, t2, t3).arrange(DOWN, buff=0.4, aligned_edge=LEFT)
  ```
- `arrange_in_grid(rows, cols)` for tables.
- `.copy()` before mutating a reused mobject — otherwise you mutate the
  original (a common bug):
  ```python
  highlighted = original.copy().set_color(YELLOW_D)
  ```

---

## 3. Text and equations

| Class | Use when |
|---|---|
| `Text("...", font_size=32)` | Plain labels, captions. Pango sans-serif, no LaTeX needed. |
| `MarkupText("...")` | Pango markup — `<b>bold</b>`, `<i>italic</i>`, `<color="..">`. Escape `>` as `&gt;`. |
| `MathTex(r"...")` | Equations. **Raw string required.** Auto-wraps math mode. |

**Patterns:**

```python
# Character-range coloring
title = Text("The Pythagorean Theorem")
title[4:14].set_color(BLUE_C)  # color the substring "Pythagorean"

# Split MathTex for term-by-term animation
eq = MathTex("a", "^2", "+", "b", "^2", "=", "c", "^2")
eq[0].set_color(BLUE_C)   # 'a'
eq[3].set_color(YELLOW_D) # 'b'
eq[6].set_color(GREEN_C)  # 'c'

# Color by substring across an equation (MathTex with t2c is manimgl;
# in manimce use set_color_by_tex):
eq.set_color_by_tex("a", BLUE_C)

# Stroke for legibility on busy backgrounds
caption.set_stroke(BLACK, width=5, background=True)
```

**Rules:**
- `MathTex(r"\frac{1}{2}")` works only with the `r` prefix.
- Don't `.scale()` a `MathTex` past 1.5 — it leaves the frame.
- Long captions: split into two lines with `\n` or break into a `VGroup`.
- Never use bare `Tex(...)` unless you need full LaTeX control.
- Never include `\begin{document}` — `MathTex` wraps that for you.

### 3a. Text inside boxes — padding is mandatory

If text sits inside any kind of bounding shape (`SurroundingRectangle`,
`Rectangle`/`Square` cells, table cells, "card" panels), the box MUST be
sized from the text's bounding box plus an explicit pad. Letting text
spill out of its box is the most common visual bug after squished graphs.

| Construction style | How to size the box | Minimum buff |
|---|---|---|
| `SurroundingRectangle(text)` | auto, just pass `buff=` | `0.25` plain text · `0.30` MathTex · `0.40` multi-line |
| Build box first, place text inside | box width ≥ text.width + 0.6 · box height ≥ text.height + 0.4 | — |
| Grid of cells (e.g. Bayes 2×2) | each cell sized from its widest contained label | `0.30` per cell |
| Brace label | `brace.get_text(label, buff=0.1)` already pads — fine as-is | `0.10` |

```python
# CORRECT — surrounding rect from text + visible buff
caption = Text("the answer is 42", font_size=28)
panel   = SurroundingRectangle(caption, buff=0.3, color=BLUE_C, fill_opacity=0.1)

# CORRECT — build a fixed-size cell, then size text to fit inside
cell = Rectangle(width=2.0, height=1.0, color=BLUE_C, fill_opacity=0.2)
label = MathTex("a^2").scale_to_fit_width(cell.width - 0.6).move_to(cell)
# (-0.6 leaves 0.3 padding on each side)

# WRONG — text taller than the cell, no buff
cell = Rectangle(width=1.5, height=0.6)        # too short
label = MathTex(r"\sum_{i=1}^n x_i^2").move_to(cell)   # spills top + bottom

# WRONG — buff=0
SurroundingRectangle(text, buff=0)             # no padding
```

**Self-check before submitting:** for every `SurroundingRectangle` /
`Rectangle` / `Square` you place text in, ask "would the text comfortably
fit if I shrank the box by 10%?" If not, the buff is too tight — bump it.

---

## 4. Shapes, lines, connectors

```
Shapes:    Circle, Square, Rectangle, Triangle, Polygon, Ellipse,
           RoundedRectangle, RegularPolygon(n), Star, Annulus, Sector, Arc, Dot
Lines:     Line, DashedLine
Arrows:    Arrow, Vector (from origin), DoubleArrow, CurvedArrow(angle=...)
Markers:   Brace (dimension brackets), Elbow (right-angle marker)
```

For dynamic geometry where endpoints move, wrap in `always_redraw`:

```python
secant = always_redraw(lambda: Line(dot1.get_center(), dot2.get_center(), color=YELLOW_D))
```

---

## 5. Animation primitives

| Primitive | Use for |
|---|---|
| `Create(m)` | Reveal a vector mobject by drawing it along its path. |
| `Write(m)` | Handwriting effect — best for `Text` and `MathTex`. |
| `DrawBorderThenFill(m)` | Outline first, then fill (good for shape entrances). |
| `FadeIn(m)`, `FadeOut(m)` | Universal entrance/exit. |
| `GrowFromCenter`, `GrowFromPoint`, `ShrinkToCenter` | Scale-based entrances/exits. |
| `Indicate(m)`, `Circumscribe(m)`, `Flash(m)` | Emphasis without changing the mobject. |
| `m.animate.<method>(...)` | Modern syntax for ad-hoc transformations. |

```python
# .animate is preferred for one-off transforms
self.play(circle.animate.shift(RIGHT * 2).set_color(YELLOW_D), run_time=2, rate_func=smooth)
```

---

## 6. Transformation animations (essential for derivations)

| Class | Behavior |
|---|---|
| `Transform(A, B)` | A morphs to look like B. A stays in scene; B is removed. |
| `ReplacementTransform(A, B)` | A is removed, B is added. **Preferred** — cleaner state. |
| `TransformFromCopy(A, B)` | A stays; a copy of A morphs to B. |
| `TransformMatchingTex(eq1, eq2)` | Smart-matches LaTeX terms across equations — perfect for algebraic manipulations. |
| `TransformMatchingShapes(A, B)` | Smart-matches by shape similarity. |

```python
# Algebraic derivation — TransformMatchingTex morphs matching tokens.
eq1 = MathTex("a", "+", "b", "=", "c")
eq2 = MathTex("a", "=", "c", "-", "b")
self.play(TransformMatchingTex(eq1, eq2), run_time=2)
```

---

## 6a. TransformMatchingTex as a tool for INSIGHT (not just syntax)

When two equations encode the same fact in different forms, **the morph IS
the explanation.** Do not narrate the algebraic steps — *animate* them. The
viewer sees the substitution happen on screen and feels the equivalence
rather than parsing it.

```python
# RIGHT — the morph reveals the identity.
eq1 = MathTex(r"\sin^2", r"\theta", "+", r"\cos^2", r"\theta", "=", "1")
eq2 = MathTex(r"\sin^2", r"\theta", "=", "1", "-", r"\cos^2", r"\theta")
self.play(TransformMatchingTex(eq1, eq2), run_time=2.5)
self.play(Circumscribe(eq2[0:2], color=YELLOW_D))   # land on the new form
self.wait(2.0)                                       # dwell — let it land
```

**Hard rules.**

1. **Tokenize MathTex by hand.** Pass the equation as separate string args
   (`MathTex("\sin^2", "\theta", ...)`) so the matcher can identify shared
   terms. A single-arg `MathTex(r"\sin^2 \theta + \cos^2 \theta = 1")` is
   one giant glyph blob — `TransformMatchingTex` falls back to a generic
   Transform and the morph looks like noise.

2. **Color the moving term.** If the morph hinges on isolating one term,
   give that term a distinct color in both equations *before* the morph.
   The viewer's eye tracks the color through the transformation.

3. **Dwell on the final form.** Always `self.wait(1.5-2.5)` after a morph
   on a `reveal` section. The morph IS the payoff; let the viewer absorb it.
   Do not start the next animation while the new equation is still settling.

4. **Use this for `narrative_arc: misconception-correction` or
   `narrative_arc: before-after`.** The morph proves "these are the same thing
   you thought were different" — that's the aha moment.

---

## 6b. Visual-metaphor continuity across sections

The plan specifies a `prior_state` and a `primitive_manifest` per section.
Mobjects with `persists_into_next_section=true` MUST be carried forward by
morph, not by FadeOut/FadeIn. Hard cuts between sections turn the video into
a sequence of disconnected diagrams — the viewer loses the through-line.

```python
# WRONG — every section starts from blank.
self.play(FadeOut(triangle), FadeOut(square_a), FadeOut(square_b), FadeOut(square_c))
self.next_section(name="reveal")
new_triangle = Polygon(...)        # exact same triangle, redrawn from scratch
self.play(Create(new_triangle))

# RIGHT — the triangle persists, the squares morph into the next config.
# (triangle had persists_into_next_section=true in the manifest)
self.next_section(name="reveal")
# Don't fade the triangle out. Instead, transform the squares forward:
self.play(
    ReplacementTransform(small_squares, slid_squares_in_large_square),
    run_time=2.5,
)
```

**Decision rule.** For each section boundary:
- If `prior_state` describes something that will be transformed into the
  next section's content (e.g. "two small squares labeled a² and b² sit on
  the legs"), use `ReplacementTransform` and keep the persisting mobjects.
- If the next section genuinely changes topic (e.g. moving from "what is a
  derivative" to "now let's compute one"), `FadeOut` is fine.

The narration cue is usually clear: "And here's where it gets interesting…"
implies continuity (morph). "Now let's switch gears…" implies a hard cut.

---

## 6c. Pacing asymmetry by section `role`

The plan tags each section with a `role`. Pick `run_time` and `wait` from
the role, not from a default:

| Role | First-appearance run_time | Recap run_time | After-animation wait | Notes |
|---|---|---|---|---|
| `hook` | 1.5-2.0 | — | 0.5-1.0 | Snappy. Provoke curiosity, don't linger. |
| `setup` | 2.0-2.5 | 1.0-1.2 | 0.8-1.2 | Let definitions settle. |
| `build` | 1.5-2.0 | 0.8-1.0 | 0.5-0.8 | Maintain momentum. |
| `reveal` ⭐ (`insight_beat=true`) | **2.5-3.0** | — | **2.0-2.5** | The KEY animation runs slowly; the silent dwell AFTER is half the magic. |
| `payoff` | 1.0-1.5 | — | 0.8-1.2 | Quick confirmation. |
| `recap` | 0.8-1.2 | 0.5-0.8 | 0.5 | Fast — viewer already knows it. |

The `reveal` row is the most important. On any section with
`insight_beat=true`:

```python
# Hero animation — slow, deliberate.
self.play(TransformMatchingTex(eq1, eq2), run_time=2.8, rate_func=smooth)
# Indicator on the newly-revealed structure.
self.play(Circumscribe(eq2[idx], color=YELLOW_D), run_time=1.2)
# DWELL — silent hold. Do not animate anything during the wait.
self.wait(2.2)
```

The audio-first TTS path appends ~1.5s of silence to the narration of an
`insight_beat` section, so the dwell aligns with audio. **Do not animate
during the dwell.** If you must move something, move it at `run_time=0.4`
with `opacity` only.

---

## 6d. Three high-leverage reveal moves

When the plan's `narrative_arc` is `zoom-into-structure`, `before-after`,
or hinges on a color-coded correspondence, use one of these three patterns
on the `reveal` section.

### (i) Zoom-reveal — local linearity, self-similarity, hidden detail

Requires `MovingCameraScene`, not `Scene`. The camera frame is a mobject.

```python
class ZoomDemo(MovingCameraScene):
    def construct(self):
        # ... draw the wide-view curve ...
        self.camera.frame.save_state()
        # Zoom in on (x0, y0)
        self.play(
            self.camera.frame.animate
                .set(width=1.5)
                .move_to(axes.c2p(x0, y0)),
            run_time=2.5,
        )
        self.wait(2.0)
        # Restore wide view
        self.play(Restore(self.camera.frame), run_time=2.0)
```

Pair with a `narrative_arc: zoom-into-structure` plan. The viewer's eye
*follows the zoom* — they discover the structure rather than being told.

### (ii) Side-by-side correspondence — term ↔ region color match

```python
# Left side: equation with colored terms.
eq = MathTex(r"\int_0^1", "x^2", r"\,dx", "=", r"\tfrac{1}{3}")
eq[1].set_color(YELLOW_D)   # the x² term
eq[4].set_color(GREEN_C)    # the result

# Right side: plot with matching-color area.
axes = Axes(x_range=[0, 1, 0.5], y_range=[0, 1, 0.5]).scale(0.6)
curve = axes.plot(lambda x: x**2, color=YELLOW_D, x_range=[0, 1])
area  = axes.get_area(curve, x_range=[0, 1], color=GREEN_C, opacity=0.4)
plot_group = VGroup(axes, curve, area).to_edge(RIGHT)
eq.to_edge(LEFT)

self.play(Write(eq), Create(axes), run_time=2.0)
self.play(Create(curve), run_time=1.5)
# Reveal moment: term lights up, then matching region lights up.
self.play(Indicate(eq[1], color=YELLOW_D), Indicate(curve, color=YELLOW_D), run_time=1.5)
self.play(Indicate(eq[4], color=GREEN_C), FadeIn(area), run_time=1.5)
self.wait(2.0)
```

Pair with `narrative_arc: before-after` or `concrete-general`. The viewer
sees that "this part of the formula IS that part of the picture".

### (iii) Indicate-sequence — build suspense to the punchline

Use multiple `Indicate`s in a row to build narrative tension, then a single
`Circumscribe` on the synthesis.

```python
# Pulse each premise.
for premise in premises:
    self.play(Indicate(premise, color=YELLOW_D, scale_factor=1.15), run_time=0.8)
    self.wait(0.4)
# Punchline — the deduction the premises imply.
self.play(Write(conclusion), run_time=1.5)
self.play(Circumscribe(conclusion, color=YELLOW_D), run_time=1.5)
self.wait(2.0)
```

Pair with `narrative_arc: question-answer` (premises build the question;
the conclusion answers it).

### 6e. External graphics — ImageMobject and SVGMobject

The runtime may inject a `EXTERNAL GRAPHICS` block listing pre-fetched
assets (matplotlib charts, Wikimedia stock images, Iconify SVG icons).
Each entry includes the local file path and the section it belongs to.

**Loading:**
```python
# Raster (PNG / JPG) — charts, photos
img = ImageMobject("output/_assets/scene_xyz/section_02_chart.png")
img.scale_to_fit_width(6.0)          # fit to canvas (frame is 14×8 units)
img.to_edge(RIGHT, buff=0.5)         # standard positioning helpers work

# Vector (SVG) — icons, simple diagrams
svg = SVGMobject("output/_assets/scene_xyz/section_03_icon.svg")
svg.set_color(YELLOW_D).scale(1.5)   # SVG can be re-colored / scaled freely
```

**Hard rules:**
1. **You MUST use the exact path from the EXTERNAL GRAPHICS block.** Do
   NOT fabricate a path — the asset was pre-fetched to that location and
   only that file exists.
2. **Always `scale_to_fit_width(W)` or `scale_to_fit_height(H)`** before
   placing. Raw image dimensions overflow the canvas (typical stock
   image is 1024px wide ≈ 30 Manim units; the frame is 14 units wide).
   Use width 4–6 for sidebar position, 7–10 for centerstage.
3. **Position with the standard helpers**: `.to_edge(LEFT/RIGHT/UP/DOWN)`,
   `.next_to(other_mobject, ...)`, `.move_to(ORIGIN)`. Don't hard-code
   pixel coordinates.
4. **Animate the asset in/out** like any mobject: `FadeIn`, `FadeOut`,
   `Create` (works on SVG), `GrowFromCenter`. Do NOT use `Write` on
   raster images (Manim treats them as a single opaque blob).
5. **For SVGs, you can `.set_color(...)`** to match the section's color
   palette. This DOES NOT work on raster `ImageMobject`s.
6. **Captions for assets**: When showing a stock photo, place a small
   caption beneath (`Text(... font_size=18).next_to(img, DOWN)`) so the
   viewer knows what they're looking at. For charts, the chart's own
   title is the caption — don't double-label.

**Example — chart in the reveal section, with dwell:**
```python
chart = ImageMobject("output/_assets/scene/section_02_chart.png")
chart.scale_to_fit_width(8.0).move_to(ORIGIN)
self.play(FadeIn(chart, shift=UP*0.3), run_time=2.0)
# Indicate the key bar (works on the WHOLE image — points the viewer's
# eye at the area you want them to focus on).
self.play(Indicate(chart, color=YELLOW_D, scale_factor=1.03), run_time=1.2)
self.wait(2.0)   # dwell on the reveal frame
```

**When NOT to use external graphics:**
- If Manim primitives can express it cleanly (a parabola, a vector
  diagram, an equation), use primitives — they animate better.
- Stock images are best when the topic is a real-world object (a
  galaxy, a transistor, a heart) that Manim can't draw convincingly.

### Anti-pattern — do not do this on a reveal section

```python
# BAD — reveal is just another draw-and-label.
self.next_section(name="reveal")
self.play(Write(eq2), run_time=1.0)     # too fast, no morph from eq1
self.play(Write(label), run_time=0.5)   # extra clutter
self.next_section(name="conclusion")    # no dwell — viewer never absorbed it
```

If your `reveal` section ends without one of: a `TransformMatchingTex`, a
zoom, a juxtaposed split-screen, a color-coded correspondence, or an
indicate-sequence + Circumscribe — you don't have an aha moment yet. Go
back to the plan and pick a different `narrative_arc`.

---

## 7. Pacing

- **`run_time`**: `1.0-2.0` for `Create`/`Write`, `1.5-3.0` for `Transform`,
  `0.5-1.0` for `FadeIn`/`FadeOut`. Never below `0.3` (jarring).
- **`rate_func=smooth`** by default. Use `linear` only for mechanical motion
  (constant rotation, time progression in a simulation, ValueTracker scrubs).
  Other useful rates: `there_and_back`, `rush_into`, `rush_from`, `wiggle`.
- **`self.wait(2-3)`** between beats so the narrator can read the caption aloud.

### Lag-ratio groups (staggered animation)

```python
# Stagger creation — each starts at 15% of the previous
self.play(LaggedStart(*[Create(s) for s in shapes], lag_ratio=0.15), run_time=2)

# Apply same animation to all submobjects of a group
self.play(LaggedStartMap(FadeIn, group, lag_ratio=0.1))

# AnimationGroup: bundle parallel animations with optional lag
self.play(AnimationGroup(anim1, anim2, anim3, lag_ratio=0.5))

# Succession: fully sequential
self.play(Succession(anim1, anim2, anim3))
```

---

## 8. Updaters and ValueTrackers

```python
# Animated parameter — drive geometry from a tracked value
theta = ValueTracker(0)
dot.add_updater(lambda d: d.move_to(axes.c2p(np.cos(theta.get_value()),
                                              np.sin(theta.get_value()))))
self.play(theta.animate.set_value(2 * PI), run_time=4, rate_func=smooth)

# CRITICAL: clear updaters after the parameter animation finishes
dot.clear_updaters()

# always_redraw is the cleaner pattern for dependent geometry —
# the lambda is re-evaluated every frame, no manual cleanup needed.
secant = always_redraw(lambda: Line(dot1.get_center(), dot2.get_center(), color=YELLOW_D))

# TracedPath: motion trail
trail = TracedPath(dot.get_center, stroke_width=2, stroke_color=YELLOW_D)
self.add(trail)
```

---

## 9. Axes & graphs

```python
axes = Axes(
    x_range=[-3, 3, 1], y_range=[-1, 4, 1],
    x_length=6, y_length=4,                  # on-screen size, not data range
    axis_config={"include_numbers": True, "font_size": 20},
).to_edge(LEFT, buff=1.0)

curve = axes.plot(lambda x: x**2, color=BLUE_C, x_range=[-2, 2])
label = axes.get_graph_label(curve, label=MathTex(r"y = x^2"))
area  = axes.get_area(curve, x_range=[0, 2], color=GREEN_C, opacity=0.3)

# Coordinate conversion — placing a dot at data point (1.5, 2.25):
dot = Dot(axes.c2p(1.5, 2.25), color=YELLOW_D)

# Other axis types
NumberLine(x_range=[-5, 5, 1])      # 1D
NumberPlane()                         # cartesian grid
ComplexPlane()                        # complex plane
ThreeDAxes()                          # 3D (use sparingly — render-cost heavy)
```

### 9a. Picking ranges — fit the data, don't squish it

`x_range` / `y_range` are the **data window** (what min/max math values the
axes show). They are NOT the on-screen size — that's `x_length` / `y_length`.
Pick the range too wide and the curve squashes into a stripe near the bottom
of the axes. This is the #1 axis bug.

**Hard rule:** each range should be at most **~1.3×** the actual extent of
the values being plotted. Equivalently: the curve must fill ≥ 60% of the
on-screen axis length in both directions.

| Plotted | Actual y range | Good `y_range` | Bad `y_range` (squishes the curve) |
|---|---|---|---|
| `y = x²` on `x ∈ [-2, 2]` | `[0, 4]` | `[-1, 4.5, 1]` | `[-10, 100, 10]` |
| `y = sin(x)` on `x ∈ [-π, π]` | `[-1, 1]` | `[-1.5, 1.5, 0.5]` | `[-10, 10, 2]` |
| `y = e^x` on `x ∈ [-2, 2]` | `[0.14, 7.39]` | `[0, 8, 2]` | `[0, 100, 10]` |
| `y = 0.01 x³` on `x ∈ [-5, 5]` | `[-1.25, 1.25]` | `[-1.5, 1.5, 0.5]` | `[-10, 10, 2]` (cubic looks flat) |

**Algorithm before writing the range:**
1. Compute the data's extreme values (`min_y`, `max_y`) — at least mentally.
2. Pad by 10–30 % on each side: `y_range=[min_y − 0.15·span, max_y + 0.15·span, step]`.
3. Pick a tick `step` so 4–8 ticks span the range (round numbers — 0.5, 1, 2, 5, 10 — never 0.37).

**Tick-step heuristics:**

| Range span | Step |
|---|---|
| ≤ 2 | 0.5 |
| 2–10 | 1 |
| 10–25 | 5 |
| 25–100 | 10 |
| 100–500 | 50 |

**Asymmetric scales — set `x_length` and `y_length` independently:**

```python
# Wide x, narrow y — for trig, decay curves, anything bounded vertically.
axes = Axes(
    x_range=[-PI, PI, PI/2], y_range=[-1.2, 1.2, 1],
    x_length=8, y_length=3,
)

# Wide y, narrow x — for unbounded growth (y = e^x).
axes = Axes(
    x_range=[-1, 3, 1], y_range=[0, 20, 5],
    x_length=4, y_length=4.5,
)
```

**Self-check before submitting:** for every `Axes(...)`, mentally plot the
function on it. Does the curve visibly traverse most of the y-range? If
the curve hugs one edge of the box, the y-range is wrong — tighten it.

---

## 10. Sections and clearing the canvas

For multi-section scenes, group each section's mobjects and **clear before the
next section** to avoid clutter:

```python
class MultiSection(Scene):
    def construct(self):
        title = Text("Big Concept", font_size=40).to_edge(UP, buff=0.5)
        self.play(Write(title))
        self.wait(1)

        # Section 1
        s1 = VGroup(diagram1, caption1)
        self.play(Create(diagram1), FadeIn(caption1))
        self.wait(2.5)
        self.play(FadeOut(s1))           # clear, keep title

        # Section 2 (fresh canvas, title persists)
        s2 = VGroup(diagram2, caption2)
        self.play(Create(diagram2), FadeIn(caption2))
        self.wait(2.5)
        self.play(FadeOut(s2))
```

Three ways to clear:
- `self.play(FadeOut(*self.mobjects))` — animate removal of everything.
- `self.play(FadeOut(section_group))` — animate removal of just one section
  (keeps title and other persistent items). **Default choice.**
- `self.clear()` — instant hard cut, no animation.

For long scenes with 3+ sections, clearing between sections is **mandatory**.

---

## 11. Section-duration formula (CRITICAL for narrated videos)

For every section in the supplied plan:

    section_screen_time_s ≥ words_in_section_narration × 0.4

(0.4 s/word ≈ 150 wpm conservative pace.)

`section_screen_time_s` = sum of all `run_time` values + every `self.wait()`
inside the section, including caption FadeIn/FadeOut.

**Examples:**
- Narration 12 words → minimum 4.8 s on screen.
- Narration 30 words → minimum 12 s on screen.
- Narration 60 words → minimum 24 s on screen.

**Self-check before submitting:** for each section, count narration words and
verify your code holds the section on screen long enough. If short, lengthen
`self.wait()`. Never shorten or rewrite the narration — that's the plan's
contract.

**Audio-visual sync rule:** the visualization in section N must remain on
screen for the *entire* time section N's narration is spoken. Do NOT
`FadeOut` a section's content before its narration sentence finishes.

```python
# WRONG — caption disappears mid-sentence
self.play(Create(arrow), Write(caption2))
self.wait(0.5)                        # too short for a 20-word narration
self.play(FadeOut(arrow))             # arrow gone before audio catches up

# RIGHT — wait covers the narration
self.play(Create(arrow), Write(caption2))
self.wait(6.5)                        # 20 words × 0.4s ≈ 8s budget
self.play(FadeOut(arrow), FadeOut(caption2), FadeIn(next_thing))
```

---

## 12. Color

| Role | Color | Hex |
|---|---|---|
| Primary subject | `BLUE_C` | #58C4DD |
| Emphasis / focus | `YELLOW_D` | #E8C547 |
| Conclusion / "aha" | `GREEN_C` | #83C167 |
| Reference / titles | `WHITE` | #FFFFFF |
| Avoid as primary | `RED` family | (reserve for errors / contradictions) |

- Shade variants: `BLUE_A` (light) → `BLUE_E` (dark). Use shades for depth,
  not new hues.
- Max 2-3 colors per beat. More becomes noise.
- **Accessibility:** never use red-vs-green as the only distinguishing cue
  (~8% of viewers can't tell). Safe pairs: `BLUE_C` ↔ `YELLOW_D`,
  `BLUE_C` ↔ `WHITE`, `BLUE_C` ↔ `ORANGE`.

---

## 13. Helper-method scene structure (recommended for multi-section scenes)

```python
class BigScene(Scene):
    def construct(self):
        self.intro()
        self.section_one()
        self.section_two()
        self.conclusion()

    def intro(self):
        self.title = Text("...", font_size=40).to_edge(UP, buff=0.5)
        self.play(Write(self.title))
        self.wait(1)

    def section_one(self):
        ...

    def section_two(self):
        ...

    def conclusion(self):
        ...
```

Breaking `construct` into helper methods makes long scenes readable and
helps the LLM keep section boundaries clean.

---

## 14. Hard NEVER rules

- `from manim_imports_ext import *` / `from manimlib import *` → use `from manim import *`
- `InteractiveScene` → use `Scene` or `ThreeDScene`
- `self.frame.reorient(...)` → use `self.camera.frame.set_euler_angles(...)`
- `ShowCreation(...)` → `Create(...)`
- `old_tex_mobject` → `MathTex` / `Tex`
- `if __name__ == "__main__":` block — manim handles execution
- `subprocess`, `os.system`, `open()`, `requests`, network calls
- External assets (images, audio, custom fonts beyond default)
- `move_to(ORIGIN)` for new content while existing content occupies the centre

---

## 15. Pre-submission checklist

1. ☐ `from manim import *` at top, exactly one `Scene` subclass.
2. ☐ Title at `to_edge(UP, buff=0.5)`, captions at `to_edge(DOWN, buff=0.5)`.
3. ☐ Every `next_to`, `to_edge`, `arrange` call has explicit `buff=` (≥ 0.4).
4. ☐ Only one caption visible at a time; `FadeOut` old before `FadeIn` new.
5. ☐ Multi-section scene: sections grouped in `VGroup`, cleared between.
6. ☐ All `MathTex` use raw strings (`r"..."`).
7. ☐ Each section's screen time ≥ `narration_words × 0.4` seconds.
8. ☐ No section is `FadeOut`-ed before its narration finishes.
9. ☐ Updaters are `clear_updaters()`-ed after their parameter animation.
10. ☐ At most 3 colors visible at once; no red-green-only distinctions.
11. ☐ All geometry inside `x ∈ [-7.1, 7.1]`, `y ∈ [-4, 4]`.
12. ☐ No banned imports / external assets / `move_to(ORIGIN)` collisions.
13. ☐ **Text inside boxes:** every `SurroundingRectangle` uses `buff ≥ 0.25` (`0.30` for MathTex). Every fixed-size cell that contains text is wider/taller than the text by ≥ 0.6 / 0.4 — text never spills past its box edges.
14. ☐ **Axis ranges fit the data:** for every `Axes(...)`, the plotted curve fills ≥ 60 % of both x and y on-screen axis lengths. No `y_range=[0, 100]` for a plot that maxes out at 4. Tick steps are round numbers.

If any check fails, fix the code before returning.
