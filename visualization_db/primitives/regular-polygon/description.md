---
id: regular-polygon
category: primitive
name: RegularPolygon
topic_keywords: [regular polygon, n-sided, hexagon, pentagon, symmetry, tessellation]
manim_primitives: [RegularPolygon, Create, LaggedStart]
duration_s: 6
narrative_pattern: foundational
pedagogical_role: primitive
---

# RegularPolygon

**When to use**: Symmetric n-sided shapes — hexagonal tilings, group-theory cycle diagrams, approximations to a circle (large n), polygon symmetry demos.

**Pairs well with**: rotate (show n-fold symmetry), Create / DrawBorderThenFill, VGroup arrange for tessellation patterns.

**Snippet for prompt injection**:
```python
hex = RegularPolygon(n=6, color=YELLOW_D, fill_opacity=0.3)
self.play(Create(hex))
self.play(hex.animate.rotate(PI / 6))   # show n-fold rotational symmetry
```

**Pitfall**: Default `start_angle` rotates the first vertex to the right (3 o'clock). To put a flat side at the bottom (typical hex tile orientation) use `start_angle=PI/n`.
