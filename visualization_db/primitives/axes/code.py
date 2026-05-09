from manim import *


class AxesPrimitive(Scene):
    def construct(self):
        title = Text("Axes + axes.plot", font_size=36).to_edge(UP, buff=0.5)
        axes = Axes(
            x_range=[-3, 3, 1],
            y_range=[-1, 5, 1],
            x_length=8,
            y_length=4.2,
            axis_config={"include_numbers": True, "font_size": 22},
        ).shift(DOWN * 0.4)
        graph = axes.plot(lambda x: 0.5 * x**2, color=BLUE_C)
        label = MathTex(r"y = \tfrac{1}{2}x^2", color=BLUE_C).scale(0.8).next_to(graph, UR, buff=0.1)

        self.play(Write(title), run_time=1.0)
        self.play(Create(axes), run_time=1.4)
        self.play(Create(graph), Write(label), run_time=1.8)
        self.wait(2.0)
        self.play(FadeOut(VGroup(title, axes, graph, label)), run_time=0.8)
