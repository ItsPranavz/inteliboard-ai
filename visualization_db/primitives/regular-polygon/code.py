from manim import *


class RegularPolygonDemo(Scene):
    def construct(self):
        title = Text("RegularPolygon — symmetric n-sided shapes", font_size=30).to_edge(UP, buff=0.6)
        self.play(Write(title), run_time=1.0)

        # n=5 (pentagon), n=6 (hexagon), n=12 (approaches circle).
        p5 = RegularPolygon(n=5, color=BLUE_C, fill_opacity=0.3, stroke_width=3).scale(0.9)
        p6 = RegularPolygon(n=6, color=YELLOW_D, fill_opacity=0.3, stroke_width=3).scale(0.9)
        p12 = RegularPolygon(n=12, color=GREEN_C, fill_opacity=0.3, stroke_width=3).scale(0.9)

        VGroup(p5, p6, p12).arrange(RIGHT, buff=1.0).shift(DOWN * 0.2)

        l5 = Text("n=5 pentagon", font_size=22, color=BLUE_C).next_to(p5, DOWN, buff=0.3)
        l6 = Text("n=6 hexagon", font_size=22, color=YELLOW_D).next_to(p6, DOWN, buff=0.3)
        l12 = Text("n=12 → circle", font_size=22, color=GREEN_C).next_to(p12, DOWN, buff=0.3)

        self.play(LaggedStart(Create(p5), Create(p6), Create(p12), lag_ratio=0.25), run_time=1.6)
        self.play(LaggedStart(Write(l5), Write(l6), Write(l12), lag_ratio=0.2), run_time=1.0)
        # 3b1b idiom: rotate to show symmetry.
        self.play(p6.animate.rotate(PI / 6), run_time=1.0)
        self.wait(1.4)
        self.play(FadeOut(VGroup(title, p5, p6, p12, l5, l6, l12)), run_time=0.7)
