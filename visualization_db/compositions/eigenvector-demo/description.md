---
id: eigenvector-demo
category: composition
name: Eigenvectors stay on their line
topic_keywords: [eigenvector, eigenvalue, invariant direction, linear algebra, matrix transformation, span]
manim_primitives: [NumberPlane, Arrow, DashedLine, apply_matrix, Indicate]
duration_s: 11
narrative_pattern: parameter-sweep
pedagogical_role: derivation
---

# Eigenvector Demo

**When to use this composition**: Defining what an eigenvector *is* — a direction that the transformation only stretches/compresses, never rotates. Best paired with the matrix-transform composition (which establishes that matrices warp space).

**What it visualizes**: A NumberPlane with two eigenvectors (yellow, along ±(1,1)) and one non-eigenvector (blue, along x-axis). After applying the matrix, the yellow arrows stay on their dashed reference lines (just stretched); the blue one rotates off the x-axis. Indicate emphasizes the invariance.

**Pattern overview**:
1. Pick a symmetric matrix with clean eigenvectors. `[[2,1],[1,2]]` has eigvals 3 and 1 along (1,1) and (1,-1).
2. Draw dashed reference lines for each eigen-span.
3. Show eigenvectors in YELLOW_D, a non-eigenvector in BLUE_C.
4. Group plane + all arrows; `.animate.apply_matrix(matrix)`.
5. Indicate the eigenvectors after — they're still on their dashed lines.

**Snippet for prompt injection**:
```python
matrix = [[2, 1], [1, 2]]
eig_a = Arrow(plane.c2p(0, 0), plane.c2p(1, 1), color=YELLOW_D, buff=0)
non   = Arrow(plane.c2p(0, 0), plane.c2p(1, 0), color=BLUE_C,  buff=0)
span_a = DashedLine(plane.c2p(-2.5, -2.5), plane.c2p(2.5, 2.5), color=YELLOW_D)
moving = VGroup(plane, eig_a, eig_b, non)
self.play(moving.animate.apply_matrix(matrix), run_time=2.6)
self.play(Indicate(eig_a, color=YELLOW_D))   # still on its span
```

**Pitfall**: Pick eigenvectors with simple integer/rational components so the dashed reference lines line up exactly. For non-symmetric matrices, eigenvectors may be complex — use real-spectrum matrices (symmetric or upper-triangular with distinct diagonal) for visual demos.
