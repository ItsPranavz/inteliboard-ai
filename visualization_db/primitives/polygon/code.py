from manim import *


class PolygonDemo(Scene):
    def construct(self):
        title = Text("Polygon — custom closed paths from vertex lists", font_size=30).to_edge(UP, buff=0.6)
        self.play(Write(title), run_time=1.0)

        # Irregular pentagon.
        pent = Polygon(
            [0, 1.2, 0],
            [1.1, 0.4, 0],
            [0.7, -1.0, 0],
            [-0.7, -1.0, 0],
            [-1.1, 0.4, 0],
            color=BLUE_C, fill_opacity=0.3, stroke_width=3,
        )

        # Star-of-david built from two overlapping triangles. Use VGroup to
        # animate both at once and `set_color_by_gradient` to add visual depth.
        tri_up = Polygon(
            [0, 1.0, 0], [0.87, -0.5, 0], [-0.87, -0.5, 0],
            stroke_width=3,
        )
        tri_dn = Polygon(
            [0, -1.0, 0], [0.87, 0.5, 0], [-0.87, 0.5, 0],
            stroke_width=3,
        )
        star = VGroup(tri_up, tri_dn).set_color_by_gradient(YELLOW_D, GREEN_C)

        # Concave shape (arrow-ish chevron) showing Polygon handles non-convex.
        chevron = Polygon(
            [-1.0, 0.6, 0], [0.0, 0.6, 0], [0.6, 0, 0], [0.0, -0.6, 0],
            [-1.0, -0.6, 0], [-0.4, 0, 0],
            color=RED_C, fill_opacity=0.3, stroke_width=3,
        )

        VGroup(pent, star, chevron).arrange(RIGHT, buff=1.3).shift(DOWN * 0.2)

        l1 = Text("convex pentagon", font_size=20, color=BLUE_C).next_to(pent, DOWN, buff=0.3)
        l2 = Text("two triangles", font_size=20).next_to(star, DOWN, buff=0.3)
        l3 = Text("concave shape", font_size=20, color=RED_C).next_to(chevron, DOWN, buff=0.3)

        self.play(DrawBorderThenFill(pent), Write(l1), run_time=1.0)
        self.play(Create(tri_up), Create(tri_dn), Write(l2), run_time=1.2)
        self.play(DrawBorderThenFill(chevron), Write(l3), run_time=1.0)
        self.wait(1.4)
        self.play(FadeOut(VGroup(title, pent, star, chevron, l1, l2, l3)), run_time=0.7)
