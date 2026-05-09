from manim import *


class BayesGrid(Scene):
    """Conditional probability via a 2×2 area grid (Eddy-style)."""

    def construct(self):
        title = Text("Bayes' rule: conditional probability as area", font_size=28, color=BLUE_C).to_edge(UP, buff=0.4)
        self.play(Write(title), run_time=1.0)

        # Build a 2x2 grid of rectangles whose areas equal joint probabilities.
        # Sample numbers (illustrative): P(B)=0.4, P(¬B)=0.6.
        # Within B: P(A|B)=0.7, P(¬A|B)=0.3.  → P(A,B)=0.28, P(¬A,B)=0.12.
        # Within ¬B: P(A|¬B)=0.2, P(¬A|¬B)=0.8. → P(A,¬B)=0.12, P(¬A,¬B)=0.48.
        scale_x, scale_y = 6.0, 3.4
        bw, nbw = 0.4 * scale_x, 0.6 * scale_x
        ah_b, nah_b = 0.7 * scale_y, 0.3 * scale_y
        ah_nb, nah_nb = 0.2 * scale_y, 0.8 * scale_y

        # Bottom-left = (¬A, ¬B). Build counter-clockwise from BL.
        BL = LEFT * 3 + DOWN * 1.2
        # Column "B" on the left, "¬B" on the right.
        # Row "A" on top, "¬A" on bottom.
        ab_rect = Rectangle(width=bw, height=ah_b, color=BLUE_C, fill_opacity=0.65, stroke_width=2)
        ab_rect.move_to(BL + RIGHT * (bw / 2) + UP * (nah_b + ah_b / 2))
        nab_rect = Rectangle(width=bw, height=nah_b, color=BLUE_E, fill_opacity=0.45, stroke_width=2)
        nab_rect.move_to(BL + RIGHT * (bw / 2) + UP * (nah_b / 2))
        anb_rect = Rectangle(width=nbw, height=ah_nb, color=BLUE_C, fill_opacity=0.25, stroke_width=2)
        anb_rect.move_to(BL + RIGHT * (bw + nbw / 2) + UP * (nah_nb + ah_nb / 2))
        nanb_rect = Rectangle(width=nbw, height=nah_nb, color=BLUE_E, fill_opacity=0.20, stroke_width=2)
        nanb_rect.move_to(BL + RIGHT * (bw + nbw / 2) + UP * (nah_nb / 2))

        grid = VGroup(ab_rect, nab_rect, anb_rect, nanb_rect)

        # Axis labels — column under each, row to the left of each row.
        b_label = MathTex("B", color=YELLOW_D).next_to(VGroup(ab_rect, nab_rect), DOWN, buff=0.15)
        nb_label = MathTex(r"\neg B", color=GREY_B).next_to(VGroup(anb_rect, nanb_rect), DOWN, buff=0.15)
        a_label = MathTex("A").next_to(VGroup(ab_rect, anb_rect), LEFT, buff=0.15).shift(UP * 0.0)
        na_label = MathTex(r"\neg A").next_to(VGroup(nab_rect, nanb_rect), LEFT, buff=0.15)

        self.play(LaggedStart(
            DrawBorderThenFill(ab_rect),
            DrawBorderThenFill(nab_rect),
            DrawBorderThenFill(anb_rect),
            DrawBorderThenFill(nanb_rect),
            lag_ratio=0.15,
        ), run_time=2.0)
        self.play(LaggedStart(Write(a_label), Write(na_label), Write(b_label), Write(nb_label), lag_ratio=0.15), run_time=1.0)

        # Highlight column B with a SurroundingRectangle (3b1b emphasis idiom).
        b_col = VGroup(ab_rect, nab_rect)
        b_box = SurroundingRectangle(b_col, color=YELLOW_D, buff=0.08, stroke_width=4)
        self.play(Create(b_box), b_label.animate.set_color(YELLOW_D), run_time=1.0)

        # Bayes equation: P(A|B) = P(A,B) / P(B). Use color to link to the grid.
        eq = MathTex(
            r"P(A \mid B) = \frac{P(A,\,B)}{P(B)}",
            font_size=42,
            tex_to_color_map={r"P(A,\,B)": BLUE_C, r"P(B)": YELLOW_D},
        ).to_edge(DOWN, buff=0.4)

        self.play(Write(eq), run_time=1.4)
        # Indicate the numerator's referent (the A∩B cell).
        self.play(Indicate(ab_rect, color=BLUE_C, scale_factor=1.05), run_time=1.0)
        self.wait(1.2)

        all_objs = VGroup(title, grid, a_label, na_label, b_label, nb_label, b_box, eq)
        self.play(FadeOut(all_objs), run_time=0.7)
