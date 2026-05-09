from manim import *


class NumberLinePrimitive(Scene):
    def construct(self):
        title = Text("NumberLine + moving Dot", font_size=36).to_edge(UP, buff=0.6)
        nl = NumberLine(
            x_range=[-4, 4, 1],
            length=10,
            include_numbers=True,
            font_size=24,
        )
        marker = Dot(nl.n2p(-3), color=YELLOW_D, radius=0.12)
        label = always_redraw(
            lambda: DecimalNumber(nl.p2n(marker.get_center()), num_decimal_places=1, color=YELLOW_D)
            .scale(0.7)
            .next_to(marker, UP, buff=0.2)
        )

        self.play(Create(nl), run_time=1.2)
        self.play(FadeIn(marker), run_time=0.4)
        self.add(label)
        self.play(marker.animate.move_to(nl.n2p(2.5)), run_time=2.5, rate_func=smooth)
        self.wait(1.5)
        self.play(FadeOut(VGroup(title, nl, marker, label)), run_time=0.8)
