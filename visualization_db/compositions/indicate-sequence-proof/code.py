from manim import *


class IndicateSequenceProof(Scene):
    """Modus ponens: A → B, A, therefore B — animated as a suspense sequence."""

    def construct(self):
        title = Text(
            "If we know A→B and we know A...",
            font_size=26,
            color=BLUE_C,
        ).to_edge(UP, buff=0.4)
        self.play(Write(title), run_time=1.0)

        # Premises, stacked.
        p1 = MathTex(r"A \;\Rightarrow\; B", font_size=54).shift(UP * 1.0)
        p2 = MathTex("A", font_size=54)
        self.play(Write(p1), run_time=0.9)
        self.play(Write(p2), run_time=0.5)
        self.wait(0.6)

        # Sequential emphasis — each premise gets a pause AFTER its pulse.
        self.play(Indicate(p1, color=YELLOW_D, scale_factor=1.15), run_time=0.9)
        self.wait(0.4)
        self.play(Indicate(p2, color=YELLOW_D, scale_factor=1.15), run_time=0.9)
        self.wait(0.4)

        # The deduction.
        arrow = Arrow(
            p2.get_bottom() + DOWN * 0.15,
            p2.get_bottom() + DOWN * 1.1,
            color=GREEN_C,
            buff=0,
            stroke_width=4,
            max_tip_length_to_length_ratio=0.25,
        )
        concl = MathTex(r"\therefore\;\; B", font_size=58, color=GREEN_C).next_to(
            arrow, DOWN, buff=0.2
        )

        self.play(GrowArrow(arrow), run_time=0.8)
        self.play(Write(concl), run_time=0.8)
        self.play(Circumscribe(concl, color=YELLOW_D), run_time=1.2)
        self.wait(2.0)  # dwell

        # Cleanup
        self.play(FadeOut(VGroup(title, p1, p2, arrow, concl)), run_time=0.6)
