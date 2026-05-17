---
id: split-screen-method-compare
category: composition
name: Two methods side-by-side reach the same answer
topic_keywords: [side by side, comparison, two methods, alternative proof, equivalent approach, integration by parts, substitution]
manim_primitives: [Line, MathTex, VGroup, Write, Indicate]
duration_s: 12
narrative_pattern: before-after-split
pedagogical_role: comparison
---

# Split-Screen Method Comparison

**When to use this composition**: Whenever there are two valid methods to reach the same result (integration by parts vs substitution, geometric vs algebraic proof, recursion vs closed form, induction vs direct argument). The split-screen makes the equivalence physical and lets the viewer choose which they prefer.

**What it visualizes**: Vertical line down the center. LEFT: Method A (e.g. expand and integrate term by term). RIGHT: Method B (e.g. substitution u = ...). Both methods are written step by step in parallel, each step revealed via LaggedStart. At the end, both sides converge on the SAME final answer; an animation brings them together (or just Indicates both finals at once).

**Pattern overview**:
1. Draw a vertical Line down the center of the screen.
2. Title each half with the method name (e.g. "Expand & integrate" vs "Substitution").
3. For each step of the methods, reveal LEFT step then RIGHT step (or in parallel).
4. **Reveal**: when both methods reach the final answer, simultaneously Indicate both finals.
5. Dwell.

**Why this is an aha moment**

The result is the same! Different roads, same destination. This is reassuring — it tells the viewer that mathematics has multiple valid expressive choices. The split-screen also lets the viewer COMPARE which method felt cleaner — useful metacognition.

**Snippet for prompt injection**:
```python
divider = Line(UP * 3.5, DOWN * 3.5, color=GRAY_C, stroke_width=1)
self.add(divider)

left_title = Text("Method A: Expand", font_size=22, color=BLUE_C).to_corner(UL, buff=0.5)
right_title = Text("Method B: Substitute", font_size=22, color=GREEN_C).to_corner(UR, buff=0.5)
self.play(Write(left_title), Write(right_title), run_time=1.0)

# Steps for each method, stacked top-down.
left_steps = VGroup(*[
    MathTex(r"\int (x+1)^2\, dx"), MathTex(r"= \int (x^2 + 2x + 1)\, dx"),
    MathTex(r"= \tfrac{x^3}{3} + x^2 + x + C"),
]).arrange(DOWN, buff=0.35).to_edge(LEFT, buff=0.5).shift(DOWN*0.2)
right_steps = VGroup(*[
    MathTex(r"u = x + 1,\; du = dx"), MathTex(r"= \int u^2\, du"),
    MathTex(r"= \tfrac{(x+1)^3}{3} + C"),
]).arrange(DOWN, buff=0.35).to_edge(RIGHT, buff=0.5).shift(DOWN*0.2)

for L, R in zip(left_steps, right_steps):
    self.play(Write(L), Write(R), run_time=0.9)
self.play(Indicate(left_steps[-1], color=YELLOW_D), Indicate(right_steps[-1], color=YELLOW_D), run_time=1.2)
self.wait(2.0)
```

**Pitfall**: Both halves must have similar step counts AND similar visual heft (use the same font size, similar bracket complexity). If method A is 3 lines of straightforward algebra and method B is 5 lines of substitution gymnastics, the viewer will perceive method B as "harder" even if it's faster — unfair comparison. Aim for parity in line count.
