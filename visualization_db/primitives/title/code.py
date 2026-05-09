from manim import *


class TitlePrimitive(Scene):
    def construct(self):
        # Title auto-underlines and pins to the top edge.
        t = Title("The Pythagorean Theorem", color=BLUE_C)
        body = MathTex(r"a^2 + b^2 = c^2", font_size=72)
        caption = Text(
            "Title() = top-line + auto-underline.",
            font_size=24,
            color=GREY_B,
        ).to_edge(DOWN, buff=0.5)

        self.play(Write(t), run_time=1.4)
        self.play(Write(body), run_time=1.4)
        self.play(FadeIn(caption), run_time=0.6)
        self.wait(2.0)
        self.play(FadeOut(VGroup(t, body, caption)), run_time=0.8)
