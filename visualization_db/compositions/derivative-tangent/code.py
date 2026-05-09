from manim import *


class DerivativeTangent(Scene):
    """Tangent line riding a parabola — derivative as instantaneous slope."""

    def construct(self):
        title = Text("Derivative = slope of the tangent", font_size=32, color=BLUE_C).to_edge(UP, buff=0.4)
        self.play(Write(title), run_time=1.0)

        axes = Axes(
            x_range=[-2, 4, 1],
            y_range=[-1, 4, 1],
            x_length=8,
            y_length=4.4,
            axis_config={"include_numbers": True, "font_size": 20, "stroke_width": 2},
        ).shift(DOWN * 0.4)
        parabola = axes.plot(lambda x: 0.5 * x**2, color=BLUE_C, x_range=[-1.8, 3.6])
        parabola_label = MathTex(r"f(x) = \tfrac{1}{2} x^2", color=BLUE_C).scale(0.7)
        parabola_label.next_to(axes.c2p(3.5, 0.5 * 3.5**2), UR, buff=0.1)

        self.play(Create(axes), run_time=1.0)
        self.play(Create(parabola), Write(parabola_label), run_time=1.4)

        # ValueTracker drives x; tangent + slope readout follow.
        x_tracker = ValueTracker(1.0)

        dot = always_redraw(
            lambda: Dot(
                axes.c2p(x_tracker.get_value(), 0.5 * x_tracker.get_value() ** 2),
                color=YELLOW_D, radius=0.1,
            )
        )

        def make_tangent():
            # f'(x) = x for f = x^2/2.
            x = x_tracker.get_value()
            y = 0.5 * x * x
            slope = x
            x_a, x_b = x - 1.4, x + 1.4
            return Line(
                axes.c2p(x_a, y + slope * (x_a - x)),
                axes.c2p(x_b, y + slope * (x_b - x)),
                color=GREEN_C, stroke_width=4,
            )

        tangent = always_redraw(make_tangent)

        # Slope readout — STATIC MathTex + DecimalNumber driven by tracker.
        # NEVER recreate MathTex inside an updater (LaTeX subprocess per frame).
        slope_label = MathTex(r"f'(x) = ", color=GREEN_C).scale(0.7)
        slope_value = DecimalNumber(
            x_tracker.get_value(),
            num_decimal_places=2,
            color=GREEN_C,
        ).scale(0.7)
        slope_value.add_updater(lambda d: d.set_value(x_tracker.get_value()))
        slope_group = VGroup(slope_label, slope_value).arrange(RIGHT, buff=0.15).to_corner(UR, buff=0.4)

        self.add(dot, tangent, slope_group)
        self.play(Write(slope_group), run_time=0.6)
        self.play(x_tracker.animate.set_value(2.5), run_time=4.0, rate_func=smooth)
        self.wait(0.8)

        slope_value.clear_updaters()
        self.play(FadeOut(VGroup(title, axes, parabola, parabola_label, dot, tangent, slope_group)), run_time=0.7)
