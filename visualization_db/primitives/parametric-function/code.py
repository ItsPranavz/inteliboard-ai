from manim import *

import numpy as np


class ParametricFunctionPrimitive(Scene):
    def construct(self):
        title = Text("ParametricFunction (a circle)", font_size=36).to_edge(UP, buff=0.6)
        circle = ParametricFunction(
            lambda t: np.array([1.6 * np.cos(t), 1.6 * np.sin(t), 0]),
            t_range=[0, TAU, 0.01],
            color=BLUE_C,
            stroke_width=5,
        )
        caption = Text(
            "Any (x(t), y(t)) curve — circles, spirals, lissajous.",
            font_size=24,
            color=GREY_B,
        ).to_edge(DOWN, buff=0.5)

        self.play(Write(title), run_time=1.0)
        self.play(Create(circle), run_time=2.4)
        self.play(FadeIn(caption), run_time=0.6)
        self.wait(1.8)
        self.play(FadeOut(VGroup(title, circle, caption)), run_time=0.8)
