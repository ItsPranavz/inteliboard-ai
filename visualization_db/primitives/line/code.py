from manim import *


class LineDemo(Scene):
    def construct(self):
        title = Text("Line — connectors, axes, dividers, dashed forms", font_size=30).to_edge(UP, buff=0.6)
        self.play(Write(title), run_time=1.0)

        solid = Line(LEFT * 1.5, RIGHT * 1.5, color=BLUE_C, stroke_width=4)
        dashed = DashedLine(LEFT * 1.5, RIGHT * 1.5, color=YELLOW_D, stroke_width=4, dash_length=0.18)
        # A diagonal "secant" line connecting two dots.
        a = Dot([-1.5, -0.8, 0], color=GREEN_C, radius=0.08)
        b = Dot([1.5, 0.8, 0], color=GREEN_C, radius=0.08)
        secant = Line(a.get_center(), b.get_center(), color=GREEN_C, stroke_width=3)
        secant_grp = VGroup(a, b, secant)

        VGroup(solid, dashed, secant_grp).arrange(DOWN, buff=0.5).shift(DOWN * 0.3)

        l_solid = Text("Line", font_size=22, color=BLUE_C).next_to(solid, RIGHT, buff=0.3)
        l_dashed = Text("DashedLine", font_size=22, color=YELLOW_D).next_to(dashed, RIGHT, buff=0.3)
        l_secant = Text("between two Dots", font_size=22, color=GREEN_C).next_to(secant_grp, RIGHT, buff=0.3)

        self.play(Create(solid), Write(l_solid), run_time=0.9)
        self.play(Create(dashed), Write(l_dashed), run_time=0.9)
        self.play(FadeIn(a), FadeIn(b), run_time=0.5)
        self.play(Create(secant), Write(l_secant), run_time=0.9)
        self.wait(1.5)
        self.play(FadeOut(VGroup(title, solid, dashed, secant_grp, l_solid, l_dashed, l_secant)), run_time=0.7)
