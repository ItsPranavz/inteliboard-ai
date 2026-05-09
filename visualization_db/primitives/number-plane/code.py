from manim import *


class NumberPlanePrimitive(Scene):
    def construct(self):
        title = Text("NumberPlane (coord grid)", font_size=36).to_edge(UP, buff=0.5)
        plane = NumberPlane(
            x_range=[-5, 5, 1],
            y_range=[-3, 3, 1],
            background_line_style={"stroke_color": BLUE_E, "stroke_width": 1},
        )
        i_hat = Arrow(plane.c2p(0, 0), plane.c2p(1, 0), color=GREEN_C, buff=0)
        j_hat = Arrow(plane.c2p(0, 0), plane.c2p(0, 1), color=RED_C, buff=0)
        i_label = MathTex(r"\hat{i}", color=GREEN_C).next_to(i_hat, DOWN, buff=0.1)
        j_label = MathTex(r"\hat{j}", color=RED_C).next_to(j_hat, LEFT, buff=0.1)

        self.play(Write(title), run_time=0.8)
        self.play(Create(plane), run_time=1.6)
        self.play(GrowArrow(i_hat), GrowArrow(j_hat), Write(i_label), Write(j_label), run_time=1.4)
        self.wait(2.0)
        self.play(FadeOut(VGroup(title, plane, i_hat, j_hat, i_label, j_label)), run_time=0.8)
