from manim import *


class SquareDemo(Scene):
    def construct(self):
        title = Text("Square — tiles, grid cells, area decomposition", font_size=30).to_edge(UP, buff=0.6)
        self.play(Write(title), run_time=1.0)

        # 1. Solo square with side label via Brace (3b1b's chapter1 idiom).
        s1 = Square(side_length=2.0, color=BLUE_C, fill_opacity=0.25, stroke_width=3)
        side = Brace(s1, direction=DOWN, buff=0.1, color=BLUE_C)
        side_label = MathTex("a", color=BLUE_C).scale(0.8).next_to(side, DOWN, buff=0.05)
        area = MathTex("a^2", color=BLUE_C).scale(0.9).move_to(s1.get_center())
        unit = VGroup(s1, side, side_label, area)

        # 2. 3x3 grid built from squares — shows arrange_in_grid.
        grid = VGroup(*[Square(side_length=0.45, stroke_width=2) for _ in range(9)])
        grid.arrange_in_grid(rows=3, cols=3, buff=0.05)
        grid.set_color_by_gradient(BLUE_C, GREEN_C, YELLOW_D)

        VGroup(unit, grid).arrange(RIGHT, buff=1.5).shift(DOWN * 0.2)

        grid_label = Text("arrange_in_grid", font_size=22).next_to(grid, DOWN, buff=0.3)
        unit_label = Text("Square + Brace", font_size=22).next_to(unit, DOWN, buff=0.3)

        self.play(DrawBorderThenFill(s1), run_time=1.0)
        self.play(GrowFromCenter(side), Write(side_label), run_time=0.9)
        self.play(Write(area), run_time=0.6)
        self.play(Write(unit_label), run_time=0.4)
        self.play(LaggedStart(*[Create(c) for c in grid], lag_ratio=0.07), Write(grid_label), run_time=1.6)
        self.wait(1.5)
        self.play(FadeOut(VGroup(title, unit, grid, unit_label, grid_label)), run_time=0.7)
