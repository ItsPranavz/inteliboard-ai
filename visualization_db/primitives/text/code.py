from manim import *


class TextPrimitive(Scene):
    def construct(self):
        title = Text("Text mobject", font_size=44, color=BLUE_C).to_edge(UP, buff=0.6)
        body = Text(
            "Plain prose, titles, on-screen labels.",
            font_size=32,
        )
        caption = Text(
            "Use Text() for non-math copy; MathTex for equations.",
            font_size=24,
            color=YELLOW_D,
        ).to_edge(DOWN, buff=0.5)

        self.play(Write(title), run_time=1.4)
        self.play(FadeIn(body, shift=UP * 0.3), run_time=1.0)
        self.wait(0.5)
        self.play(Write(caption), run_time=1.2)
        self.wait(2.0)
        self.play(FadeOut(VGroup(title, body, caption)), run_time=0.8)
