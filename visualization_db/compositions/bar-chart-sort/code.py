from manim import *


class BarChartSort(Scene):
    """Bubble sort on five bars; comparisons highlighted, swaps animated."""

    def construct(self):
        title = Text("Bubble sort — compare and swap adjacent bars", font_size=28, color=BLUE_C).to_edge(UP, buff=0.4)
        self.play(Write(title), run_time=1.0)

        # Build bars manually (BarChart does its own thing; for clean swaps
        # we want full control over each bar's identity and position).
        values = [4, 1, 5, 2, 3]
        n = len(values)
        slot_width = 1.0
        slot_buff = 0.25
        baseline_y = -2.0
        unit_h = 0.55

        def make_bar(value, slot):
            x = (slot - (n - 1) / 2) * (slot_width + slot_buff)
            rect = Rectangle(
                width=slot_width, height=value * unit_h,
                color=BLUE_C, fill_opacity=0.7, stroke_width=2,
            )
            rect.move_to([x, baseline_y + value * unit_h / 2, 0])
            label = MathTex(str(value), font_size=28).move_to([x, baseline_y - 0.35, 0])
            return rect, label

        # bars[i] is the bar currently at slot i.
        bars = []
        labels = []
        for i, v in enumerate(values):
            rect, label = make_bar(v, i)
            bars.append(rect)
            labels.append(label)

        self.play(LaggedStart(*[FadeIn(b) for b in bars], lag_ratio=0.1), run_time=1.4)
        self.play(LaggedStart(*[Write(l) for l in labels], lag_ratio=0.05), run_time=0.8)

        # Bubble sort loop. We track the permutation explicitly via the bars list.
        cur_values = list(values)
        passes_done = 0
        for end in range(n - 1, 0, -1):
            for i in range(end):
                # Highlight the pair under comparison.
                self.play(
                    bars[i].animate.set_color(YELLOW_D),
                    bars[i + 1].animate.set_color(YELLOW_D),
                    run_time=0.25,
                )
                if cur_values[i] > cur_values[i + 1]:
                    # Swap by animating each bar to the other's x-position.
                    pos_i = bars[i].get_center()
                    pos_ip = bars[i + 1].get_center()
                    label_pos_i = labels[i].get_center()
                    label_pos_ip = labels[i + 1].get_center()
                    self.play(
                        bars[i].animate.move_to([pos_ip[0], pos_i[1], 0]),
                        bars[i + 1].animate.move_to([pos_i[0], pos_ip[1], 0]),
                        labels[i].animate.move_to([label_pos_ip[0], label_pos_i[1], 0]),
                        labels[i + 1].animate.move_to([label_pos_i[0], label_pos_ip[1], 0]),
                        run_time=0.35,
                    )
                    bars[i], bars[i + 1] = bars[i + 1], bars[i]
                    labels[i], labels[i + 1] = labels[i + 1], labels[i]
                    cur_values[i], cur_values[i + 1] = cur_values[i + 1], cur_values[i]
                # Reset color.
                self.play(
                    bars[i].animate.set_color(BLUE_C),
                    bars[i + 1].animate.set_color(BLUE_C),
                    run_time=0.15,
                )
            # Mark the now-locked-in last bar green.
            self.play(bars[end].animate.set_color(GREEN_C), run_time=0.2)
            passes_done += 1
            if passes_done >= 3:
                # Cap so the demo stays under ~12s; remaining bars get colored.
                break
        # Color any remaining bars green for visual completion.
        self.play(*[b.animate.set_color(GREEN_C) for b in bars], run_time=0.4)
        self.wait(0.8)
        self.play(FadeOut(VGroup(title, *bars, *labels)), run_time=0.7)
