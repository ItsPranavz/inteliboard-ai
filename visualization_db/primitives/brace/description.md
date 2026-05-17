---
id: brace
category: primitive
name: Brace (dimension annotation)
topic_keywords: [brace, dimension, label, span, length, height, this term]
manim_primitives: [Brace, GrowFromCenter, get_text]
duration_s: 8
narrative_pattern: foundational
pedagogical_role: primitive
---

# Brace

**When to use**: Annotating dimensions (length, width, radius) of any mobject, OR labeling "this part" of an equation. Brace auto-orients perpendicular to its target along the requested direction.

**Pairs well with**: GrowFromCenter (organic reveal), `brace.get_text(...)` (auto-positioned label) or MathTex + next_to, target = a sub-mobject of MathTex (e.g., `expr[2]`) to label one term.

**Snippet for prompt injection**:
```python
brace = Brace(target, direction=DOWN, buff=0.1, color=BLUE_C)
label = brace.get_text("length").set_color(BLUE_C)
# Or for a math sub-expression:
b_term = Brace(equation[2], direction=DOWN, color=GREEN_C)
self.play(GrowFromCenter(brace), Write(label))
```

**Pitfall**: Brace direction is the OUTWARD direction of the curl, not the side of the target it sits on — `direction=DOWN` puts the brace below the target, opening upward.
