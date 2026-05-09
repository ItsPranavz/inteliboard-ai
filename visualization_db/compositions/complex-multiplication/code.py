from manim import *


class ComplexMultiplication(Scene):
    """z₁ · z₂ = rotate by arg(z₂) and scale by |z₂|."""

    def construct(self):
        title = Text("Complex multiplication = rotate + scale", font_size=28, color=BLUE_C).to_edge(UP, buff=0.4)
        self.play(Write(title), run_time=1.0)

        plane = ComplexPlane(
            x_range=[-3, 3, 1], y_range=[-3, 3, 1],
            x_length=6, y_length=6,
            background_line_style={"stroke_color": BLUE_E, "stroke_width": 1, "stroke_opacity": 0.4},
        ).scale(0.8).shift(LEFT * 0.5 + DOWN * 0.3)

        # z1 = 1 + i  (|z1| = √2, arg(z1) = π/4 = 45°)
        # z2 = √2 (cos 60° + i sin 60°)  (|z2| = √2, arg = 60°)
        # z1 * z2 has |·| = 2, arg = 105°
        z1 = complex(1, 1)
        z2 = complex(np.sqrt(2) * np.cos(np.deg2rad(60)), np.sqrt(2) * np.sin(np.deg2rad(60)))
        z3 = z1 * z2

        def vec(z, color, label_text, label_dir=UR):
            arr = Arrow(plane.n2p(0), plane.n2p(z), color=color, buff=0, stroke_width=5, max_tip_length_to_length_ratio=0.25)
            label = MathTex(label_text, color=color).scale(0.7).next_to(plane.n2p(z), label_dir, buff=0.1)
            return arr, label

        a1, l1 = vec(z1, BLUE_C, r"z_1 = 1 + i", UR)
        a2, l2 = vec(z2, GREEN_C, r"z_2", DR)
        a3, l3 = vec(z3, YELLOW_D, r"z_1 \cdot z_2", UL)

        # Formula caption with color-coded magnitude/angle terms.
        caption = MathTex(
            r"|z_1 z_2| = |z_1|\,|z_2|",
            r"\quad\quad",
            r"\arg(z_1 z_2) = \arg(z_1) + \arg(z_2)",
            font_size=26,
        ).to_edge(DOWN, buff=0.35)
        caption[0].set_color(YELLOW_D)
        caption[2].set_color(YELLOW_D)

        self.play(Create(plane), run_time=1.2)
        self.play(GrowArrow(a1), Write(l1), run_time=0.8)
        self.play(GrowArrow(a2), Write(l2), run_time=0.8)
        self.wait(0.4)
        # Reveal the product. The "rotate + scale" effect is implicit in z3's
        # length and angle vs z1.
        self.play(GrowArrow(a3), Write(l3), run_time=1.2)
        self.play(Indicate(a3, color=YELLOW_D, scale_factor=1.05), run_time=0.8)
        self.play(Write(caption), run_time=1.4)
        self.wait(1.4)
        self.play(FadeOut(VGroup(title, plane, a1, l1, a2, l2, a3, l3, caption)), run_time=0.7)
