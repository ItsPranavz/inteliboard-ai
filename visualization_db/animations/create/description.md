---
id: create
category: animation
name: Create shape outline
topic_keywords: [create, draw, outline, shape, reveal]
manim_primitives: [Create, Circle, Square, Polygon]
duration_s: 6
narrative_pattern: foundational
pedagogical_role: primitive
---

# Create — draw a shape's outline

**When to use**: Default reveal for ANY non-text shape — Circle, Square, Polygon, Line, Arrow, Axes, NumberPlane, ParametricFunction. Draws the outline as if traced.

**Pairs well with**: DrawBorderThenFill (for shapes with fill), GrowArrow (for arrows), GrowFromCenter (for shape pop-ins).

**Snippet for prompt injection**:
```python
circle = Circle(color=BLUE_C, fill_opacity=0.3)
self.play(Create(circle))
```

**Pitfall**: For text use `Write`, not `Create`. Create on Text mobjects works but is uglier than Write.
