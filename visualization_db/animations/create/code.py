from manim import *


class CreateAnimation(Scene):
    def construct(self):
        title = Text("Create — draw a shape's outline", font_size=32).to_edge(UP, buff=0.5)
        circle = Circle(radius=1.2, color=BLUE_C, fill_opacity=0.2)
        square = Square(side_length=1.6, color=GREEN_C, fill_opacity=0.2)
        triangle = Triangle(color=YELLOW_D, fill_opacity=0.2).scale(1.0)
        VGroup(circle, square, triangle).arrange(RIGHT, buff=0.8)

        self.play(Write(title), run_time=0.8)
        self.play(Create(circle), run_time=1.0)
        self.play(Create(square), run_time=1.0)
        self.play(Create(triangle), run_time=1.0)
        self.wait(1.4)
        self.play(FadeOut(VGroup(title, circle, square, triangle)), run_time=0.8)
