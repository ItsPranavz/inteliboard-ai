from manim import *
import numpy as np


class ZoomIntoCurve(MovingCameraScene):
    """Zoom into a smooth curve until it looks like a line.

    Reveals local linearity — the visual intuition behind the derivative.
    Must inherit from MovingCameraScene (not Scene) so camera.frame is a
    mobject you can animate.
    """

    def construct(self):
        title = Text(
            "Zoom in: a smooth curve looks linear up close",
            font_size=26,
            color=BLUE_C,
        ).to_edge(UP, buff=0.4)
        self.play(Write(title), run_time=1.0)

        axes = Axes(
            x_range=[-3, 3, 1],
            y_range=[-1.5, 1.5, 0.5],
            x_length=9,
            y_length=4.5,
            axis_config={"include_numbers": True, "font_size": 18, "stroke_width": 2},
        ).shift(DOWN * 0.2)
        curve = axes.plot(
            lambda x: np.sin(x), color=BLUE_C, x_range=[-3, 3], stroke_width=4
        )
        self.play(Create(axes), run_time=1.2)
        self.play(Create(curve), run_time=1.5)

        # Point of interest at x₀ = 1.
        x0 = 1.0
        y0 = np.sin(x0)
        slope = np.cos(x0)  # derivative of sin at x₀
        dot = Dot(axes.c2p(x0, y0), color=YELLOW_D, radius=0.08)
        # Tangent line passing through (x₀, y₀) with slope cos(x₀).
        tangent = axes.plot(
            lambda x: slope * (x - x0) + y0,
            color=YELLOW_D,
            x_range=[x0 - 1.2, x0 + 1.2],
            stroke_width=3,
        )
        self.play(FadeIn(dot, scale=1.5), run_time=0.7)
        self.play(Create(tangent), run_time=1.2)
        self.wait(0.4)

        # Capture wide-view state so we can return to it.
        self.camera.frame.save_state()

        # THE REVEAL: zoom in until the curve and tangent overlap visually.
        zoom_caption = Text("zooming in…", font_size=22, color=YELLOW_D).to_corner(
            UR, buff=0.4
        )
        self.play(FadeIn(zoom_caption), run_time=0.4)
        self.play(
            self.camera.frame.animate.set(width=1.6).move_to(dot.get_center()),
            run_time=2.7,
        )
        # Dwell at full zoom — curve and tangent look the same here.
        self.wait(2.0)

        # Restore the wide view so the viewer sees the global structure again.
        self.play(FadeOut(zoom_caption), run_time=0.3)
        self.play(Restore(self.camera.frame), run_time=2.0)

        deriv_label = MathTex(
            r"\frac{d}{dx}\sin(x)\Big|_{x=1} = \cos(1)", color=YELLOW_D
        ).scale(0.6).next_to(dot, UR, buff=0.3)
        self.play(Write(deriv_label), run_time=1.2)
        self.wait(1.0)

        # Cleanup
        self.play(
            FadeOut(VGroup(title, axes, curve, tangent, dot, deriv_label)),
            run_time=0.7,
        )
