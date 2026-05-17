---
id: transform-matching-tex
category: animation
name: TransformMatchingTex equation step
topic_keywords: [transform matching tex, equation derivation, step through, algebra, simplify]
manim_primitives: [MathTex, TransformMatchingTex]
duration_s: 7
narrative_pattern: morph-equivalence
pedagogical_role: primitive
---

# TransformMatchingTex — equation step-through

**When to use**: Derivations and algebraic manipulation. Matching tokens fade across, removed tokens fade out, new tokens fade in — a clean way to show "x + 1 = 2 ⇒ x = 1".

**Pairs well with**: Sequential MathTex objects, `set_color_by_tex` for highlighting changes, Indicate/Circumscribe to call out the pivot term.

**Snippet for prompt injection**:
```python
eq1 = MathTex("x", "+", "1", "=", "2")
eq2 = MathTex("x", "=", "1")
self.play(Write(eq1))
self.play(TransformMatchingTex(eq1, eq2))
```

**Pitfall**: Tokenize MathTex with separate string args (e.g., `MathTex("x","+","1")`) so the matcher can identify shared substrings. A single concatenated string blocks token-level matching.
