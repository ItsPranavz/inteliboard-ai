from manim import *


class MathtexPrimitive(Scene):
    def construct(self):
        heading = Text("MathTex — equations in LaTeX", font_size=36).to_edge(UP, buff=0.6)
        eq = MathTex(r"a^2 + b^2 = c^2", font_size=72)
        eq.set_color_by_tex("a", BLUE_C)
        eq.set_color_by_tex("b", GREEN_C)
        eq.set_color_by_tex("c", YELLOW_D)
        caption = Text(
            "set_color_by_tex highlights variables.",
            font_size=24,
        ).to_edge(DOWN, buff=0.5)

        self.play(Write(heading), run_time=1.2)
        self.play(Write(eq), run_time=1.6)
        self.wait(0.5)
        self.play(FadeIn(caption), run_time=0.8)
        self.wait(2.5)
        self.play(FadeOut(VGroup(heading, eq, caption)), run_time=0.8)
