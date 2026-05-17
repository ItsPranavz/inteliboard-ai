---
id: parameter-sweep-reveal
category: composition
name: Parameter sweep — y = a x² as a slides through values
topic_keywords: [parameter, family of curves, parabola, opens up opens down, vertex, value tracker, scrub, exploration]
manim_primitives: [ValueTracker, always_redraw, Axes, MathTex, DecimalNumber, Indicate]
duration_s: 14
narrative_pattern: parameter-sweep
pedagogical_role: example
---

# Parameter Sweep Reveal

**When to use this composition**: Whenever a function has a tunable parameter and the *behavior changes* with that parameter (y = ax², y = a sin(x), y = e^(ax), Mandelbrot zoom level, sigmoid steepness). Sweep the parameter live and let the viewer discover the qualitative regimes.

**What it visualizes**: Axes; a curve y = ax² that updates live; a slider showing the current value of a; a tick mark on the slider crossing zero. As a sweeps from -1 → 0 → +1: parabola opens down, flattens to a line at a=0, opens up. Indicate flashes at the "interesting" moments (a near zero, a at extremes).

**Pattern overview**:
1. Axes wide enough to show the family ([-3, 3] × [-3, 3]).
2. `a = ValueTracker(initial_value)`.
3. `curve = always_redraw(lambda: axes.plot(lambda x: a.get_value()*x**2, color=...))`.
4. `slider` is a NumberLine; `slider_dot = always_redraw(lambda: Dot(slider.n2p(a.get_value())))`.
5. `value_label = always_redraw(lambda: DecimalNumber(a.get_value()).next_to(slider_dot, UP))`.
6. Animate `a.animate.set_value(...)` in segments, with `self.wait()` at each interesting moment.
7. clear_updaters() at the end before final cleanup.

**Why this is an aha moment**

A static parabola says "this is what y=x² looks like." A live-updating parabola driven by a slider says "watch what changes as a changes." The viewer's eye discovers the regime transitions (vertex direction, openness, the degenerate a=0 case) — and the parameter becomes a HANDLE they understand, not a letter to plug into.

**Snippet for prompt injection**:
```python
axes = Axes(x_range=[-3, 3, 1], y_range=[-3, 3, 1], x_length=6, y_length=4)
a = ValueTracker(-1.0)

curve = always_redraw(lambda:
    axes.plot(lambda x: a.get_value() * x**2,
              color=BLUE_C, x_range=[-2.5, 2.5], stroke_width=4)
)
self.add(curve)

slider = NumberLine(x_range=[-1, 1, 0.5], length=4, include_numbers=True).to_edge(DOWN, buff=1.0)
dot = always_redraw(lambda: Dot(slider.n2p(a.get_value()), color=YELLOW_D, radius=0.1))
label = always_redraw(lambda: DecimalNumber(a.get_value(), num_decimal_places=2).next_to(dot, UP))
self.add(slider, dot, label)

self.play(a.animate.set_value(0.0), run_time=2.5)
self.play(Indicate(curve, color=YELLOW_D), run_time=1.0)   # the degenerate line
self.play(a.animate.set_value(1.0), run_time=2.5)

# Cleanup MUST clear updaters before fade.
curve.clear_updaters(); dot.clear_updaters(); label.clear_updaters()
```

**Pitfall**: ALWAYS clear_updaters() before the cleanup FadeOut — otherwise the lambda keeps recreating the mobject every frame even after a final state, leaking memory and producing render warnings. Don't use always_redraw inside a regular FadeOut — it can leave a ghost.
