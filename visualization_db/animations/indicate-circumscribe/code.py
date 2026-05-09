from manim import *


class IndicateCircumscribeAnimation(Scene):
    def construct(self):
        title = Text("Emphasis: Indicate, Circumscribe, Flash", font_size=30).to_edge(UP, buff=0.5)
        eq = MathTex(r"f(x) = ", "x", "^2", " + ", "1", font_size=72)
        x_term = eq[1]
        plus = eq[3]
        const = eq[4]

        self.play(Write(title), run_time=0.8)
        self.play(Write(eq), run_time=1.4)
        self.wait(0.4)
        self.play(Indicate(x_term, scale_factor=1.4, color=YELLOW_D), run_time=1.0)
        self.play(Circumscribe(const, color=GREEN_C, run_time=1.2))
        self.play(Flash(plus, color=BLUE_C, line_length=0.4, num_lines=12), run_time=0.8)
        self.wait(1.2)
        self.play(FadeOut(VGroup(title, eq)), run_time=0.8)
