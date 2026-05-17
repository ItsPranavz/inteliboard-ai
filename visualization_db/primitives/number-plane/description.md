---
id: number-plane
category: primitive
name: NumberPlane (2D coordinate grid)
topic_keywords: [number plane, coordinate grid, basis vectors, linear algebra, 2d coordinate system]
manim_primitives: [NumberPlane, Arrow, GrowArrow, c2p]
duration_s: 7
narrative_pattern: foundational
pedagogical_role: primitive
---

# NumberPlane (2D coordinate grid)

**When to use**: Linear algebra (transformations, basis vectors), vector fields, anything requiring a Cartesian backdrop with gridlines.

**Pairs well with**: Arrow / Vector (basis vectors î, ĵ), apply_matrix (transform the grid), Dot + always_redraw (track a position).

**Snippet for prompt injection**:
```python
plane = NumberPlane(x_range=[-5, 5, 1], y_range=[-3, 3, 1])
i_hat = Arrow(plane.c2p(0, 0), plane.c2p(1, 0), color=GREEN_C, buff=0)
j_hat = Arrow(plane.c2p(0, 0), plane.c2p(0, 1), color=RED_C,   buff=0)
self.play(Create(plane), GrowArrow(i_hat), GrowArrow(j_hat))
```

**Pitfall**: NumberPlane covers the full frame by default — its labels can collide with title/captions. Use `x_range`/`y_range` to constrain it, or `.scale(0.85)`.
