---
id: layer-by-layer-fourier
category: composition
name: Square wave built layer by layer from sinusoids
topic_keywords: [fourier series, harmonic, sinusoid, square wave, frequency, layer by layer, decomposition, signal]
manim_primitives: [Axes, axes.plot, ValueTracker, always_redraw, MathTex, LaggedStart]
duration_s: 14
narrative_pattern: layer-by-layer
pedagogical_role: derivation
---

# Layer-by-Layer Fourier Reconstruction

**When to use this composition**: Any decomposition where adding components one at a time approaches the target. Fourier series, Taylor approximations (orthogonal pattern in taylor-series catalog entry), Riemann sums, neural-net layer effects. The pattern: show the target faintly, then add components one by one, each time the running sum gets closer.

**What it visualizes**: A faint dotted line of the target square wave. Then the first harmonic sin(x) is drawn (poor fit). Then 3sin + (1/3)sin(3x) — better. Then add (1/5)sin(5x) — better still. Each harmonic appears in its own color; the running-sum approximation gets re-drawn after each addition, gradually matching the dotted target.

**Pattern overview**:
1. Plot the target square wave as a faint dotted line on Axes.
2. For each harmonic k = 1, 3, 5, 7:
   - Plot the harmonic by itself in a unique color (with brief flash).
   - Compute the running sum so far.
   - ReplacementTransform the previous approximation into the new one.
   - Add the harmonic to a small "legend" stack.
3. After 4 harmonics, the approximation visibly resembles the square wave.
4. Indicate the final approximation.
5. Dwell.

**Why this is an aha moment**

Fourier series feels mystical when introduced as "any periodic function = sum of sinusoids." The layer-by-layer build shows it AS an inevitable construction: the first sinusoid is bad, but each correction makes it closer. The viewer SEES the approximation converge. The mystical fact becomes the obvious result of a visible process.

**Snippet for prompt injection**:
```python
axes = Axes(x_range=[-PI, PI, PI/2], y_range=[-1.5, 1.5, 0.5], x_length=8, y_length=3.5)
def partial(n_terms):
    return lambda x: sum((4/PI) * np.sin((2*k+1)*x) / (2*k+1) for k in range(n_terms))

target = axes.plot(lambda x: 1.0 if x > 0 else -1.0, x_range=[-PI+0.01, PI-0.01],
                   color=GRAY_B, stroke_width=2, use_smoothing=False).set_stroke(opacity=0.5)
self.add(target)

current = axes.plot(partial(1), color=BLUE_C, x_range=[-PI, PI])
self.play(Create(current), run_time=1.2)
for n in (2, 3, 4):
    new = axes.plot(partial(n), color=BLUE_C, x_range=[-PI, PI])
    self.play(ReplacementTransform(current, new), run_time=1.4)
    current = new
self.play(Indicate(current, color=YELLOW_D), run_time=1.0)
self.wait(2.0)
```

**Pitfall**: `axes.plot(...)` for piecewise / discontinuous functions like the square wave needs `use_smoothing=False` or the corners blur. Also: the y_range should be a bit wider than the function's extremes to avoid clipping at boundary samples (Fourier overshoots near discontinuities — Gibbs phenomenon).
