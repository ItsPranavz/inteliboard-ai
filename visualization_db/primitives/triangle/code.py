from manim import *


class TriangleDemo(Scene):
    def construct(self):
        title = Text("Triangle — directional indicators, geometric proofs", font_size=30).to_edge(UP, buff=0.6)
        self.play(Write(title), run_time=1.0)

        # Equilateral (default Triangle).
        eq = Triangle(color=BLUE_C, fill_opacity=0.3, stroke_width=3).scale(1.2)
        # Right triangle constructed as Polygon — needed for Pythagorean demos.
        right = Polygon(
            [-1.2, -1.0, 0], [1.2, -1.0, 0], [-1.2, 0.8, 0],
            color=GREEN_C, fill_opacity=0.3, stroke_width=3,
        )
        # Right-angle marker (an Elbow).
        right_angle = RightAngle(
            Line(right.get_vertices()[0], right.get_vertices()[1]),
            Line(right.get_vertices()[0], right.get_vertices()[2]),
            length=0.25,
            color=GREEN_C,
        )
        right_grp = VGroup(right, right_angle)

        # Triangle as arrow head — 3b1b uses Polygon-based custom arrows often.
        arrow_head = Triangle(color=YELLOW_D, fill_opacity=1.0).scale(0.5).rotate(-PI / 2)

        VGroup(eq, right_grp, arrow_head).arrange(RIGHT, buff=1.3).shift(DOWN * 0.2)

        eq_label = Text("equilateral", font_size=22, color=BLUE_C).next_to(eq, DOWN, buff=0.3)
        right_label = Text("right triangle", font_size=22, color=GREEN_C).next_to(right_grp, DOWN, buff=0.3)
        head_label = Text("arrow / pointer", font_size=22, color=YELLOW_D).next_to(arrow_head, DOWN, buff=0.3)

        self.play(DrawBorderThenFill(eq), Write(eq_label), run_time=1.0)
        self.play(Create(right), Create(right_angle), Write(right_label), run_time=1.2)
        self.play(GrowFromCenter(arrow_head), Write(head_label), run_time=0.9)
        self.wait(1.6)
        self.play(FadeOut(VGroup(title, eq, right_grp, arrow_head, eq_label, right_label, head_label)), run_time=0.7)
