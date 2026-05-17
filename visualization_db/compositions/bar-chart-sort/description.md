---
id: bar-chart-sort
category: composition
name: Bubble sort visualization
topic_keywords: [bubble sort, sorting algorithm, comparison, swap, in-place, computer science]
manim_primitives: [Rectangle, VGroup, Transform, set_color, animate.move_to]
duration_s: 13
narrative_pattern: lagged-decomposition
pedagogical_role: example
---

# Bubble Sort Visualization

**When to use this composition**: Teaching sorting algorithms — show comparison-and-swap behavior on a small array of bars.

**What it visualizes**: Five bars of varying heights. Each comparison turns the candidate pair YELLOW_D; if a swap is needed, both bars (and their numeric labels) animate to each other's x-position. After a full pass the rightmost bar locks in (turns GREEN_C). Caps at 3 passes to fit the duration budget.

**Pattern overview**:
1. Build a list of `Rectangle`s with heights proportional to values, plus `MathTex` labels beneath.
2. Track positions via `bars[i]` (a list whose i-th entry is the bar currently at slot i).
3. For each comparison: animate both bars to YELLOW_D, swap if needed (animating `move_to` for both bars + labels), reset to BLUE_C.
4. After each pass, mark `bars[end]` GREEN_C (locked-in).

**Snippet for prompt injection**:
```python
def make_bar(value, slot, n, baseline_y, slot_width=1.0, buff=0.25):
    x = (slot - (n - 1) / 2) * (slot_width + buff)
    return Rectangle(width=slot_width, height=value * 0.55,
                     color=BLUE_C, fill_opacity=0.7).move_to([x, baseline_y + value * 0.275, 0])
# Swap animation:
self.play(
    bars[i].animate.move_to([pos_ip[0], pos_i[1], 0]),
    bars[i+1].animate.move_to([pos_i[0], pos_ip[1], 0]),
)
bars[i], bars[i+1] = bars[i+1], bars[i]
```

**Pitfall**: ManimCE's `BarChart` is a single VGroup whose internals are hard to permute mid-scene. For sortable visuals, build bars yourself out of Rectangles so each is its own Mobject and `animate.move_to` works.
