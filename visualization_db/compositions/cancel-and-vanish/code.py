from manim import *


class CancelAndVanish(Scene):
    """(x²−1)/(x−1) → (x+1) by physically deleting the common factor.

    The cancellation is the explanation — viewers see the (x−1) factors
    light up, then disappear, leaving the simplified expression.
    """

    def construct(self):
        title = Text(
            "What is the limit as x → 1?",
            font_size=28,
            color=BLUE_C,
        ).to_edge(UP, buff=0.4)
        self.play(Write(title), run_time=1.0)

        # ---- The original indeterminate form ----
        orig = MathTex(
            r"\lim_{x \to 1}\,\frac{x^2 - 1}{x - 1}",
            font_size=58,
        ).move_to(ORIGIN)
        self.play(Write(orig), run_time=1.4)
        self.wait(0.6)

        # ---- Factor the numerator ----
        factored = MathTex(
            r"\lim_{x \to 1}\,",
            r"\frac{(x-1)(x+1)}{x-1}",
            font_size=58,
        ).move_to(ORIGIN)
        self.play(TransformMatchingTex(orig, factored), run_time=2.0)
        self.wait(0.6)

        # ---- The cancel: pulse both copies of (x−1) in red, then vanish ----
        # We build the post-cancel mobject and the strike-through marks.
        # First show the (x-1) factors lighting up by Indicating the whole
        # factored expression in RED_C (cheap, conveys "look at this").
        self.play(
            Indicate(factored[1], color=RED_C, scale_factor=1.12),
            run_time=0.9,
        )
        self.wait(0.3)

        # The actual deletion: morph the fraction down to just (x+1).
        simplified = MathTex(
            r"\lim_{x \to 1}\,(x + 1)",
            font_size=58,
        ).move_to(ORIGIN)
        self.play(ReplacementTransform(factored, simplified), run_time=1.6)
        self.wait(0.4)

        # ---- The numeric payoff: plug in x=1 ----
        result = MathTex(
            r"= 1 + 1 = 2",
            font_size=58,
            color=YELLOW_D,
        ).next_to(simplified, RIGHT, buff=0.3)
        self.play(Write(result), run_time=1.0)
        self.play(Circumscribe(result, color=YELLOW_D), run_time=1.2)
        self.wait(2.0)  # dwell

        # Cleanup
        self.play(FadeOut(VGroup(title, simplified, result)), run_time=0.6)
