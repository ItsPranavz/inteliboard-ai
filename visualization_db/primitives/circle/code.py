from manim import *


class CircleDemo(Scene):
    def construct(self):
        title = Text("Circle — focal points, orbits, highlights", font_size=32).to_edge(UP, buff=0.6)
        self.play(Write(title), run_time=1.0)

        # 1. Outline only — useful for highlights / rings.
        ring = Circle(radius=1.2, color=BLUE_C, stroke_width=4)
        # 2. Filled disc — useful for solid markers.
        disc = Circle(radius=1.2, color=YELLOW_D, fill_opacity=0.5, stroke_width=2)
        # 3. Concentric rings — uses color_gradient like 3b1b's chapter1 ring scenes.
        rings = VGroup(*[
            Circle(radius=r, color=c, stroke_width=2.5)
            for r, c in zip(
                [0.4, 0.7, 1.0, 1.3],
                color_gradient([BLUE_C, GREEN_C, YELLOW_D, RED_C], 4),
            )
        ])

        VGroup(ring, disc, rings).arrange(RIGHT, buff=1.4).shift(DOWN * 0.2)

        ring_label = Text("outline", font_size=22, color=BLUE_C).next_to(ring, DOWN, buff=0.3)
        disc_label = Text("filled", font_size=22, color=YELLOW_D).next_to(disc, DOWN, buff=0.3)
        rings_label = Text("concentric", font_size=22).next_to(rings, DOWN, buff=0.3)

        self.play(Create(ring), Write(ring_label), run_time=1.0)
        self.play(DrawBorderThenFill(disc), Write(disc_label), run_time=1.2)
        self.play(
            LaggedStart(*[Create(c) for c in rings], lag_ratio=0.2),
            Write(rings_label),
            run_time=1.4,
        )
        self.wait(1.6)
        self.play(FadeOut(VGroup(title, ring, disc, rings, ring_label, disc_label, rings_label)), run_time=0.7)
