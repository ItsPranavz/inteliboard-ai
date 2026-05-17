---
id: triangle
category: primitive
name: Triangle
topic_keywords: [triangle, equilateral, right triangle, pythagoras, polygon, arrow head]
manim_primitives: [Triangle, Polygon, RightAngle, DrawBorderThenFill]
duration_s: 7
narrative_pattern: foundational
pedagogical_role: primitive
---

# Triangle

**When to use**: Equilateral via `Triangle()`, right triangles via `Polygon(*verts)`, arrow heads / direction markers via small rotated triangles. For Pythagorean and geometric proofs use the Polygon form so you control vertex coordinates.

**Pairs well with**: Polygon (custom shapes), RightAngle (the small square at a 90° corner), Brace for side labels, Indicate for highlighting a vertex.

**Snippet for prompt injection**:
```python
right = Polygon([-1.2, -1, 0], [1.2, -1, 0], [-1.2, 0.8, 0],
                color=GREEN_C, fill_opacity=0.3)
right_angle = RightAngle(
    Line(right.get_vertices()[0], right.get_vertices()[1]),
    Line(right.get_vertices()[0], right.get_vertices()[2]),
    length=0.25, color=GREEN_C,
)
self.play(Create(right), Create(right_angle))
```

**Pitfall**: `Triangle()` is always equilateral. For right or scalene triangles you must use `Polygon(*vertices)` — passing 3 points clockwise/counterclockwise.
