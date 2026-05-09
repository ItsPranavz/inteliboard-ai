from manim import *


class VectorDemo(Scene):
    def construct(self):
        title = Text("Vector — origin-anchored arrow on a coordinate plane", font_size=30).to_edge(UP, buff=0.6)
        self.play(Write(title), run_time=1.0)

        # Build a small NumberPlane so the vectors have a coordinate context.
        plane = NumberPlane(
            x_range=[-3.5, 3.5, 1],
            y_range=[-2.5, 2.5, 1],
            x_length=7,
            y_length=5,
            background_line_style={"stroke_color": BLUE_E, "stroke_width": 1, "stroke_opacity": 0.4},
        ).shift(DOWN * 0.3)

        v1 = Vector([2, 1.5], color=BLUE_C).shift(plane.get_center())
        v2 = Vector([-1.5, 1.0], color=YELLOW_D).shift(plane.get_center())
        v3 = Vector([1.0, -1.6], color=GREEN_C).shift(plane.get_center())

        l1 = MathTex(r"\vec{a} = (2,\,1.5)", color=BLUE_C).scale(0.6).next_to(v1.get_end(), UR, buff=0.05)
        l2 = MathTex(r"\vec{b} = (-1.5,\,1)", color=YELLOW_D).scale(0.6).next_to(v2.get_end(), UL, buff=0.05)
        l3 = MathTex(r"\vec{c} = (1,\,-1.6)", color=GREEN_C).scale(0.6).next_to(v3.get_end(), DR, buff=0.05)

        self.play(Create(plane), run_time=1.0)
        self.play(LaggedStart(GrowArrow(v1), GrowArrow(v2), GrowArrow(v3), lag_ratio=0.25), run_time=1.6)
        self.play(LaggedStart(Write(l1), Write(l2), Write(l3), lag_ratio=0.2), run_time=1.2)
        self.wait(1.5)
        self.play(FadeOut(VGroup(title, plane, v1, v2, v3, l1, l2, l3)), run_time=0.7)
