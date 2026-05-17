---
id: riemann-rectangles
category: composition
name: Riemann rectangles approximation
topic_keywords: [riemann sum, integration, area under curve, definite integral, calculus, approximation]
manim_primitives: [Axes, axes.plot, axes.get_riemann_rectangles, ReplacementTransform, LaggedStart]
duration_s: 11
narrative_pattern: lagged-decomposition
pedagogical_role: derivation
---

# Riemann Rectangles (Area under a Curve)

**When to use this composition**: Introducing the definite integral — show that the area under y = x² from 0 to 3 can be approximated by rectangles, and gets more accurate as the rectangles get thinner.

**What it visualizes**: Axes + y = x² curve. n=4 rectangles fade in (LaggedStart), then ReplacementTransform morphs them into n=20 fine rectangles. Final caption shows the limit equals the integral value (9).

**Pattern overview**:
1. Build axes + plot.
2. `axes.get_riemann_rectangles(curve, x_range=[0, 3], dx=0.75, color=GREEN_C)` for coarse.
3. LaggedStart of FadeIn for each rectangle (lag_ratio=0.1).
4. Build fine rectangles with `dx=0.15`, ReplacementTransform from coarse to fine.
5. End with the integral caption + Indicate emphasis.

**Snippet for prompt injection**:
```python
rects_coarse = axes.get_riemann_rectangles(
    curve, x_range=[0, 3], dx=0.75, color=GREEN_C, fill_opacity=0.5,
)
rects_fine = axes.get_riemann_rectangles(
    curve, x_range=[0, 3], dx=0.15, color=YELLOW_D, fill_opacity=0.5,
)
self.play(LaggedStart(*[FadeIn(r) for r in rects_coarse], lag_ratio=0.1))
self.play(ReplacementTransform(rects_coarse, rects_fine))
```

**Pitfall**: `get_riemann_rectangles` takes `color=` (single color or gradient list), NOT `fill_color`. Pass `dx=` for width — the function returns a VGroup of Rectangles you can iterate.
