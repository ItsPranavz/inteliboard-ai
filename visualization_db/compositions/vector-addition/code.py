from manim import *


class VectorAddition(Scene):
    """Tip-to-tail vector addition with parallelogram completion."""

    def construct(self):
        title = Text("Vector addition: tip-to-tail", font_size=30, color=BLUE_C).to_edge(UP, buff=0.4)
        self.play(Write(title), run_time=1.0)

        plane = NumberPlane(
            x_range=[-1, 5, 1], y_range=[-1, 4, 1],
            x_length=7, y_length=5,
            background_line_style={"stroke_color": BLUE_E, "stroke_width": 1, "stroke_opacity": 0.5},
        ).shift(DOWN * 0.2 + LEFT * 0.5)

        a_end = plane.c2p(2, 1)
        b_end_at_origin = plane.c2p(1, 2)
        b_end_shifted = plane.c2p(3, 3)   # b shifted to start at a's tip
        c_end = plane.c2p(3, 3)            # a + b

        a_arrow = Arrow(plane.c2p(0, 0), a_end, color=BLUE_C, buff=0, stroke_width=5, max_tip_length_to_length_ratio=0.25)
        b_arrow_orig = Arrow(plane.c2p(0, 0), b_end_at_origin, color=GREEN_C, buff=0, stroke_width=5, max_tip_length_to_length_ratio=0.25)
        a_label = MathTex(r"\vec{a}", color=BLUE_C).scale(0.8).next_to(a_arrow.get_center(), DOWN, buff=0.15)
        b_label = MathTex(r"\vec{b}", color=GREEN_C).scale(0.8).next_to(b_arrow_orig.get_center(), LEFT, buff=0.15)

        self.play(Create(plane), run_time=1.0)
        self.play(GrowArrow(a_arrow), Write(a_label), run_time=0.9)
        self.play(GrowArrow(b_arrow_orig), Write(b_label), run_time=0.9)
        self.wait(0.4)

        # Move b to start at a's tip (tip-to-tail).
        b_arrow_shifted = Arrow(a_end, b_end_shifted, color=GREEN_C, buff=0, stroke_width=5, max_tip_length_to_length_ratio=0.25)
        new_b_label = MathTex(r"\vec{b}", color=GREEN_C).scale(0.8).next_to(b_arrow_shifted.get_center(), UP, buff=0.15)
        self.play(
            Transform(b_arrow_orig, b_arrow_shifted),
            Transform(b_label, new_b_label),
            run_time=1.2,
        )

        # Reveal the resultant c = a + b.
        c_arrow = Arrow(plane.c2p(0, 0), c_end, color=YELLOW_D, buff=0, stroke_width=6, max_tip_length_to_length_ratio=0.22)
        c_label = MathTex(r"\vec{a} + \vec{b}", color=YELLOW_D).scale(0.8).next_to(c_arrow.get_end(), UR, buff=0.1)
        self.play(GrowArrow(c_arrow), Write(c_label), run_time=1.2)

        # Optional parallelogram completion (dashed) to show the alternative geometric view.
        dash_b = DashedLine(plane.c2p(0, 0), b_end_at_origin, color=GREEN_C, stroke_width=2, stroke_opacity=0.5, dash_length=0.1)
        dash_b2 = DashedLine(a_end, c_end, color=BLUE_C, stroke_width=2, stroke_opacity=0.5, dash_length=0.1)
        dash_a = DashedLine(b_end_at_origin, c_end, color=BLUE_C, stroke_width=2, stroke_opacity=0.5, dash_length=0.1)
        # (dash_b duplicates b_arrow_orig since we transformed away its position)
        self.play(Create(dash_b), Create(dash_b2), Create(dash_a), run_time=1.0)
        self.play(Indicate(c_arrow, color=YELLOW_D, scale_factor=1.05), run_time=0.9)
        self.wait(1.2)

        self.play(FadeOut(VGroup(title, plane, a_arrow, a_label, b_arrow_orig, b_label, c_arrow, c_label, dash_b, dash_b2, dash_a)), run_time=0.7)
