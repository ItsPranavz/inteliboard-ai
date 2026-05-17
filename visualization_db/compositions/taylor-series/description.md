---
id: taylor-series
category: composition
name: Taylor series approximating sin(x)
topic_keywords: [taylor series, polynomial approximation, sin x, calculus, convergence, maclaurin]
manim_primitives: [Axes, axes.plot, MathTex, Transform, Create, Indicate]
duration_s: 11
narrative_pattern: layer-by-layer
pedagogical_role: derivation
---

# Taylor Series Approximating sin(x)

**When to use this composition**: Showing how Taylor polynomials approximate a smooth function — degree-1 matches only at the origin, degree-3 widens the match, degree-5 nearly nails it across [-π, π].

**What it visualizes**: sin(x) in blue + three approximations T₁, T₃, T₅ overlaid one at a time, each in a distinct color (yellow → green → red). Earlier polynomials fade to 35% opacity as later ones land. The MathTex caption transforms through the formulas in sync.

**Pattern overview**:
1. Axes + sin(x) reference curve in BLUE_C.
2. T₁ = x in YELLOW_D — visibly diverges from sin(x) past ≈ ±0.5.
3. Transition to T₃ = x − x³/6: Create the new curve while T₁ fades, Transform the equation MathTex in place.
4. Transition to T₅ = x − x³/6 + x⁵/120: again, Create + fade prior + Transform equation.
5. Indicate the final approximation.

**Snippet for prompt injection**:
```python
sin_curve = axes.plot(np.sin, color=BLUE_C, x_range=[-PI, PI])
t1 = axes.plot(lambda x: x, color=YELLOW_D, x_range=[-PI, PI])
t3 = axes.plot(lambda x: x - x**3/6, color=GREEN_C, x_range=[-PI, PI])
self.play(Create(t1), Write(t1_eq))
self.play(Create(t3), Transform(t1_eq, t3_eq), t1.animate.set_stroke(opacity=0.35))
```

**Pitfall**: `axes.plot(lambda x: x - x**3/6 + x**5/120, x_range=[-PI, PI])` blows up well past π — keep `x_range` bounded to where you want to compare against sin(x), or the curve runs off-frame.
