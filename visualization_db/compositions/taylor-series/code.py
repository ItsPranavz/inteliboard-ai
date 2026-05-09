from manim import *


class TaylorSeries(Scene):
    """sin(x) approximated by Taylor polynomials of increasing degree."""

    def construct(self):
        title = Text("Taylor series: sin(x) approximations", font_size=30, color=BLUE_C).to_edge(UP, buff=0.4)
        self.play(Write(title), run_time=1.0)

        axes = Axes(
            x_range=[-PI - 0.5, PI + 0.5, PI / 2],
            y_range=[-1.6, 1.6, 1],
            x_length=8,
            y_length=4.0,
            axis_config={"include_numbers": False, "stroke_width": 2},
            tips=False,
        ).shift(DOWN * 0.3)

        sin_curve = axes.plot(np.sin, color=BLUE_C, x_range=[-PI, PI], stroke_width=4)
        sin_label = MathTex(r"\sin x", color=BLUE_C).scale(0.7).next_to(axes.c2p(PI, np.sin(PI)), UR, buff=0.05)

        # Three Taylor polynomials, increasing degree.
        t1 = axes.plot(lambda x: x, color=YELLOW_D, x_range=[-PI, PI], stroke_width=3)
        t3 = axes.plot(lambda x: x - x**3 / 6, color=GREEN_C, x_range=[-PI, PI], stroke_width=3)
        t5 = axes.plot(lambda x: x - x**3 / 6 + x**5 / 120, color=RED_C, x_range=[-PI, PI], stroke_width=3)

        eq_box_pos = LEFT * 4.3 + DOWN * 1.0
        t1_eq = MathTex(r"T_1 = x", color=YELLOW_D, font_size=28).move_to(eq_box_pos)
        t3_eq = MathTex(r"T_3 = x - \tfrac{x^3}{6}", color=GREEN_C, font_size=28).move_to(eq_box_pos)
        t5_eq = MathTex(r"T_5 = x - \tfrac{x^3}{6} + \tfrac{x^5}{120}", color=RED_C, font_size=28).move_to(eq_box_pos)

        self.play(Create(axes), run_time=1.0)
        self.play(Create(sin_curve), Write(sin_label), run_time=1.4)

        # Layer T_1: linear approximation, only matches near 0.
        self.play(Create(t1), Write(t1_eq), run_time=1.2)
        self.wait(0.5)

        # Layer T_3: matches further out.
        self.play(
            Create(t3),
            Transform(t1_eq, t3_eq),
            t1.animate.set_stroke(opacity=0.35),
            run_time=1.4,
        )
        self.wait(0.5)

        # Layer T_5: matches almost the full visible range.
        self.play(
            Create(t5),
            Transform(t1_eq, t5_eq),
            t3.animate.set_stroke(opacity=0.35),
            run_time=1.4,
        )
        self.play(Indicate(t5, color=RED_C, scale_factor=1.02), run_time=1.0)
        self.wait(1.0)
        self.play(FadeOut(VGroup(title, axes, sin_curve, sin_label, t1, t3, t5, t1_eq)), run_time=0.7)
