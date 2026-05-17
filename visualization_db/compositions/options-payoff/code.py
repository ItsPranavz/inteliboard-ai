from manim import *


class OptionsPayoff(Scene):
    """Iron-condor payoff — piecewise-linear, not a parabola.

    Demonstrates the right way to draw an options payoff:
    `axes.plot_line_graph(x_values, y_values)` on the strike points.
    The shape has flat floors, sloped wings, and a flat top — drawing
    it as a continuous curve is the canonical wrong-shape bug.
    """

    def construct(self):
        title = Text(
            "Iron-condor payoff at expiration",
            font_size=26,
            color=BLUE_C,
        ).to_edge(UP, buff=0.4)
        self.play(Write(title), run_time=1.0)

        axes = Axes(
            x_range=[80, 120, 5],
            y_range=[-12, 6, 2],
            x_length=9,
            y_length=4.5,
            axis_config={
                "include_numbers": True,
                "label_constructor": Text,
                "font_size": 16,
                "stroke_width": 2,
            },
        ).shift(DOWN * 0.2)
        x_label = Text("Stock price at expiration", font_size=18).next_to(
            axes.x_axis, DOWN, buff=0.3
        )
        y_label = (
            Text("Payoff ($)", font_size=18)
            .rotate(PI / 2)
            .next_to(axes.y_axis, LEFT, buff=0.3)
        )
        self.play(Create(axes), Write(x_label), Write(y_label), run_time=1.5)

        # Iron condor strike grid: long P 85, short P 95, short C 105, long C 115.
        # Net premium received: $2. Max profit = $2 between 95 and 105.
        # Max loss = -$8 (wing width 10 minus premium 2).
        strikes_x = [80, 85, 95, 105, 115, 120]
        payoff_y = [-8, -8, 2, 2, -8, -8]

        payoff = axes.plot_line_graph(
            x_values=strikes_x,
            y_values=payoff_y,
            line_color=BLUE_C,
            stroke_width=4,
            add_vertex_dots=True,
            vertex_dot_radius=0.06,
        )
        self.play(Create(payoff), run_time=2.5)

        # Reference line at zero payoff.
        zero = DashedLine(
            axes.c2p(80, 0), axes.c2p(120, 0),
            color=WHITE, stroke_width=1.5,
        )
        self.play(Create(zero), run_time=0.7)

        # Vertical strike lines + labels.
        strike_lines = VGroup()
        strike_labels = VGroup()
        for k in [85, 95, 105, 115]:
            vline = DashedLine(
                axes.c2p(k, -10), axes.c2p(k, 5),
                color=GRAY_B, stroke_width=2,
            )
            strike_lines.add(vline)
            lab = Text(f"K={k}", font_size=18, color=GRAY_B).next_to(
                axes.c2p(k, -10), DOWN, buff=0.15
            )
            strike_labels.add(lab)
        self.play(
            LaggedStart(*[Create(v) for v in strike_lines], lag_ratio=0.15),
            run_time=1.2,
        )
        self.play(LaggedStartMap(FadeIn, strike_labels), run_time=0.8)

        # Highlight the max-profit zone.
        max_profit_text = Text(
            "max profit = $2 (premium received)",
            font_size=18,
            color=GREEN_C,
        ).to_edge(DOWN, buff=0.4)
        self.play(
            Indicate(
                Line(axes.c2p(95, 2), axes.c2p(105, 2), color=GREEN_C, stroke_width=6),
                color=GREEN_C,
            ),
            FadeIn(max_profit_text),
            run_time=1.2,
        )
        self.wait(2.0)

        self.play(
            FadeOut(VGroup(
                title, axes, x_label, y_label, payoff, zero,
                strike_lines, strike_labels, max_profit_text,
            )),
            run_time=0.6,
        )
