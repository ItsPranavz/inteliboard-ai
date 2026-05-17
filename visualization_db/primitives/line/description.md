---
id: line
category: primitive
name: Line / DashedLine
topic_keywords: [line, segment, dashed line, connector, secant, divider, edge]
manim_primitives: [Line, DashedLine, Create, Dot]
duration_s: 6
narrative_pattern: foundational
pedagogical_role: primitive
---

# Line / DashedLine

**When to use**: Plain segments — secants, tangents, divider lines, edges in a graph diagram. DashedLine for guides / construction lines. For a line driven by a moving Dot, use `always_redraw(lambda: Line(dot1.get_center(), dot2.get_center()))`.

**Pairs well with**: Dot (line endpoints), always_redraw (live tracking), Brace (length annotation), Indicate / Circumscribe.

**Snippet for prompt injection**:
```python
secant = Line(a.get_center(), b.get_center(), color=GREEN_C, stroke_width=3)
self.play(Create(secant))
# Live updating between moving dots:
live = always_redraw(lambda: Line(a.get_center(), b.get_center(), color=GREEN_C))
```

**Pitfall**: To set new endpoints on an existing Line use `line.put_start_and_end_on(start, end)` — singular `on`, not `_on_points`. Avoid recreating Line every frame inside an updater unless you wrap with `always_redraw`.
