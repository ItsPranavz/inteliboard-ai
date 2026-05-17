---
id: fade-in-out
category: animation
name: FadeIn / FadeOut transitions
topic_keywords: [fade in, fade out, transition, swap, reveal, dismiss]
manim_primitives: [FadeIn, FadeOut]
duration_s: 5
narrative_pattern: foundational
pedagogical_role: primitive
---

# FadeIn / FadeOut transitions

**When to use**: The default for ENTERING and LEAVING the scene — captions, body content, anything you want to swap. Use the optional `shift=UP*0.3` for a subtle lift.

**Pairs well with**: Sectional layouts (FadeOut at end of section, FadeIn at start of next), Write (text reveal alternative), Transform (when you want to morph rather than swap).

**Snippet for prompt injection**:
```python
self.play(FadeIn(caption_a, shift=UP*0.3))
self.wait()
self.play(FadeOut(caption_a, shift=DOWN*0.3), FadeIn(caption_b, shift=UP*0.3))
```

**Pitfall**: Always FadeOut a caption before FadeIn-ing its replacement, or stack them in one `play()`, otherwise both are visible mid-transition and overlap.
