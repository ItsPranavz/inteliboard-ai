---
id: matrix-transform
category: composition
name: Matrix as linear transformation
topic_keywords: [matrix, linear transformation, basis vectors, i hat j hat, shear, scale, linear algebra]
manim_primitives: [NumberPlane, Arrow, apply_matrix, MathTex, GrowArrow, VGroup]
duration_s: 9
narrative_pattern: parameter-sweep
pedagogical_role: derivation
---

# Matrix as a Linear Transformation (3b1b signature)

**When to use this composition**: Linear algebra intuition — what a matrix *does* to space. Showing that a 2×2 matrix is a recipe for where î and ĵ go, and the rest of the plane comes along for the ride.

**What it visualizes**: A NumberPlane with î (green) along the x-axis and ĵ (red) along the y-axis. Apply matrix A as a single VGroup transform — the grid bends, the basis vectors land at A's columns, and the labels reattach at their new positions.

**Pattern overview**:
1. Build NumberPlane + î (GREEN_C) + ĵ (RED_C).
2. Show matrix `A` as a MathTex in the corner.
3. Group plane + arrows in a VGroup, animate `.apply_matrix(matrix)`.
4. Drop old labels during transform; rewrite them post-transform.

**Snippet for prompt injection**:
```python
plane = NumberPlane(x_range=[-5, 5, 1], y_range=[-3, 3, 1])
i_hat = Arrow(plane.c2p(0,0), plane.c2p(1,0), color=GREEN_C, buff=0)
j_hat = Arrow(plane.c2p(0,0), plane.c2p(0,1), color=RED_C, buff=0)
moving = VGroup(plane, i_hat, j_hat)
self.play(moving.animate.apply_matrix([[1.5, 1.0], [0, 1.5]]), run_time=2.4)
```

**Pitfall**: The arrow's text label (e.g. `MathTex("\\hat{i}")`) is positioned with `next_to(arrow.get_end(), ...)` at construction time — it does NOT follow during apply_matrix. FadeOut the label before transforming and rewrite a new one at the post-transform tip.
