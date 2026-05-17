---
id: bayes-grid
category: composition
name: Bayes rule via 2×2 probability grid
topic_keywords: [bayes, conditional probability, joint probability, area model, eddy bayes, posterior]
manim_primitives: [Rectangle, VGroup, SurroundingRectangle, MathTex, LaggedStart, Indicate, tex_to_color_map]
duration_s: 11
narrative_pattern: concrete-to-abstract
pedagogical_role: example
---

# Bayes Rule (2×2 Area Grid)

**When to use this composition**: Building intuition for conditional probability — that P(A|B) is just "the fraction of column B that's also in row A". This is the Eddy / area-model style that 3b1b's bayes-theorem video popularized.

**What it visualizes**: A 2×2 grid where rectangle areas equal joint probabilities (P(A,B), P(¬A,B), P(A,¬B), P(¬A,¬B)). Column "B" is highlighted with a SurroundingRectangle; the formula P(A|B) = P(A,B)/P(B) appears with the numerator/denominator color-coded to the grid (BLUE_C for P(A,B), YELLOW_D for P(B)).

**Pattern overview**:
1. Compute rectangle widths/heights from the joint probabilities (so areas literally encode P).
2. LaggedStart of DrawBorderThenFill for the four cells.
3. Margin labels A, ¬A, B, ¬B via LaggedStart of Write.
4. SurroundingRectangle around column B (the "given B" condition).
5. MathTex with `tex_to_color_map` linking the formula colors to the grid.
6. Indicate the A∩B cell — the numerator's referent.

**Snippet for prompt injection**:
```python
ab_rect = Rectangle(width=p_b * scale_x, height=p_a_given_b * scale_y,
                    color=BLUE_C, fill_opacity=0.65)
b_box = SurroundingRectangle(VGroup(ab_rect, nab_rect), color=YELLOW_D, buff=0.08)
eq = MathTex(
    r"P(A \mid B) = \frac{P(A,\,B)}{P(B)}",
    tex_to_color_map={r"P(A,\,B)": BLUE_C, r"P(B)": YELLOW_D},
)
self.play(Indicate(ab_rect, color=BLUE_C))
```

**Pitfall**: `tex_to_color_map` matches LaTeX *strings* literally — if your equation has `P(A,B)` (no comma-space) but the map has `P(A,\,B)`, the color won't apply. Match the exact tokenization you write.
