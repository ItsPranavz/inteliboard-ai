from manim import *

import numpy as np


class DotDemo(Scene):
    def construct(self):
        title = Text("Dot — points, intersections, markers, graph nodes", font_size=30).to_edge(UP, buff=0.6)
        self.play(Write(title), run_time=1.0)

        # 1. A single labeled dot.
        d_solo = Dot([0, 0, 0], color=BLUE_C, radius=0.12)
        solo_label = MathTex("P", color=BLUE_C).scale(0.7).next_to(d_solo, UR, buff=0.1)

        # 2. A scatter cluster.
        rng = np.random.default_rng(42)
        scatter = VGroup(*[
            Dot([float(x), float(y), 0], color=YELLOW_D, radius=0.06)
            for x, y in rng.normal(0, 0.6, size=(20, 2))
        ])

        # 3. Graph nodes connected by lines (3b1b's network-diagram pattern).
        node_pts = [LEFT * 1.0 + UP * 0.6, RIGHT * 1.0 + UP * 0.6, ORIGIN, LEFT * 1.0 + DOWN * 0.6, RIGHT * 1.0 + DOWN * 0.6]
        nodes = VGroup(*[Dot(p, color=GREEN_C, radius=0.1) for p in node_pts])
        edges = VGroup(
            Line(node_pts[0], node_pts[2], stroke_width=2, color=GREY_B),
            Line(node_pts[1], node_pts[2], stroke_width=2, color=GREY_B),
            Line(node_pts[2], node_pts[3], stroke_width=2, color=GREY_B),
            Line(node_pts[2], node_pts[4], stroke_width=2, color=GREY_B),
            Line(node_pts[0], node_pts[1], stroke_width=2, color=GREY_B),
        )
        graph = VGroup(edges, nodes)

        VGroup(VGroup(d_solo, solo_label), scatter, graph).arrange(RIGHT, buff=1.4).shift(DOWN * 0.3)

        l1 = Text("labeled point", font_size=20, color=BLUE_C).next_to(d_solo, DOWN, buff=0.6)
        l2 = Text("scatter cluster", font_size=20, color=YELLOW_D).next_to(scatter, DOWN, buff=0.4)
        l3 = Text("graph nodes", font_size=20, color=GREEN_C).next_to(graph, DOWN, buff=0.5)

        self.play(FadeIn(d_solo), Write(solo_label), Write(l1), run_time=0.9)
        self.play(LaggedStart(*[FadeIn(d) for d in scatter], lag_ratio=0.05), Write(l2), run_time=1.4)
        self.play(LaggedStart(*[Create(e) for e in edges], lag_ratio=0.15), Write(l3), run_time=1.0)
        self.play(LaggedStart(*[GrowFromCenter(n) for n in nodes], lag_ratio=0.1), run_time=0.7)
        self.wait(1.4)
        self.play(FadeOut(VGroup(title, d_solo, solo_label, scatter, graph, l1, l2, l3)), run_time=0.7)
