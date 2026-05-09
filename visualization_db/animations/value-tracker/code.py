from manim import *


class ValueTrackerAnimation(Scene):
    def construct(self):
        title = Text("ValueTracker + always_redraw", font_size=32).to_edge(UP, buff=0.5)
        tracker = ValueTracker(0)
        label = always_redraw(
            lambda: DecimalNumber(tracker.get_value(), num_decimal_places=1, color=BLUE_C)
            .scale(2.0)
        )
        nl = NumberLine(x_range=[0, 10, 1], length=8, include_numbers=True, font_size=20).to_edge(DOWN, buff=1.0)
        marker = always_redraw(
            lambda: Triangle(color=YELLOW_D, fill_opacity=1)
            .scale(0.18)
            .next_to(nl.n2p(tracker.get_value()), UP, buff=0.05)
        )

        self.play(Write(title), Create(nl), run_time=1.0)
        self.add(label, marker)
        self.play(tracker.animate.set_value(7.5), run_time=3.5, rate_func=smooth)
        self.wait(1.2)
        self.play(FadeOut(VGroup(title, nl, label, marker)), run_time=0.8)
