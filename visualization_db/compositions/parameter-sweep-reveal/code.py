from manim import *


class ParameterSweepReveal(Scene):
    """y = a x² as a slides through -1, 0, +1.

    A single ValueTracker drives both the curve and the slider readout.
    The reveal moment is when a passes through zero — the parabola
    flattens to a line, the only value of a where y=ax² is degenerate.
    """

    def construct(self):
        title = Text(
            "y = a x²  —  watch the family change",
            font_size=26,
            color=BLUE_C,
        ).to_edge(UP, buff=0.4)
        self.play(Write(title), run_time=1.0)

        axes = Axes(
            x_range=[-3, 3, 1],
            y_range=[-3, 3, 1],
            x_length=7,
            y_length=4.2,
            axis_config={"include_numbers": True, "font_size": 18, "stroke_width": 2},
        ).shift(UP * 0.2)

        # The single source of truth for the parameter.
        a = ValueTracker(-1.0)

        # Live-updating curve.
        curve = always_redraw(
            lambda: axes.plot(
                lambda x: a.get_value() * x**2,
                color=BLUE_C,
                x_range=[-2.5, 2.5],
                stroke_width=4,
            )
        )
        # Live-updating equation in top-left corner.
        eq_label = always_redraw(
            lambda: MathTex(
                rf"y = {a.get_value():+.2f}\,x^2",
                font_size=36,
                color=BLUE_C,
            ).to_corner(UL, buff=0.5).shift(DOWN * 0.6)
        )

        self.play(Create(axes), run_time=1.2)
        self.add(curve, eq_label)
        self.wait(0.4)

        # Slider for the parameter, below the axes.
        slider = NumberLine(
            x_range=[-1, 1, 0.5],
            length=5,
            include_numbers=True,
            font_size=20,
        ).to_edge(DOWN, buff=0.6)
        slider_dot = always_redraw(
            lambda: Dot(slider.n2p(a.get_value()), color=YELLOW_D, radius=0.1)
        )
        a_readout = always_redraw(
            lambda: DecimalNumber(
                a.get_value(),
                num_decimal_places=2,
                font_size=30,
                color=YELLOW_D,
            ).next_to(slider_dot, UP, buff=0.15)
        )
        slider_label = MathTex("a =", font_size=30).next_to(slider, LEFT, buff=0.3)
        self.play(Create(slider), Write(slider_label), run_time=1.0)
        self.add(slider_dot, a_readout)
        self.wait(0.4)

        # First sweep: -1 to 0 (parabola opens down → flattens to a line).
        self.play(a.animate.set_value(0.0), run_time=2.5)
        # Reveal moment: the degenerate a=0 case.
        self.play(Indicate(curve, color=YELLOW_D, scale_factor=1.05), run_time=1.0)
        self.wait(0.6)

        # Second sweep: 0 to +1 (line flexes back into an upward parabola).
        self.play(a.animate.set_value(1.0), run_time=2.5)
        self.wait(2.0)  # dwell

        # IMPORTANT: clear updaters before any cleanup or the lambdas keep
        # recreating mobjects every frame.
        curve.clear_updaters()
        eq_label.clear_updaters()
        slider_dot.clear_updaters()
        a_readout.clear_updaters()

        self.play(
            FadeOut(VGroup(title, axes, curve, eq_label, slider, slider_label,
                           slider_dot, a_readout)),
            run_time=0.7,
        )
