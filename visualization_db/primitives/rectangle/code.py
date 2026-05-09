from manim import *


class RectangleDemo(Scene):
    def construct(self):
        title = Text("Rectangle — flexible aspect ratio, frames, bars", font_size=30).to_edge(UP, buff=0.6)
        self.play(Write(title), run_time=1.0)

        # Three rectangles showing different aspect ratios. The Brace idiom
        # labels width and height like 3b1b's chapter1.
        r1 = Rectangle(width=3.0, height=1.6, color=BLUE_C, fill_opacity=0.25, stroke_width=3)
        h_brace = Brace(r1, direction=LEFT, buff=0.1, color=BLUE_C)
        w_brace = Brace(r1, direction=DOWN, buff=0.1, color=BLUE_C)
        h_label = MathTex("h", color=BLUE_C).scale(0.8).next_to(h_brace, LEFT, buff=0.05)
        w_label = MathTex("w", color=BLUE_C).scale(0.8).next_to(w_brace, DOWN, buff=0.05)
        labeled = VGroup(r1, h_brace, w_brace, h_label, w_label)

        # Tall narrow rect (frame style).
        r2 = Rectangle(width=0.8, height=2.4, color=YELLOW_D, fill_opacity=0.25, stroke_width=3)
        # Wide thin rect (bar / banner).
        r3 = Rectangle(width=2.4, height=0.4, color=GREEN_C, fill_opacity=0.5, stroke_width=2)
        variants = VGroup(r2, r3).arrange(DOWN, buff=0.5)

        VGroup(labeled, variants).arrange(RIGHT, buff=1.2).shift(DOWN * 0.1)

        area = MathTex(r"\text{Area} = w \cdot h", color=BLUE_C).scale(0.7)
        area.next_to(labeled, UP, buff=0.3)

        self.play(DrawBorderThenFill(r1), run_time=1.0)
        self.play(GrowFromCenter(w_brace), GrowFromCenter(h_brace), Write(w_label), Write(h_label), run_time=1.0)
        self.play(Write(area), run_time=0.7)
        self.play(LaggedStart(DrawBorderThenFill(r2), DrawBorderThenFill(r3), lag_ratio=0.4), run_time=1.4)
        self.wait(1.6)
        self.play(FadeOut(VGroup(title, labeled, variants, area)), run_time=0.7)
