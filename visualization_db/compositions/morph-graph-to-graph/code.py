from manim import *


class MorphGraphToGraph(Scene):
    """y = x²  →  y = (x-1)²  by morphing the curve, not re-drawing it.

    The transformation is the explanation: viewer sees the parabola slide
    right by 1 while the equation morphs in parallel.
    """

    def construct(self):
        title = Text(
            "A horizontal shift, made visible",
            font_size=26,
            color=BLUE_C,
        ).to_edge(UP, buff=0.4)
        self.play(Write(title), run_time=1.0)

        axes = Axes(
            x_range=[-3, 4, 1],
            y_range=[-1, 6, 1],
            x_length=7,
            y_length=4.2,
            axis_config={"include_numbers": True, "font_size": 18, "stroke_width": 2},
        ).shift(DOWN * 0.1)
        self.play(Create(axes), run_time=1.2)

        old_curve = axes.plot(
            lambda x: x**2, color=BLUE_C, x_range=[-2.4, 2.4], stroke_width=4
        )
        old_eq = MathTex(
            "y", "=", "x^2",
            font_size=48,
        ).to_edge(DOWN, buff=0.8)
        old_eq[2].set_color(BLUE_C)

        old_vertex = Dot(axes.c2p(0, 0), color=YELLOW_D, radius=0.08)

        self.play(Create(old_curve), Write(old_eq), run_time=1.6)
        self.play(FadeIn(old_vertex, scale=1.5), run_time=0.5)
        self.wait(0.6)

        # The new curve and its equation.
        new_curve = axes.plot(
            lambda x: (x - 1) ** 2,
            color=BLUE_C,
            x_range=[-1.4, 3.4],
            stroke_width=4,
        )
        new_eq = MathTex(
            "y", "=", "(x-1)^2",
            font_size=48,
        ).to_edge(DOWN, buff=0.8)
        new_eq[2].set_color(BLUE_C)

        # THE REVEAL: curve and equation morph in parallel.
        self.play(
            ReplacementTransform(old_curve, new_curve),
            TransformMatchingTex(old_eq, new_eq),
            old_vertex.animate.move_to(axes.c2p(1, 0)),
            run_time=2.6,
        )
        # Indicate the new vertex and the (x-1) that drove the shift.
        self.play(
            Indicate(old_vertex, color=YELLOW_D, scale_factor=1.6),
            Indicate(new_eq[2], color=YELLOW_D, scale_factor=1.15),
            run_time=1.2,
        )
        self.wait(2.0)  # dwell

        # Cleanup
        self.play(
            FadeOut(VGroup(title, axes, new_curve, new_eq, old_vertex)),
            run_time=0.7,
        )
