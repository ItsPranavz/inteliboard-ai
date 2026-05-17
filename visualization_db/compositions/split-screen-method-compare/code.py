from manim import *


class SplitScreenMethodCompare(Scene):
    """Two methods to integrate (x+1)² — expand vs substitute — both arrive
    at the same answer. The split-screen makes the equivalence visible."""

    def construct(self):
        title = Text(
            "Two roads, same destination",
            font_size=26,
            color=BLUE_C,
        ).to_edge(UP, buff=0.4)
        self.play(Write(title), run_time=1.0)

        # Center divider.
        divider = Line(UP * 2.6, DOWN * 2.6, color=GRAY_C, stroke_width=2)
        self.play(Create(divider), run_time=0.7)

        # Method headers.
        left_title = Text(
            "Method A — Expand",
            font_size=22,
            color=BLUE_C,
        ).to_edge(LEFT, buff=0.5).shift(UP * 2.0)
        right_title = Text(
            "Method B — Substitute",
            font_size=22,
            color=GREEN_C,
        ).to_edge(RIGHT, buff=0.5).shift(UP * 2.0)
        self.play(Write(left_title), Write(right_title), run_time=0.9)

        # Three steps per method, kept to similar visual weight.
        left_steps = VGroup(
            MathTex(r"\int (x+1)^2\, dx"),
            MathTex(r"= \int (x^2 + 2x + 1)\, dx"),
            MathTex(r"= \tfrac{x^3}{3} + x^2 + x + C"),
        ).arrange(DOWN, buff=0.4, aligned_edge=LEFT).to_edge(LEFT, buff=0.6).shift(DOWN * 0.4)

        right_steps = VGroup(
            MathTex(r"u = x + 1,\; du = dx"),
            MathTex(r"\int (x+1)^2\, dx = \int u^2\, du"),
            MathTex(r"= \tfrac{(x+1)^3}{3} + C"),
        ).arrange(DOWN, buff=0.4, aligned_edge=LEFT).to_edge(RIGHT, buff=0.6).shift(DOWN * 0.4)

        # Reveal step by step in parallel.
        for L, R in zip(left_steps, right_steps):
            self.play(Write(L), Write(R), run_time=1.0)
            self.wait(0.2)

        # Both reach the same answer (just written differently — expand
        # (x+1)³/3 and you get x³/3 + x² + x + 1/3, which equals the LEFT
        # final up to the constant). Highlight the equivalence.
        self.play(
            Indicate(left_steps[-1], color=YELLOW_D, scale_factor=1.12),
            Indicate(right_steps[-1], color=YELLOW_D, scale_factor=1.12),
            run_time=1.4,
        )
        equiv = MathTex(
            r"\equiv",
            font_size=44,
            color=YELLOW_D,
        ).move_to(
            (left_steps[-1].get_right() + right_steps[-1].get_left()) / 2
        )
        self.play(Write(equiv), run_time=0.6)
        self.wait(2.0)  # dwell

        # Cleanup
        self.play(
            FadeOut(VGroup(
                title, divider, left_title, right_title,
                left_steps, right_steps, equiv,
            )),
            run_time=0.7,
        )
