---
id: gradient-descent
category: composition
name: Gradient descent on a parabola
topic_keywords: [gradient descent, optimization, learning rate, convergence, minimum, calculus, machine learning]
manim_primitives: [Axes, axes.plot, Dot, Arrow, GrowArrow, Indicate]
duration_s: 10
narrative_pattern: parameter-sweep
pedagogical_role: example
---

# Gradient Descent (1D)

**When to use this composition**: Showing how iterative optimization works — start somewhere, step in the negative-gradient direction, repeat until you converge to the minimum.

**What it visualizes**: A parabola f(x) = ½x² + ½ + a Dot starting at x = -2.5. Each iteration: an Arrow shows the step the gradient takes, a new Dot lands at the lower x. The "step n" caption updates per iteration; final Indicate highlights convergence.

**Pattern overview**:
1. Axes + parabola + label.
2. Compute the descent path in pure Python first (deterministic): `x_{k+1} = x_k − lr·f'(x_k)`.
3. For each consecutive pair, build a Dot at the new x and an Arrow from old → new dot.
4. Animate sequentially: FadeIn first dot, then per step: GrowArrow + FadeIn next dot.
5. Caption "step N" via Transform on a single Text mobject (no per-frame re-creation).
6. Indicate at the minimum to underline convergence.

**Snippet for prompt injection**:
```python
xs = [-2.5]
while abs(xs[-1]) > 0.05 and len(xs) < 8:
    xs.append(xs[-1] - lr * f_prime(xs[-1]))
dots = [Dot(axes.c2p(x, f(x)), color=YELLOW_D) for x in xs]
arrows = [Arrow(d1.get_center(), d2.get_center(), color=GREEN_C, buff=0)
          for d1, d2 in zip(dots, dots[1:])]
for arr, dot in zip(arrows, dots[1:]):
    self.play(GrowArrow(arr), run_time=0.45)
    self.play(FadeIn(dot), run_time=0.35)
```

**Pitfall**: With `lr=1` on x², descent overshoots and oscillates forever. Use `lr=0.5` for monotonic convergence; for visual drama use `lr=0.9` (slow approach) or animate decreasing lr.
