---
id: arrow
category: primitive
name: Arrow / DoubleArrow / CurvedArrow
topic_keywords: [arrow, directed flow, causality, mapping, transformation, transition]
manim_primitives: [Arrow, DoubleArrow, CurvedArrow, GrowArrow]
duration_s: 6
narrative_pattern: foundational
pedagogical_role: primitive
---

# Arrow / DoubleArrow / CurvedArrow

**When to use**: Pointing, directed flow, function mapping, before→after transitions, causality. Pick `Arrow` for one-way, `DoubleArrow` for symmetric relations, `CurvedArrow` for state transitions in diagrams.

**Pairs well with**: GrowArrow (the canonical reveal animation — stretches from tail to head), Vector (subclass anchored at origin), MathTex labels for "f", "→".

**Snippet for prompt injection**:
```python
arrow = Arrow(LEFT * 1.5, RIGHT * 1.5, color=BLUE_C, buff=0, stroke_width=5)
self.play(GrowArrow(arrow))
# State transitions:
edge = CurvedArrow(node_a.get_top(), node_b.get_top(), color=GREEN_C, angle=-PI/3)
```

**Pitfall**: `buff=0.25` (default) shrinks the arrow away from its start/end — pass `buff=0` if you anchored to specific points and want them touched exactly.
