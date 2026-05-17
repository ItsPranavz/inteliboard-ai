from manim import *
import numpy as np


class LayerByLayerFourier(Scene):
    """Approximate a square wave by adding sin terms one at a time."""

    def construct(self):
        title = Text(
            "Square wave as a sum of sines",
            font_size=26,
            color=BLUE_C,
        ).to_edge(UP, buff=0.4)
        self.play(Write(title), run_time=1.0)

        axes = Axes(
            x_range=[-PI, PI, PI / 2],
            y_range=[-1.7, 1.7, 0.5],
            x_length=8.5,
            y_length=4.0,
            axis_config={"font_size": 18, "stroke_width": 2},
        ).shift(DOWN * 0.2)
        self.play(Create(axes), run_time=1.2)

        # Target: the square wave (faint, dotted-ish).
        target_up = axes.plot(
            lambda x: 1.0,
            color=GRAY_B,
            x_range=[0.05, PI - 0.05],
            stroke_width=2,
        )
        target_down = axes.plot(
            lambda x: -1.0,
            color=GRAY_B,
            x_range=[-PI + 0.05, -0.05],
            stroke_width=2,
        )
        target = VGroup(target_up, target_down).set_opacity(0.45)
        self.play(Create(target), run_time=1.0)

        # Partial-sum factory.
        def partial(n_terms):
            def f(x):
                return sum(
                    (4 / PI) * np.sin((2 * k + 1) * x) / (2 * k + 1)
                    for k in range(n_terms)
                )
            return f

        # Start with the first harmonic.
        current = axes.plot(
            partial(1), color=BLUE_C, x_range=[-PI, PI], stroke_width=4
        )
        legend = MathTex(
            r"\tfrac{4}{\pi}\sin(x)",
            font_size=28,
            color=BLUE_C,
        ).to_corner(UR, buff=0.5)
        self.play(Create(current), Write(legend), run_time=1.4)
        self.wait(0.5)

        # Add each odd harmonic in succession, morphing the curve.
        descriptions = [
            r"+\tfrac{4}{3\pi}\sin(3x)",
            r"+\tfrac{4}{5\pi}\sin(5x)",
            r"+\tfrac{4}{7\pi}\sin(7x)",
        ]
        legend_lines = [legend]
        for i, desc in enumerate(descriptions, start=2):
            new_curve = axes.plot(
                partial(i), color=BLUE_C, x_range=[-PI, PI], stroke_width=4
            )
            new_legend_line = MathTex(
                desc,
                font_size=28,
                color=BLUE_C,
            ).next_to(legend_lines[-1], DOWN, buff=0.15, aligned_edge=LEFT)
            self.play(
                ReplacementTransform(current, new_curve),
                Write(new_legend_line),
                run_time=1.5,
            )
            current = new_curve
            legend_lines.append(new_legend_line)
            self.wait(0.2)

        # Hero indication on the final approximation.
        self.play(Indicate(current, color=YELLOW_D, scale_factor=1.04), run_time=1.0)
        self.wait(2.0)  # dwell

        # Cleanup
        legend_grp = VGroup(*legend_lines)
        self.play(
            FadeOut(VGroup(title, axes, target, current, legend_grp)),
            run_time=0.7,
        )
