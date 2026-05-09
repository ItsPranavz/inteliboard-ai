from manim import *


class GradientDescent(Scene):
    """Ball stepping down a parabola, taking discrete gradient steps."""

    def construct(self):
        title = Text("Gradient descent: roll downhill, step by step", font_size=28, color=BLUE_C).to_edge(UP, buff=0.4)
        self.play(Write(title), run_time=1.0)

        axes = Axes(
            x_range=[-3, 3, 1],
            y_range=[0, 5, 1],
            x_length=8,
            y_length=4.2,
            axis_config={"include_numbers": True, "font_size": 20, "stroke_width": 2},
        ).shift(DOWN * 0.3)
        f = lambda x: 0.5 * x**2 + 0.5
        f_prime = lambda x: x

        curve = axes.plot(f, color=BLUE_C, x_range=[-2.8, 2.8], stroke_width=4)
        curve_label = MathTex(r"f(x) = \tfrac{1}{2} x^2 + \tfrac{1}{2}", color=BLUE_C).scale(0.65).next_to(axes.c2p(2.5, f(2.5)), UR, buff=0.05)

        self.play(Create(axes), run_time=1.0)
        self.play(Create(curve), Write(curve_label), run_time=1.4)

        # Discrete descent: x_{k+1} = x_k - lr * f'(x_k). lr=0.5 → x halves each step.
        lr = 0.5
        xs = [-2.5]
        while abs(xs[-1]) > 0.05 and len(xs) < 8:
            xs.append(xs[-1] - lr * f_prime(xs[-1]))
        # xs ≈ [-2.5, -1.25, -0.625, -0.3125, -0.156, ...]

        dots = []
        arrows = []
        prev_dot = None
        for i, x in enumerate(xs):
            dot = Dot(axes.c2p(x, f(x)), color=YELLOW_D, radius=0.1)
            dots.append(dot)
            if prev_dot is not None:
                arr = Arrow(
                    prev_dot.get_center(), dot.get_center(),
                    color=GREEN_C, buff=0, stroke_width=4,
                    max_tip_length_to_length_ratio=0.25,
                )
                arrows.append(arr)
            prev_dot = dot

        # Start dot fades in, then each subsequent step is shown with the
        # arrow first (the gradient step) then the new dot.
        self.play(FadeIn(dots[0], scale=1.5), run_time=0.5)
        step_caption = Text("step 1", font_size=22, color=GREEN_C).to_corner(UR, buff=0.4)
        self.play(Write(step_caption), run_time=0.4)
        for i, (arr, dot) in enumerate(zip(arrows, dots[1:]), start=1):
            self.play(GrowArrow(arr), run_time=0.45)
            self.play(FadeIn(dot, scale=1.3), run_time=0.35)
            new_caption = Text(f"step {i}", font_size=22, color=GREEN_C).to_corner(UR, buff=0.4)
            if i < len(arrows):
                self.play(Transform(step_caption, new_caption), run_time=0.2)
        # Highlight convergence at the minimum.
        min_label = MathTex(r"x \to 0", color=YELLOW_D).scale(0.7).next_to(dots[-1], UR, buff=0.15)
        self.play(Write(min_label), Indicate(dots[-1], color=YELLOW_D, scale_factor=1.4), run_time=1.2)
        self.wait(1.0)

        all_objs = VGroup(title, axes, curve, curve_label, step_caption, min_label, *dots, *arrows)
        self.play(FadeOut(all_objs), run_time=0.7)
