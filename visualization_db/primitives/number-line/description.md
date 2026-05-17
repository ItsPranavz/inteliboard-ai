---
id: number-line
category: primitive
name: NumberLine with moving Dot
topic_keywords: [number line, real numbers, sequence, inequality, scalar, real axis]
manim_primitives: [NumberLine, Dot, DecimalNumber, always_redraw, n2p, p2n]
duration_s: 7
narrative_pattern: foundational
pedagogical_role: primitive
---

# NumberLine with moving Dot

**When to use**: Anytime the topic is on the real line — inequalities, sequences, single-variable calculus, scalar values, intervals.

**Pairs well with**: Dot (markers), Brace (interval annotation), ValueTracker, DecimalNumber + always_redraw (live label).

**Snippet for prompt injection**:
```python
nl = NumberLine(x_range=[-4, 4, 1], length=10, include_numbers=True)
marker = Dot(nl.n2p(-3), color=YELLOW_D)
self.play(Create(nl), FadeIn(marker))
self.play(marker.animate.move_to(nl.n2p(2.5)), run_time=2)
```

**Pitfall**: Use `nl.n2p(x)` (number-to-point) to put a Dot at a value, NOT raw 3D coordinates.
