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

## 1. Three-region layout

```
┌──────────────────────────────────┐
│  TITLE BAND   to_edge(UP, buff=0.5)
├──────────────────────────────────┤
│  MAIN CONTENT (centered or two-column)
├──────────────────────────────────┤
│  CAPTION BAND   to_edge(DOWN, buff=0.5)
└──────────────────────────────────┘
```

**Hard rules:**
- Always pass `buff=` (default 0.25 is too tight). Use `0.4-0.6` for most edges.
- Only one caption visible at a time. `FadeOut(old)` before `FadeIn(new)`.
- Never `move_to(ORIGIN)` for new content while old content occupies the centre.
- Two-column layout: `vgroup_left.shift(LEFT * 3)`, `vgroup_right.shift(RIGHT * 3)`.
  Each column ≤ 5 units wide.
- Limit `Axes` `y_length` to 4 when a title is present.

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
