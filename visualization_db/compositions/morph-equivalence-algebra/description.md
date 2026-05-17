---
id: morph-equivalence-algebra
category: composition
name: Morph between equivalent equation forms
topic_keywords: [pythagorean identity, sin squared cos squared, trig identity, algebraic equivalence, isolation, rearrangement, morph]
manim_primitives: [MathTex, TransformMatchingTex, Circumscribe, set_color_by_tex]
duration_s: 9
narrative_pattern: morph-equivalence
pedagogical_role: derivation
---

# Morph Between Equivalent Equation Forms

**When to use this composition**: When two equations encode the same fact in different forms (sin²θ+cos²θ=1 ↔ sin²θ=1-cos²θ, ax²+bx+c=0 ↔ x=(-b±√(b²-4ac))/2a, F=ma ↔ a=F/m). The morph IS the proof of equivalence — the viewer SEES the substitution happen rather than parsing it.

**What it visualizes**: First equation written with color-coded terms; brief beat; TransformMatchingTex morphs the matching tokens into the rearranged form; Circumscribe lands on the newly-isolated term; ~2s silent dwell.

**Pattern overview**:
1. Write the source equation, tokenized so TransformMatchingTex can match terms.
2. Set distinct colors on the term that will be "moved" so the viewer's eye tracks it.
3. self.wait(0.8) — give the viewer time to read the equation.
4. Build the target equation, tokenized the same way, same colors on shared terms.
5. self.play(TransformMatchingTex(eq1, eq2), run_time=2.6).
6. Circumscribe the new form's key term.
7. self.wait(2.0) — silent dwell on the reveal frame.

**Why this is an aha moment**

The viewer expects to see algebra "happen" — they expect to track the moving term. When the matching morph carries the color across the equals sign, the equivalence becomes visceral: the *same* thing has been *moved*. This is the foundational 3B1B move for any algebraic identity — the morph replaces a sentence of explanation.

**Snippet for prompt injection**:
```python
eq1 = MathTex(r"\sin^2", r"\theta", "+", r"\cos^2", r"\theta", "=", "1")
eq1[0].set_color(YELLOW_D)  # the term that will be isolated
eq1[3].set_color(BLUE_C)    # the term being subtracted
self.play(Write(eq1), run_time=1.4)
self.wait(0.8)
eq2 = MathTex(r"\sin^2", r"\theta", "=", "1", "-", r"\cos^2", r"\theta")
eq2[0].set_color(YELLOW_D)
eq2[5].set_color(BLUE_C)
self.play(TransformMatchingTex(eq1, eq2), run_time=2.6)
self.play(Circumscribe(eq2[0:2], color=YELLOW_D, run_time=1.2))
self.wait(2.0)  # dwell — let the new form land
```

**Pitfall**: MathTex MUST be tokenized as separate string arguments. `MathTex(r"\sin^2 \theta + \cos^2 \theta = 1")` is one glyph blob; the matcher falls back to a generic Transform and the morph looks like noise. Always pass each term/operator as its own string. Same tokenization on both equations — if eq1 has `r"\sin^2"` and eq2 has `r"\sin^{2}"`, no match.
