from manim import *


class FadeInOutAnimation(Scene):
    def construct(self):
        title = Text("FadeIn / FadeOut — clean section transitions", font_size=30).to_edge(UP, buff=0.5)
        a = Text("First idea", font_size=40, color=BLUE_C)
        b = Text("Second idea", font_size=40, color=GREEN_C)

        self.play(Write(title), run_time=0.8)
        self.play(FadeIn(a, shift=UP * 0.4), run_time=0.9)
        self.wait(1.0)
        # Swap: FadeOut the old + FadeIn the new in the same play() to overlap.
        self.play(FadeOut(a, shift=DOWN * 0.4), FadeIn(b, shift=UP * 0.4), run_time=1.0)
        self.wait(1.2)
        self.play(FadeOut(VGroup(title, b)), run_time=0.8)
