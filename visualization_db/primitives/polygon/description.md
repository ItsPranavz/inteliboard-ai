---
id: polygon
category: primitive
name: Polygon
topic_keywords: [polygon, custom shape, vertices, irregular, concave, closed path]
manim_primitives: [Polygon, VGroup, set_color_by_gradient, DrawBorderThenFill]
duration_s: 7
narrative_pattern: foundational
pedagogical_role: primitive
---

# Polygon

**When to use**: Anything that isn't a stock shape — right triangles, pentagons, chevrons, custom prisms, star-of-david built from two overlapping triangles. Pass vertices as 3D `[x, y, 0]` arrays in winding order.

**Pairs well with**: VGroup of overlapping Polygons (compound shapes), set_color_by_gradient (for visual depth), Brace (label sides).

**Snippet for prompt injection**:
```python
shape = Polygon(
    [0, 1.2, 0], [1.1, 0.4, 0], [0.7, -1, 0], [-0.7, -1, 0], [-1.1, 0.4, 0],
    color=BLUE_C, fill_opacity=0.3, stroke_width=3,
)
self.play(DrawBorderThenFill(shape))
```

**Pitfall**: Vertices are 3D points (z=0 for 2D). Concave shapes render fine in ManimCE but fill rules can produce surprises with self-intersecting paths — keep simple polygons for filled visuals.
