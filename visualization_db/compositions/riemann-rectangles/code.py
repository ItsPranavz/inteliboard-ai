from manim import *


class RiemannRectangles(Scene):
    """Area under x² approximated by Riemann sums; coarse → fine."""

    def construct(self):
        title = Text("Riemann sum: area under a curve", font_size=32, color=BLUE_C).to_edge(UP, buff=0.4)
        self.play(Write(title), run_time=1.0)

        axes = Axes(
            x_range=[0, 3, 1],
            y_range=[0, 9, 2],
            x_length=7.5,
            y_length=4.2,
            axis_config={"include_numbers": True, "font_size": 20, "stroke_width": 2},
        ).shift(DOWN * 0.3)
        curve = axes.plot(lambda x: x**2, color=BLUE_C, x_range=[0, 3], stroke_width=4)
        curve_label = MathTex(r"y = x^2", color=BLUE_C).scale(0.7).next_to(axes.c2p(2.7, 7.3), UR, buff=0.05)

        self.play(Create(axes), run_time=1.0)
        self.play(Create(curve), Write(curve_label), run_time=1.4)

        # Coarse approximation (n=4 rectangles).
        rects_coarse = axes.get_riemann_rectangles(
            curve, x_range=[0, 3], dx=0.75,
            color=GREEN_C, stroke_width=2, fill_opacity=0.5,
        )
        coarse_label = MathTex(r"n=4", color=GREEN_C).scale(0.7).to_edge(DOWN, buff=0.4).shift(LEFT * 2)

        self.play(LaggedStart(*[FadeIn(r) for r in rects_coarse], lag_ratio=0.1), Write(coarse_label), run_time=1.6)
        self.wait(0.8)

        # Transition: ReplacementTransform from coarse to fine.
        rects_fine = axes.get_riemann_rectangles(
            curve, x_range=[0, 3], dx=0.15,
            color=YELLOW_D, stroke_width=1, fill_opacity=0.5,
        )
        fine_label = MathTex(r"n=20 \rightarrow \int_0^3 x^2\,dx = 9", color=YELLOW_D).scale(0.7).to_edge(DOWN, buff=0.4)

        self.play(
            ReplacementTransform(rects_coarse, rects_fine),
            ReplacementTransform(coarse_label, fine_label),
            run_time=1.8,
        )
        self.play(Indicate(fine_label, scale_factor=1.05, color=YELLOW_D), run_time=1.0)
        self.wait(0.8)
        self.play(FadeOut(VGroup(title, axes, curve, curve_label, rects_fine, fine_label)), run_time=0.7)
