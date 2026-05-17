from manim import *


class MorphEquivalenceAlgebra(Scene):
    """sin²θ + cos²θ = 1   ↔   sin²θ = 1 − cos²θ, by morph.

    Demonstrates the 3B1B-style reveal move: when two equations are the
    same fact in different forms, animate the morph and let the viewer
    SEE the rearrangement rather than read about it.
    """

    def construct(self):
        title = Text(
            "Two ways of writing the same fact",
            font_size=28,
            color=BLUE_C,
        ).to_edge(UP, buff=0.5)
        self.play(Write(title), run_time=1.0)

        # Equation 1: sin²θ + cos²θ = 1, tokenized for matching.
        eq1 = MathTex(
            r"\sin^2", r"\theta",
            "+",
            r"\cos^2", r"\theta",
            "=",
            "1",
            font_size=64,
        ).move_to(ORIGIN)
        eq1[0].set_color(YELLOW_D)   # sin² — the term to isolate
        eq1[1].set_color(YELLOW_D)
        eq1[3].set_color(BLUE_C)     # cos² — the term being subtracted
        eq1[4].set_color(BLUE_C)

        self.play(Write(eq1), run_time=1.6)
        self.wait(0.8)

        # Equation 2: sin²θ = 1 − cos²θ. Same tokens, same colors on the
        # shared terms — TransformMatchingTex will carry the color across.
        eq2 = MathTex(
            r"\sin^2", r"\theta",
            "=",
            "1",
            "-",
            r"\cos^2", r"\theta",
            font_size=64,
        ).move_to(ORIGIN)
        eq2[0].set_color(YELLOW_D)
        eq2[1].set_color(YELLOW_D)
        eq2[5].set_color(BLUE_C)
        eq2[6].set_color(BLUE_C)

        # THE REVEAL — the morph IS the explanation.
        self.play(TransformMatchingTex(eq1, eq2), run_time=2.6)

        # Indicator on the newly-isolated form.
        self.play(
            Circumscribe(eq2[0:2], color=YELLOW_D, run_time=1.2),
        )
        # Silent dwell — let the viewer absorb the new form.
        self.wait(2.0)

        # Cleanup
        self.play(FadeOut(VGroup(title, eq2)), run_time=0.6)
