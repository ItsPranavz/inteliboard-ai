---
id: markuptext
category: primitive
name: MarkupText with inline color/bold
topic_keywords: [markuptext, markup, inline color, span, bold, emphasis]
manim_primitives: [MarkupText, Write, FadeIn]
duration_s: 7
narrative_pattern: foundational
pedagogical_role: primitive
---

# MarkupText with inline color / bold

**When to use**: Plain prose where you want to emphasize a single word with color or bold WITHOUT switching to MathTex. Uses Pango markup spans.

**Pairs well with**: Write, FadeIn, paired Text mobjects for surrounding context.

**Snippet for prompt injection**:
```python
body = MarkupText(
    'A <span fgcolor="#58C4DD">cool</span> way to '
    '<b>emphasize</b> a key word.',
    font_size=36,
)
self.play(Write(body))
```

**Pitfall**: Use `fgcolor="#RRGGBB"` for spans (Pango), NOT `color`. The hex must include the `#`.
