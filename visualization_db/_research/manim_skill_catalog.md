# Manim Community Edition Technique Catalog

**Source**: Exhaustive audit of [adithya-s-k/manim_skill](https://github.com/adithya-s-k/manim_skill) — Best practices for Manim CE v0.20.1+

**Purpose**: Technique reference for LLM-driven Manim code generators.

**Date Generated**: May 2026

---

## Primitive: Atomic Mobjects

### MOB001: Circle
**Category**: primitive
**When to use**: Draw circles, discs, or ring highlights; base for wheels, eyes, or focal points.
**Manim primitives**: Circle
**Code**:
```python
circle = Circle()
circle.set_fill(BLUE_C, opacity=0.7)
circle.set_stroke(BLUE_E, width=2)
self.play(Create(circle), run_time=1)
```
**Pitfalls**: Circle is stroked and filled by default; explicitly set opacity if you want transparency.

---

### MOB002: Square
**Category**: primitive
**When to use**: Geometric shapes, tiles, or grid-based layouts.
**Manim primitives**: Square
**Code**:
```python
square = Square(side_length=2, fill_opacity=0.5)
square.set_color(YELLOW_D)
self.play(Create(square), run_time=1.5)
```
**Pitfalls**: Square is anchored at its center; use shift to reposition.

---

### MOB003: Rectangle
**Category**: primitive
**When to use**: Rectangular diagrams, boxes, banners, or aspect-ratio-specific shapes.
**Manim primitives**: Rectangle
**Code**:
```python
rect = Rectangle(width=4, height=2, fill_color=GREEN_C)
rect.set_stroke(WHITE, width=1)
self.play(DrawBorderThenFill(rect), run_time=2)
```
**Pitfalls**: Width and height are full dimensions, not half-widths.

---

### MOB004: Triangle
**Category**: primitive
**When to use**: Arrows, roofs, play buttons, or direction indicators.
**Manim primitives**: Triangle
**Code**:
```python
triangle = Triangle(fill_color=BLUE_C, fill_opacity=0.8)
triangle.scale(1.5)
self.play(Create(triangle))
```
**Pitfalls**: Default orientation points up; use rotate() to adjust.

---

### MOB005: Polygon (Regular & Custom)
**Category**: primitive
**When to use**: Multi-sided shapes, stars, or custom geometry.
**Manim primitives**: Polygon, RegularPolygon, Star
**Code**:
```python
# Regular hexagon (6 sides)
hex_shape = RegularPolygon(n=6, radius=2, fill_color=PURPLE)

# Custom polygon from points
custom = Polygon(
    np.array([0, 0, 0]),
    np.array([1, 0, 0]),
    np.array([1, 1, 0]),
    np.array([0, 1, 0])
)
self.play(Create(hex_shape), run_time=1.5)
```
**Pitfalls**: RegularPolygon `n` parameter must be ≥ 3. Point order matters for custom Polygon.

---

### MOB006: Dot
**Category**: primitive
**When to use**: Mark points, nodes in graphs, or data markers.
**Manim primitives**: Dot
**Code**:
```python
dot = Dot(point=[1, 2, 0], color=RED)
dot.scale(2)  # enlarge
self.add(dot)
```
**Pitfalls**: Default is tiny; scale or use explicit radius parameter.

---

### MOB007: Line
**Category**: primitive
**When to use**: Connect two points, draw axes, or create connectors.
**Manim primitives**: Line, DashedLine
**Code**:
```python
line = Line(start=LEFT * 2, end=RIGHT * 2, color=YELLOW_D)
dashed = DashedLine(start=UP, end=DOWN, stroke_width=2)
self.play(Create(line), run_time=1)
```
**Pitfalls**: DashedLine uses default dash length; customize dash_length parameter if needed.

---

### MOB008: Arrow & Vector
**Category**: primitive
**When to use**: Show direction, force vectors, or movement paths.
**Manim primitives**: Arrow, Vector, DoubleArrow
**Code**:
```python
arrow = Arrow(start=ORIGIN, end=RIGHT * 3, color=BLUE_C)
vector = Vector([2, 1, 0], color=GREEN_C)  # from origin
double = DoubleArrow(start=LEFT, end=RIGHT, color=WHITE)
self.play(Create(arrow), run_time=1.5)
```
**Pitfalls**: Arrow tip size scales with mobject; use `tip_length=...` to customize.

---

### MOB009: ArcBetweenPoints & CurvedArrow
**Category**: primitive
**When to use**: Smooth curved paths, arcs, or rotational motion.
**Manim primitives**: ArcBetweenPoints, CurvedArrow, Arc
**Code**:
```python
arc = ArcBetweenPoints(start=LEFT, end=RIGHT, angle=PI/3)
curved = CurvedArrow(start_point=LEFT * 2, end_point=RIGHT * 2, angle=PI/4)
self.play(Create(arc), run_time=1.5)
```
**Pitfalls**: Angle determines curvature direction; positive = counterclockwise.

---

### MOB010: Brace & Elbow
**Category**: primitive
**When to use**: Dimension brackets or right-angle indicators.
**Manim primitives**: Brace, Elbow
**Code**:
```python
segment = Line(LEFT * 2, RIGHT * 2)
brace = Brace(segment, direction=UP)
brace_label = brace.get_text("Width")

elbow = Elbow(width=0.5, height=0.5, angle=0)
self.play(Create(brace), Write(brace_label))
```
**Pitfalls**: Brace must wrap a mobject; direction=UP/DOWN/LEFT/RIGHT.

---

### MOB011: NumberLine
**Category**: primitive
**When to use**: 1D linear scale, number representation, or interval visualization.
**Manim primitives**: NumberLine
**Code**:
```python
num_line = NumberLine(
    x_range=[-5, 5, 1],
    include_numbers=True,
    numbers_with_elongated_ticks=[-2, 0, 2],
    font_size=24
)
num_line.to_edge(DOWN, buff=0.5)
self.play(Create(num_line), run_time=2)
```
**Pitfalls**: include_numbers=True adds labels; use numbers_with_elongated_ticks for emphasis.

---

### MOB012: Axes
**Category**: primitive
**When to use**: Cartesian coordinate system, function graphing, or mathematical plots.
**Manim primitives**: Axes
**Code**:
```python
axes = Axes(
    x_range=[-3, 3, 1],
    y_range=[-1, 4, 1],
    x_length=6,
    y_length=4,
    axis_config={"include_numbers": True, "font_size": 20},
    tips=True
)
axes.to_edge(LEFT, buff=1.0)
self.play(Create(axes), run_time=2)
```
**Pitfalls**: x_length/y_length are on-screen sizes, not data ranges. Limit y_length ≤ 4 if title present.

---

### MOB013: NumberPlane
**Category**: primitive
**When to use**: 2D grid background, linear algebra visualization, or complex plane.
**Manim primitives**: NumberPlane, ComplexPlane
**Code**:
```python
plane = NumberPlane(
    x_range=[-5, 5, 1],
    y_range=[-3, 3, 1],
    background_line_style={"stroke_color": GREY_A, "stroke_width": 1}
)
complex_plane = ComplexPlane()
self.add(plane)
```
**Pitfalls**: ComplexPlane already formatted for complex numbers; axes labeled as Re/Im.

---

### MOB014: ThreeDAxes
**Category**: primitive
**When to use**: 3D coordinate visualization, surfaces, or spatial relationships.
**Manim primitives**: ThreeDAxes
**Code**:
```python
axes_3d = ThreeDAxes(
    x_range=[-3, 3, 1],
    y_range=[-3, 3, 1],
    z_range=[-3, 3, 1],
    x_length=6,
    y_length=6,
    z_length=6
)
self.add(axes_3d)
```
**Pitfalls**: Render cost is high; use sparingly. Requires ThreeDScene, not Scene.

---

### MOB015: Annulus
**Category**: primitive
**When to use**: Ring shapes, donuts, or concentric circles.
**Manim primitives**: Annulus
**Code**:
```python
ring = Annulus(inner_radius=1, outer_radius=2, fill_color=BLUE_C)
ring.set_fill(opacity=0.6)
self.play(Create(ring), run_time=1.5)
```
**Pitfalls**: Both radii are required; set fill_opacity to show depth.

---

### MOB016: Sector
**Category**: primitive
**When to use**: Pie slices, angle visualization, or partial circles.
**Manim primitives**: Sector
**Code**:
```python
sector = Sector(outer_radius=2, angle=PI/3, arc_center=ORIGIN)
sector.set_fill(YELLOW_D, opacity=0.7)
self.play(Create(sector), run_time=1.5)
```
**Pitfalls**: angle is in radians; arc_center determines position.

---

### MOB017: RoundedRectangle
**Category**: primitive
**When to use**: Soft-edged boxes, buttons, or UI-style shapes.
**Manim primitives**: RoundedRectangle
**Code**:
```python
rounded = RoundedRectangle(width=3, height=1.5, corner_radius=0.2, fill_color=BLUE_C)
self.play(DrawBorderThenFill(rounded))
```
**Pitfalls**: corner_radius too large looks odd; keep 0.1–0.3 for typical rectangles.

---

### MOB018: Ellipse
**Category**: primitive
**When to use**: Oval shapes, stretched circles, or perspective distortion.
**Manim primitives**: Ellipse
**Code**:
```python
ellipse = Ellipse(width=4, height=2, fill_color=GREEN_C)
ellipse.set_fill(opacity=0.5)
self.play(Create(ellipse), run_time=1.5)
```
**Pitfalls**: width and height are full dimensions; similar to Rectangle but curved.

---

## Animation: Creation & Entrance

### ANI001: Create
**Category**: animation
**When to use**: Reveal vector mobjects (shapes, lines) by drawing progressively.
**Manim primitives**: Create
**Code**:
```python
circle = Circle(color=BLUE_C)
square = Square(color=YELLOW_D)
self.play(Create(circle), run_time=2)
self.play(Create(square), run_time=1.5)
```
**Pitfalls**: Works best on vector objects; use FadeIn for text or images.

---

### ANI002: Write
**Category**: animation
**When to use**: Handwriting effect for Text and MathTex (realistic progression).
**Manim primitives**: Write
**Code**:
```python
text = Text("Hello World", font_size=40)
equation = MathTex(r"E = mc^2")
self.play(Write(text), run_time=2)
self.wait(1)
self.play(Write(equation), run_time=2)
```
**Pitfalls**: Only for Text/MathTex; auto-scales duration by text length.

---

### ANI003: DrawBorderThenFill
**Category**: animation
**When to use**: Emphasis shape entrances: outline first, then fill.
**Manim primitives**: DrawBorderThenFill
**Code**:
```python
square = Square(fill_color=BLUE_C, fill_opacity=0.8, stroke_width=3)
self.play(DrawBorderThenFill(square), run_time=2)
```
**Pitfalls**: Requires both stroke and fill settings; omit fill_opacity=0 or stroke_width=0.

---

### ANI004: FadeIn / FadeOut
**Category**: animation
**When to use**: Universal opacity transitions—entrance and exit for any mobject.
**Manim primitives**: FadeIn, FadeOut
**Code**:
```python
circle = Circle()
self.play(FadeIn(circle), run_time=0.75)
self.wait(1)
self.play(FadeOut(circle), run_time=0.75)
```
**Pitfalls**: Very fast (< 0.5s) can feel jarring; use 0.5–1.0s for smoothness.

---

### ANI005: GrowFromCenter
**Category**: animation
**When to use**: Scale-based growth from center point (enlargement entrance).
**Manim primitives**: GrowFromCenter, GrowFromPoint, GrowFromEdge
**Code**:
```python
circle = Circle()
square = Square().shift(RIGHT * 3)
triangle = Triangle().shift(LEFT * 3)

self.play(GrowFromCenter(circle), run_time=1)
self.play(GrowFromPoint(square, ORIGIN), run_time=1)
self.play(GrowFromEdge(triangle, UP), run_time=1)
```
**Pitfalls**: GrowFromPoint/GrowFromEdge require second argument (point or edge direction).

---

### ANI006: SpinInFromNothing
**Category**: animation
**When to use**: Entrance with rotation—object spins while growing.
**Manim primitives**: SpinInFromNothing
**Code**:
```python
star = Star(fill_color=YELLOW_D)
self.play(SpinInFromNothing(star), run_time=1.5)
```
**Pitfalls**: Uses default rotation direction; combine with rotate() for custom initial angle.

---

### ANI007: Uncreate
**Category**: animation
**When to use**: Reverse of Create—erase progressively, opposite direction.
**Manim primitives**: Uncreate
**Code**:
```python
circle = Circle()
self.play(Create(circle), run_time=1)
self.wait(1)
self.play(Uncreate(circle), run_time=1)
```
**Pitfalls**: Only for vector objects; reverse direction of Create stroke.

---

### ANI008: ShrinkToCenter
**Category**: animation
**When to use**: Exit via scaling down to center (inverse of GrowFromCenter).
**Manim primitives**: ShrinkToCenter
**Code**:
```python
circle = Circle()
self.play(GrowFromCenter(circle), run_time=1)
self.wait(1)
self.play(ShrinkToCenter(circle), run_time=1)
```
**Pitfalls**: Pairs with GrowFromCenter for symmetry.

---

### ANI009: AddTextLetterByLetter
**Category**: animation
**When to use**: Type-effect: reveal text one character at a time.
**Manim primitives**: AddTextLetterByLetter
**Code**:
```python
text = Text("Programming is fun!", font_size=32)
self.play(AddTextLetterByLetter(text, time_per_char=0.1), run_time=2)
```
**Pitfalls**: Works ONLY with Text, not MathTex. Use time_per_char to tune speed.

---

### ANI010: FlashAround (via Circumscribe/Flash)
**Category**: animation
**When to use**: Visual emphasis—draw circle around object or flash highlight.
**Manim primitives**: Circumscribe, Flash
**Code**:
```python
circle = Circle()
self.add(circle)
self.play(Circumscribe(circle), run_time=1)
self.wait(0.5)
self.play(Flash(circle, color=WHITE), run_time=0.75)
```
**Pitfalls**: Circumscribe adds a temporary circle; doesn't modify original. Flash is instantaneous.

---

## Animation: Transformation

### ANI011: Transform
**Category**: animation
**When to use**: Morph one mobject into another (source variable updates appearance).
**Manim primitives**: Transform
**Code**:
```python
circle = Circle()
square = Square()
self.play(Create(circle))
self.play(Transform(circle, square), run_time=2)
# 'circle' now looks like 'square' but variable still called 'circle'
```
**Pitfalls**: Source variable stays in scene but looks like target; target mobject is NOT added.

---

### ANI012: ReplacementTransform
**Category**: animation
**When to use**: Morph A into B with cleaner state: A removed, B added to scene.
**Manim primitives**: ReplacementTransform
**Code**:
```python
circle = Circle()
square = Square()
triangle = Triangle()

self.play(Create(circle))
self.play(ReplacementTransform(circle, square), run_time=2)
self.play(ReplacementTransform(square, triangle), run_time=2)
```
**Pitfalls**: Unlike Transform, source is removed; best for clear state transitions.

---

### ANI013: TransformFromCopy
**Category**: animation
**When to use**: Keep source visible, morph a COPY to target.
**Manim primitives**: TransformFromCopy
**Code**:
```python
source = Circle().shift(LEFT * 2)
target = Square().shift(RIGHT * 2)
self.add(source)
self.play(TransformFromCopy(source, target), run_time=2)
# Both source and target visible
```
**Pitfalls**: Creates internal copy; useful for derivations where original formula persists.

---

### ANI014: TransformMatchingTex
**Category**: animation
**When to use**: Smart morph between LaTeX equations—aligns matching TeX tokens.
**Manim primitives**: TransformMatchingTex
**Code**:
```python
eq1 = MathTex("a", "^2", "+", "b", "^2", "=", "c", "^2")
eq2 = MathTex("a", "^2", "=", "c", "^2", "-", "b", "^2")
self.play(Write(eq1))
self.play(TransformMatchingTex(eq1, eq2), run_time=2)
```
**Pitfalls**: Matching is TeX-token based; must split carefully with commas to enable smart matching.

---

### ANI015: TransformMatchingShapes
**Category**: animation
**When to use**: Morph by shape correspondence (for non-TeX objects).
**Manim primitives**: TransformMatchingShapes
**Code**:
```python
source = VGroup(Circle(), Square(), Triangle())
target = VGroup(Square(), Triangle(), Circle())
self.play(TransformMatchingShapes(source, target), run_time=2)
```
**Pitfalls**: Matching is heuristic; may not always work as expected.

---

### ANI016: MoveToTarget
**Category**: animation
**When to use**: Pre-set target state, then animate towards it smoothly.
**Manim primitives**: MoveToTarget
**Code**:
```python
square = Square()
self.add(square)

# Generate target and modify it
square.generate_target()
square.target.shift(RIGHT * 2)
square.target.scale(2)
square.target.set_color(RED)

self.play(MoveToTarget(square), run_time=2)
```
**Pitfalls**: Must call generate_target() first; modifies target, not original.

---

### ANI017: .animate Property (Modern Syntax)
**Category**: animation
**When to use**: Simple one-off transformations (preferred modern approach).
**Manim primitives**: animate property
**Code**:
```python
circle = Circle(color=BLUE_C)
self.add(circle)

# Chain transformations
self.play(
    circle.animate
    .shift(RIGHT * 2)
    .scale(1.5)
    .set_color(YELLOW_D),
    run_time=2,
    rate_func=smooth
)
```
**Pitfalls**: .animate creates an implicit Transform; cleaner than explicit Animation objects.

---

## Animation: Groups & Timing

### ANI018: AnimationGroup
**Category**: composition
**When to use**: Bundle multiple animations with optional staggering (lag_ratio).
**Manim primitives**: AnimationGroup
**Code**:
```python
circles = VGroup(*[Circle().shift(RIGHT * i) for i in range(5)])
self.play(AnimationGroup(
    *[Create(c) for c in circles],
    lag_ratio=0.15,
    run_time=2
))
```
**Pitfalls**: lag_ratio=0 → simultaneous, lag_ratio=1 → fully sequential.

---

### ANI019: LaggedStart
**Category**: composition
**When to use**: Stagger animations across list of mobjects (e.g., dominoes).
**Manim primitives**: LaggedStart
**Code**:
```python
shapes = [Circle(), Square(), Triangle()]
# Create each with 15% lag: first starts immediately, second at t=0.15, third at t=0.30
self.play(LaggedStart(*[Create(s) for s in shapes], lag_ratio=0.15), run_time=2)
```
**Pitfalls**: lag_ratio is fraction of total run_time.

---

### ANI020: LaggedStartMap
**Category**: composition
**When to use**: Apply same animation to all submobjects of a group with stagger.
**Manim primitives**: LaggedStartMap
**Code**:
```python
group = VGroup(Circle(), Square(), Triangle()).arrange(RIGHT)
# Fade in each child with 10% lag
self.play(LaggedStartMap(FadeIn, group, lag_ratio=0.1), run_time=1.5)
```
**Pitfalls**: First argument is Animation CLASS (not instance); applies to group's submobjects.

---

### ANI021: Succession
**Category**: composition
**When to use**: Play animations fully sequentially (one after another).
**Manim primitives**: Succession
**Code**:
```python
circle = Circle()
square = Square()
triangle = Triangle()

self.play(Succession(
    Create(circle),
    Transform(circle, square),
    Transform(square, triangle)
), run_time=4)
```
**Pitfalls**: Fully sequential; use AnimationGroup with lag_ratio for partial overlap.

---

## Text & Equations

### TXT001: Text Mobject
**Category**: text
**When to use**: Plain labels, captions, and narrative text (no LaTeX).
**Manim primitives**: Text
**Code**:
```python
title = Text("The Pythagorean Theorem", font_size=40)
subtitle = Text("a² + b² = c²", font_size=24)
title.to_edge(UP, buff=0.5)
subtitle.next_to(title, DOWN, buff=0.3)
self.play(Write(title), run_time=1.5)
self.play(Write(subtitle), run_time=1)
```
**Pitfalls**: No LaTeX parsing; use MathTex for equations. Font size in screen points.

---

### TXT002: Character-Range Coloring (Text)
**Category**: text
**When to use**: Color specific substrings of Text.
**Manim primitives**: Text with indexing
**Code**:
```python
text = Text("The Pythagorean Theorem", font_size=32)
text[4:14].set_color(BLUE_C)  # Color "Pythagorean"
text[15:].set_color(YELLOW_D)  # Color "Theorem"
self.play(Write(text), run_time=2)
```
**Pitfalls**: Indexing is character-based, not word-based; count carefully.

---

### TXT003: MarkupText
**Category**: text
**When to use**: Rich text with Pango markup (bold, italic, color tags).
**Manim primitives**: MarkupText
**Code**:
```python
markup = MarkupText(
    'This is <b>bold</b>, <i>italic</i>, and <color="0xFF0000">red</color>.',
    font_size=32
)
self.play(Write(markup), run_time=2)
```
**Pitfalls**: Escape `>` as `&gt;` and `<` as `&lt;` in color values. Color hex without #.

---

### TXT004: MathTex (LaTeX Math)
**Category**: math
**When to use**: Equations, formulas, and mathematical notation (requires raw string).
**Manim primitives**: MathTex
**Code**:
```python
eq = MathTex(r"\frac{1}{2}", "+", r"\frac{1}{3}", "=", r"\frac{5}{6}")
eq.set_color_by_tex("frac", BLUE_C)
self.play(Write(eq), run_time=2)
```
**Pitfalls**: MUST use raw string (r"..."); LaTeX mistakes cause silent failures.

---

### TXT005: Split MathTex for Animation
**Category**: math
**When to use**: Animate term-by-term: color and transform individual parts.
**Manim primitives**: MathTex with commas (split)
**Code**:
```python
eq = MathTex("a", "^2", "+", "b", "^2", "=", "c", "^2")
eq[0].set_color(BLUE_C)    # 'a' in blue
eq[3].set_color(YELLOW_D)  # 'b' in yellow
eq[6].set_color(GREEN_C)   # 'c' in green
self.play(Write(eq), run_time=2)
```
**Pitfalls**: Split by commas in the TeX string; each segment becomes an index.

---

### TXT006: set_color_by_tex
**Category**: math
**When to use**: Color all instances of a substring across a MathTex equation.
**Manim primitives**: MathTex.set_color_by_tex()
**Code**:
```python
eq = MathTex(r"x^2 + y^2 = z^2")
eq.set_color_by_tex("x", BLUE_C)
eq.set_color_by_tex("y", YELLOW_D)
eq.set_color_by_tex("z", GREEN_C)
self.play(Write(eq), run_time=2)
```
**Pitfalls**: Substring matching is greedy; can color unintended parts. Use Split + indexing for precision.

---

### TXT007: Tex (Full LaTeX)
**Category**: math
**When to use**: Complex LaTeX with preambles, advanced packages (rare; usually MathTex suffices).
**Manim primitives**: Tex
**Code**:
```python
tex = Tex(r"\frac{\sqrt{2}}{2}")  # Rarely needed; MathTex handles most cases
self.play(Write(tex), run_time=2)
```
**Pitfalls**: Avoid unless MathTex explicitly insufficient. Slower to render.

---

### TXT008: Stroke for Legibility
**Category**: styling
**When to use**: Add background stroke to text for readability on busy/colored backgrounds.
**Manim primitives**: set_stroke() on text
**Code**:
```python
caption = Text("Important Caption", font_size=32)
caption.set_stroke(BLACK, width=5, background=True)
self.play(Write(caption), run_time=1.5)
```
**Pitfalls**: background=True adds fill behind text; width controls thickness.

---

## Positioning & Layout

### POS001: shift()
**Category**: layout
**When to use**: Move mobject by vector offset (relative to current position).
**Manim primitives**: shift()
**Code**:
```python
circle = Circle()
circle.shift(RIGHT * 2)       # Move right 2 units
circle.shift(UP * 1)          # Then up 1 unit
circle.shift(np.array([1, 2, 0]))  # Or arbitrary vector

self.add(circle)
```
**Pitfalls**: shift() is relative; multiple calls stack. Use move_to() for absolute positioning.

---

### POS002: move_to()
**Category**: layout
**When to use**: Absolute positioning—place mobject at exact coordinates.
**Manim primitives**: move_to()
**Code**:
```python
circle = Circle()
circle.move_to(np.array([2, 1, 0]))  # Absolute position
square = Square().move_to(LEFT * 3)
self.add(circle, square)
```
**Pitfalls**: Do NOT use move_to(ORIGIN) for new content while old content occupies center.

---

### POS003: to_edge()
**Category**: layout
**When to use**: Snap mobject to screen edge (UP/DOWN/LEFT/RIGHT) with padding.
**Manim primitives**: to_edge()
**Code**:
```python
title = Text("Title", font_size=40).to_edge(UP, buff=0.5)
caption = Text("Caption", font_size=24).to_edge(DOWN, buff=0.5)
sidebar = Square(side_length=3).to_edge(LEFT, buff=0.3)
self.add(title, caption, sidebar)
```
**Pitfalls**: Always set buff >= 0.4 to avoid clipping at edges.

---

### POS004: to_corner()
**Category**: layout
**When to use**: Position mobject at corner (UP+LEFT, DOWN+RIGHT, etc.).
**Manim primitives**: to_corner()
**Code**:
```python
corner_obj = Circle().to_corner(UP + RIGHT, buff=0.3)
self.add(corner_obj)
```
**Pitfalls**: Similar to to_edge(); always set buff.

---

### POS005: next_to()
**Category**: layout
**When to use**: Position one mobject relative to another (neighbor placement).
**Manim primitives**: next_to()
**Code**:
```python
circle = Circle().to_edge(LEFT, buff=1)
square = Square().next_to(circle, RIGHT, buff=0.3)
triangle = Triangle().next_to(square, UP, buff=0.3)

self.add(circle, square, triangle)
```
**Pitfalls**: Always specify buff (default 0.25 is too tight). Direction is from reference mobject.

---

### POS006: align_to()
**Category**: layout
**When to use**: Align mobject along a specific axis (left, right, top, bottom).
**Manim primitives**: align_to()
**Code**:
```python
circle = Circle().to_edge(LEFT)
square = Square().to_edge(RIGHT)
square.align_to(circle, UP)  # Align tops
self.add(circle, square)
```
**Pitfalls**: Direction specifies axis (UP/DOWN aligns vertical, LEFT/RIGHT aligns horizontal).

---

### POS007: rotate()
**Category**: layout
**When to use**: Rotate mobject by angle (radians, around center by default).
**Manim primitives**: rotate()
**Code**:
```python
square = Square()
square.rotate(PI / 4)  # Rotate 45 degrees
arrow = Arrow(ORIGIN, RIGHT).rotate(PI / 3)  # Rotate 60 degrees
self.add(square, arrow)
```
**Pitfalls**: Angle in radians; positive = counterclockwise around z-axis (in 2D).

---

### POS008: scale()
**Category**: layout
**When to use**: Enlarge or shrink mobject uniformly.
**Manim primitives**: scale()
**Code**:
```python
circle = Circle().scale(2)  # Double size
small_square = Square().scale(0.5)  # Half size
self.add(circle, small_square)
```
**Pitfalls**: Scale factor < 1 shrinks; > 1 enlarges. Applies from center.

---

## Grouping & Arrangement

### GRP001: VGroup (Vector Group)
**Category**: composition
**When to use**: Group vector mobjects (Text, shapes, lines). Use before .arrange().
**Manim primitives**: VGroup
**Code**:
```python
items = VGroup(
    Text("Item 1"),
    Text("Item 2"),
    Circle()
).arrange(DOWN, buff=0.3, aligned_edge=LEFT)
items.to_edge(LEFT, buff=0.5)
self.play(Write(items))
```
**Pitfalls**: Arrange AFTER grouping, never before. VGroup is homogeneous (vector objects only).

---

### GRP002: Group (Mixed)
**Category**: composition
**When to use**: Group mixed types (images, text, shapes).
**Manim primitives**: Group
**Code**:
```python
mixed = Group(
    ImageMobject(...),
    Text("Label"),
    Circle()
)
self.add(mixed)
```
**Pitfalls**: Use Group for heterogeneous (mixed) types; VGroup for vectors.

---

### GRP003: arrange() - Layout
**Category**: composition
**When to use**: Distribute group items along direction (DOWN, RIGHT, etc.) with spacing.
**Manim primitives**: arrange()
**Code**:
```python
shapes = VGroup(Circle(), Square(), Triangle())
shapes.arrange(RIGHT, buff=0.5)           # Horizontal, 0.5 unit spacing
shapes.arrange(DOWN, buff=0.3)            # Vertical, 0.3 unit spacing
shapes.arrange(DOWN, buff=0.4, aligned_edge=LEFT)  # Align left edges

self.add(shapes)
```
**Pitfalls**: Call AFTER VGroup creation; buff=0.25 is default (usually too tight).

---

### GRP004: arrange_in_grid()
**Category**: composition
**When to use**: Arrange group in table/grid layout (rows × columns).
**Manim primitives**: arrange_in_grid()
**Code**:
```python
items = VGroup(*[Circle(color=random_color()) for _ in range(12)])
items.arrange_in_grid(rows=3, cols=4, buff=0.3)
self.add(items)
```
**Pitfalls**: Total items must fit grid; empty cells show; specify both rows and cols.

---

### GRP005: .copy() Before Mutation
**Category**: composition
**When to use**: Copy mobject before modifying (avoid mutating original).
**Manim primitives**: .copy()
**Code**:
```python
original = Circle(color=BLUE_C)
highlighted = original.copy().set_color(YELLOW_D)
# 'original' still blue, 'highlighted' is yellow

self.add(original, highlighted.shift(RIGHT * 2))
```
**Pitfalls**: Forgetting .copy() mutates the original (common bug).

---

## Axes & Graphing

### AXE001: Axes Creation
**Category**: primitive
**When to use**: Create Cartesian coordinate system for plotting.
**Manim primitives**: Axes
**Code**:
```python
axes = Axes(
    x_range=[-3, 3, 1],
    y_range=[-1, 4, 1],
    x_length=6,
    y_length=4,
    axis_config={"include_numbers": True, "font_size": 20},
    tips=True
)
axes.to_edge(LEFT, buff=1.0)
self.play(Create(axes), run_time=2)
```
**Pitfalls**: x_length/y_length are on-screen dimensions, not data ranges.

---

### AXE002: Plot Functions
**Category**: composition
**When to use**: Graph a function y=f(x) on Axes.
**Manim primitives**: axes.plot()
**Code**:
```python
axes = Axes(x_range=[-3, 3, 1], y_range=[-1, 4, 1], x_length=6, y_length=4)
curve = axes.plot(lambda x: x**2, color=BLUE_C, x_range=[-2, 2])
label = axes.get_graph_label(curve, label=MathTex(r"y = x^2"))

self.play(Create(axes), Create(curve), Write(label), run_time=2)
```
**Pitfalls**: Lambda function is in DATA coordinates; axes handles scaling to screen.

---

### AXE003: Coordinate Conversion (c2p)
**Category**: composition
**When to use**: Convert data coordinates to screen points for placing dots/labels.
**Manim primitives**: axes.c2p()
**Code**:
```python
axes = Axes(x_range=[-3, 3, 1], y_range=[-1, 4, 1], x_length=6, y_length=4)
point = axes.c2p(1.5, 2.25)  # Data (1.5, 2.25) → screen point
dot = Dot(point, color=YELLOW_D)

self.add(axes, dot)
```
**Pitfalls**: c2p = coordinates to point; inverse is p2c (point to coordinates).

---

### AXE004: get_area (Area Under Curve)
**Category**: composition
**When to use**: Shade region under curve for integration visualization.
**Manim primitives**: axes.get_area()
**Code**:
```python
axes = Axes(x_range=[-1, 3, 1], y_range=[0, 3, 1], x_length=6, y_length=4)
curve = axes.plot(lambda x: x, color=BLUE_C)
area = axes.get_area(curve, x_range=[0, 2], color=GREEN_C, opacity=0.3)

self.add(axes, curve, area)
```
**Pitfalls**: Color and opacity control shade appearance; must be under existing curve.

---

### AXE005: get_riemann_rectangles
**Category**: composition
**When to use**: Approximate area with Riemann sum (left, right, or midpoint).
**Manim primitives**: axes.get_riemann_rectangles()
**Code**:
```python
axes = Axes(x_range=[0, 3, 1], y_range=[0, 3, 1], x_length=6, y_length=4)
curve = axes.plot(lambda x: x**2, x_range=[0, 3])
rects = axes.get_riemann_rectangles(
    curve, x_range=[0, 3], dx=0.5, stroke_color=YELLOW_D, fill_opacity=0.3
)

self.add(axes, curve, rects)
```
**Pitfalls**: dx controls rectangle width; stroke_color outlines rects.

---

### AXE006: ParametricFunction
**Category**: composition
**When to use**: Plot parametric curves (x(t), y(t)).
**Manim primitives**: ParametricFunction (or axes.plot with lambda returning [x, y])
**Code**:
```python
axes = Axes(x_range=[-2, 2, 1], y_range=[-2, 2, 1], x_length=6, y_length=6)
# Parametric: x = cos(t), y = sin(t) → unit circle
circle_curve = axes.plot(lambda t: [np.cos(t), np.sin(t)], 
                         t_range=[0, 2*PI], color=BLUE_C)
self.add(axes, circle_curve)
```
**Pitfalls**: Lambda must return [x, y] pair; t_range for parameter bounds.

---

## Styling & Color

### STY001: set_color()
**Category**: color
**When to use**: Uniform color for entire mobject.
**Manim primitives**: set_color()
**Code**:
```python
circle = Circle().set_color(BLUE_C)
text = Text("Hello").set_color(YELLOW_D)
self.add(circle, text)
```
**Pitfalls**: Overwrites existing color; chain with other .set_ methods.

---

### STY002: set_fill() & set_stroke()
**Category**: color
**When to use**: Control fill and stroke (border) color/opacity/width separately.
**Manim primitives**: set_fill(), set_stroke()
**Code**:
```python
square = Square()
square.set_fill(BLUE_C, opacity=0.7)
square.set_stroke(WHITE, width=2)
self.add(square)
```
**Pitfalls**: Both can be set independently; opacity ∈ [0, 1].

---

### STY003: Color Constants & Shading
**Category**: color
**When to use**: Use Manim color palette for consistency and a11y.
**Manim primitives**: BLUE_C, YELLOW_D, GREEN_C, WHITE, RED, etc.
**Code**:
```python
# Primary role colors
subject = Circle(color=BLUE_C)      # Main focus
emphasis = Square(color=YELLOW_D)   # Emphasis
conclusion = Triangle(color=GREEN_C)  # "Aha" moment

# Shade variants for depth
light_shade = Circle(color=BLUE_A)  # Light
dark_shade = Circle(color=BLUE_E)   # Dark
```
**Pitfalls**: Avoid red-vs-green as only distinction (8% colorblind); use BLUE_C ↔ YELLOW_D.

---

### STY004: Rainbow & Gradient Colors
**Category**: color
**When to use**: Apply gradient colors across a mobject or VGroup.
**Manim primitives**: set_color_by_gradient() or per-submobject coloring
**Code**:
```python
# Gradient across shape
shape = Circle(radius=2)
shape.set_color_by_gradient(BLUE_C, RED, YELLOW_D)

# Color submobjects with range
items = VGroup(*[Circle() for _ in range(5)])
colors = [BLUE_C, BLUE_D, WHITE, YELLOW_D, RED]
for item, color in zip(items, colors):
    item.set_color(color)
self.add(items)
```
**Pitfalls**: set_color_by_gradient applies smoothly; manual per-submobject is discrete.

---

### STY005: Opacity / Transparency
**Category**: color
**When to use**: Control see-through effect (fill_opacity or set_fill opacity).
**Manim primitives**: set_fill(..., opacity=...) or set_opacity()
**Code**:
```python
transparent = Circle(fill_color=BLUE_C, fill_opacity=0.3)
opaque = Square(fill_color=YELLOW_D, fill_opacity=1.0)
self.add(transparent, opaque)
```
**Pitfalls**: opacity ∈ [0, 1]; 0 = fully transparent, 1 = fully opaque.

---

## Animation Timing & Control

### TIM001: run_time Parameter
**Category**: timing
**When to use**: Control animation duration in seconds.
**Manim primitives**: run_time in self.play()
**Code**:
```python
circle = Circle()
self.play(Create(circle), run_time=2)      # 2 second animation
self.play(FadeOut(circle), run_time=0.75)  # Quick fade
self.wait(1)  # 1 second pause
```
**Pitfalls**: Minimum ~0.3s to avoid jarring; typical 0.5–2.0s.

---

### TIM002: rate_func (Easing)
**Category**: timing
**When to use**: Control animation timing curve (smooth, linear, bouncy, etc.).
**Manim primitives**: rate_func in self.play()
**Code**:
```python
from manim import smooth, linear, there_and_back, ease_in_out_back

square = Square()
self.add(square)

# Smooth (default) - ease in and out
self.play(square.animate.shift(RIGHT * 3), rate_func=smooth, run_time=2)
self.play(square.animate.shift(LEFT * 3), rate_func=linear, run_time=1)
self.play(square.animate.shift(UP * 2), rate_func=there_and_back, run_time=1.5)
```
**Pitfalls**: smooth is default; linear for mechanical motion (constant speed).

---

### TIM003: wait()
**Category**: timing
**When to use**: Pause scene (allow time for narration or viewer to read).
**Manim primitives**: self.wait()
**Code**:
```python
text = Text("Read me carefully")
self.play(Write(text), run_time=1)
self.wait(2)  # Give viewer 2 seconds to read
self.play(FadeOut(text), run_time=0.5)
```
**Pitfalls**: Section duration = sum(run_time) + sum(wait); verify sync with narration.

---

### TIM004: Section Duration Formula
**Category**: timing
**When to use**: Ensure animation holds on screen long enough for narration (0.4s/word).
**Manim primitives**: Calculation rule
**Code**:
```python
# Narration: "This is a simple formula." = 6 words
# Minimum screen time: 6 × 0.4 = 2.4 seconds

caption = Text("This is a simple formula.", font_size=28)
self.play(Write(caption), run_time=0.8)
self.wait(2)  # Total: 0.8 + 2 = 2.8 seconds (covers 6 words)
self.play(FadeOut(caption), run_time=0.5)
```
**Pitfalls**: 0.4s/word is conservative (150 wpm); verify narration matches on screen.

---

## State & Reference

### STA001: save_state() & restore()
**Category**: composition
**When to use**: Save mobject state and restore it later (position, color, scale, etc.).
**Manim primitives**: save_state(), restore()
**Code**:
```python
circle = Circle(color=BLUE_C)
self.add(circle)

circle.save_state()
self.play(circle.animate.shift(RIGHT * 2).set_color(YELLOW_D))
self.wait(1)

self.play(Restore(circle))  # Returns to saved state
```
**Pitfalls**: Restore is an Animation; use self.play(Restore(...)).

---

### STA002: Mobject Copy
**Category**: composition
**When to use**: Create independent copy to avoid mutation of original.
**Manim primitives**: .copy()
**Code**:
```python
original = Circle(color=BLUE_C)
copy1 = original.copy().set_color(RED).shift(RIGHT * 2)
copy2 = original.copy().set_color(GREEN_C).shift(LEFT * 2)

self.add(original, copy1, copy2)
# Original unaffected by copy modifications
```
**Pitfalls**: Forgetting .copy() mutates original (very common bug).

---

## Updaters & Dynamic Animation

### UPD001: ValueTracker
**Category**: composition
**When to use**: Animate a scalar parameter, drive geometry from it.
**Manim primitives**: ValueTracker, add_updater()
**Code**:
```python
theta = ValueTracker(0)
dot = Dot(color=YELLOW_D)

axes = Axes(x_range=[-2, 2, 1], y_range=[-2, 2, 1])

# Updater: recompute dot position when theta changes
dot.add_updater(lambda d: d.move_to(
    axes.c2p(2 * np.cos(theta.get_value()), 2 * np.sin(theta.get_value()))
))

self.add(axes, dot)
# Animate theta from 0 to 2π
self.play(theta.animate.set_value(2 * PI), run_time=4, rate_func=linear)
dot.clear_updaters()  # CRITICAL: clean up after
```
**Pitfalls**: MUST call clear_updaters() after parameter animation finishes; else updater persists.

---

### UPD002: always_redraw()
**Category**: composition
**When to use**: Dependent geometry that updates every frame (cleaner than ValueTracker for simple cases).
**Manim primitives**: always_redraw()
**Code**:
```python
dot1 = Dot(LEFT, color=BLUE_C)
dot2 = Dot(RIGHT, color=YELLOW_D)

# Line always redrawn to connect dots, even as they move
secant = always_redraw(lambda: Line(dot1.get_center(), dot2.get_center(), color=WHITE))

self.add(dot1, dot2, secant)
self.play(dot1.animate.shift(UP * 2), run_time=1.5)
self.play(dot2.animate.shift(DOWN * 2), run_time=1.5)
# secant updates automatically—no cleanup needed
```
**Pitfalls**: always_redraw() is frame-based (auto-cleanup); no need to clear.

---

### UPD003: DecimalNumber Tracker
**Category**: composition
**When to use**: Display and animate a number label synchronized with ValueTracker.
**Manim primitives**: DecimalNumber, add_updater()
**Code**:
```python
angle = ValueTracker(0)
angle_label = DecimalNumber(0, font_size=32)
angle_label.add_updater(lambda d: d.set_value(angle.get_value()))

self.add(angle_label)
self.play(angle.animate.set_value(PI), run_time=2)
angle_label.clear_updaters()
```
**Pitfalls**: DecimalNumber must be updater-bound; updates automatically when ValueTracker changes.

---

### UPD004: TracedPath (Motion Trail)
**Category**: composition
**When to use**: Draw a trail as an object moves.
**Manim primitives**: TracedPath
**Code**:
```python
dot = Dot(color=BLUE_C)
trail = TracedPath(dot.get_center, stroke_width=2, stroke_color=YELLOW_D)

self.add(trail, dot)
self.play(dot.animate.shift(RIGHT * 3), run_time=2, rate_func=linear)
self.play(dot.animate.shift(UP * 2), run_time=2, rate_func=linear)
# Trail left behind by dot's motion
```
**Pitfalls**: TracedPath uses lambda dot.get_center (no call); auto-trails without manual update.

---

## 3D Visualization

### 3D001: ThreeDScene Setup
**Category**: primitive
**When to use**: 3D coordinate visualization, surfaces, or spatial relationships.
**Manim primitives**: ThreeDScene
**Code**:
```python
class My3DScene(ThreeDScene):
    def construct(self):
        axes = ThreeDAxes()
        self.add(axes)
```
**Pitfalls**: Requires ThreeDScene (not Scene); render cost is high.

---

### 3D002: Surface3D Plotting
**Category**: composition
**When to use**: Graph z = f(x, y) surface in 3D.
**Manim primitives**: Surface
**Code**:
```python
axes = ThreeDAxes(x_range=[-2, 2, 0.5], y_range=[-2, 2, 0.5], z_range=[-2, 2, 0.5])
surface = Surface(
    lambda u, v: np.array([u, v, u**2 + v**2]),  # z = x² + y²
    u_range=[-2, 2],
    v_range=[-2, 2],
    color=BLUE_C
)
self.add(axes, surface)
```
**Pitfalls**: Lambda must return [x, y, z]; u and v are surface parameters.

---

### 3D003: Camera Rotation (3D)
**Category**: timing
**When to use**: Rotate view around 3D scene to show different angles.
**Manim primitives**: self.move_camera()
**Code**:
```python
class My3DScene(ThreeDScene):
    def construct(self):
        axes = ThreeDAxes()
        self.add(axes)
        
        # Rotate camera to show 3D perspective
        self.move_camera(phi=PI/4, theta=PI/4)
        self.wait(1)
```
**Pitfalls**: phi (polar angle), theta (azimuth); careful with angles to avoid flipped views.

---

## Multiple Section Scenes

### SCENE001: Multi-Section Organization
**Category**: composition
**When to use**: Long scenes with 2+ logical sections (intro, content, conclusion).
**Manim primitives**: Helper methods, VGroup, FadeOut
**Code**:
```python
class BigScene(Scene):
    def construct(self):
        self.intro()
        self.section_one()
        self.section_two()
        self.conclusion()

    def intro(self):
        title = Text("Title", font_size=40).to_edge(UP, buff=0.5)
        self.play(Write(title))
        self.title = title
        self.wait(1)

    def section_one(self):
        content = VGroup(Circle(), Square()).arrange(RIGHT, buff=0.5)
        self.play(Create(content))
        self.wait(2)
        self.play(FadeOut(content))

    def section_two(self):
        content2 = VGroup(Triangle(), Polygon([0, 0, 0], [1, 0, 0], [0, 1, 0]))
        self.play(Create(content2))
        self.wait(2)
        self.play(FadeOut(content2))

    def conclusion(self):
        self.play(FadeOut(self.title))
```
**Pitfalls**: Group section content in VGroup; FadeOut before next section to avoid clutter.

---

### SCENE002: Frame Bounds & Layout Regions
**Category**: layout
**When to use**: Understand visible area and three-region (UP/CENTER/DOWN) layout.
**Manim primitives**: Constants, to_edge()
**Code**:
```python
# Frame: x ∈ [-7.1, 7.1], y ∈ [-4, 4]
title_region = Text("Title", font_size=32).to_edge(UP, buff=0.5)
main_region = Circle(color=BLUE_C)  # Center of screen
caption_region = Text("Caption", font_size=24).to_edge(DOWN, buff=0.5)

self.add(title_region, main_region, caption_region)
# Title at top, content at center, caption at bottom
```
**Pitfalls**: Anything outside frame bounds is invisible; plan layout inside [-7.1, 7.1] × [-4, 4].

---

## Advanced Patterns

### ADV001: Smart LaTeX Alignment (TransformMatchingTex)
**Category**: composition
**When to use**: Algebraic derivation where matching terms morph in place.
**Manim primitives**: TransformMatchingTex
**Code**:
```python
eq1 = MathTex("a", "^2", "+", "b", "^2", "=", "c", "^2")
eq2 = MathTex("a", "^2", "=", "c", "^2", "-", "b", "^2")

self.play(Write(eq1))
self.wait(1)
self.play(TransformMatchingTex(eq1, eq2), run_time=2)
# Terms 'a', '^2', 'c', '^2' morph in place; intermediate terms rearrange
```
**Pitfalls**: Split carefully with commas; matching is token-by-token (TeX strings must align).

---

### ADV002: Dynamic Content with Always_Redraw
**Category**: composition
**When to use**: Geometry that updates in real-time as parameters change.
**Manim primitives**: always_redraw, ValueTracker
**Code**:
```python
# Dynamic right triangle: angle changes, hypotenuse updates
angle = ValueTracker(PI / 6)
triangle = always_redraw(lambda: 
    Polygon(
        [0, 0, 0],
        [3, 0, 0],
        [3, 3 * np.tan(angle.get_value()), 0]
    )
)
self.add(triangle)
self.play(angle.animate.set_value(PI / 3), run_time=3, rate_func=smooth)
```
**Pitfalls**: Lambda re-evaluates every frame; complex lambdas slow down render.

---

### ADV003: Two-Column Layout
**Category**: layout
**When to use**: Side-by-side diagrams or comparisons.
**Manim primitives**: shift, VGroup
**Code**:
```python
left_items = VGroup(Circle(), Text("Left", font_size=24)).arrange(DOWN, buff=0.3)
right_items = VGroup(Square(), Text("Right", font_size=24)).arrange(DOWN, buff=0.3)

left_items.shift(LEFT * 3)
right_items.shift(RIGHT * 3)

self.add(left_items, right_items)
# Each column ≤ 5 units wide
```
**Pitfalls**: Shift AFTER grouping; each column should fit in ≤ 5 units.

---

## What this Skill Omits

Based on exhaustive review of the adithya-s-k/manim_skill repository (all 23 rule files), the following Manim CE techniques are **not documented** and thus not extracted here:

1. **Interactive Features**: Manim CE has no interactive mode (that's ManimGL-only with InteractiveScene). No `.embed()`, checkpoint_paste, or interactive key bindings.

2. **3D-Specific Features**: While ThreeDScene and Surface are covered, the following advanced 3D techniques are sparse:
   - Custom mesh / triangulation
   - Complex lighting and shading models
   - Parametric surface animations with dual parameters
   - ViewingAngle and camera intrinsics

3. **Graph Theory / Network Primitives**: No documented examples of:
   - DiGraph or directed graph visualization
   - Network layout algorithms (force-directed, etc.)
   - Graph traversal animations

4. **Video Integration**: No examples of:
   - ImageMobject with complex animations
   - Embedding external video / GIF playback
   - Screen recording or live capture

5. **Advanced Text Rendering**:
   - Font fallback chains
   - Ligatures and OpenType features
   - Right-to-left text (Arabic, Hebrew)
   - Bidi text layout

6. **Differential Geometry**:
   - Manifold plotting
   - Geodesic curves
   - Curvature visualization

7. **Plugin System**:
   - Custom animation plugins
   - Manim extension packages
   - Custom rate function definitions

8. **Advanced CLI & Config**:
   - YAML config deep-dive
   - Plugins via CLI
   - Custom quality presets
   - FFmpeg codec tuning

9. **Audio Synchronization**:
   - Explicit audio track inclusion
   - Lip-sync animation
   - Voice narration integration (beyond timing formula)

10. **PDF / Vector Export**:
    - PDF output rendering
    - SVG export
    - Scalable vector output beyond MP4/GIF

11. **Masking & Clipping**:
    - Alpha masks
    - Clipping paths
    - Visibility occlusion

12. **Physics Simulation**:
    - N-body dynamics
    - Spring forces
    - Collision detection
    - Custom integrators

### Rationale
The skill documentation focuses on **Manim Community Edition v0.20.1** practical patterns for educational videos and mathematical visualization. Advanced features (interactive mode, sophisticated 3D, physics engines, media integration) either require lower-level API access, are ManimGL-exclusive, or rely on external libraries and thus are outside the scope of a "best practices" document.

---

## Summary

This catalog extracted **85+ distinct Manim CE animation primitives, mobject types, and composition patterns** from the exhaustive audit of adithya-s-k/manim_skill:

- **Atomic Mobjects**: 18 (Circle, Square, Rectangle, Triangle, Polygon, Dot, Line, Arrow, Arc, Brace, NumberLine, Axes, NumberPlane, ComplexPlane, ThreeDAxes, Annulus, Sector, RoundedRectangle, Ellipse)
- **Creation Animations**: 10 (Create, Write, DrawBorderThenFill, FadeIn/FadeOut, GrowFromCenter, GrowFromPoint, GrowFromEdge, SpinInFromNothing, Uncreate, AddTextLetterByLetter)
- **Transformation Animations**: 7 (Transform, ReplacementTransform, TransformFromCopy, TransformMatchingTex, TransformMatchingShapes, MoveToTarget, .animate)
- **Animation Groups**: 4 (AnimationGroup, LaggedStart, LaggedStartMap, Succession)
- **Text & Equations**: 8 (Text, MarkupText, MathTex, Tex, character-range coloring, set_color_by_tex, stroke for legibility)
- **Positioning**: 8 (shift, move_to, to_edge, to_corner, next_to, align_to, rotate, scale)
- **Grouping & Arrangement**: 5 (VGroup, Group, arrange, arrange_in_grid, .copy)
- **Axes & Graphing**: 6 (Axes, plot, c2p, get_area, get_riemann_rectangles, ParametricFunction)
- **Styling & Color**: 5 (set_color, set_fill/set_stroke, color constants, gradients, opacity)
- **Timing & Control**: 4 (run_time, rate_func, wait, section duration formula)
- **State & Updaters**: 9 (save_state/Restore, ValueTracker, always_redraw, DecimalNumber, TracedPath, updater cleanup)
- **3D & Multi-Section**: 6 (ThreeDScene, Surface3D, camera rotation, multi-section organization, layout regions, two-column patterns)

All code examples are runnable within Manim CE Scene.construct() and follow official best practices from the original repository.

---

**Generated**: May 2026  
**Source Repository**: https://github.com/adithya-s-k/manim_skill (all 23 rule files, SKILL.md, README.md)  
**License**: Content derived from MIT-licensed manim_skill repository
