---
id: rectangle
category: primitive
name: Rectangle
topic_keywords: [rectangle, frame, banner, bar, aspect ratio, width height, area]
manim_primitives: [Rectangle, Brace, MathTex, DrawBorderThenFill]
duration_s: 8
narrative_pattern: foundational
pedagogical_role: primitive
---

# Rectangle

**When to use**: Anywhere you need a non-square box — frames around content, banners, joint-probability cells, data bars, container regions. Brace labels for width and height are the 3b1b way to show area = w·h.

**Pairs well with**: Brace (top/bottom for width, left/right for height), DrawBorderThenFill, MathTex for area formula, BackgroundRectangle for "behind text" panels.

**Snippet for prompt injection**:
```python
r = Rectangle(width=3.0, height=1.6, color=BLUE_C, fill_opacity=0.25)
h_brace = Brace(r, direction=LEFT, buff=0.1)
w_brace = Brace(r, direction=DOWN, buff=0.1)
self.play(DrawBorderThenFill(r), GrowFromCenter(h_brace), GrowFromCenter(w_brace))
```

**Pitfall**: For semi-transparent panels behind text use `BackgroundRectangle(target, fill_opacity=0.7)` — it auto-sizes and stays behind the text.
