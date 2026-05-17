---
id: zoom-into-curve
category: composition
name: Zoom into a curve to reveal local linearity
topic_keywords: [derivative, tangent line, local linearity, zoom, microscope, smooth function, calculus]
manim_primitives: [MovingCameraScene, Axes, axes.plot, Dot, save_state, camera.frame, Restore]
duration_s: 13
narrative_pattern: zoom-reveal
pedagogical_role: derivation
---

# Zoom Into a Curve

**When to use this composition**: Building intuition for the derivative — that a differentiable function is *locally linear*. Also useful for self-similarity (fractals), continuity arguments, and any "look closer to see the structure" reveal.

**What it visualizes**: A curve (e.g. y = sin(x) or y = x³ − x) plotted on Axes at normal scale. A Dot marks a point of interest. The camera zooms in (camera.frame width shrinks 6 → 0.4 over ~2.5s), centered on the dot. At full zoom, the curve and a tangent line are visually indistinguishable in the small window — local linearity revealed. Camera restores to wide view.

**Pattern overview**:
1. **MUST extend MovingCameraScene**, not Scene. The camera frame is a mobject only in MovingCameraScene.
2. Set up Axes + curve at normal scale.
3. Place a Dot at (x₀, f(x₀)) and a tangent line whose slope = f′(x₀).
4. `self.camera.frame.save_state()` — capture the wide view.
5. Animate `self.camera.frame.animate.set(width=W).move_to(dot)` with W small (0.4–1.0).
6. Hold (self.wait(2.0)) — the dwell where the viewer sees the curve and the tangent overlap.
7. `Restore(self.camera.frame)` to return to wide view.

**Why this is an aha moment**

Students are told "the derivative is the slope of the tangent line" and they take it on faith. The zoom turns the abstraction into a perception: the closer you look, the more the curve LOOKS LIKE A LINE — and that line's slope IS the derivative. The reveal is physical, not algebraic.

**Snippet for prompt injection**:
```python
class ZoomCurve(MovingCameraScene):
    def construct(self):
        axes = Axes(x_range=[-3, 3, 1], y_range=[-2, 2, 1], x_length=8, y_length=4.5)
        curve = axes.plot(lambda x: np.sin(x), color=BLUE_C, x_range=[-3, 3])
        x0 = 1.0
        dot = Dot(axes.c2p(x0, np.sin(x0)), color=YELLOW_D)
        slope = np.cos(x0)
        tangent = axes.plot(lambda x: slope*(x-x0) + np.sin(x0),
                            color=YELLOW_D, x_range=[x0-1.0, x0+1.0])
        self.play(Create(axes), Create(curve), run_time=2.0)
        self.play(FadeIn(dot), Create(tangent), run_time=1.0)
        self.camera.frame.save_state()
        self.play(self.camera.frame.animate.set(width=1.5).move_to(dot),
                  run_time=2.5)
        self.wait(2.0)
        self.play(Restore(self.camera.frame), run_time=2.0)
```

**Pitfall**: `Scene` does NOT allow camera.frame manipulation. Must declare `class Foo(MovingCameraScene)`. Also: if you reduce frame width to below ~0.2 the curve stroke gets noticeably thick — keep zoom width ≥ 0.3 for clean visuals. Reset color/opacity on Restore: `self.camera.frame.set_color(BLACK)` if the frame becomes visible during animation.
