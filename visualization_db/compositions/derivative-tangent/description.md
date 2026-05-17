---
id: derivative-tangent
category: composition
name: Derivative as tangent slope
topic_keywords: [derivative, slope, tangent, calculus, instantaneous rate, parabola, f prime]
manim_primitives: [Axes, axes.plot, ValueTracker, always_redraw, DecimalNumber, Line]
duration_s: 10
narrative_pattern: parameter-sweep
pedagogical_role: derivation
---

# Derivative as Tangent Slope

**When to use this composition**: Explaining the derivative — that it's the slope of the tangent line at a point, that for f = ½x² the derivative *is* x. Show calculus intuition before the limit definition.

**What it visualizes**: A parabola y = ½x² + a moving Dot riding it + a Line that's always tangent at that point + a live numeric slope readout in the corner. As x slides from 1 to 2.5, the tangent rotates and the slope reading changes.

**Pattern overview**:
1. Axes + parabola via `axes.plot(lambda x: 0.5*x**2)`.
2. ValueTracker(1.0) is the live x.
3. `always_redraw` rebuilds the Dot, tangent Line each frame from x_tracker.
4. Slope readout = static MathTex `f'(x) = ` + DecimalNumber updater. NEVER rebuild MathTex inside an updater (each MathTex shells out to LaTeX → 10-min hangs).
5. Animate `x_tracker.animate.set_value(2.5)` over ~4s.

**Snippet for prompt injection**:
```python
x_tracker = ValueTracker(1.0)
tangent = always_redraw(lambda: Line(
    axes.c2p(x - 1.4, y + slope * (x - 1.4 - x)),
    axes.c2p(x + 1.4, y + slope * (x + 1.4 - x)),
    color=GREEN_C,
))
slope_value = DecimalNumber(x_tracker.get_value(), color=GREEN_C)
slope_value.add_updater(lambda d: d.set_value(x_tracker.get_value()))
self.play(x_tracker.animate.set_value(2.5), run_time=4)
```

**Pitfall**: For live-updating numeric labels use DecimalNumber + add_updater, NOT `m.become(MathTex(f"{val:.2f}"))` — MathTex re-renders LaTeX every frame.
