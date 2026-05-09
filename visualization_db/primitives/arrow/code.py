from manim import *


class ArrowDemo(Scene):
    def construct(self):
        title = Text("Arrow — directed flow, causality, transformations", font_size=30).to_edge(UP, buff=0.6)
        self.play(Write(title), run_time=1.0)

        # Standard arrow.
        a1 = Arrow(LEFT * 1.5, RIGHT * 1.5, color=BLUE_C, buff=0, stroke_width=5)
        # Bidirectional.
        a2 = DoubleArrow(LEFT * 1.5, RIGHT * 1.5, color=YELLOW_D, buff=0, stroke_width=5)
        # Curved (CurvedArrow with explicit angle).
        a3 = CurvedArrow(LEFT * 1.5, RIGHT * 1.5, color=GREEN_C, angle=-PI / 3, stroke_width=4)

        VGroup(a1, a2, a3).arrange(DOWN, buff=0.55).shift(DOWN * 0.3)

        l1 = Text("Arrow", font_size=22, color=BLUE_C).next_to(a1, RIGHT, buff=0.3)
        l2 = Text("DoubleArrow (relation)", font_size=22, color=YELLOW_D).next_to(a2, RIGHT, buff=0.3)
        l3 = Text("CurvedArrow (transition)", font_size=22, color=GREEN_C).next_to(a3, RIGHT, buff=0.3)

        self.play(GrowArrow(a1), Write(l1), run_time=0.9)
        self.play(GrowFromCenter(a2), Write(l2), run_time=0.9)
        self.play(Create(a3), Write(l3), run_time=1.1)
        self.wait(1.5)
        self.play(FadeOut(VGroup(title, a1, a2, a3, l1, l2, l3)), run_time=0.7)
