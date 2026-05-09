from manim import *


class WriteAnimation(Scene):
    def construct(self):
        title = Text("Write — pen-stroke text reveal", font_size=32).to_edge(UP, buff=0.5)
        line1 = Text("Reveals like handwriting.", font_size=36)
        eq = MathTex(r"\int_0^1 x^2 \, dx = \tfrac{1}{3}", font_size=60).to_edge(DOWN, buff=1.0)

        self.play(Write(title), run_time=1.2)
        self.play(Write(line1), run_time=1.4)
        self.wait(0.6)
        self.play(Write(eq), run_time=1.8)
        self.wait(1.4)
        self.play(FadeOut(VGroup(title, line1, eq)), run_time=0.8)
