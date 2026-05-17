from manim import *


class ConcreteToAbstractCounting(Scene):
    """Coin-flip outcomes → tallies → binomial coefficients.

    Concrete: enumerate the 8 outcomes of 3 coin flips, grouped by heads-count.
    Tally: 1, 3, 3, 1.
    Abstract: morph into C(3,0), C(3,1), C(3,2), C(3,3).
    """

    def construct(self):
        title = Text(
            "Counting heads in 3 coin flips",
            font_size=26,
            color=BLUE_C,
        ).to_edge(UP, buff=0.4)
        self.play(Write(title), run_time=1.0)

        # All 8 outcomes, grouped by number of heads (k = 0..3).
        outcomes_by_k = [
            [("T", "T", "T")],
            [("H", "T", "T"), ("T", "H", "T"), ("T", "T", "H")],
            [("H", "H", "T"), ("H", "T", "H"), ("T", "H", "H")],
            [("H", "H", "H")],
        ]
        colors = [GRAY_B, YELLOW_D, ORANGE, RED_C]

        # Build columns of outcomes per k.
        columns = VGroup()
        for k, group in enumerate(outcomes_by_k):
            col = VGroup(
                *[
                    Text("".join(o), font_size=22, color=colors[k])
                    for o in group
                ]
            ).arrange(DOWN, buff=0.18)
            columns.add(col)
        columns.arrange(RIGHT, buff=0.7).shift(UP * 0.6)

        # Column headers (k=0, k=1, ...).
        headers = VGroup()
        for k in range(4):
            hdr = MathTex(f"k = {k}", font_size=26, color=colors[k]).next_to(
                columns[k], UP, buff=0.25
            )
            headers.add(hdr)

        # Reveal outcomes column by column with LaggedStart.
        self.play(Write(headers), run_time=1.0)
        self.play(
            LaggedStart(
                *[
                    LaggedStart(
                        *[FadeIn(o, scale=1.2) for o in columns[k]],
                        lag_ratio=0.12,
                    )
                    for k in range(4)
                ],
                lag_ratio=0.25,
            ),
            run_time=3.5,
        )
        self.wait(0.4)

        # Counts (the concrete tally).
        counts = VGroup()
        for k, group in enumerate(outcomes_by_k):
            cnt = MathTex(str(len(group)), font_size=44, color=colors[k]).next_to(
                columns[k], DOWN, buff=0.4
            )
            counts.add(cnt)
        # Center counts as a row.
        counts_row_y = counts[0].get_y()
        for k in range(4):
            counts[k].set_y(counts_row_y)

        self.play(
            LaggedStart(*[Write(c) for c in counts], lag_ratio=0.2),
            run_time=1.6,
        )
        self.wait(0.4)

        # THE REVEAL — counts morph into the abstract binomial coefficients.
        abstract = VGroup()
        for k in range(4):
            sym = MathTex(rf"\binom{{3}}{{{k}}}", font_size=44, color=colors[k])
            sym.move_to(counts[k].get_center() + DOWN * 0.8)
            abstract.add(sym)

        self.play(
            *[
                ReplacementTransform(counts[k].copy(), abstract[k])
                for k in range(4)
            ],
            run_time=2.0,
        )
        # Indicate the correspondence: tallied count IS the binomial.
        self.play(
            *[Indicate(abstract[k], color=colors[k]) for k in range(4)],
            run_time=1.2,
        )
        self.wait(2.0)  # dwell

        # Cleanup
        self.play(
            FadeOut(VGroup(title, headers, columns, counts, abstract)),
            run_time=0.7,
        )
