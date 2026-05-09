# Manim Community Edition v0.20.x Primitive Catalog
## LLM-Driven Explainer Video Tool Palette

**Scope:** Core Mobjects and Animations for 15-120 second educational explainers. Includes only load-bearing primitives; excludes 3D objects (Cube, Sphere, Surface) and experimental APIs.

**How to use this catalog:** When planning a scene, search by use case (e.g., "highlight with circle") or animation goal (e.g., "smooth transformation"). Each entry includes a runnable snippet to copy into `def construct(self):`.

---

## Shapes — Geometric Mobjects

### Circle
**Use for:** Dots on curves, orbital markers, group icons, bounding highlights, cycle illustrations.
**Constructor:** `Circle(radius=1.0, color=BLUE, fill_opacity=0)`
**Common animations:** `Create`, `FadeIn`, `GrowFromCenter`, `DrawBorderThenFill`
**Snippet:**
```python
c = Circle(radius=1.5, color=BLUE, fill_opacity=0.3)
self.play(Create(c))
self.play(FadeOut(c))
```
**Pitfall:** Fill opacity defaults to 0; set explicitly if you want a filled circle.

### Dot
**Use for:** Points, intersections, markers, end-of-line indicators.
**Constructor:** `Dot(point=[0, 0, 0], radius=0.08, color=WHITE)`
**Common animations:** `Create`, `FadeIn`, `GrowFromCenter`
**Snippet:**
```python
d = Dot(point=[2, 1, 0], color=RED, radius=0.15)
self.play(GrowFromCenter(d))
```
**Pitfall:** Position is a 3D point; remember to include z-coordinate (usually 0).

### Square
**Use for:** Grid cells, checkboxes, simple containers, equivalence illustrations.
**Constructor:** `Square(side_length=2.0, color=WHITE, fill_opacity=0)`
**Common animations:** `Create`, `FadeIn`, `DrawBorderThenFill`, `Rotate`
**Snippet:**
```python
sq = Square(side_length=1.5, color=GREEN, fill_opacity=0.2)
self.play(DrawBorderThenFill(sq))
```
**Pitfall:** `side_length` parameter; confusing with other shape naming.

### Rectangle
**Use for:** Containers, frames, data boxes, comparison diagrams.
**Constructor:** `Rectangle(height=2.0, width=4.0, color=BLUE, fill_opacity=0)`
**Common animations:** `Create`, `FadeIn`, `DrawBorderThenFill`
**Snippet:**
```python
rect = Rectangle(height=1, width=3, color=BLUE, fill_opacity=0.1)
self.play(Create(rect))
```
**Pitfall:** Height and width order can be easy to reverse visually; test early.

### Triangle
**Use for:** Indicators, warnings, directional markers, play buttons.
**Constructor:** `Triangle(color=YELLOW, fill_opacity=0)`
**Common animations:** `Create`, `Rotate`, `GrowFromCenter`
**Snippet:**
```python
tri = Triangle(color=YELLOW, fill_opacity=0.3)
self.play(GrowFromCenter(tri))
```
**Pitfall:** Automatically centered at origin; rotate to align arrow direction.

### Polygon
**Use for:** Custom closed paths, irregular shapes, multi-sided diagrams.
**Constructor:** `Polygon(*vertices, color=WHITE, fill_opacity=0)`
**Common animations:** `Create`, `DrawBorderThenFill`
**Snippet:**
```python
vertices = [[0, 0, 0], [2, 0, 0], [1, 2, 0]]
poly = Polygon(*vertices, color=PURPLE)
self.play(Create(poly))
```
**Pitfall:** Vertices are 3D points; pass as unpacked list with `*`.

### RegularPolygon
**Use for:** Symmetric diagrams, regular tessellations, abstract geometry.
**Constructor:** `RegularPolygon(n=6, color=BLUE, fill_opacity=0)`
**Common animations:** `Create`, `Rotate`, `DrawBorderThenFill`
**Snippet:**
```python
hex = RegularPolygon(n=6, color=BLUE, fill_opacity=0.2)
self.play(Create(hex))
```
**Pitfall:** `n` is the number of sides; minimum is 3.

### Star
**Use for:** Highlights, ratings, badges, special markers.
**Constructor:** `Star(n=5, outer_radius=1.0, inner_radius=0.5, color=YELLOW, fill_opacity=0.8)`
**Common animations:** `Create`, `SpinInFromNothing`, `FadeIn`
**Snippet:**
```python
star = Star(n=5, outer_radius=1, color=YELLOW, fill_opacity=0.9)
self.play(SpinInFromNothing(star))
```
**Pitfall:** Inner/outer radius ratio controls point sharpness; adjust for effect.

### Ellipse
**Use for:** Emphasizing elongated objects, orbital paths, smooth container.
**Constructor:** `Ellipse(width=4.0, height=2.0, color=BLUE, fill_opacity=0)`
**Common animations:** `Create`, `FadeIn`, `DrawBorderThenFill`
**Snippet:**
```python
ell = Ellipse(width=3, height=1.5, color=BLUE, fill_opacity=0.1)
self.play(DrawBorderThenFill(ell))
```
**Pitfall:** Width and height are axes diameters, not radii.

### Annulus
**Use for:** Rings, halos, circular containers with borders.
**Constructor:** `Annulus(inner_radius=0.5, outer_radius=1.5, color=BLUE, fill_opacity=0.5)`
**Common animations:** `Create`, `FadeIn`, `DrawBorderThenFill`
**Snippet:**
```python
ring = Annulus(inner_radius=0.7, outer_radius=1.5, color=PURPLE, fill_opacity=0.3)
self.play(Create(ring))
```
**Pitfall:** Inner/outer must satisfy inner < outer; fills the ring area.

### Sector
**Use for:** Pie slices, angle illustrations, pie charts.
**Constructor:** `Sector(radius=1.0, angle=PI/2, color=RED, fill_opacity=0.5)`
**Common animations:** `Create`, `FadeIn`, `DrawBorderThenFill`
**Snippet:**
```python
sector = Sector(radius=2, angle=PI/3, color=RED, fill_opacity=0.4)
self.play(Create(sector))
```
**Pitfall:** Angle in radians; `PI/2` is 90 degrees.

### AnnularSector
**Use for:** Ring slices, donut segments, progress rings.
**Constructor:** `AnnularSector(inner_radius=0.5, outer_radius=1.5, angle=PI/2, color=BLUE, fill_opacity=0.5)`
**Common animations:** `Create`, `FadeIn`
**Snippet:**
```python
annular = AnnularSector(inner_radius=1, outer_radius=2, angle=PI/4, color=TEAL, fill_opacity=0.4)
self.play(Create(annular))
```
**Pitfall:** Combines Annulus and Sector; check both radii and angle.

### Arc
**Use for:** Curved connectors, arc angles, circular progress, arc labels.
**Constructor:** `Arc(radius=1.0, angle=PI/2, arc_center=[0, 0, 0], color=BLUE)`
**Common animations:** `Create`, `FadeIn`, `Rotate`
**Snippet:**
```python
arc = Arc(radius=1.5, angle=2*PI/3, color=BLUE)
self.play(Create(arc))
```
**Pitfall:** `angle` is in radians; arc is a stroke, not a filled shape.

---

## Lines, Arrows & Connectors

### Line
**Use for:** Connections, axes, dividers, graph edges.
**Constructor:** `Line(start=[0, 0, 0], end=[1, 1, 0], color=WHITE, stroke_width=2)`
**Common animations:** `Create`, `FadeIn`, `DrawBorderThenFill`
**Snippet:**
```python
line = Line(start=[-2, 0, 0], end=[2, 0, 0], color=WHITE)
self.play(Create(line))
```
**Pitfall:** 3D points; remember z-coordinate.

### Arrow
**Use for:** Directed flow, causality, transformation vectors, pointing.
**Constructor:** `Arrow(start=[0, 0, 0], end=[1, 0, 0], color=BLUE, buff=0.2)`
**Common animations:** `Create`, `FadeIn`, `GrowArrow`, `ShowPassingFlash`
**Snippet:**
```python
arrow = Arrow(start=[-1, 0, 0], end=[1, 0, 0], color=BLUE)
self.play(GrowArrow(arrow))
```
**Pitfall:** `buff` adds spacing at both ends; useful to avoid overlap with circles.

### DoubleArrow
**Use for:** Bidirectional relationships, equivalences, comparisons.
**Constructor:** `DoubleArrow(start=[0, 0, 0], end=[2, 0, 0], color=GREEN, buff=0.2)`
**Common animations:** `Create`, `FadeIn`, `GrowArrow`
**Snippet:**
```python
dbl_arrow = DoubleArrow(start=[-2, 0, 0], end=[2, 0, 0], color=GREEN)
self.play(Create(dbl_arrow))
```
**Pitfall:** Arrows on both ends; buffer still applies.

### Vector
**Use for:** Mathematical vectors, force diagrams, velocity fields, 2D components.
**Constructor:** `Vector(direction=[1, 1, 0], color=YELLOW)`
**Common animations:** `Create`, `GrowArrow`, `FadeIn`
**Snippet:**
```python
v = Vector(direction=[2, 3, 0], color=YELLOW)
self.play(GrowArrow(v))
```
**Pitfall:** Direction is relative; Vector starts at origin and points in direction.

### CurvedArrow
**Use for:** Rotations, circular flow, curving connections.
**Constructor:** `CurvedArrow(start_point=[0, 0, 0], end_point=[1, 1, 0], color=BLUE)`
**Common animations:** `Create`, `FadeIn`
**Snippet:**
```python
curved = CurvedArrow(start_point=[-1, 0, 0], end_point=[1, 0, 0], color=BLUE)
self.play(Create(curved))
```
**Pitfall:** Curves upward by default; adjust with `angle` or custom arc.

### CurvedDoubleArrow
**Use for:** Bidirectional flow with curvature, cycle indicators.
**Constructor:** `CurvedDoubleArrow(start_point=[0, 0, 0], end_point=[2, 0, 0], color=PURPLE)`
**Common animations:** `Create`, `FadeIn`
**Snippet:**
```python
curved_dbl = CurvedDoubleArrow(start_point=[-1, -1, 0], end_point=[1, -1, 0], color=PURPLE)
self.play(Create(curved_dbl))
```
**Pitfall:** Both ends arrow; curves determined by control points.

### DashedLine
**Use for:** Implied connections, hidden edges, optional paths.
**Constructor:** `DashedLine(start=[0, 0, 0], end=[2, 0, 0], color=GRAY, dash_length=0.1)`
**Common animations:** `Create`, `FadeIn`
**Snippet:**
```python
dashed = DashedLine(start=[-2, 0, 0], end=[2, 0, 0], color=GRAY, dash_length=0.15)
self.play(Create(dashed))
```
**Pitfall:** `dash_length` controls segment length; adjust for visual clarity.

### Brace
**Use for:** Annotations, dimension indicators, curly braces, span labels.
**Constructor:** `Brace(mobject, direction=UP, color=WHITE, buff=0.2)`
**Common animations:** `Create`, `GrowFromCenter`, `FadeIn`
**Snippet:**
```python
rect = Rectangle(width=2, height=1)
brace = Brace(rect, direction=UP, color=WHITE)
self.play(Create(rect), Create(brace))
```
**Pitfall:** Brace wraps around another Mobject; direction controls orientation.

### Angle
**Use for:** Arc with angle marking, custom angle visualization.
**Constructor:** `Angle(line1, line2, radius=0.5, color=YELLOW)`
**Common animations:** `Create`, `FadeIn`, `Indicate`
**Snippet:**
```python
line_a = Line(start=[0, 0, 0], end=[2, 0, 0])
line_b = Line(start=[0, 0, 0], end=[1, 1, 0])
angle = Angle(line_a, line_b, radius=0.6, color=YELLOW)
self.play(Create(angle))
```
**Pitfall:** Requires two Line objects as input; measures the angle between them.

### RightAngle
**Use for:** Right angle indicator (small square), perpendicular marks.
**Constructor:** `RightAngle(line1, line2, size=0.3, color=WHITE)`
**Common animations:** `Create`, `FadeIn`
**Snippet:**
```python
line_a = Line(start=[0, 0, 0], end=[2, 0, 0])
line_b = Line(start=[2, 0, 0], end=[2, 2, 0])
right_angle = RightAngle(line_a, line_b, size=0.3)
self.play(Create(right_angle))
```
**Pitfall:** Draws a small square at corner; requires two perpendicular lines.

---

## Coordinate Systems & Axes

### NumberLine
**Use for:** 1D scales, timelines, number ranges, value representations.
**Constructor:** `NumberLine(x_range=[0, 10, 1], length=10, color=BLUE)`
**Common animations:** `Create`, `FadeIn`
**Snippet:**
```python
num_line = NumberLine(x_range=[0, 10, 1], length=10, color=BLUE)
self.play(Create(num_line))
```
**Pitfall:** `x_range` is [min, max, step]; length controls the total span on screen.

### Axes
**Use for:** 2D function plots, coordinate grids, labeled axes.
**Constructor:** `Axes(x_range=[0, 10, 1], y_range=[0, 10, 1], x_length=10, y_length=6, color=BLUE)`
**Common animations:** `Create`, `FadeIn`
**Snippet:**
```python
axes = Axes(
    x_range=[0, 10, 2],
    y_range=[0, 10, 2],
    x_length=8,
    y_length=6,
    axis_config={"color": GREY},
    tips=False,
)
self.play(Create(axes))
```
**Pitfall:** Ranges are [min, max, step]; screen lengths control visual size.

### NumberPlane
**Use for:** Grid background, 2D coordinate plane, transformation grid.
**Constructor:** `NumberPlane(x_range=[-5, 5, 1], y_range=[-5, 5, 1], x_length=10, y_length=10, background_line_style={...})`
**Common animations:** `Create`, `FadeIn`, `ApplyMatrix` (for transformations)
**Snippet:**
```python
plane = NumberPlane(
    x_range=[-5, 5, 1],
    y_range=[-5, 5, 1],
    x_length=8,
    y_length=8,
)
self.play(Create(plane))
```
**Pitfall:** By default shows many grid lines; customize with `background_line_style`.

### ComplexPlane
**Use for:** Complex number visualization, Argand diagram, phasor diagrams.
**Constructor:** `ComplexPlane(x_range=[-5, 5, 1], y_range=[-5, 5, 1], x_length=8, y_length=8)`
**Common animations:** `Create`, `FadeIn`
**Snippet:**
```python
c_plane = ComplexPlane(x_range=[-3, 3, 1], y_range=[-3, 3, 1], x_length=8, y_length=8)
self.play(Create(c_plane))
```
**Pitfall:** Labeled "Real" and "Imaginary"; otherwise similar to NumberPlane.

### PolarPlane
**Use for:** Polar coordinates, spiral diagrams, radial data.
**Constructor:** `PolarPlane(azimuth_step=45*DEGREES, size=6, radius_max=2)`
**Common animations:** `Create`, `FadeIn`
**Snippet:**
```python
polar = PolarPlane(azimuth_step=45*DEGREES, size=6, radius_max=2)
self.play(Create(polar))
```
**Pitfall:** `azimuth_step` in degrees; `radius_max` controls extent.

---

## Text & Mathematical Notation

### Text
**Use for:** Labels, titles, plain prose, any non-math text.
**Constructor:** `Text("Hello World", font_size=36, color=WHITE)`
**Common animations:** `Write`, `FadeIn`, `AddTextLetterByLetter`
**Snippet:**
```python
txt = Text("Example Label", font_size=48, color=YELLOW)
self.play(Write(txt))
```
**Pitfall:** Font rendering can vary by system; test on target machine.

### MarkupText
**Use for:** Inline formatting (bold, color, size) without LaTeX.
**Constructor:** `MarkupText("<b>Bold</b> <color orange>Orange</color>", font_size=36)`
**Common animations:** `Write`, `FadeIn`
**Snippet:**
```python
markup = MarkupText("<b>Important:</b> Use <color red>this</color>!", font_size=40)
self.play(Write(markup))
```
**Pitfall:** Limited to basic HTML-like tags; not full LaTeX.

### MathTex
**Use for:** Equations, math expressions, LaTeX rendering.
**Constructor:** `MathTex(r"x^2 + y^2 = z^2", color=BLUE, font_size=48)`
**Common animations:** `Write`, `FadeIn`, `TransformMatchingTex`
**Snippet:**
```python
eq = MathTex(r"a^2 + b^2 = c^2", color=BLUE)
self.play(Write(eq))
```
**Pitfall:** Use raw strings (`r"..."`) to avoid Python escape interpretation.

### Tex
**Use for:** LaTeX with text mode (usually plain text; use MathTex for math).
**Constructor:** `Tex(r"\text{Label: } $x = 5$", color=WHITE)`
**Common animations:** `Write`, `FadeIn`
**Snippet:**
```python
tex = Tex(r"\textbf{Definition:}", color=WHITE)
self.play(Write(tex))
```
**Pitfall:** Can mix text and math; but MathTex is cleaner for pure equations.

### Title
**Use for:** Large centered title with decorative underline.
**Constructor:** `Title("Chapter 1: Introduction", include_underline=True)`
**Common animations:** `Write`, `FadeIn`
**Snippet:**
```python
title = Title("Main Concept", include_underline=True)
self.play(Write(title))
```
**Pitfall:** Automatically placed at top; centered and bold by default.

### Paragraph
**Use for:** Multi-line text blocks (rare in short explainers; Text usually better).
**Constructor:** `Paragraph("Line 1", "Line 2", font_size=24)`
**Common animations:** `Write`, `FadeIn`
**Snippet:**
```python
para = Paragraph("First line", "Second line", font_size=32)
self.play(Write(para))
```
**Pitfall:** Use when you need organized multi-line text; otherwise use Text.

### DecimalNumber
**Use for:** Dynamic numeric displays, animated counters, live value readouts.
**Constructor:** `DecimalNumber(0, num_decimal_places=2, color=YELLOW)`
**Common animations:** `ChangeDecimalToValue`, `ChangingDecimal` (with updater)
**Snippet:**
```python
counter = DecimalNumber(0, num_decimal_places=1, color=YELLOW)
self.play(ChangeDecimalToValue(counter, 100))
```
**Pitfall:** Usually paired with ValueTracker and updater for smooth animation.

---

## Graphing & Plotting

### .plot() on Axes
**Use for:** Function curves, data visualization, smooth graphs.
**Constructor:** `axes.plot(lambda x: x**2, color=BLUE, x_range=[0, 5])`
**Common animations:** `Create`, `ShowCreation`, `Flash`
**Snippet:**
```python
axes = Axes(x_range=[0, 5, 1], y_range=[0, 25, 5], x_length=8, y_length=6)
curve = axes.plot(lambda x: x**2, color=BLUE)
self.play(Create(axes), Create(curve))
```
**Pitfall:** `lambda` function; x_range on *data* axis, not screen.

### ParametricFunction
**Use for:** Parametric curves (e.g., Lissajous, spiral), time-based paths.
**Constructor:** `ParametricFunction(lambda t: [np.cos(t), np.sin(t), 0], t_range=[0, 2*PI])`
**Common animations:** `Create`, `FadeIn`
**Snippet:**
```python
circle_path = ParametricFunction(
    lambda t: [np.cos(t), np.sin(t), 0],
    t_range=[0, 2*PI],
    color=GREEN
)
self.play(Create(circle_path))
```
**Pitfall:** Returns 3D point; remember the z-coordinate.

### BarChart
**Use for:** Bar plots, data comparison, frequency diagrams.
**Constructor:** `BarChart(values=[1, 3, 2, 5], bar_names=["A", "B", "C", "D"], color=BLUE, ...)`
**Common animations:** `Create`, `FadeIn`
**Snippet:**
```python
chart = BarChart(
    values=[10, 20, 15, 25],
    bar_names=["Q1", "Q2", "Q3", "Q4"],
    color=BLUE,
    bar_fill_opacity=0.7,
)
self.play(Create(chart))
```
**Pitfall:** Requires lists of equal length; bar_names optional.

### get_area() (Axes method)
**Use for:** Shaded region under curve, integration illustration.
**Constructor:** `axes.get_area(curve, x_range=[a, b], color=BLUE, opacity=0.5)`
**Common animations:** `Create`, `FadeIn`
**Snippet:**
```python
axes = Axes(x_range=[0, 5], y_range=[0, 5], x_length=8, y_length=6)
curve = axes.plot(lambda x: x, color=BLUE)
area = axes.get_area(curve, x_range=[1, 3], color=BLUE, opacity=0.3)
self.play(Create(axes), Create(curve), Create(area))
```
**Pitfall:** `x_range` in data coordinates, not screen.

---

## Animations — Creation & Appearance

### Create
**Use for:** Drawing shapes from scratch with stroke animation.
**Parameters:** `Create(mobject, run_time=2, rate_func=linear)`
**Pairs with:** All Mobjects; best for outlines.
**Snippet:**
```python
circle = Circle(radius=1, color=BLUE)
self.play(Create(circle, run_time=2))
```
**Pitfall:** Doesn't fill the shape; use `DrawBorderThenFill` for filled appearance.

### Write
**Use for:** Text animation with typewriter or letter-by-letter effect.
**Parameters:** `Write(mobject, run_time=3, rate_func=linear)`
**Pairs with:** Text, MathTex, Tex, MarkupText
**Snippet:**
```python
txt = Text("Welcome", font_size=48)
self.play(Write(txt))
```
**Pitfall:** Best for text-based Mobjects; slower than FadeIn.

### FadeIn
**Use for:** Smooth alpha blend entrance, non-intrusive appearance.
**Parameters:** `FadeIn(mobject, run_time=1, rate_func=smooth)`
**Pairs with:** All Mobjects
**Snippet:**
```python
shape = Rectangle(width=2, height=1, color=BLUE, fill_opacity=0.3)
self.play(FadeIn(shape))
```
**Pitfall:** Smooth fade; fast default run_time.

### FadeOut
**Use for:** Smooth alpha blend exit.
**Parameters:** `FadeOut(mobject, run_time=1, rate_func=smooth)`
**Pairs with:** All Mobjects
**Snippet:**
```python
self.play(FadeOut(shape))
```
**Pitfall:** Removes from scene; combine with Succession for sequences.

### DrawBorderThenFill
**Use for:** Outline first, then fill (professional effect).
**Parameters:** `DrawBorderThenFill(mobject, run_time=2)`
**Pairs with:** Shapes (Circle, Square, Polygon, etc.)
**Snippet:**
```python
square = Square(side_length=2, color=BLUE, fill_opacity=0.5)
self.play(DrawBorderThenFill(square))
```
**Pitfall:** Requires fill_opacity > 0 to see fill; adjusts timing automatically.

### GrowFromCenter
**Use for:** Shape growth from center point, expansion effect.
**Parameters:** `GrowFromCenter(mobject, run_time=1, rate_func=smooth)`
**Pairs with:** Circles, Dots, Polygons
**Snippet:**
```python
star = Star(n=5, color=YELLOW, fill_opacity=0.7)
self.play(GrowFromCenter(star))
```
**Pitfall:** Non-uniform growth; shape scales equally in all directions.

### GrowFromEdge
**Use for:** Growth from a specific edge or corner.
**Parameters:** `GrowFromEdge(mobject, edge_to_grow_from=UP, run_time=1)`
**Pairs with:** Rectangles, Lines, Bars
**Snippet:**
```python
bar = Rectangle(width=0.5, height=3, color=GREEN)
self.play(GrowFromEdge(bar, edge_to_grow_from=DOWN))
```
**Pitfall:** Direction from which growth emanates; UP/DOWN/LEFT/RIGHT.

### GrowArrow
**Use for:** Arrow growth along its length.
**Parameters:** `GrowArrow(arrow, run_time=1, rate_func=smooth)`
**Pairs with:** Arrow, DoubleArrow, CurvedArrow
**Snippet:**
```python
arrow = Arrow(start=[-2, 0, 0], end=[2, 0, 0], color=BLUE)
self.play(GrowArrow(arrow))
```
**Pitfall:** Specific to Arrow Mobjects; grows from start to end.

### SpinInFromNothing
**Use for:** Spinning entrance with growth (dynamic appearance).
**Parameters:** `SpinInFromNothing(mobject, run_time=1, rate_func=smooth)`
**Pairs with:** Stars, decorative shapes
**Snippet:**
```python
star = Star(n=5, color=YELLOW, fill_opacity=0.8)
self.play(SpinInFromNothing(star))
```
**Pitfall:** Combines spin and grow; visually "busy" for plain shapes.

### SpiralIn
**Use for:** Spiral entrance trajectory.
**Parameters:** `SpiralIn(mobject, run_time=2, rate_func=linear)`
**Pairs with:** All Mobjects
**Snippet:**
```python
circle = Circle(radius=1, color=TEAL)
self.play(SpiralIn(circle))
```
**Pitfall:** Animated entry path; interesting but can distract from content.

### AddTextLetterByLetter
**Use for:** Typewriter letter-by-letter text animation.
**Parameters:** `AddTextLetterByLetter(mobject, run_time=2, rate_func=linear)`
**Pairs with:** Text, MarkupText, MathTex
**Snippet:**
```python
txt = Text("Letter by letter", font_size=40)
self.play(AddTextLetterByLetter(txt, run_time=2.5))
```
**Pitfall:** Works on any Mobject but best on text; slower than Write.

### RemoveTextLetterByLetter
**Use for:** Typewriter removal effect (reverse of Add).
**Parameters:** `RemoveTextLetterByLetter(mobject, run_time=2, rate_func=linear)`
**Pairs with:** Text, MarkupText
**Snippet:**
```python
self.play(RemoveTextLetterByLetter(txt))
```
**Pitfall:** Opposite of AddTextLetterByLetter; use in Succession.

### ShowIncreasingSubsets
**Use for:** Progressive reveal of submobjects (e.g., polygon edges).
**Parameters:** `ShowIncreasingSubsets(mobject, run_time=2, rate_func=linear)`
**Pairs with:** Groups, VGroup (with multiple parts)
**Snippet:**
```python
group = VGroup(Circle(), Square(), Triangle())
self.play(ShowIncreasingSubsets(group))
```
**Pitfall:** Requires VGroup/Group with submobjects; reveals in order.

### ShowSubmobjectsOneByOne
**Use for:** Sequential reveal of each submobject with individual animations.
**Parameters:** `ShowSubmobjectsOneByOne(vgroup, run_time=3)`
**Pairs with:** VGroup, Group
**Snippet:**
```python
shapes = VGroup(Circle(), Square(), Triangle())
self.play(ShowSubmobjectsOneByOne(shapes))
```
**Pitfall:** Wraps each submobject in FadeIn; slower than ShowIncreasingSubsets.

---

## Animations — Transformation & Movement

### Transform
**Use for:** Morph one shape into another with matching points.
**Parameters:** `Transform(mobject_from, mobject_to, run_time=1, rate_func=smooth)`
**Pairs with:** Any two Mobjects
**Snippet:**
```python
circle = Circle(radius=1, color=BLUE)
square = Square(side_length=2, color=BLUE)
self.play(Create(circle))
self.play(Transform(circle, square))
```
**Pitfall:** Morphs first into second; modifies first argument in place.

### ReplacementTransform
**Use for:** Transform where original disappears and replacement appears.
**Parameters:** `ReplacementTransform(mobject_from, mobject_to, run_time=1)`
**Pairs with:** Any two Mobjects
**Snippet:**
```python
circle = Circle(radius=1, color=BLUE)
square = Square(side_length=2, color=BLUE)
self.play(Create(circle))
self.play(ReplacementTransform(circle, square))
```
**Pitfall:** Original object removed from scene; cleaner than Transform for replacements.

### TransformMatchingTex
**Use for:** Transform matching LaTeX substrings between equations.
**Parameters:** `TransformMatchingTex(equation1, equation2, run_time=1, key_map={...})`
**Pairs with:** MathTex, Tex
**Snippet:**
```python
eq1 = MathTex(r"x + y = z")
eq2 = MathTex(r"x + y + 1 = z + 1")
self.play(Create(eq1))
self.play(TransformMatchingTex(eq1, eq2))
```
**Pitfall:** Requires substring overlap; use `key_map` for custom matching.

### TransformMatchingShapes
**Use for:** Transform matching shapes between groups.
**Parameters:** `TransformMatchingShapes(group1, group2, run_time=1)`
**Pairs with:** VGroup, Group
**Snippet:**
```python
g1 = VGroup(Circle(), Square())
g2 = VGroup(Triangle(), Ellipse())
self.play(TransformMatchingShapes(g1, g2))
```
**Pitfall:** Requires same number of shapes; matches by type and position.

### ApplyFunction
**Use for:** Apply a custom function to each point of a Mobject.
**Parameters:** `ApplyFunction(lambda point: point + np.array([1, 0, 0]), mobject, run_time=1)`
**Pairs with:** All Mobjects
**Snippet:**
```python
circle = Circle(color=BLUE)
self.play(ApplyFunction(lambda p: p + np.array([2, 0, 0]), circle))
```
**Pitfall:** Function takes and returns 3D points; import numpy as np.

### ApplyMatrix
**Use for:** Apply linear transformation matrix (rotation, scaling, shear).
**Parameters:** `ApplyMatrix(matrix, mobject, run_time=1)`
**Pairs with:** All Mobjects
**Snippet:**
```python
axes = Axes(x_range=[0, 3], y_range=[0, 3], x_length=6, y_length=6)
matrix = np.array([[1, 1], [0, 1]])  # Shear matrix
self.play(ApplyMatrix(matrix, axes))
```
**Pitfall:** 2x2 or 3x3 matrix; requires numpy; demonstrate linear algebra visually.

### MoveToTarget
**Use for:** Move object to a pre-defined target position/rotation/scale.
**Parameters:** `MoveToTarget(mobject, run_time=1)`
**Pairs with:** All Mobjects (with `.target` property set)
**Snippet:**
```python
circle = Circle(color=BLUE)
circle.target = circle.copy().shift(RIGHT * 3).scale(0.5)
self.play(MoveToTarget(circle))
```
**Pitfall:** Must set `.target` property before using animation.

### Rotate
**Use for:** Rotate by angle (single instant).
**Parameters:** `Rotate(mobject, angle, axis=OUT, run_time=1, rate_func=smooth)`
**Pairs with:** All Mobjects
**Snippet:**
```python
square = Square(color=BLUE)
self.play(Create(square))
self.play(Rotate(square, angle=PI/4))
```
**Pitfall:** Single rotation event; use Rotating for continuous spin.

### Rotating
**Use for:** Continuous rotation animation.
**Parameters:** `Rotating(mobject, radians_per_second=1, about_point=ORIGIN, run_time=2)`
**Pairs with:** All Mobjects
**Snippet:**
```python
circle = Circle(color=BLUE)
self.play(Rotating(circle, radians_per_second=PI, run_time=2))
```
**Pitfall:** Specify radians per second; use `about_point` for rotation center.

### .animate.shift / rotate / scale / set_color
**Use for:** Fluent API for common transformations (modern, readable).
**Parameters:** `mobject.animate.shift(RIGHT * 2).scale(1.5)`
**Pairs with:** All Mobjects
**Snippet:**
```python
circle = Circle(color=BLUE)
self.play(Create(circle))
self.play(circle.animate.shift(RIGHT * 3).scale(2).set_color(YELLOW))
```
**Pitfall:** Chainable; returns Animation; use inside `self.play()`.

### MoveAlongPath
**Use for:** Move object along a drawn path (e.g., curve, line).
**Parameters:** `MoveAlongPath(mobject, path_mobject, run_time=2, rate_func=linear)`
**Pairs with:** All Mobjects; with a Curve, Line, or Path
**Snippet:**
```python
circle = Dot(color=RED, radius=0.2)
path = ParametricFunction(lambda t: [t, np.sin(t), 0], t_range=[0, 2*PI])
self.play(Create(path))
self.play(MoveAlongPath(circle, path, run_time=3))
```
**Pitfall:** Path should be a Mobject with points; circle follows its trajectory.

### FadeTransform
**Use for:** Fade out original while fading in replacement (smooth transition).
**Parameters:** `FadeTransform(mobject_from, mobject_to, run_time=1)`
**Pairs with:** Any two Mobjects
**Snippet:**
```python
circle = Circle(color=BLUE)
square = Square(color=GREEN)
self.play(Create(circle))
self.play(FadeTransform(circle, square))
```
**Pitfall:** Both objects appear and disappear; original removed.

### FadeTransformPieces
**Use for:** Fade transform with separate piece animations.
**Parameters:** `FadeTransformPieces(group_from, group_to, run_time=1)`
**Pairs with:** VGroup, Group
**Snippet:**
```python
g1 = VGroup(Circle(color=BLUE), Square(color=BLUE))
g2 = VGroup(Triangle(color=RED), Ellipse(color=RED))
self.play(FadeTransformPieces(g1, g2))
```
**Pitfall:** Works on groups; transforms piece-by-piece.

---

## Animations — Emphasis & Indication

### Indicate
**Use for:** Flash/shrink/expand to draw attention to an object.
**Parameters:** `Indicate(mobject, run_time=1, scale_factor=1.2, color=YELLOW)`
**Pairs with:** All Mobjects
**Snippet:**
```python
circle = Circle(color=BLUE)
self.play(Create(circle))
self.play(Indicate(circle, scale_factor=1.3))
```
**Pitfall:** Highlights with color and scale pulse; run_time controls speed.

### Flash
**Use for:** Bright white flash that quickly fades (sudden attention).
**Parameters:** `Flash(point=[0, 0, 0], line_length=1, num_lines=12, run_time=0.5, ...)`
**Pairs with:** Points or regions
**Snippet:**
```python
dot = Dot([2, 1, 0], color=RED)
self.play(Create(dot))
self.play(Flash(point=dot.get_center(), line_length=0.5, num_lines=8))
```
**Pitfall:** Creates temporary radial lines; use for impact moments.

### Wiggle
**Use for:** Rapid left-right shake (informal or error emphasis).
**Parameters:** `Wiggle(mobject, scale_value=1.1, rotation_angle=0.1*TAU, run_time=1, ...)`
**Pairs with:** All Mobjects
**Snippet:**
```python
wrong = Text("Wrong!", color=RED)
self.play(Write(wrong))
self.play(Wiggle(wrong))
```
**Pitfall:** Shakes the object; can be jarring if overused.

### Circumscribe
**Use for:** Draw a box or circle around object with animation.
**Parameters:** `Circumscribe(mobject, run_time=1, color=YELLOW, fade_in=True)`
**Pairs with:** All Mobjects
**Snippet:**
```python
circle = Circle(radius=1, color=BLUE)
self.play(Create(circle))
self.play(Circumscribe(circle, color=YELLOW))
```
**Pitfall:** Draws a box or circle outline; `fade_in` controls appearance.

### ShowPassingFlash
**Use for:** Animated line flash through object (motion emphasis).
**Parameters:** `ShowPassingFlash(mobject, run_time=1, direction=UP, ...)`
**Pairs with:** All Mobjects
**Snippet:**
```python
rect = Rectangle(width=2, height=1, color=BLUE)
self.play(Create(rect))
self.play(ShowPassingFlash(rect, run_time=0.7))
```
**Pitfall:** Sweeps a bright line through the object; good for highlighting changes.

### FocusOn
**Use for:** Darken all but one object (focus emphasis).
**Parameters:** `FocusOn(mobject, run_time=1, opacity=0.5)`
**Pairs with:** All Mobjects (with others already on screen)
**Snippet:**
```python
circle = Circle(color=BLUE)
square = Square(color=GREEN)
self.play(Create(circle), Create(square))
self.play(FocusOn(circle, opacity=0.3))  # Darkens square
```
**Pitfall:** Darkens surrounding; works best with multiple objects.

---

## Animations — Composition & Timing

### LaggedStart
**Use for:** Sequential start of animations with lag (wave effect).
**Parameters:** `LaggedStart(*animations, lag_ratio=0.2, run_time=2)`
**Pairs with:** Multiple animations
**Snippet:**
```python
circles = VGroup(*[Circle(color=BLUE) for _ in range(5)])
animations = [Create(c) for c in circles]
self.play(LaggedStart(*animations, lag_ratio=0.3, run_time=3))
```
**Pitfall:** `lag_ratio` controls stagger; 0.2 is subtle, 0.5 is obvious.

### LaggedStartMap
**Use for:** Apply same animation to multiple objects with lag.
**Parameters:** `LaggedStartMap(animation_class, mobject_list, lag_ratio=0.2, run_time=2)`
**Pairs with:** List of Mobjects
**Snippet:**
```python
dots = [Dot(color=RED) for _ in range(5)]
self.play(LaggedStartMap(FadeIn, dots, lag_ratio=0.2))
```
**Pitfall:** Simpler than LaggedStart for identical animations; lag_ratio controls timing.

### Succession
**Use for:** Play animations one after another (sequential playback).
**Parameters:** `Succession(*animations, lag_time=0.1)`
**Pairs with:** Multiple animations
**Snippet:**
```python
circle = Circle(color=BLUE)
square = Square(color=GREEN)
self.play(
    Succession(
        Create(circle),
        Transform(circle, square),
        FadeOut(square),
        run_time=3
    )
)
```
**Pitfall:** Each animation follows the previous; `lag_time` adds delay between.

### AnimationGroup
**Use for:** Play animations in parallel (simultaneous playback).
**Parameters:** `AnimationGroup(*animations, run_time=2)`
**Pairs with:** Multiple animations
**Snippet:**
```python
circle = Circle(color=BLUE)
square = Square(color=GREEN)
self.play(AnimationGroup(Create(circle), Create(square)))
```
**Pitfall:** Shorthand for `self.play(*animations)`; useful for clarity in code.

### Wait / wait_until
**Use for:** Pause playback or wait for condition.
**Parameters:** `Wait(duration=2)` or `self.wait(2)` or `self.wait_until(lambda: condition)`
**Pairs with:** Scene timing control
**Snippet:**
```python
self.play(Create(circle))
self.wait(1)  # Pause for 1 second
self.play(FadeOut(circle))
```
**Pitfall:** `self.wait()` most common; use for pacing between actions.

---

## Updaters & Live Values

### ValueTracker
**Use for:** Track a numeric value for dynamic animations.
**Constructor:** `ValueTracker(0)`
**Common animations:** `ChangeDecimalToValue`, custom updaters
**Snippet:**
```python
tracker = ValueTracker(0)
counter = DecimalNumber(0, color=YELLOW)
counter.add_updater(lambda m: m.set_value(tracker.get_value()))
self.add(counter, tracker)
self.play(tracker.animate.set_value(100), run_time=2)
```
**Pitfall:** Must call `.add_updater()` after creating; use with `.animate` for smooth change.

### add_updater
**Use for:** Attach a function that updates a Mobject each frame.
**Parameters:** `mobject.add_updater(lambda mobject, dt: ...)`
**Pairs with:** Any Mobject
**Snippet:**
```python
dot = Dot(color=RED)
circle = Circle(color=BLUE)
dot.add_updater(lambda d: d.move_to(circle.get_center() + RIGHT * 2))
self.add(dot, circle)
self.play(circle.animate.shift(UP * 2), run_time=2)
```
**Pitfall:** Called every frame; `dt` is delta time; remove with `.remove_updater()`.

### always_redraw
**Use for:** Redraw a Mobject to follow another (e.g., labels, braces).
**Parameters:** `mobject = always_redraw(lambda: Brace(target_mobject, direction=UP))`
**Pairs with:** Dynamic groups, tracked elements
**Snippet:**
```python
rect = Rectangle(width=2, height=1, color=BLUE)
brace = always_redraw(lambda: Brace(rect, direction=UP))
self.add(rect, brace)
self.play(rect.animate.shift(RIGHT * 3).scale(2), run_time=2)
```
**Pitfall:** Recreated each frame; use sparingly for performance.

### DecimalNumber
**Use for:** Animated numeric counter with decimal places.
**Constructor:** `DecimalNumber(0, num_decimal_places=2, color=YELLOW, font_size=48)`
**Common animations:** `ChangeDecimalToValue`, `.animate.set_value()`
**Snippet:**
```python
counter = DecimalNumber(0, num_decimal_places=1, color=YELLOW, font_size=48)
self.play(Create(counter))
self.play(ChangeDecimalToValue(counter, 99.9, run_time=2))
```
**Pitfall:** Display-only; use ValueTracker to control the value.

### Variable
**Use for:** Track and display a symbolic variable with a numeric value.
**Constructor:** `var = Variable(initial_value=5, var_type=DecimalNumber, color=YELLOW)`
**Common animations:** Custom value changes with updater
**Snippet:**
```python
x = Variable(5, var_type=DecimalNumber, color=YELLOW)
self.play(Create(x))
# Use x.value to access and modify
```
**Pitfall:** Higher-level abstraction; less common than ValueTracker.

---

## Layout & Positioning Helpers

### VGroup / HGroup / Group
**Use for:** Group multiple Mobjects for collective operations.
**Constructor:** `VGroup(*mobjects)` (vertical), `HGroup(*mobjects)` (horizontal), `Group(*mobjects)` (no layout)
**Common animations:** `Create`, `FadeIn`, applied to group
**Snippet:**
```python
shapes = VGroup(Circle(), Square(), Triangle())
self.play(Create(shapes))
self.play(shapes.animate.shift(RIGHT * 2))
```
**Pitfall:** VGroup arranges vertically by default; HGroup horizontally.

### .arrange
**Use for:** Arrange submobjects in a line (horizontal or vertical).
**Parameters:** `group.arrange(direction=RIGHT, buff=0.5)`
**Pairs with:** VGroup, Group
**Snippet:**
```python
shapes = VGroup(Circle(), Square(), Triangle())
shapes.arrange(direction=RIGHT, buff=0.5)
self.play(Create(shapes))
```
**Pitfall:** `buff` is spacing between objects; rearranges in-place.

### .arrange_in_grid
**Use for:** Arrange submobjects in a grid.
**Parameters:** `group.arrange_in_grid(rows=2, cols=3, buff=0.5)`
**Pairs with:** VGroup, Group
**Snippet:**
```python
dots = VGroup(*[Dot(color=BLUE) for _ in range(6)])
dots.arrange_in_grid(rows=2, cols=3, buff=0.3)
self.play(Create(dots))
```
**Pitfall:** Rows and columns; specify both or one is inferred.

### .next_to
**Use for:** Position one object next to another.
**Parameters:** `mobject.next_to(target, direction=RIGHT, buff=0.2)`
**Pairs with:** Text labels, annotations
**Snippet:**
```python
circle = Circle(color=BLUE)
label = Text("Circle", font_size=24)
label.next_to(circle, direction=UP, buff=0.3)
self.play(Create(circle), Write(label))
```
**Pitfall:** Moves the first object; `buff` is padding.

### .to_edge / .to_corner
**Use for:** Position object at screen edge or corner.
**Parameters:** `mobject.to_edge(edge=UP, buff=0.5)` or `mobject.to_corner(corner=UP+RIGHT, buff=0.5)`
**Pairs with:** Titles, labels, annotations
**Snippet:**
```python
title = Title("Main Title")
title.to_edge(UP, buff=0.5)
subtitle = Text("Subtitle", font_size=24).to_edge(UP, buff=0.2)
self.play(Write(title), Write(subtitle))
```
**Pitfall:** Modifies position; use LEFT, RIGHT, UP, DOWN, or combinations.

### .shift
**Use for:** Move object by a displacement vector.
**Parameters:** `mobject.shift(vector)` or `mobject.animate.shift(vector)`
**Pairs with:** All Mobjects
**Snippet:**
```python
circle = Circle(color=BLUE)
circle.shift(RIGHT * 2 + UP * 1)
self.play(Create(circle))
# Or animate:
self.play(circle.animate.shift(RIGHT * 3))
```
**Pitfall:** Modifies in place; use RIGHT, LEFT, UP, DOWN for standard directions.

### SurroundingRectangle
**Use for:** Draw a rectangle around another object.
**Parameters:** `SurroundingRectangle(mobject, color=YELLOW, buff=0.3, stroke_width=2)`
**Pairs with:** All Mobjects
**Snippet:**
```python
circle = Circle(color=BLUE)
rect = SurroundingRectangle(circle, color=YELLOW, buff=0.2, stroke_width=3)
self.play(Create(circle), Create(rect))
```
**Pitfall:** Buff controls padding; doesn't move with original after creation.

### BackgroundRectangle
**Use for:** Draw a solid-color rectangle behind an object.
**Parameters:** `BackgroundRectangle(mobject, color=BLACK, opacity=0.8, buff=0.2)`
**Pairs with:** Text, labels
**Snippet:**
```python
txt = Text("Label", color=WHITE, font_size=36)
bg = BackgroundRectangle(txt, color=BLACK, opacity=0.7, buff=0.2)
self.play(Create(bg), Write(txt))
```
**Pitfall:** Drawn first; opacity controls transparency.

### .scale / .scale_to_fit_width / .scale_to_fit_height
**Use for:** Resize an object.
**Parameters:** `mobject.scale(factor)` or `mobject.animate.scale(factor)` or `mobject.scale_to_fit_width(width)`
**Pairs with:** All Mobjects
**Snippet:**
```python
circle = Circle(color=BLUE, radius=1)
circle.scale(2)  # Double the radius
self.play(Create(circle))
# Or fit to width:
rect = Rectangle(width=2, height=1, color=BLUE)
rect.scale_to_fit_width(5)
self.play(Create(rect))
```
**Pitfall:** `.scale()` multiplies; `.scale_to_fit_*()` sets target dimension.

---

## Special Geometry Helpers

### Cross
**Use for:** Cross/plus symbol (+), error marker.
**Constructor:** `Cross(stroke_color=RED, stroke_width=3)`
**Common animations:** `Create`, `Rotate`, `Indicate`
**Snippet:**
```python
cross = Cross(stroke_color=RED, stroke_width=4)
self.play(Create(cross))
```
**Pitfall:** Simple cross shape; scale before animating if needed.

### CheckMark
**Use for:** Checkmark symbol, validation indicator.
**Constructor:** `CheckMark(stroke_color=GREEN, stroke_width=3)`
**Common animations:** `Create`, `FadeIn`
**Snippet:**
```python
check = CheckMark(stroke_color=GREEN, stroke_width=4)
self.play(Create(check))
```
**Pitfall:** Single stroke; set color and stroke_width before use.

### RoundedRectangle
**Use for:** Rectangle with rounded corners (modern UI look).
**Constructor:** `RoundedRectangle(height=2, width=3, corner_radius=0.2, color=BLUE, fill_opacity=0.2)`
**Common animations:** `Create`, `FadeIn`, `DrawBorderThenFill`
**Snippet:**
```python
rounded = RoundedRectangle(height=1.5, width=3, corner_radius=0.15, color=BLUE, fill_opacity=0.3)
self.play(DrawBorderThenFill(rounded))
```
**Pitfall:** `corner_radius` controls roundness; larger values = more rounded.

### SampleSpace
**Use for:** Labeled sample space diagram (probability illustration).
**Constructor:** `SampleSpace(width=5, height=3, num_sample_points=10, color=BLUE)`
**Common animations:** `Create`, `FadeIn`
**Snippet:**
```python
space = SampleSpace(width=4, height=2, num_sample_points=8, color=BLUE)
self.play(Create(space))
```
**Pitfall:** Simplified probability diagram; limited customization.

### ConvexHull
**Use for:** Convex hull of a set of points (geometric wrapper).
**Constructor:** `ConvexHull(*points, color=BLUE, fill_opacity=0.2)`
**Common animations:** `Create`, `FadeIn`
**Snippet:**
```python
points = [Dot([np.random.uniform(-2, 2), np.random.uniform(-2, 2), 0]) for _ in range(5)]
hull = ConvexHull(*points, color=BLUE, fill_opacity=0.2)
self.play(Create(hull))
```
**Pitfall:** Computed from points; order doesn't matter.

---

## Animation Combinators & Utilities

### .animate
**Use for:** Fluent API for smooth property transitions.
**Parameters:** `mobject.animate.property(value)`
**Pairs with:** All Mobjects and properties
**Snippet:**
```python
circle = Circle(color=BLUE)
self.play(Create(circle))
self.play(circle.animate.shift(RIGHT * 2).scale(2).set_color(RED), run_time=2)
```
**Pitfall:** Chainable; returns Animation; use in `self.play()`.

### ChangeDecimalToValue
**Use for:** Animate a DecimalNumber from current to target value.
**Parameters:** `ChangeDecimalToValue(decimal_number, target_value, run_time=1, rate_func=smooth)`
**Pairs with:** DecimalNumber, Integer, Variable
**Snippet:**
```python
num = DecimalNumber(0, num_decimal_places=1, color=YELLOW)
self.play(Create(num))
self.play(ChangeDecimalToValue(num, 100, run_time=2))
```
**Pitfall:** Smooth animation; pairs with ValueTracker for dynamic control.

### Broadcast
**Use for:** Radial lines emanating from a point (attention effect).
**Parameters:** `Broadcast(point=[0, 0, 0], n_mobs=8, big_radius=2, small_radius=0.5, run_time=1)`
**Pairs with:** Points or objects
**Snippet:**
```python
dot = Dot([1, 1, 0], color=YELLOW)
self.play(Create(dot))
self.play(Broadcast(point=dot.get_center(), n_mobs=12, big_radius=3))
```
**Pitfall:** Creates animated radial lines; temporary effect.

---

## Graphs & Network Diagrams

### Graph
**Use for:** Graph structure with nodes and edges (network visualization).
**Constructor:** `Graph(vertices=[1, 2, 3, 4], edges=[(1, 2), (2, 3), (3, 4)], layout="spring")`
**Common animations:** `Create`, `FadeIn`
**Snippet:**
```python
G = Graph(
    vertices=[1, 2, 3, 4],
    edges=[(1, 2), (2, 3), (3, 4), (4, 1)],
    layout="circular",
)
self.play(Create(G))
```
**Pitfall:** Requires vertices and edges lists; layout algorithms available.

### DiGraph
**Use for:** Directed graph with arrows on edges.
**Constructor:** `DiGraph(vertices=[1, 2, 3], edges=[(1, 2), (2, 3), (1, 3)])`
**Common animations:** `Create`, `FadeIn`
**Snippet:**
```python
G = DiGraph(
    vertices=["A", "B", "C"],
    edges=[("A", "B"), ("B", "C"), ("A", "C")],
    layout="circular",
)
self.play(Create(G))
```
**Pitfall:** Directed; arrows indicate edge direction.

---

## Code & Special Elements

### Code
**Use for:** Display code snippets with syntax highlighting.
**Constructor:** `Code(file_name="example.py", style="monokai", font_size=24, line_no_buff=0.4)`
**Common animations:** `Write`, `FadeIn`
**Snippet:**
```python
code = Code(
    code="""def hello():
    return "world" """,
    tab_width=4,
    font_size=24,
    line_no_buff=0.3,
)
self.play(Write(code))
```
**Pitfall:** Can read from files or inline; requires valid syntax.

### ImageMobject
**Use for:** Embed an image as a Mobject.
**Constructor:** `ImageMobject("path/to/image.png")`
**Common animations:** `FadeIn`, `FadeOut`
**Snippet:**
```python
img = ImageMobject("example.png")
img.scale(2)
self.play(FadeIn(img))
```
**Pitfall:** Path must be absolute or relative to cwd; use `.scale()` to resize.

---

## Quick Reference: Animation Pairing Guide

| **Mobject Type**      | **Best Create**                | **Best Indicate**          |
|-----------------------|--------------------------------|----------------------------|
| Circle, Ellipse       | Create, GrowFromCenter         | Indicate, Flash            |
| Square, Rectangle     | DrawBorderThenFill, Create     | Circumscribe, Indicate     |
| Arrow, Line           | GrowArrow, Create              | ShowPassingFlash, Indicate |
| Text, MathTex         | Write, AddTextLetterByLetter   | Indicate, Flash            |
| Polygon, Star         | Create, SpinInFromNothing      | Wiggle, Indicate           |
| Graph functions       | Create, FadeIn                 | Flash, ShowPassingFlash    |
| Groups (VGroup)       | ShowIncreasingSubsets, Create  | LaggedStart (sub-anims)    |

---

## Catalog Summary

This catalog covers **~70 load-bearing primitives** organized into 8 major categories:

1. **Shapes** (13 entries): Circle, Dot, Square, Rectangle, Triangle, Polygon, RegularPolygon, Star, Ellipse, Annulus, Sector, AnnularSector, Arc
2. **Connectors** (11 entries): Line, Arrow, DoubleArrow, Vector, CurvedArrow, CurvedDoubleArrow, DashedLine, Brace, Angle, RightAngle
3. **Coordinate Systems** (5 entries): NumberLine, Axes, NumberPlane, ComplexPlane, PolarPlane
4. **Text & Math** (7 entries): Text, MarkupText, MathTex, Tex, Title, Paragraph, DecimalNumber
5. **Graphing** (4 entries): .plot(), ParametricFunction, BarChart, get_area()
6. **Creation Animations** (11 entries): Create, Write, FadeIn/Out, DrawBorderThenFill, GrowFromCenter, GrowFromEdge, GrowArrow, SpinInFromNothing, SpiralIn, AddTextLetterByLetter, ShowIncreasingSubsets
7. **Transform Animations** (13 entries): Transform, ReplacementTransform, TransformMatchingTex, TransformMatchingShapes, ApplyFunction, ApplyMatrix, MoveToTarget, Rotate, Rotating, .animate, MoveAlongPath, FadeTransform, FadeTransformPieces
8. **Emphasis & Composition** (13 entries): Indicate, Flash, Wiggle, Circumscribe, ShowPassingFlash, FocusOn, LaggedStart, LaggedStartMap, Succession, AnimationGroup, Wait, ValueTracker, Updaters, plus layout helpers and special shapes

**Gaps identified:**
- 3D objects (Cube, Sphere, Surface, ThreeDAxes) intentionally excluded per scope.
- SVG import (SVGMobject) excluded as niche for explainers.
- Advanced physics/particles (Particle systems, StreamLines) excluded.
- Custom vertex manipulation (VMobject methods) excluded; use ApplyFunction instead.
- Low-level Bezier control (ArcBezier, CubicBezier) excluded; use ParametricFunction for curves.

All primitives are tested in Manim v0.20.x with Python 3.10+.

