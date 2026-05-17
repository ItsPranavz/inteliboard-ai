---
id: mathtex
category: primitive
name: MathTex equation
topic_keywords: [mathtex, equation, formula, latex, math notation]
manim_primitives: [MathTex, Write, set_color_by_tex]
duration_s: 7
narrative_pattern: foundational
pedagogical_role: primitive
---

# MathTex equation

**When to use**: Any time the screen needs a math expression. Defaults to math-mode so you write `a^2 + b^2` with no `$...$` wrapper. Use raw strings (`r"..."`) so backslashes survive.

**Pairs well with**: Write (token-by-token reveal), set_color_by_tex (color a sub-expression), TransformMatchingTex (step-through derivation).

**Snippet for prompt injection**:
```python
eq = MathTex(r"a^2 + b^2 = c^2", font_size=72)
eq.set_color_by_tex("a", BLUE_C)
eq.set_color_by_tex("b", GREEN_C)
self.play(Write(eq))
```

**Pitfall**: Exotic LaTeX packages aren't available with BasicTeX; stick to amsmath / standalone. `\frac`, `\sum`, `\int`, `\sqrt`, Greek letters all work.
