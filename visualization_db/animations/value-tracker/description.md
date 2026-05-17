---
id: value-tracker
category: animation
name: ValueTracker + always_redraw
topic_keywords: [value tracker, always redraw, dynamic label, live update, animate parameter]
manim_primitives: [ValueTracker, always_redraw, DecimalNumber]
duration_s: 7
narrative_pattern: parameter-sweep
pedagogical_role: primitive
---

# ValueTracker + always_redraw

**When to use**: Anything driven by a single scalar that animates — a moving point, a live numerical readout, a tangent line that follows x, a sine wave that traces as θ grows.

**Pairs well with**: DecimalNumber (numeric display), Dot (moving marker), Line (tangent / secant), Axes.c2p (place a graphical thing at a math coord).

**Snippet for prompt injection**:
```python
tracker = ValueTracker(0)
label = always_redraw(
    lambda: DecimalNumber(tracker.get_value(), num_decimal_places=2)
)
self.add(label)
self.play(tracker.animate.set_value(10), run_time=3)
```

**Pitfall**: `always_redraw` rebuilds the mobject every frame — keep its lambda cheap. Don't recompute heavy derivations inside; precompute them outside the lambda.
