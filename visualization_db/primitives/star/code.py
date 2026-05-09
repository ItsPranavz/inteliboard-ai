from manim import *


class StarDemo(Scene):
    def construct(self):
        title = Text("Star — accents, ratings, focal markers", font_size=30).to_edge(UP, buff=0.6)
        self.play(Write(title), run_time=1.0)

        s5 = Star(n=5, outer_radius=1.0, color=YELLOW_D, fill_opacity=0.7, stroke_width=2)
        s6 = Star(n=6, outer_radius=1.0, color=BLUE_C, fill_opacity=0.4, stroke_width=2)
        s8 = Star(n=8, outer_radius=1.0, color=GREEN_C, fill_opacity=0.4, stroke_width=2)

        VGroup(s5, s6, s8).arrange(RIGHT, buff=1.2).shift(DOWN * 0.2)

        l5 = Text("n=5", font_size=22, color=YELLOW_D).next_to(s5, DOWN, buff=0.3)
        l6 = Text("n=6", font_size=22, color=BLUE_C).next_to(s6, DOWN, buff=0.3)
        l8 = Text("n=8", font_size=22, color=GREEN_C).next_to(s8, DOWN, buff=0.3)

        self.play(LaggedStart(SpinInFromNothing(s5), SpinInFromNothing(s6), SpinInFromNothing(s8), lag_ratio=0.25), run_time=1.6)
        self.play(LaggedStart(Write(l5), Write(l6), Write(l8), lag_ratio=0.2), run_time=1.0)
        # Highlight the 5-pointed one with Indicate (3b1b emphasis idiom).
        self.play(Indicate(s5, scale_factor=1.3, color=YELLOW_D), run_time=1.0)
        self.wait(1.2)
        self.play(FadeOut(VGroup(title, s5, s6, s8, l5, l6, l8)), run_time=0.7)
