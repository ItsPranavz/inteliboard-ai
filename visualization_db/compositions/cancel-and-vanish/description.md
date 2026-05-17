---
id: cancel-and-vanish
category: composition
name: Animated cancel-and-vanish for algebraic simplification
topic_keywords: [limit, indeterminate form, factor cancellation, simplification, removable discontinuity, common factor]
manim_primitives: [MathTex, Indicate, Strike, FadeOut, TransformMatchingTex, Circumscribe]
duration_s: 10
narrative_pattern: cancel-vanish
pedagogical_role: derivation
---

# Cancel-and-Vanish Simplification

**When to use this composition**: Algebraic simplification where two factors cancel (limits with removable singularities, fraction reduction, ratio identities). Whenever the explanation "and the X cancels" deserves to be *seen* rather than narrated.

**What it visualizes**: A fraction with a common factor in numerator and denominator (e.g. (x²-1)/(x-1)). The numerator factors: x²-1 morphs into (x-1)(x+1). The two (x-1) factors flash, get a strike-through (or red color flash), then physically fade out — leaving the simplified expression (x+1). A Circumscribe lands on the simplified form.

**Pattern overview**:
1. Write the original expression (the indeterminate form) at center.
2. Factor the numerator: morph x²-1 → (x-1)(x+1) via TransformMatchingTex.
3. Pause briefly.
4. **Cancel reveal**: simultaneously Indicate both (x-1) factors with bright color (RED_C or YELLOW_D).
5. FadeOut both (x-1) factors at the same time, plus the division bar.
6. The remaining (x+1) lands centered with a Circumscribe.
7. self.wait(2.0) — silent dwell.

**Why this is an aha moment**

"You can't divide by zero, but…" — the student is conditioned to expect failure. The cancel-and-vanish makes the *removable* part of the discontinuity literally vanish from the screen. The leftover expression IS the limit value: you can plug in x=1 into x+1 and get 2. The disappearance is the proof that there was nothing problematic about that point — only at the unfactored level did it look broken.

**Snippet for prompt injection**:
```python
# Original: (x²−1) / (x−1)
orig = MathTex(r"\frac{x^2 - 1}{x - 1}", font_size=64)
self.play(Write(orig), run_time=1.2)

# Factored numerator
factored = MathTex(r"\frac{(x-1)(x+1)}{x-1}", font_size=64)
self.play(TransformMatchingTex(orig, factored), run_time=2.0)
self.wait(0.5)

# Identify the common factor — color both copies of (x-1) the same.
# After the morph, group the (x-1) glyphs (the second factor in numerator
# and the entire denominator) and flash them simultaneously.
self.play(Indicate(factored, color=RED_C, scale_factor=1.1), run_time=0.8)

# Cancel: morph to (x+1) by deleting the (x-1) factors and the fraction bar.
simplified = MathTex("x+1", font_size=64)
self.play(ReplacementTransform(factored, simplified), run_time=1.6)
self.play(Circumscribe(simplified, color=YELLOW_D), run_time=1.2)
self.wait(2.0)
```

**Pitfall**: The "cancel" animation looks weak if you just FadeOut text — viewers don't register the deletion. Either (a) Indicate first with bright color (RED_C) BEFORE the FadeOut, or (b) animate a strike-through Line through the factors first. Don't skip the brief pre-cancel pause — the viewer needs to SEE both factors before they vanish.
