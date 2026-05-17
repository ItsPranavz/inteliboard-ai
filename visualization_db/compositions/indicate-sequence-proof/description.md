---
id: indicate-sequence-proof
category: composition
name: Indicate sequence building to a deduction
topic_keywords: [logic, deduction, modus ponens, syllogism, proof step, implication, conditional]
manim_primitives: [MathTex, Indicate, Circumscribe, Arrow, Write, FadeOut]
duration_s: 10
narrative_pattern: indicate-sequence
pedagogical_role: proof
---

# Indicate Sequence — Build Suspense to a Deduction

**When to use this composition**: Any logical chain where premises combine into a deduction (modus ponens, syllogism, transitive reasoning, mathematical induction's inductive step, application of a theorem). Build narrative tension by pulsing each premise in turn, then resolve with a Circumscribe on the conclusion.

**What it visualizes**: Two premises stacked vertically. Each premise pulses (Indicate) for ~0.8s with a brief pause. After both premises have been emphasized, an arrow grows from below the premises to the conclusion; the conclusion is written; Circumscribe lands on it. Silent dwell.

**Pattern overview**:
1. Write both premises (e.g. "A → B" and "A").
2. self.wait briefly — let the viewer read.
3. **Indicate the first premise** with YELLOW_D; brief pause.
4. **Indicate the second premise** with YELLOW_D; brief pause.
5. Grow an arrow from between/below the premises pointing down.
6. Write the conclusion ("∴ B").
7. Circumscribe the conclusion.
8. self.wait(2.0) — dwell.

**Why this is an aha moment**

Logic feels arbitrary when premises and conclusion are presented together. The suspense rhythm makes inference feel earned: "premise 1 (pause), premise 2 (pause), therefore — yes — conclusion." The same trick works for chained reasoning, where pulsing each step in turn lets the viewer connect each link before the next is asserted.

**Snippet for prompt injection**:
```python
p1 = MathTex(r"A \Rightarrow B", font_size=48).shift(UP * 1.0)
p2 = MathTex("A", font_size=48)
self.play(Write(p1), run_time=0.9)
self.play(Write(p2), run_time=0.6)
self.wait(0.5)

# Sequential emphasis builds suspense.
self.play(Indicate(p1, color=YELLOW_D, scale_factor=1.15), run_time=0.8)
self.wait(0.4)
self.play(Indicate(p2, color=YELLOW_D, scale_factor=1.15), run_time=0.8)
self.wait(0.4)

# The deduction lands with an arrow + Circumscribe.
arrow = Arrow(p2.get_bottom() + DOWN*0.1, DOWN*1.2, color=GREEN_C, buff=0)
concl = MathTex(r"\therefore B", font_size=52, color=GREEN_C).next_to(arrow, DOWN, buff=0.2)
self.play(GrowArrow(arrow), run_time=0.7)
self.play(Write(concl), run_time=0.8)
self.play(Circumscribe(concl, color=YELLOW_D), run_time=1.2)
self.wait(2.0)
```

**Pitfall**: The pauses between Indicate calls matter — without them the sequence reads as a single flash, not a build-up. Aim for ~0.4-0.6s wait between each Indicate, 0.8-1.0s for the Indicate run_time itself. Don't pile on visual effects (no Flash + Circumscribe + Indicate all at once); one emphasis at a time.
