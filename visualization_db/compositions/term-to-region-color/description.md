---
id: term-to-region-color
category: composition
name: Color-coded term-to-region correspondence
topic_keywords: [integral, area under curve, term region mapping, color correspondence, definite integral, x squared dx]
manim_primitives: [Axes, axes.plot, axes.get_area, MathTex, Indicate, set_color_by_tex]
duration_s: 12
narrative_pattern: term-to-region-correspondence
pedagogical_role: derivation
---

# Term-to-Region Color Correspondence

**When to use this composition**: An algebraic expression and a geometric picture where each term in the expression maps to a specific region or feature of the picture. Classic 3B1B technique: viewer's eye uses shared color to track meaning between algebra and geometry. Perfect for definite integrals, geometric series, Cauchy-Schwarz visualizations.

**What it visualizes**: A curve y = x² on Axes. An integral expression ∫₀¹ x² dx = 1/3 with each token in a different color. The "x²" in the expression is YELLOW, and the curve is YELLOW. The "1/3" in the expression is GREEN, and the area under the curve is GREEN. An Indicate sequence pulses the term then its region, then the next term then its region — closing the loop.

**Pattern overview**:
1. Set up Axes + plot a curve in a deliberate color (YELLOW_D).
2. Write the expression with `set_color_by_tex` so corresponding tokens carry the curve's / area's color.
3. Reveal the area under the curve (axes.get_area) in another color (GREEN_C).
4. **Reveal**: Indicate the algebraic term, simultaneously Indicate the geometric region.
5. Run this for each (term, region) pair.
6. Dwell so viewer's eye absorbs the linkage.

**Why this is an aha moment**

The student knows ∫x²dx evaluates to x³/3 but doesn't FEEL why. When the "x²" is the curve they're staring at, and the "1/3" is the shaded region under it, the integral stops being a calculation and becomes a description: "this expression is talking about that picture." Color is the bridge that makes the connection unmistakable.

**Snippet for prompt injection**:
```python
axes = Axes(x_range=[0, 1.2, 0.5], y_range=[0, 1.2, 0.5], x_length=5, y_length=4)
curve = axes.plot(lambda x: x**2, color=YELLOW_D, x_range=[0, 1])
area = axes.get_area(curve, x_range=[0, 1], color=GREEN_C, opacity=0.45)

eq = MathTex(r"\int_0^1", "x^2", r"\,dx", "=", r"\tfrac{1}{3}", font_size=44)
eq[1].set_color(YELLOW_D)   # match the curve
eq[4].set_color(GREEN_C)    # match the shaded area
eq.to_edge(LEFT, buff=0.6)
plot_group = VGroup(axes, curve, area).to_edge(RIGHT, buff=0.6)

self.play(Write(eq), Create(axes), Create(curve), run_time=2.0)
self.play(Indicate(eq[1], color=YELLOW_D), Indicate(curve, color=YELLOW_D), run_time=1.2)
self.play(FadeIn(area), run_time=1.0)
self.play(Indicate(eq[4], color=GREEN_C), Indicate(area, color=GREEN_C), run_time=1.2)
self.wait(2.0)
```

**Pitfall**: Reuse EXACT color constants on both sides — `YELLOW_D` on the eq AND on the curve, not `YELLOW_D` on one and `YELLOW` on the other. Manim's color set has subtle differences (YELLOW_C vs YELLOW_D vs YELLOW_E); the viewer won't track the correspondence if the shades disagree. Keep the color palette to ≤ 3 distinct colors per scene.
