---
id: axes
category: primitive
name: Axes with plotted function
topic_keywords: [axes, graph, function plot, calculus, derivative, integral, parabola]
manim_primitives: [Axes, axes.plot, MathTex, Create, Write]
duration_s: 7
narrative_pattern: foundational
pedagogical_role: primitive
---

# Axes with plotted function

**When to use**: 2D Cartesian plots — function curves, derivatives, integrals, anywhere you need x and y axes.

**Pairs well with**: ParametricFunction, ValueTracker (animate a tangent or moving dot), Brace (slope/area annotations), get_riemann_rectangles (integrals).

**Snippet for prompt injection**:
```python
axes = Axes(x_range=[-3, 3, 1], y_range=[-1, 5, 1], x_length=8, y_length=4)
graph = axes.plot(lambda x: 0.5 * x**2, color=BLUE_C)
label = MathTex(r"y = \tfrac{1}{2}x^2", color=BLUE_C).next_to(graph, UR)
self.play(Create(axes), Create(graph), Write(label))
```

**Pitfall**: `axes.plot` returns a parametric curve; use `axes.coords_to_point(x, y)` (or `c2p`) to convert math coords to scene coords for placing dots/labels.
