---
id: write
category: animation
name: Write text reveal
topic_keywords: [write, reveal, pen stroke, text, equation, handwriting]
manim_primitives: [Write, MathTex, Text]
duration_s: 6
narrative_pattern: foundational
pedagogical_role: primitive
---

# Write — pen-stroke text reveal

**When to use**: The default reveal for Text and MathTex. Pen-stroke style; feels like the text is being written. Snappier than FadeIn for short copy.

**Pairs well with**: Text, MathTex, MarkupText. Switch to FadeIn when you want a softer entry (intro/outro).

**Snippet for prompt injection**:
```python
self.play(Write(title), run_time=1.4)
self.play(Write(MathTex(r"a^2 + b^2 = c^2")), run_time=1.6)
```

**Pitfall**: Write with very long copy (10+ words) feels slow. Either bump `run_time` up (1.8–2.2 s) or break into multiple lines.
