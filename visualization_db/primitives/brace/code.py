from manim import *


class BraceDemo(Scene):
    def construct(self):
        title = Text("Brace — dimension annotations with labels", font_size=30).to_edge(UP, buff=0.6)
        self.play(Write(title), run_time=1.0)

        # Brace beneath a Line, labeled "L" (3b1b idiom for length / radius).
        seg = Line(LEFT * 2, RIGHT * 2, color=BLUE_C, stroke_width=4).shift(UP * 0.7)
        b_seg = Brace(seg, direction=DOWN, buff=0.1, color=BLUE_C)
        l_seg = b_seg.get_text("length").set_color(BLUE_C)

        # Brace on the side of a Rectangle for "height" annotation.
        rect = Rectangle(width=1.6, height=2.0, color=YELLOW_D, fill_opacity=0.25, stroke_width=3).shift(LEFT * 2.0 + DOWN * 1.4)
        b_h = Brace(rect, direction=LEFT, buff=0.1, color=YELLOW_D)
        l_h = MathTex("h", color=YELLOW_D).scale(0.9).next_to(b_h, LEFT, buff=0.1)

        # Brace on a math expression to label "this term".
        expr = MathTex("3", "x", "+", "5", font_size=72).shift(RIGHT * 2.0 + DOWN * 1.2)
        b_term = Brace(expr[1], direction=DOWN, buff=0.1, color=GREEN_C)
        l_term = b_term.get_text("variable").set_color(GREEN_C).scale(0.9)

        self.play(Create(seg), run_time=0.7)
        self.play(GrowFromCenter(b_seg), Write(l_seg), run_time=1.0)
        self.play(DrawBorderThenFill(rect), run_time=0.8)
        self.play(GrowFromCenter(b_h), Write(l_h), run_time=0.9)
        self.play(Write(expr), run_time=0.9)
        self.play(GrowFromCenter(b_term), Write(l_term), run_time=0.9)
        self.wait(1.6)
        self.play(FadeOut(VGroup(title, seg, b_seg, l_seg, rect, b_h, l_h, expr, b_term, l_term)), run_time=0.7)
