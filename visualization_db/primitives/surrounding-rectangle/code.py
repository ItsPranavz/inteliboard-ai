from manim import *


class SurroundingRectanglePrimitive(Scene):
    def construct(self):
        title = Text("SurroundingRectangle highlight", font_size=36).to_edge(UP, buff=0.6)
        formula = MathTex(r"E = mc^2", font_size=72)
        box = SurroundingRectangle(formula, color=YELLOW_D, buff=0.25, stroke_width=4)
        caption = Text(
            "Box-frame any mobject in one line.",
            font_size=24,
            color=GREY_B,
        ).to_edge(DOWN, buff=0.5)

        self.play(Write(title), run_time=0.8)
        self.play(Write(formula), run_time=1.2)
        self.play(Create(box), run_time=0.9)
        self.play(Indicate(box, scale_factor=1.05, color=YELLOW_D), run_time=1.2)
        self.play(FadeIn(caption), run_time=0.6)
        self.wait(1.6)
        self.play(FadeOut(VGroup(title, formula, box, caption)), run_time=0.8)
