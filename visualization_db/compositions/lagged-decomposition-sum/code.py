from manim import *
import numpy as np


class LaggedDecompositionSum(Scene):
    """1+2+...+n = n(n+1)/2 by two-triangles-make-a-rectangle.

    Builds a staircase of dots, then doubles it by rotating a copy 180°.
    The two triangles together form an n × (n+1) rectangle of dots, so
    the sum is exactly half of n(n+1).
    """

    def construct(self):
        title = Text(
            "Why 1+2+...+n = n(n+1)/2 — without algebra",
            font_size=26,
            color=BLUE_C,
        ).to_edge(UP, buff=0.4)
        self.play(Write(title), run_time=1.0)

        n = 6
        spacing = 0.45
        radius = 0.14

        # Row k (0-indexed from top) has k+1 dots; place them in a triangular
        # grid offset so the LEFT edge of every row is x=0.
        def make_tri(color: str) -> VGroup:
            dots = VGroup()
            for row in range(n):
                for col in range(row + 1):
                    pos = np.array(
                        [col * spacing, -row * spacing, 0.0]
                    )
                    dots.add(Dot(pos, color=color, radius=radius))
            return dots

        tri1 = make_tri(BLUE_C)
        tri1.move_to(LEFT * 1.8 + DOWN * 0.2)

        # Lagged reveal of the first triangle.
        self.play(
            LaggedStart(
                *[FadeIn(d, scale=1.6) for d in tri1],
                lag_ratio=0.05,
            ),
            run_time=2.4,
        )
        self.wait(0.4)

        # Make a copy, color it differently; we'll rotate + translate it.
        tri2 = tri1.copy().set_color(YELLOW_D)
        # Rotation + translation: after a 180° turn, the tip aligns with
        # the bottom-right of the first triangle. Slide it right by (n)*spacing
        # so the two triangles touch but don't overlap.
        target_shift = RIGHT * (n) * spacing

        # Bring it on stage at the right edge first, then animate into place.
        tri2.shift(RIGHT * 4)
        self.play(FadeIn(tri2), run_time=0.7)
        self.play(
            tri2.animate.rotate(PI).move_to(
                tri1.get_center() + target_shift + RIGHT * spacing * 0.5
            ),
            run_time=2.0,
        )
        self.wait(0.6)

        # Together the two triangles span n rows of (n+1) dots. Draw the
        # surrounding rectangle as a visual confirmation.
        both = VGroup(tri1, tri2)
        bounding = SurroundingRectangle(both, color=WHITE, buff=0.2, stroke_width=2)
        self.play(Create(bounding), run_time=1.0)

        # The formula and the dimension labels.
        formula = MathTex(
            "1 + 2 + \\cdots + n", "=", r"\frac{n(n+1)}{2}",
            font_size=44,
        ).to_edge(DOWN, buff=0.6)
        formula[2].set_color(GREEN_C)
        self.play(Write(formula), run_time=1.6)
        self.play(
            Indicate(formula[2], color=GREEN_C, scale_factor=1.2),
            Indicate(bounding, color=GREEN_C, scale_factor=1.02),
            run_time=1.2,
        )
        self.wait(2.0)

        # Cleanup
        self.play(
            FadeOut(VGroup(title, tri1, tri2, bounding, formula)),
            run_time=0.7,
        )
