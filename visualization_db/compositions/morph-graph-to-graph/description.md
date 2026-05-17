---
id: morph-graph-to-graph
category: composition
name: Morph one graph into another (function transformation)
topic_keywords: [function transformation, horizontal shift, vertical shift, scaling, reflection, graph morph]
manim_primitives: [Axes, axes.plot, Transform, ReplacementTransform, MathTex, TransformMatchingTex]
duration_s: 10
narrative_pattern: morph-equivalence
pedagogical_role: example
---

# Morph Graph to Graph

**When to use this composition**: Function transformations — horizontal shift, vertical shift, vertical scaling, reflection. The point: rather than re-drawing the transformed graph from scratch, MORPH the original into the new one so the viewer sees the transformation as a continuous motion.

**What it visualizes**: y = x² drawn on Axes; equation `y = x²` shown below. The equation morphs (TransformMatchingTex) into `y = (x-1)²`. Simultaneously the parabola morphs (Transform) — its shape stays the same but the vertex slides right by 1. Indicate the new vertex location.

**Pattern overview**:
1. Plot y = x² in BLUE_C on a wide axes. Label it.
2. Reveal the new equation form in the bottom-half via TransformMatchingTex.
3. **Simultaneously**: Transform the curve mobject from the old plot into the new plot.
4. Add a labelled Dot at the new vertex (1, 0).
5. Indicate the vertex and the corresponding "(x-1)" in the equation.
6. Dwell.

**Why this is an aha moment**

Students are taught "f(x-h) shifts right by h" and they memorize the rule. The morph turns the rule into a *kinematic event*: the parabola IS THE SAME PARABOLA, just slid sideways. The visible motion is what the algebra describes. Once seen, the rule is no longer arbitrary.

**Snippet for prompt injection**:
```python
axes = Axes(x_range=[-3, 4, 1], y_range=[-1, 6, 1], x_length=7, y_length=4)
old = axes.plot(lambda x: x**2, color=BLUE_C, x_range=[-2.4, 2.4])
new = axes.plot(lambda x: (x-1)**2, color=BLUE_C, x_range=[-1.4, 3.4])
old_eq = MathTex("y", "=", "x^2").to_edge(DOWN, buff=0.8)
new_eq = MathTex("y", "=", "(x-1)^2").to_edge(DOWN, buff=0.8)
self.play(Create(axes), Create(old), Write(old_eq), run_time=2.0)
self.play(ReplacementTransform(old, new), TransformMatchingTex(old_eq, new_eq), run_time=2.6)
vertex_dot = Dot(axes.c2p(1, 0), color=YELLOW_D)
self.play(FadeIn(vertex_dot, scale=2), Indicate(new_eq[2]), run_time=1.2)
self.wait(2.0)
```

**Pitfall**: Match the x_range of the new plot to the new domain you want shown — don't reuse the old x_range or part of the curve will be off-screen. Also: ensure the parabola fits inside the y_range; for y=(x-c)² with c far from 0, you may need to widen the y_range or reduce x_range.
