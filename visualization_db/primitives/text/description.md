---
id: text
category: primitive
name: Text mobject
topic_keywords: [text, label, title, caption, prose, on-screen-text]
manim_primitives: [Text, Write, FadeIn, FadeOut]
duration_s: 7
narrative_pattern: foundational
pedagogical_role: primitive
---

# Text mobject

**When to use**: Plain English copy on screen — titles, captions, section labels, prose. For anything with mathematical notation reach for MathTex instead.

**Pairs well with**: Write (reveal), FadeIn / FadeOut, .to_edge(DOWN, buff=0.5) for captions, .to_edge(UP) for titles.

**Snippet for prompt injection**:
```python
title = Text("Heading", font_size=44, color=BLUE_C).to_edge(UP, buff=0.6)
caption = Text("Sub-line", font_size=28).to_edge(DOWN, buff=0.5)
self.play(Write(title), FadeIn(caption))
```

**Pitfall**: Long Text strings overflow the frame. Cap captions at ~8 words; for longer prose use Paragraph or split across sections.
