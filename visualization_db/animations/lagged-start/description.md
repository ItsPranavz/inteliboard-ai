---
id: lagged-start
category: animation
name: LaggedStart staggered reveal
topic_keywords: [lagged start, staggered, sequence, list, build up, reveal]
manim_primitives: [LaggedStart, GrowFromCenter, Write]
duration_s: 7
narrative_pattern: lagged-decomposition
pedagogical_role: primitive
---

# LaggedStart — staggered reveal

**When to use**: Showing a sequence (list, axiom set, multiple items) one at a time without writing N separate `self.play(...)` calls. Pairs each child animation with a small offset.

**Pairs well with**: VGroup with arrange, Write, GrowFromCenter, Create. Use `LaggedStartMap(Write, group)` for the single-animator-per-child case.

**Snippet for prompt injection**:
```python
dots = VGroup(*[Dot(radius=0.2) for _ in range(5)]).arrange(RIGHT, buff=0.6)
self.play(LaggedStart(*[GrowFromCenter(d) for d in dots], lag_ratio=0.3))
```

**Pitfall**: `lag_ratio=1` plays sequentially (no overlap); `0` plays simultaneously. 0.2–0.3 is the sweet spot for a "ripple" feel.
