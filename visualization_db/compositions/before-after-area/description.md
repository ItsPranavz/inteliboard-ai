---
id: before-after-area
category: composition
name: Distributive law via rectangle split
topic_keywords: [distributive law, distributive property, expand multiplication, a times b plus c, area model, geometric proof, multiplication]
manim_primitives: [Rectangle, MathTex, Brace, Indicate, ReplacementTransform, VGroup]
duration_s: 11
narrative_pattern: before-after-split
pedagogical_role: proof
---

# Distributive Law as a Rectangle Split

**When to use this composition**: Showing that multiplication distributes over addition: a(b+c) = ab + ac. Works for any "this equals these two combined" identity where area or count conservation makes the result obvious.

**What it visualizes**: A single rectangle of height a and width (b+c) on the left. A vertical dashed line splits it into two rectangles of widths b and c. The right half of the screen shows the same total area as two separate ab and ac rectangles. The equation a(b+c) = ab + ac appears under each side; an Indicate sequence ties the algebraic terms to the geometric regions.

**Pattern overview**:
1. Draw the "before" rectangle (a × (b+c)) on the LEFT half, with Braces labeling height a and width (b+c).
2. Write the equation a(b+c) below.
3. Reveal a dashed split line at x=b inside the rectangle.
4. **Reveal move**: morph the right half into a "split" view — two separate rectangles ab and ac with a `+` between them; equation morphs in parallel to ab + ac.
5. Indicate ping-pong: pulse the ab term in the equation + the ab rectangle; then ac + ac rectangle.
6. self.wait(2.0) dwell on the side-by-side correspondence.

**Why this is an aha moment**

Algebra students memorize "FOIL" or "distribute"; they don't *see* that a(b+c) and ab+ac are the same quantity. The juxtaposition makes it geometric: the same rectangle, partitioned differently, has the same total area. The color-coded correspondence (b-region ↔ ab term, c-region ↔ ac term) closes the loop — algebra becomes a description of what you can SEE.

**Snippet for prompt injection**:
```python
# Left side: unified rectangle a × (b+c).
left = Rectangle(width=4.0, height=1.5, color=WHITE).move_to(LEFT * 3 + DOWN * 0.5)
left_eq = MathTex("a", "(", "b", "+", "c", ")").next_to(left, DOWN, buff=0.3)

# Right side: split rectangles ab + ac.
ab = Rectangle(width=2.5, height=1.5, color=BLUE_C, fill_opacity=0.4)
ac = Rectangle(width=1.5, height=1.5, color=GREEN_C, fill_opacity=0.4)
split = VGroup(ab, ac).arrange(RIGHT, buff=0.4).move_to(RIGHT * 3 + DOWN * 0.5)
right_eq = MathTex("a", "b", "+", "a", "c").next_to(split, DOWN, buff=0.3)

# Indicate the correspondence — pulse term ↔ region.
self.play(Indicate(right_eq[0:2], color=BLUE_C), Indicate(ab, color=BLUE_C), run_time=1.0)
self.play(Indicate(right_eq[3:5], color=GREEN_C), Indicate(ac, color=GREEN_C), run_time=1.0)
self.wait(2.0)
```

**Pitfall**: Position the LEFT rectangle to roughly match the COMBINED width of the RIGHT split rectangles so the eye reads "same total". If b's region and ab rectangle have different aspect ratios, the equivalence visually breaks. Keep heights identical and total widths matched within ±10%.
