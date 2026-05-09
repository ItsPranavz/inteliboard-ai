from manim import *


class MatrixTransform(Scene):
    """Linear transformation as grid + basis-vector deformation (3b1b's signature)."""

    def construct(self):
        title = Text("Matrix as a linear transformation", font_size=30, color=BLUE_C).to_edge(UP, buff=0.4)
        self.play(Write(title), run_time=1.0)

        plane = NumberPlane(
            x_range=[-5, 5, 1], y_range=[-3, 3, 1],
            x_length=8, y_length=5,
            background_line_style={"stroke_color": BLUE_E, "stroke_width": 1, "stroke_opacity": 0.5},
            faded_line_ratio=0,
        ).shift(DOWN * 0.2)

        # Basis vectors î (green) and ĵ (red), 3b1b's standard color choice.
        i_hat = Arrow(plane.c2p(0, 0), plane.c2p(1, 0), color=GREEN_C, buff=0, stroke_width=6, max_tip_length_to_length_ratio=0.25)
        j_hat = Arrow(plane.c2p(0, 0), plane.c2p(0, 1), color=RED_C, buff=0, stroke_width=6, max_tip_length_to_length_ratio=0.25)

        i_label = MathTex(r"\hat{\imath}", color=GREEN_C).scale(0.8).next_to(i_hat.get_end(), DR, buff=0.1)
        j_label = MathTex(r"\hat{\jmath}", color=RED_C).scale(0.8).next_to(j_hat.get_end(), UL, buff=0.1)

        # Matrix to apply: a shear that also scales horizontally — visually striking.
        matrix = [[1.5, 1.0], [0.0, 1.5]]
        matrix_eq = MathTex(
            r"A = \begin{bmatrix} 1.5 & 1 \\ 0 & 1.5 \end{bmatrix}",
            font_size=32,
        ).to_corner(UR, buff=0.4)

        self.play(Create(plane), run_time=1.2)
        self.play(GrowArrow(i_hat), GrowArrow(j_hat), Write(i_label), Write(j_label), run_time=1.0)
        self.play(Write(matrix_eq), run_time=0.8)
        self.wait(0.4)

        # Apply the matrix to plane + basis vectors as one unit so they stay
        # locked together. The labels are dropped during the transform and
        # repositioned afterwards (they don't transform-with the arrow tip).
        moving = VGroup(plane, i_hat, j_hat)
        self.play(
            moving.animate.apply_matrix(matrix),
            FadeOut(i_label),
            FadeOut(j_label),
            run_time=2.4,
        )

        # Reattach labels at the new tip positions.
        i_label_new = MathTex(r"\hat{\imath}'", color=GREEN_C).scale(0.8).next_to(i_hat.get_end(), DR, buff=0.1)
        j_label_new = MathTex(r"\hat{\jmath}'", color=RED_C).scale(0.8).next_to(j_hat.get_end(), UL, buff=0.1)
        self.play(Write(i_label_new), Write(j_label_new), run_time=0.7)
        self.wait(1.4)
        self.play(FadeOut(VGroup(title, plane, i_hat, j_hat, i_label_new, j_label_new, matrix_eq)), run_time=0.7)
