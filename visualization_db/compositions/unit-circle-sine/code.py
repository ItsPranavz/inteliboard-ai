from manim import *


class UnitCircleSine(Scene):
    """Rotating point on the unit circle traces a sine wave on adjacent axes.

    Classic 3b1b co-visualization: theta drives both the circle position and
    the sine plot, locked together with always_redraw / TracedPath.
    """

    def construct(self):
        title = Text("Sine = y-coordinate on the unit circle", font_size=30).to_edge(UP, buff=0.4)
        self.play(Write(title), run_time=1.0)

        # ----- LEFT: unit circle -----
        circle_center = LEFT * 3.6 + DOWN * 0.3
        radius = 1.3
        circle = Circle(radius=radius, color=BLUE_C, stroke_width=3).move_to(circle_center)
        cross_h = Line(circle_center + LEFT * radius, circle_center + RIGHT * radius,
                       stroke_width=1.0, color=GREY_B)
        cross_v = Line(circle_center + DOWN * radius, circle_center + UP * radius,
                       stroke_width=1.0, color=GREY_B)

        # ----- RIGHT: sine axes -----
        axes = Axes(
            x_range=[0, 2 * PI + 0.1, PI / 2],
            y_range=[-1.4, 1.4, 1],
            x_length=5.4,
            y_length=2.8,
            axis_config={"include_numbers": False, "stroke_width": 2},
            tips=False,
        ).move_to(RIGHT * 1.8 + DOWN * 0.3)
        axes_label_x = MathTex(r"\theta", font_size=24, color=GREY_B).next_to(axes.x_axis.get_end(), DOWN, buff=0.1)
        axes_label_y = MathTex(r"\sin \theta", font_size=24, color=YELLOW_D).next_to(axes.y_axis.get_end(), LEFT, buff=0.1)

        # ----- ValueTracker drives both sides -----
        theta = ValueTracker(0.0)

        moving_dot = always_redraw(
            lambda: Dot(
                circle_center + radius * np.array([np.cos(theta.get_value()), np.sin(theta.get_value()), 0]),
                color=YELLOW_D, radius=0.09,
            )
        )
        radius_line = always_redraw(
            lambda: Line(
                circle_center,
                circle_center + radius * np.array([np.cos(theta.get_value()), np.sin(theta.get_value()), 0]),
                color=BLUE_C, stroke_width=3,
            )
        )
        # Horizontal "height" line from the y-axis to the moving dot — visualizes sin θ.
        height_line = always_redraw(
            lambda: DashedLine(
                np.array([circle_center[0], circle_center[1] + radius * np.sin(theta.get_value()), 0]),
                circle_center + radius * np.array([np.cos(theta.get_value()), np.sin(theta.get_value()), 0]),
                color=YELLOW_D, stroke_width=2, dash_length=0.08,
            )
        )

        # The sine plot, drawn from 0 up to the current theta.
        sine_curve = always_redraw(
            lambda: axes.plot(
                lambda x: np.sin(x),
                x_range=[0, max(theta.get_value(), 0.001)],
                color=YELLOW_D,
                stroke_width=4,
            )
        )
        # Marker on the sine plot showing where we are right now.
        sine_dot = always_redraw(
            lambda: Dot(
                axes.c2p(theta.get_value(), np.sin(theta.get_value())),
                color=YELLOW_D, radius=0.08,
            )
        )
        # Connector between the unit-circle dot and the sine plot at the same θ.
        connector = always_redraw(
            lambda: DashedLine(
                circle_center + radius * np.array([np.cos(theta.get_value()), np.sin(theta.get_value()), 0]),
                axes.c2p(theta.get_value(), np.sin(theta.get_value())),
                color=GREY_B, stroke_width=1.5, dash_length=0.1,
            )
        )

        self.play(
            Create(circle), Create(axes),
            Create(cross_h), Create(cross_v),
            Write(axes_label_x), Write(axes_label_y),
            run_time=1.3,
        )
        self.add(moving_dot, radius_line, height_line, sine_curve, sine_dot, connector)
        self.play(theta.animate.set_value(2 * PI), run_time=6.0, rate_func=linear)
        self.wait(0.8)

        # Drop updaters before fading.
        for m in (moving_dot, radius_line, height_line, sine_curve, sine_dot, connector):
            m.clear_updaters()
        self.play(FadeOut(VGroup(
            title, circle, axes, cross_h, cross_v, axes_label_x, axes_label_y,
            moving_dot, radius_line, height_line, sine_curve, sine_dot, connector,
        )), run_time=0.7)
