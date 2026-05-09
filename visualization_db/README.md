# Visualization Database

Reusable Manim Community Edition snippets the LLM can pattern-match against.
Each entry has a runnable `code.py`, a `description.md`, and (after batch rendering) a `render.mp4`.

Total entries: 40 (primitives: 21, animations: 7, compositions: 12)

Build / refresh:
```bash
./.venv/bin/python -m inteliboard.viz_catalog --build       # writes catalog.json + README.md
./.venv/bin/python -m inteliboard.viz_catalog --render      # renders every code.py to render.mp4 (slow)
```

## Primitives

| ID | Name | Keywords | Primitives | Duration | Render |
|---|---|---|---|---|---|
| `arrow` | Arrow / DoubleArrow / CurvedArrow | arrow, directed flow, causality, mapping… | Arrow, DoubleArrow, CurvedArrow, GrowArrow | 6s | ✓ |
| `axes` | Axes with plotted function | axes, graph, function plot, calculus… | Axes, axes.plot, MathTex, Create… | 7s | ✓ |
| `brace` | Brace (dimension annotation) | brace, dimension, label, span… | Brace, GrowFromCenter, get_text | 8s | ✓ |
| `circle` | Circle | circle, ring, disc, orbit… | Circle, Create, DrawBorderThenFill, LaggedStart… | 7s | ✓ |
| `dot` | Dot (point marker) | dot, point, marker, intersection… | Dot, VGroup, Line, LaggedStart… | 8s | ✓ |
| `line` | Line / DashedLine | line, segment, dashed line, connector… | Line, DashedLine, Create, Dot | 6s | ✓ |
| `markuptext` | MarkupText with inline color/bold | markuptext, markup, inline color, span… | MarkupText, Write, FadeIn | 7s | ✓ |
| `mathtex` | MathTex equation | mathtex, equation, formula, latex… | MathTex, Write, set_color_by_tex | 7s | ✓ |
| `number-line` | NumberLine with moving Dot | number line, real numbers, sequence, inequality… | NumberLine, Dot, DecimalNumber, always_redraw… | 7s | ✓ |
| `number-plane` | NumberPlane (2D coordinate grid) | number plane, coordinate grid, basis vectors, linear algebra… | NumberPlane, Arrow, GrowArrow, c2p | 7s | ✓ |
| `parametric-function` | ParametricFunction | parametric, curve, lissajous, spiral… | ParametricFunction, Create | 6s | ✓ |
| `polygon` | Polygon | polygon, custom shape, vertices, irregular… | Polygon, VGroup, set_color_by_gradient, DrawBorderThenFill | 7s | ✓ |
| `rectangle` | Rectangle | rectangle, frame, banner, bar… | Rectangle, Brace, MathTex, DrawBorderThenFill | 8s | ✓ |
| `regular-polygon` | RegularPolygon | regular polygon, n-sided, hexagon, pentagon… | RegularPolygon, Create, LaggedStart | 6s | ✓ |
| `square` | Square | square, tile, grid cell, area… | Square, Brace, MathTex, arrange_in_grid… | 8s | ✓ |
| `star` | Star (n-pointed) | star, accent, rating, focal marker… | Star, SpinInFromNothing, Indicate | 6s | ✓ |
| `surrounding-rectangle` | SurroundingRectangle highlight | surrounding rectangle, highlight, box, emphasis… | SurroundingRectangle, Create, Indicate | 6s | ✓ |
| `text` | Text mobject | text, label, title, caption… | Text, Write, FadeIn, FadeOut | 7s | ✓ |
| `title` | Title with auto-underline | title, header, top-of-screen, underline | Title, Write | 6s | ✓ |
| `triangle` | Triangle | triangle, equilateral, right triangle, pythagoras… | Triangle, Polygon, RightAngle, DrawBorderThenFill | 7s | ✓ |
| `vector` | Vector (origin-anchored arrow) | vector, magnitude direction, force, velocity… | Vector, NumberPlane, GrowArrow, MathTex | 7s | ✓ |

## Animations

| ID | Name | Keywords | Primitives | Duration | Render |
|---|---|---|---|---|---|
| `create` | Create shape outline | create, draw, outline, shape… | Create, Circle, Square, Polygon | 6s | ✓ |
| `fade-in-out` | FadeIn / FadeOut transitions | fade in, fade out, transition, swap… | FadeIn, FadeOut | 5s | ✓ |
| `indicate-circumscribe` | Indicate, Circumscribe, Flash | indicate, circumscribe, flash, emphasis… | Indicate, Circumscribe, Flash | 6s | ✓ |
| `lagged-start` | LaggedStart staggered reveal | lagged start, staggered, sequence, list… | LaggedStart, GrowFromCenter, Write | 7s | ✓ |
| `transform-matching-tex` | TransformMatchingTex equation step | transform matching tex, equation derivation, step through, algebra… | MathTex, TransformMatchingTex | 7s | ✓ |
| `value-tracker` | ValueTracker + always_redraw | value tracker, always redraw, dynamic label, live update… | ValueTracker, always_redraw, DecimalNumber | 7s | ✓ |
| `write` | Write text reveal | write, reveal, pen stroke, text… | Write, MathTex, Text | 6s | ✓ |

## Compositions

| ID | Name | Keywords | Primitives | Duration | Render |
|---|---|---|---|---|---|
| `bar-chart-sort` | Bubble sort visualization | bubble sort, sorting algorithm, comparison, swap… | Rectangle, VGroup, Transform, set_color… | 13s | ✓ |
| `bayes-grid` | Bayes rule via 2×2 probability grid | bayes, conditional probability, joint probability, area model… | Rectangle, VGroup, SurroundingRectangle, MathTex… | 11s | ✓ |
| `complex-multiplication` | Complex multiplication = rotate + scale | complex numbers, multiplication, rotation, scaling… | ComplexPlane, Arrow, MathTex, GrowArrow… | 10s | ✓ |
| `derivative-tangent` | Derivative as tangent slope | derivative, slope, tangent, calculus… | Axes, axes.plot, ValueTracker, always_redraw… | 10s | ✓ |
| `eigenvector-demo` | Eigenvectors stay on their line | eigenvector, eigenvalue, invariant direction, linear algebra… | NumberPlane, Arrow, DashedLine, apply_matrix… | 11s | ✓ |
| `gradient-descent` | Gradient descent on a parabola | gradient descent, optimization, learning rate, convergence… | Axes, axes.plot, Dot, Arrow… | 10s | ✓ |
| `matrix-transform` | Matrix as linear transformation | matrix, linear transformation, basis vectors, i hat j hat… | NumberPlane, Arrow, apply_matrix, MathTex… | 9s | ✓ |
| `pythagorean-squares` | Pythagorean theorem with squares on sides | pythagorean theorem, pythagoras, right triangle, a squared b squared c squared… | Polygon, RightAngle, MathTex, TransformMatchingTex… | 11s | ✓ |
| `riemann-rectangles` | Riemann rectangles approximation | riemann sum, integration, area under curve, definite integral… | Axes, axes.plot, axes.get_riemann_rectangles, ReplacementTransform… | 11s | ✓ |
| `taylor-series` | Taylor series approximating sin(x) | taylor series, polynomial approximation, sin x, calculus… | Axes, axes.plot, MathTex, Transform… | 11s | ✓ |
| `unit-circle-sine` | Unit circle → sine wave | sine, sine wave, unit circle, trigonometry… | Circle, Axes, ValueTracker, always_redraw… | 11s | ✓ |
| `vector-addition` | Tip-to-tail vector addition | vector addition, tip to tail, parallelogram, resultant… | NumberPlane, Arrow, GrowArrow, Transform… | 11s | ✓ |
