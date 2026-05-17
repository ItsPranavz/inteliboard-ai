---
id: surrounding-rectangle
category: primitive
name: SurroundingRectangle highlight
topic_keywords: [surrounding rectangle, highlight, box, emphasis, frame, focus]
manim_primitives: [SurroundingRectangle, Create, Indicate]
duration_s: 6
narrative_pattern: foundational
pedagogical_role: primitive
---

# SurroundingRectangle highlight

**When to use**: Draw attention to one mobject (a term in an equation, a row in a matrix, a labeled point). One line; auto-fits the target.

**Pairs well with**: Create (reveal), Indicate (pulse), FadeOut (dismiss), Circumscribe.

**Snippet for prompt injection**:
```python
box = SurroundingRectangle(target, color=YELLOW_D, buff=0.25, stroke_width=4)
self.play(Create(box))
self.play(Indicate(box, scale_factor=1.05))
```

**Pitfall**: `buff` defaults to 0.1 (too tight). Use 0.2–0.3 for legibility, especially around equations.
