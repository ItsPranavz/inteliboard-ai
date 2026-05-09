from manim import *


class EigenvectorDemo(Scene):
    """Eigenvectors stay on their span; non-eigenvectors get rotated."""

    def construct(self):
        title = Text("Eigenvectors stay on their line", font_size=30, color=BLUE_C).to_edge(UP, buff=0.4)
        self.play(Write(title), run_time=1.0)

        plane = NumberPlane(
            x_range=[-4, 4, 1], y_range=[-3, 3, 1],
            x_length=7, y_length=5,
            background_line_style={"stroke_color": BLUE_E, "stroke_width": 1, "stroke_opacity": 0.4},
        ).shift(DOWN * 0.2)

        # Matrix [[2,1],[1,2]]: eigenvalues 3 (along (1,1)) and 1 (along (1,-1)).
        matrix = [[2, 1], [1, 2]]

        # Two eigenvectors (yellow — they'll stay on their line).
        eig_a = Arrow(plane.c2p(0, 0), plane.c2p(1, 1), color=YELLOW_D, buff=0, stroke_width=6, max_tip_length_to_length_ratio=0.18)
        eig_b = Arrow(plane.c2p(0, 0), plane.c2p(-1, 1), color=YELLOW_D, buff=0, stroke_width=6, max_tip_length_to_length_ratio=0.18)
        # A non-eigenvector (cyan — it'll rotate off its line).
        non = Arrow(plane.c2p(0, 0), plane.c2p(1, 0), color=BLUE_C, buff=0, stroke_width=6, max_tip_length_to_length_ratio=0.25)

        # Reference dashed lines showing the eigen-spans.
        span_a = DashedLine(plane.c2p(-2.5, -2.5), plane.c2p(2.5, 2.5), color=YELLOW_D, stroke_width=1.5, stroke_opacity=0.5)
        span_b = DashedLine(plane.c2p(-2.5, 2.5), plane.c2p(2.5, -2.5), color=YELLOW_D, stroke_width=1.5, stroke_opacity=0.5)

        legend = VGroup(
            Text("eigenvectors (yellow)", font_size=22, color=YELLOW_D),
            Text("other vector (blue)", font_size=22, color=BLUE_C),
        ).arrange(DOWN, buff=0.15, aligned_edge=LEFT).to_corner(UR, buff=0.3)

        matrix_eq = MathTex(r"A = \begin{bmatrix} 2 & 1 \\ 1 & 2 \end{bmatrix}", font_size=28).to_corner(UL, buff=0.3)

        self.play(Create(plane), Write(matrix_eq), run_time=1.0)
        self.play(Create(span_a), Create(span_b), run_time=0.8)
        self.play(GrowArrow(eig_a), GrowArrow(eig_b), GrowArrow(non), Write(legend), run_time=1.3)
        self.wait(0.6)

        # Apply matrix. Group eig_a, eig_b, non with the plane so all transform together.
        moving = VGroup(plane, eig_a, eig_b, non)
        self.play(moving.animate.apply_matrix(matrix), run_time=2.6)
        self.wait(0.4)

        # After: indicate the eigenvectors are still on their dashed lines.
        self.play(Indicate(eig_a, color=YELLOW_D, scale_factor=1.2), Indicate(eig_b, color=YELLOW_D, scale_factor=1.2), run_time=1.2)
        self.wait(1.0)
        self.play(FadeOut(VGroup(title, plane, eig_a, eig_b, non, span_a, span_b, legend, matrix_eq)), run_time=0.7)
