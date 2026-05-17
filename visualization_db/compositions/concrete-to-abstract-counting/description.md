---
id: concrete-to-abstract-counting
category: composition
name: Coin flips → Pascal's triangle → binomial coefficients
topic_keywords: [pascal triangle, binomial coefficient, n choose k, counting, combinatorics, coin flips, concrete abstract]
manim_primitives: [Text, MathTex, Tree, VGroup, LaggedStart, ReplacementTransform, Indicate]
duration_s: 16
narrative_pattern: concrete-to-abstract
pedagogical_role: derivation
---

# Concrete-to-Abstract: Coin Flips Become Pascal's Triangle

**When to use this composition**: When an abstract formula emerges naturally from counting concrete cases. The structure: enumerate small cases → notice a pattern → name the pattern → introduce the abstract formula as a label for what you already see.

**What it visualizes**: Three coin flips drawn as letter cards (H, T). All 8 outcomes laid out in a grid. Count "exactly 2 heads" — 3 outcomes highlighted. Recap for k=0,1,2,3 — counts are 1, 3, 3, 1. Build Pascal's triangle row by row; the row for n=3 lights up as the SAME 1,3,3,1. Then MathTex C(3,k) appears as the abstract label.

**Pattern overview**:
1. Show 3 coins flipping (sequential reveal of HHH).
2. Lay out all 8 outcomes as small VGroups of letters.
3. Color-code outcomes by number of heads.
4. Tally the counts beneath: 1, 3, 3, 1.
5. **Reveal**: morph the counts into the corresponding row of Pascal's triangle (already partially drawn above).
6. Then morph (Transform) the tally row into the abstract MathTex `\binom{3}{0}, \binom{3}{1}, ...`.
7. Indicate that the count (concrete) equals C(3,k) (abstract).

**Why this is an aha moment**

The binomial coefficient is usually introduced via a formula `n! / (k!(n-k)!)`, which feels arbitrary. When the viewer sees that 1,3,3,1 IS the count of outcomes by number of heads AND IS Pascal's triangle row 3 AND IS C(3,k), the formula stops being arbitrary — it's a label for something they just counted.

**Snippet for prompt injection**:
```python
# 8 outcomes, grouped by # heads:
outcomes_by_k = [
    [["T","T","T"]],
    [["H","T","T"], ["T","H","T"], ["T","T","H"]],
    [["H","H","T"], ["H","T","H"], ["T","H","H"]],
    [["H","H","H"]],
]
colors = [GRAY_B, YELLOW_D, ORANGE, RED_C]

columns = VGroup()
counts_below = VGroup()
for k, group in enumerate(outcomes_by_k):
    col = VGroup(*[
        Text("".join(o), font_size=22, color=colors[k]) for o in group
    ]).arrange(DOWN, buff=0.15)
    columns.add(col)
    cnt = MathTex(str(len(group)), font_size=36, color=colors[k])
    counts_below.add(cnt)
columns.arrange(RIGHT, buff=0.6).to_edge(DOWN, buff=1.5)
counts_below.arrange(RIGHT, buff=1.0).next_to(columns, DOWN, buff=0.4)

# Counts morph into the abstract MathTex binomial coefficients.
abstract = VGroup(*[
    MathTex(rf"\binom{{3}}{{{k}}}", font_size=36, color=colors[k]) for k in range(4)
]).arrange(RIGHT, buff=0.8).next_to(counts_below, DOWN, buff=0.5)
self.play(*[ReplacementTransform(counts_below[k], abstract[k]) for k in range(4)], run_time=2.0)
```

**Pitfall**: Use small font sizes for the outcome strings — at default font_size=48 you'll run out of horizontal space with 8 outcomes. Aim for font_size 20-24 on the outcomes; 36-44 on the counts and abstract symbols. Color code consistently: all "2-head" items share one color.
