from manim import *


class PythagoreanSquares(Scene):
    """3-4-5 right triangle with the three squares-on-sides + a²+b²=c²."""

    def construct(self):
        title = Text("Pythagorean theorem: a² + b² = c²", font_size=32, color=BLUE_C).to_edge(UP, buff=0.4)
        self.play(Write(title), run_time=1.0)

        # Triangle vertices for a 3-4-5 right triangle, scaled so the whole
        # figure (squares + triangle) fits in the frame. Centered on origin.
        s = 0.42
        # Right-angle vertex at C=(0,0), then translate so the triangle
        # bounding box is roughly centered.
        C = np.array([-0.5, -0.4, 0])           # right angle
        P = C + np.array([3 * s, 0, 0])         # leg "a" endpoint (length 3s)
        Q = C + np.array([0, 4 * s, 0])         # leg "b" endpoint (length 4s)

        triangle = Polygon(C, P, Q, color=WHITE, stroke_width=3, fill_opacity=0.0)
        right_marker = RightAngle(Line(C, P), Line(C, Q), length=0.18, color=WHITE)

        # Squares on each side, on the OUTSIDE of the triangle.
        # Side a: from C to P (along +x). Square hangs DOWN.
        sq_a = Polygon(
            C, P, P + np.array([0, -3 * s, 0]), C + np.array([0, -3 * s, 0]),
            color=BLUE_C, fill_opacity=0.35, stroke_width=2,
        )
        # Side b: from C to Q (along +y). Square hangs LEFT.
        sq_b = Polygon(
            C, Q, Q + np.array([-4 * s, 0, 0]), C + np.array([-4 * s, 0, 0]),
            color=GREEN_C, fill_opacity=0.35, stroke_width=2,
        )
        # Side c (hypotenuse): from P to Q. Outward perpendicular = (+4,+3)/5.
        out = np.array([4, 3, 0]) / 5 * 5 * s   # length-5 perp scaled
        sq_c = Polygon(
            P, Q, Q + out, P + out,
            color=YELLOW_D, fill_opacity=0.35, stroke_width=2,
        )

        # Side-length labels via Brace where they fit cleanly.
        a_label = MathTex("a = 3", color=BLUE_C).scale(0.55).move_to(sq_a.get_center())
        b_label = MathTex("b = 4", color=GREEN_C).scale(0.55).move_to(sq_b.get_center())
        c_label = MathTex("c = 5", color=YELLOW_D).scale(0.55).move_to(sq_c.get_center())

        self.play(Create(triangle), Create(right_marker), run_time=1.2)
        self.play(
            LaggedStart(
                DrawBorderThenFill(sq_a),
                DrawBorderThenFill(sq_b),
                DrawBorderThenFill(sq_c),
                lag_ratio=0.25,
            ),
            run_time=2.2,
        )
        self.play(LaggedStart(Write(a_label), Write(b_label), Write(c_label), lag_ratio=0.2), run_time=1.0)

        # The classic equation, with TransformMatchingTex showing arithmetic.
        eq1 = MathTex("a^2", "+", "b^2", "=", "c^2", font_size=56).to_edge(DOWN, buff=0.5)
        eq1[0].set_color(BLUE_C)
        eq1[2].set_color(GREEN_C)
        eq1[4].set_color(YELLOW_D)

        eq2 = MathTex("9", "+", "16", "=", "25", font_size=56).to_edge(DOWN, buff=0.5)
        eq2[0].set_color(BLUE_C)
        eq2[2].set_color(GREEN_C)
        eq2[4].set_color(YELLOW_D)

        self.play(Write(eq1), run_time=1.2)
        self.wait(0.6)
        self.play(TransformMatchingTex(eq1, eq2), run_time=1.4)
        self.play(Indicate(eq2[4], scale_factor=1.3, color=YELLOW_D), run_time=1.0)
        self.wait(1.0)
        self.play(FadeOut(VGroup(title, triangle, right_marker, sq_a, sq_b, sq_c, a_label, b_label, c_label, eq2)), run_time=0.7)
