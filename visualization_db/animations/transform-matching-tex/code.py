from manim import *


class TransformMatchingTexAnimation(Scene):
    def construct(self):
        title = Text("TransformMatchingTex — equation step-through", font_size=32).to_edge(UP, buff=0.5)
        eq1 = MathTex("x", "+", "1", "=", "2", font_size=80)
        eq2 = MathTex("x", "=", "1", font_size=80)

        self.play(Write(title), run_time=0.8)
        self.play(Write(eq1), run_time=1.4)
        self.wait(0.6)
        self.play(TransformMatchingTex(eq1, eq2), run_time=1.6)
        self.wait(1.2)
        # Show a second step.
        eq3 = MathTex("x", "=", "1", font_size=80, color=GREEN_C)
        self.play(TransformMatchingTex(eq2, eq3), run_time=0.8)
        self.wait(1.4)
        self.play(FadeOut(VGroup(title, eq3)), run_time=0.8)
