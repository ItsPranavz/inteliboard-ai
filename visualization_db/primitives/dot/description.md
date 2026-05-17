---
id: dot
category: primitive
name: Dot (point marker)
topic_keywords: [dot, point, marker, intersection, graph node, scatter, cluster]
manim_primitives: [Dot, VGroup, Line, LaggedStart, FadeIn]
duration_s: 8
narrative_pattern: foundational
pedagogical_role: primitive
---

# Dot

**When to use**: Single points (P, Q on a curve), scatter clusters, graph nodes, intersections, end markers on a line. Combine with Lines to build network diagrams (3b1b's attention-mechanism pattern).

**Pairs well with**: Lines (edges), MathTex labels (point names), Brace (annotated distances), Axes.c2p / NumberLine.n2p (math-coordinate placement).

**Snippet for prompt injection**:
```python
d = Dot([0, 0, 0], color=BLUE_C, radius=0.12)
label = MathTex("P", color=BLUE_C).next_to(d, UR, buff=0.1)
# Graph: nodes + edges
nodes = VGroup(*[Dot(p, color=GREEN_C) for p in node_pts])
edges = VGroup(*[Line(p1, p2, color=GREY_B) for p1, p2 in pairs])
self.play(LaggedStart(*[Create(e) for e in edges], lag_ratio=0.15))
```

**Pitfall**: `radius=0.08` is the default; bump to 0.12+ for visibility on busy backgrounds. Use `Dot(point=..., color=...)` — pass the position as the `point` arg, not as a list of coordinates.
