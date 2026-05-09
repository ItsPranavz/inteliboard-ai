from manim import *


class LaggedStartAnimation(Scene):
    def construct(self):
        title = Text("LaggedStart — staggered reveal", font_size=32).to_edge(UP, buff=0.5)
        dots = VGroup(*[
            Dot(radius=0.2, color=color)
            for color in [BLUE_C, YELLOW_D, GREEN_C, RED_C, PURPLE_C]
        ]).arrange(RIGHT, buff=0.6)
        labels = VGroup(*[
            Text(c, font_size=22).next_to(d, DOWN, buff=0.2)
            for d, c in zip(dots, ["1", "2", "3", "4", "5"])
        ])

        self.play(Write(title), run_time=0.8)
        self.play(LaggedStart(*[GrowFromCenter(d) for d in dots], lag_ratio=0.3), run_time=2.2)
        self.play(LaggedStart(*[Write(l) for l in labels], lag_ratio=0.2), run_time=1.8)
        self.wait(1.4)
        self.play(FadeOut(VGroup(title, dots, labels)), run_time=0.8)
