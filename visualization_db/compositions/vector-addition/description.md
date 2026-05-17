---
id: vector-addition
category: composition
name: Tip-to-tail vector addition
topic_keywords: [vector addition, tip to tail, parallelogram, resultant, sum of vectors, linear algebra]
manim_primitives: [NumberPlane, Arrow, GrowArrow, Transform, DashedLine, Indicate]
duration_s: 11
narrative_pattern: before-after-split
pedagogical_role: example
---

# Tip-to-Tail Vector Addition

**When to use this composition**: Showing the geometric construction of a + b. Two distinct visual conventions: tip-to-tail (move b's tail to a's tip) and parallelogram (a and b from common origin, sum is the diagonal). This composition shows both.

**What it visualizes**: Vectors a (blue) and b (green) drawn from origin. Then b animates to start at a's tip via Transform. Sum vector c = a+b in yellow goes from origin to b's new endpoint. Dashed parallelogram outlines confirm the alternative view.

**Pattern overview**:
1. Build NumberPlane.
2. GrowArrow a (blue, origin → (2,1)) and b (green, origin → (1,2)).
3. Transform b: move its tail from origin to a's tip — same vector, repositioned.
4. GrowArrow c (yellow, origin → (3,3)) — the resultant.
5. Add dashed lines to complete the parallelogram view.
6. Indicate c.

**Snippet for prompt injection**:
```python
a_arrow = Arrow(plane.c2p(0,0), plane.c2p(2,1), color=BLUE_C, buff=0)
b_arrow = Arrow(plane.c2p(0,0), plane.c2p(1,2), color=GREEN_C, buff=0)
b_arrow_shifted = Arrow(plane.c2p(2,1), plane.c2p(3,3), color=GREEN_C, buff=0)
c_arrow = Arrow(plane.c2p(0,0), plane.c2p(3,3), color=YELLOW_D, buff=0)
self.play(Transform(b_arrow, b_arrow_shifted))
self.play(GrowArrow(c_arrow))
```

**Pitfall**: After Transform, the original mobject (`b_arrow_orig`) IS the new shifted form — don't FadeOut both, only the original reference.
