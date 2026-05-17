---
id: square
category: primitive
name: Square
topic_keywords: [square, tile, grid cell, area, side length, a squared]
manim_primitives: [Square, Brace, MathTex, arrange_in_grid, DrawBorderThenFill]
duration_s: 8
narrative_pattern: foundational
pedagogical_role: primitive
---

# Square

**When to use**: Pythagorean-style area-on-side decomposition, grid cells, tiles, "unit area" demos. The Brace + MathTex pattern is the 3b1b idiom for labeling side lengths and areas.

**Pairs well with**: Brace + Brace.get_text() for side labels, MathTex for area annotation, arrange_in_grid for tessellations, DrawBorderThenFill for solid reveal.

**Snippet for prompt injection**:
```python
s = Square(side_length=2.0, color=BLUE_C, fill_opacity=0.25)
side_brace = Brace(s, direction=DOWN, buff=0.1)
side_label = MathTex("a", color=BLUE_C).next_to(side_brace, DOWN)
area = MathTex("a^2").move_to(s.get_center())
self.play(DrawBorderThenFill(s), GrowFromCenter(side_brace), Write(side_label), Write(area))
```

**Pitfall**: `arrange_in_grid` requires a flat VGroup of equal-sized children; mix sizes and the layout drifts. Pass `buff` (a scalar or (h, v) tuple) explicitly — defaults are too tight.
