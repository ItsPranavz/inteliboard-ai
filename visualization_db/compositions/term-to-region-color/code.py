from manim import *


class TermToRegionColor(Scene):
    """∫₀¹ x² dx = 1/3 with color-coded term ↔ region correspondence.

    The "x²" term and the curve share YELLOW_D. The "1/3" result and the
    shaded area share GREEN_C. Indicate pings tie algebra to geometry.
    """

    def construct(self):
        title = Text(
            "Each color = a term and its picture",
            font_size=26,
            color=BLUE_C,
        ).to_edge(UP, buff=0.4)
        self.play(Write(title), run_time=1.0)

        # ---- Plot on the RIGHT ----
        axes = Axes(
            x_range=[0, 1.2, 0.25],
            y_range=[0, 1.2, 0.25],
            x_length=5,
            y_length=4,
            axis_config={
                "include_numbers": True, "font_size": 18, "stroke_width": 2,
            },
        )
        curve = axes.plot(
            lambda x: x**2, color=YELLOW_D, x_range=[0, 1.0], stroke_width=5
        )
        area = axes.get_area(
            curve, x_range=[0, 1.0], color=GREEN_C, opacity=0.55,
        )
        plot_group = VGroup(axes, curve, area).to_edge(RIGHT, buff=0.6).shift(DOWN * 0.2)

        # ---- Equation on the LEFT ----
        eq = MathTex(
            r"\int_0^1",
            "x^2",
            r"\,dx",
            "=",
            r"\tfrac{1}{3}",
            font_size=52,
        ).to_edge(LEFT, buff=0.8).shift(DOWN * 0.2)
        eq[1].set_color(YELLOW_D)
        eq[4].set_color(GREEN_C)

        # Reveal: write equation + axes + curve in parallel.
        self.play(
            Write(eq), Create(axes), run_time=1.6,
        )
        self.play(Create(curve), run_time=1.4)
        self.wait(0.4)

        # First correspondence: x² term ↔ the YELLOW curve.
        self.play(
            Indicate(eq[1], color=YELLOW_D, scale_factor=1.3),
            Indicate(curve, color=YELLOW_D, scale_factor=1.05),
            run_time=1.2,
        )
        self.wait(0.3)

        # Reveal the area.
        self.play(FadeIn(area), run_time=1.0)
        self.wait(0.3)

        # Second correspondence: 1/3 result ↔ the GREEN area.
        self.play(
            Indicate(eq[4], color=GREEN_C, scale_factor=1.3),
            Indicate(area, color=GREEN_C, scale_factor=1.05),
            run_time=1.2,
        )
        self.wait(2.0)  # dwell — viewer absorbs the linkage

        # Cleanup
        self.play(
            FadeOut(VGroup(title, eq, axes, curve, area)),
            run_time=0.6,
        )
