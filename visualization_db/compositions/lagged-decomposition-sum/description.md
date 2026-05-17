---
id: lagged-decomposition-sum
category: composition
name: Sum 1+2+...+n via doubling into a rectangle
topic_keywords: [sum of integers, triangular number, gauss sum, n n plus 1 over 2, geometric proof, induction free proof]
manim_primitives: [Dot, VGroup, LaggedStart, Rotate, ReplacementTransform, MathTex]
duration_s: 12
narrative_pattern: lagged-decomposition
pedagogical_role: proof
---

# Triangular Number Visual Proof

**When to use this composition**: Proving 1+2+...+n = n(n+1)/2 without algebra — the doubling-into-a-rectangle argument. The pattern generalizes to any pairing argument or "two copies make a regular shape" proof.

**What it visualizes**: A triangle of dots — row 1 has 1 dot, row 2 has 2, ..., row n has n. The dots appear with LaggedStart. A second copy of the triangle rotates 180° and slides into place, completing the staircase into a rectangle of size n by (n+1). The equation 1+2+...+n = n(n+1)/2 lands underneath; Indicate ties "n" and "(n+1)" to the rectangle's dimensions.

**Pattern overview**:
1. Pre-compute dot positions for the triangle (n=6 works visually).
2. LaggedStart-create the triangle row by row (lag_ratio ≈ 0.1).
3. Copy the triangle, color it differently.
4. Rotate the copy 180° AND translate it so the two triangles dovetail into a rectangle.
5. Reveal a Brace below labeled "n+1"; reveal a Brace right labeled "n".
6. Write the formula 1+2+...+n = n(n+1)/2.
7. Indicate ping-pong the n and n+1 in the formula and their respective braces.
8. Dwell.

**Why this is an aha moment**

The induction proof feels arbitrary; the geometric proof feels inevitable. Once the viewer sees that two copies of the triangle pack into an n × (n+1) rectangle, the formula isn't something to memorize — it's the obvious count. This is the foundational technique for combinatorial proofs.

**Snippet for prompt injection**:
```python
n = 6
dot_radius = 0.18
spacing = 0.45
def tri_dot(row, col, color):
    # Row 0 at top has 1 dot; row k has k+1 dots.
    return Dot(
        np.array([col*spacing - (row*spacing)/2, -row*spacing, 0]),
        color=color, radius=dot_radius,
    )

tri1 = VGroup(*[tri_dot(r, c, BLUE_C) for r in range(n) for c in range(r+1)])
tri1.shift(LEFT * 2.5 + UP * 1.0)
self.play(LaggedStart(*[FadeIn(d, scale=1.5) for d in tri1], lag_ratio=0.08), run_time=2.5)

tri2 = tri1.copy().set_color(YELLOW_D)
self.play(
    tri2.animate.rotate(PI).shift(RIGHT * (n+1) * spacing),
    run_time=2.2,
)
self.wait(2.0)
```

**Pitfall**: Position the dots so the two rotated triangles ACTUALLY pack into a rectangle, not just appear close. Compute the offset: the second triangle's tip should land where the first triangle's base ends, with one column of horizontal gap = `spacing`. Test render with n=4 first; with n=10+ the dots get too small.
