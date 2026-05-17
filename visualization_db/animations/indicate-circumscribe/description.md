---
id: indicate-circumscribe
category: animation
name: Indicate, Circumscribe, Flash
topic_keywords: [indicate, circumscribe, flash, emphasis, highlight, attention, focus]
manim_primitives: [Indicate, Circumscribe, Flash]
duration_s: 6
narrative_pattern: indicate-sequence
pedagogical_role: primitive
---

# Emphasis animations: Indicate, Circumscribe, Flash

**When to use**: Calling attention to a term, sub-expression, or shape mid-explanation. Indicate pulses/scales; Circumscribe traces a box; Flash radiates lines.

**Pairs well with**: MathTex sub-mobjects (`eq[2]`), `set_color_by_tex` for permanent emphasis, `SurroundingRectangle` for static highlights.

**Snippet for prompt injection**:
```python
self.play(Indicate(eq[1], scale_factor=1.4, color=YELLOW_D))
self.play(Circumscribe(eq[3], color=GREEN_C))
self.play(Flash(eq[2], color=BLUE_C, num_lines=12))
```

**Pitfall**: Indicate scales then returns; if your target is part of a larger group with updaters, the scale can flicker. Indicate the whole group, or drop updaters during the cue.
