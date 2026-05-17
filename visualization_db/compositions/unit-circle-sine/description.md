---
id: unit-circle-sine
category: composition
name: Unit circle → sine wave
topic_keywords: [sine, sine wave, unit circle, trigonometry, theta, angle, y coordinate]
manim_primitives: [Circle, Axes, ValueTracker, always_redraw, DashedLine, Line, Dot, axes.plot]
duration_s: 11
narrative_pattern: parameter-sweep
pedagogical_role: derivation
---

# Unit Circle → Sine Wave

**When to use this composition**: Explaining trigonometry — what sine *is*, why it's periodic, why amplitude is between -1 and 1, how the unit circle definition matches the wave plot.

**What it visualizes**: Unit circle on the left + Cartesian axes on the right. A single ValueTracker (θ) drives a moving dot around the circle AND traces sin(θ) on the right. Dashed connectors show the y-coordinate is exactly the sine height.

**Pattern overview**:
1. Build circle + axes side by side.
2. ValueTracker(0) drives `theta` from 0 to 2π linearly over ~6s.
3. `always_redraw` for the moving dot, radius line, height line, sine curve (drawn up to current θ), sine-plot marker, and circle→sine connector.
4. After the full revolution, drop updaters and fade out.

**Snippet for prompt injection**:
```python
theta = ValueTracker(0.0)
moving_dot = always_redraw(
    lambda: Dot(circle_center + r * np.array([np.cos(theta.get_value()),
                                              np.sin(theta.get_value()), 0]),
                color=YELLOW_D)
)
sine_curve = always_redraw(
    lambda: axes.plot(np.sin, x_range=[0, max(theta.get_value(), 0.001)],
                      color=YELLOW_D)
)
self.play(theta.animate.set_value(2 * PI), run_time=6.0, rate_func=linear)
```

**Pitfall**: `axes.plot` with `x_range=[0, 0]` raises; use `max(theta.get_value(), 0.001)` so the x-range always has positive length even at frame 1.
