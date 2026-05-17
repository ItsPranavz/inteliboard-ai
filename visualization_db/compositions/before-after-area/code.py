from manim import *


class BeforeAfterArea(Scene):
    """a(b+c) = ab + ac, shown as a rectangle partitioned two ways.

    The left rectangle is a × (b+c) as one block. The right is the same
    total area, split into a×b and a×c. The Indicate ping-pong ties the
    algebraic terms to the geometric regions — color carries meaning.
    """

    def construct(self):
        title = Text(
            "Distributive law as area: a(b+c) = ab + ac",
            font_size=26,
            color=BLUE_C,
        ).to_edge(UP, buff=0.4)
        self.play(Write(title), run_time=1.0)

        # Heights and widths in scene units.
        a_height = 1.5
        b_width = 2.4
        c_width = 1.6
        total_width = b_width + c_width

        # ---- LEFT: unified rectangle a × (b+c) ----
        left_rect = Rectangle(
            width=total_width, height=a_height,
            color=WHITE, stroke_width=3,
        )
        left_group = VGroup(left_rect).move_to(LEFT * 3.2 + DOWN * 0.3)

        brace_height = Brace(left_rect, LEFT, buff=0.1)
        a_label = brace_height.get_tex("a").scale(0.8)
        brace_width = Brace(left_rect, DOWN, buff=0.1)
        bc_label = brace_width.get_tex("b+c").scale(0.8)

        left_eq = MathTex("a", "(", "b", "+", "c", ")", font_size=44).next_to(
            brace_width, DOWN, buff=0.35
        )

        self.play(Create(left_rect), run_time=1.0)
        self.play(
            GrowFromCenter(brace_height), Write(a_label),
            GrowFromCenter(brace_width), Write(bc_label),
            run_time=1.2,
        )
        self.play(Write(left_eq), run_time=0.8)
        self.wait(0.6)

        # ---- RIGHT: split rectangles ab (blue) + ac (green) ----
        ab_rect = Rectangle(
            width=b_width, height=a_height,
            color=BLUE_C, fill_opacity=0.35, stroke_width=3,
        )
        ac_rect = Rectangle(
            width=c_width, height=a_height,
            color=GREEN_C, fill_opacity=0.35, stroke_width=3,
        )
        split_group = VGroup(ab_rect, ac_rect).arrange(RIGHT, buff=0.25).move_to(
            RIGHT * 3.2 + DOWN * 0.3
        )

        ab_inner = MathTex("ab", color=BLUE_C).scale(0.9).move_to(ab_rect.get_center())
        ac_inner = MathTex("ac", color=GREEN_C).scale(0.9).move_to(ac_rect.get_center())

        right_eq = MathTex("a", "b", "+", "a", "c", font_size=44).next_to(
            split_group, DOWN, buff=0.6
        )
        right_eq[0:2].set_color(BLUE_C)
        right_eq[3:5].set_color(GREEN_C)

        # The reveal: split appears alongside the unified rect.
        self.play(
            Create(ab_rect), Create(ac_rect),
            run_time=1.2,
        )
        self.play(Write(ab_inner), Write(ac_inner), run_time=0.8)
        self.play(Write(right_eq), run_time=0.9)
        self.wait(0.5)

        # ---- Indicate ping-pong: term ↔ region correspondence ----
        self.play(
            Indicate(right_eq[0:2], color=BLUE_C, scale_factor=1.2),
            Indicate(ab_rect, color=BLUE_C, scale_factor=1.05),
            Indicate(ab_inner, color=BLUE_C, scale_factor=1.15),
            run_time=1.0,
        )
        self.play(
            Indicate(right_eq[3:5], color=GREEN_C, scale_factor=1.2),
            Indicate(ac_rect, color=GREEN_C, scale_factor=1.05),
            Indicate(ac_inner, color=GREEN_C, scale_factor=1.15),
            run_time=1.0,
        )

        # Final equality bridge between the two equations.
        bridge = MathTex("=", font_size=44).move_to(
            (left_eq.get_right() + right_eq.get_left()) / 2 + DOWN * 0.05
        )
        self.play(Write(bridge), run_time=0.6)
        self.wait(2.0)  # dwell on the side-by-side correspondence

        # Cleanup
        everything = VGroup(
            title, left_rect, brace_height, a_label, brace_width, bc_label,
            left_eq, ab_rect, ac_rect, ab_inner, ac_inner, right_eq, bridge,
        )
        self.play(FadeOut(everything), run_time=0.6)
