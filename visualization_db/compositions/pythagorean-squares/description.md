---
id: pythagorean-squares
category: composition
name: Pythagorean theorem with squares on sides
topic_keywords: [pythagorean theorem, pythagoras, right triangle, a squared b squared c squared, area decomposition, geometric proof]
manim_primitives: [Polygon, RightAngle, MathTex, TransformMatchingTex, DrawBorderThenFill, LaggedStart, Indicate]
duration_s: 11
narrative_pattern: before-after-split
pedagogical_role: proof
---

# Pythagorean Theorem (squares-on-sides)

**When to use this composition**: Explaining the Pythagorean theorem, area-based geometric proofs, "the sum of squares on the legs equals the square on the hypotenuse" — any time you want a *geometric* (not algebraic) intuition.

**What it visualizes**: A 3-4-5 right triangle with three filled squares attached to each side; areas labeled a², b², c²; equation a²+b²=c² rewritten via TransformMatchingTex into 9+16=25.

**Pattern overview**:
1. Draw the right triangle + RightAngle marker.
2. DrawBorderThenFill on each square in LaggedStart (blue/green/yellow).
3. Label side lengths inside each square.
4. Reveal symbolic equation a²+b²=c² with color-coded terms.
5. TransformMatchingTex into the numeric form 9+16=25; Indicate the result.

**Snippet for prompt injection**:
```python
C = np.array([-0.5, -0.4, 0])
P, Q = C + np.array([3*s, 0, 0]), C + np.array([0, 4*s, 0])
triangle = Polygon(C, P, Q, color=WHITE, stroke_width=3)
sq_a = Polygon(C, P, P + np.array([0, -3*s, 0]), C + np.array([0, -3*s, 0]),
               color=BLUE_C, fill_opacity=0.35)
# ... sq_b on side b, sq_c on hypotenuse with outward perpendicular ...
eq1 = MathTex("a^2", "+", "b^2", "=", "c^2")  # tokenize for TransformMatchingTex
self.play(TransformMatchingTex(eq1, eq2_with_numbers))
```

**Pitfall**: For TransformMatchingTex to work, MathTex must be tokenized (each chunk passed as a separate string arg). A single `MathTex("a^2 + b^2 = c^2")` won't morph cleanly to `MathTex("9 + 16 = 25")`.
