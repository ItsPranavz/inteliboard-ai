---
id: options-payoff
category: composition
name: Options payoff diagram (long call / iron condor / spread)
topic_keywords: [options payoff, iron condor, long call, short call, put, options greeks, strike price, breakeven, options strategy, options profit loss, delta gamma theta]
manim_primitives: [Axes, axes.plot_line_graph, axes.c2p, Polygon, Dot, Line, DashedLine, Text]
duration_s: 12
narrative_pattern: before-after-split
pedagogical_role: example
---

# Options Payoff Diagram (piecewise-linear, NOT a curve)

**When to use this composition**: Any options strategy — long call, short
put, vertical spread, iron condor, butterfly, straddle, strangle. Also
applies to any payoff/return function that is piecewise linear:
insurance contracts, deductibles, bonus structures.

**Most common failure (avoided by this template)**: The LLM draws a
smooth curve (parabola, sine, etc.) when the payoff should be piecewise
linear. An iron condor payoff has a **flat top between the two short
strikes, sloped wings down to the long strikes, and flat floors outside.**
Same for long call: flat at -premium below the strike, then linear at +1
slope above. Drawing this as a parabola is the canonical wrong-shape bug.

**What it visualizes**: Stock-price-vs-payoff axes; piecewise-linear
curve drawn via `axes.plot_line_graph` on the strike points + outer
limits; vertical dashed lines at each strike; a horizontal dashed line
at zero for breakeven reference; colored zones above/below zero (green
= profit, red = loss); strike labels.

**Pattern overview**:
1. Set up Axes with x = stock price (5 above and below the strikes),
   y = payoff (room for ±max profit/loss).
2. Compute the strike points + outer limits as a list of (x, y) tuples.
3. Use `axes.plot_line_graph(x_values=..., y_values=..., line_color=...)`
   to draw the piecewise-linear payoff. **Critical: pass `add_vertex_dots=True`**
   so the strike corners are visible.
4. Draw vertical `DashedLine`s at each strike via `axes.c2p(strike, y_min)` to
   `axes.c2p(strike, y_max)`.
5. Horizontal dashed line at y=0 across the plot.
6. Color the profit zone (`axes.get_area` between curve and y=0 where curve > 0)
   green; loss zone red.
7. Label each strike with `Text("K1=90", font_size=18).next_to(axes.c2p(90, 0), DOWN)`.
8. Animate sections: first draw axes + curve, then strikes appear with
   `LaggedStart(*[Create(line) for line in vlines])`, then profit/loss zones
   fade in, then strike labels.

**Why this is an aha moment**

The piecewise linearity IS the math — each kink corresponds to an option
contract becoming "in the money". The horizontal floor is "your loss is
capped at the premium you paid"; the sloped wings are "every dollar move
beyond the strike is one dollar of P&L"; the flat top is "you've maxed
out on this leg". When the viewer sees the shape, the strategy clicks.

**Snippet for prompt injection**:
```python
# Iron condor: long P at 85, short P at 95, short C at 105, long C at 115
# Premium received: $2 net.
axes = Axes(
    x_range=[80, 120, 5], y_range=[-12, 6, 2],
    x_length=9, y_length=4.5,
    axis_config={"include_numbers": True, "label_constructor": Text, "font_size": 16},
)
self.add(axes)

# Piecewise-linear payoff in DATA space:
#   below 85: loss caps at -8 (10 wing - 2 premium)
#   85 → 95: rises linearly from -8 to +2
#   95 → 105: flat at +2 (max profit = premium)
#   105 → 115: falls linearly from +2 to -8
#   above 115: loss caps at -8
strikes_x = [80, 85, 95, 105, 115, 120]
payoff_y  = [-8, -8,  2,  2,  -8, -8]
payoff = axes.plot_line_graph(
    x_values=strikes_x, y_values=payoff_y,
    line_color=BLUE_C, stroke_width=4,
    add_vertex_dots=True, vertex_dot_radius=0.06,
)
self.play(Create(payoff), run_time=2)

# Vertical strike lines.
for k in [85, 95, 105, 115]:
    vline = DashedLine(axes.c2p(k, -10), axes.c2p(k, 5), color=GRAY_B, stroke_width=2)
    self.play(Create(vline), run_time=0.3)

# Zero-payoff reference.
zero = DashedLine(axes.c2p(80, 0), axes.c2p(120, 0), color=WHITE, stroke_width=1)
self.add(zero)

# Strike labels.
labels = VGroup(*[
    Text(f"K={k}", font_size=18).next_to(axes.c2p(k, -10), DOWN, buff=0.15)
    for k in [85, 95, 105, 115]
])
self.play(LaggedStartMap(FadeIn, labels), run_time=1.0)
self.wait(2.0)
```

**Pitfalls**:
- **NEVER use `axes.plot(lambda x: ...)`** to draw a piecewise payoff —
  that takes a continuous function and the result will be a smooth curve
  through the corners, not piecewise linear. Use `plot_line_graph` with
  explicit (x, y) point lists.
- **NEVER label using `MathTex(r"K_1")`** when latex is unavailable —
  use `Text("K1=85", font_size=18)` instead.
- **Match strikes to scenario**: if the narration says "long call at 100",
  the kink in the payoff MUST be at x=100, not x=95 or anywhere else.
  Numerical disagreement is the second-most-common bug after wrong shape.
