from manim import *


class MarkuptextPrimitive(Scene):
    def construct(self):
        title = Text("MarkupText: inline color/bold", font_size=36).to_edge(UP, buff=0.6)
        body = MarkupText(
            'A <span fgcolor="#58C4DD">cool</span> way to '
            '<b>emphasize</b> a <span fgcolor="#FFFF00">single word</span>.',
            font_size=36,
        )
        caption = Text(
            "Pango markup — no LaTeX needed.",
            font_size=24,
            color=GREY_B,
        ).to_edge(DOWN, buff=0.5)

        self.play(Write(title), run_time=1.2)
        self.play(FadeIn(body, shift=UP * 0.3), run_time=1.4)
        self.play(FadeIn(caption), run_time=0.6)
        self.wait(2.5)
        self.play(FadeOut(VGroup(title, body, caption)), run_time=0.8)
