---
id: circle
category: primitive
name: Circle
topic_keywords: [circle, ring, disc, orbit, highlight, focal-point, radius]
manim_primitives: [Circle, Create, DrawBorderThenFill, LaggedStart, color_gradient]
duration_s: 7
narrative_pattern: foundational
pedagogical_role: primitive
---

# Circle

**When to use**: Focal points, orbital markers, ring highlights, area-of-circle demos, set diagrams. Use the outline form for emphasis (no fill), filled form for solid markers, and concentric rings for "decomposition" visuals (3b1b's chapter1 ring scenes).

**Pairs well with**: Create / DrawBorderThenFill, color_gradient (multi-tone rings), LaggedStart (staggered reveal), Brace + label for radius annotation.

**Snippet for prompt injection**:
```python
ring = Circle(radius=1.2, color=BLUE_C, stroke_width=4)
disc = Circle(radius=1.2, color=YELLOW_D, fill_opacity=0.5)
rings = VGroup(*[Circle(radius=r, color=c) for r, c in
    zip([0.4, 0.7, 1.0, 1.3], color_gradient([BLUE_C, GREEN_C, YELLOW_D, RED_C], 4))])
self.play(LaggedStart(*[Create(c) for c in rings], lag_ratio=0.2))
```

**Pitfall**: `fill_opacity` defaults to 0; set explicitly if you want a filled disc. For "ring" visuals (annulus shape), use Annulus instead — Circle outlines are still 1D paths.
