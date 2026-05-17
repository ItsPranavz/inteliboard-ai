---
id: complex-multiplication
category: composition
name: Complex multiplication = rotate + scale
topic_keywords: [complex numbers, multiplication, rotation, scaling, argument, modulus, polar form]
manim_primitives: [ComplexPlane, Arrow, MathTex, GrowArrow, Indicate]
duration_s: 10
narrative_pattern: parameter-sweep
pedagogical_role: derivation
---

# Complex Multiplication = Rotate + Scale

**When to use this composition**: Showing the geometric meaning of complex multiplication — magnitudes multiply, angles add. This is the foundation for understanding why complex roots of unity sit on a circle and why complex multiplication = 2D rotation.

**What it visualizes**: A ComplexPlane with three arrows: z₁ (blue), z₂ (green), and z₁·z₂ (yellow). The yellow arrow's length is |z₁|·|z₂|; its angle is arg(z₁) + arg(z₂). A MathTex caption states both rules explicitly.

**Pattern overview**:
1. Build ComplexPlane.
2. Compute z₁, z₂, and z₃ = z₁·z₂ in pure Python (numpy complex).
3. Build three Arrows from origin to each value via `plane.n2p(z)`.
4. GrowArrow each in sequence; Indicate the product.
5. MathTex caption stating |z₁z₂| = |z₁||z₂| and arg(z₁z₂) = arg(z₁) + arg(z₂).

**Snippet for prompt injection**:
```python
plane = ComplexPlane(x_range=[-3, 3, 1], y_range=[-3, 3, 1])
z1 = complex(1, 1)
z2 = complex(np.sqrt(2) * np.cos(np.deg2rad(60)), np.sqrt(2) * np.sin(np.deg2rad(60)))
z3 = z1 * z2
a1 = Arrow(plane.n2p(0), plane.n2p(z1), color=BLUE_C, buff=0)
a3 = Arrow(plane.n2p(0), plane.n2p(z3), color=YELLOW_D, buff=0)
self.play(GrowArrow(a1), GrowArrow(a3))
```

**Pitfall**: `plane.n2p(complex)` accepts complex numbers directly in ComplexPlane (vs `plane.c2p(x, y)` for real coords). Don't mix the two.
