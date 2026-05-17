---
id: title
category: primitive
name: Title with auto-underline
topic_keywords: [title, header, top-of-screen, underline]
manim_primitives: [Title, Write]
duration_s: 6
narrative_pattern: foundational
pedagogical_role: primitive
---

# Title with auto-underline

**When to use**: The very top label of a video — it auto-underlines and pins to the top edge so you don't need .to_edge(UP).

**Pairs well with**: Write (reveal), FadeOut at end of intro section.

**Snippet for prompt injection**:
```python
t = Title("The Derivative", color=BLUE_C)
self.play(Write(t))
```

**Pitfall**: Title is sized assuming the standard frame; long strings auto-wrap awkwardly. Keep it short (<35 chars).
