---
id: parametric-function
category: primitive
name: ParametricFunction
topic_keywords: [parametric, curve, lissajous, spiral, circle, trajectory]
manim_primitives: [ParametricFunction, Create]
duration_s: 6
narrative_pattern: foundational
pedagogical_role: primitive
---

# ParametricFunction

**When to use**: Any curve defined as (x(t), y(t)) — circles, spirals, lissajous figures, particle trajectories. More general than `axes.plot` (which is y as a function of x).

**Pairs well with**: Create / Write, MoveAlongPath (a Dot riding the curve), TracedPath.

**Snippet for prompt injection**:
```python
import numpy as np
curve = ParametricFunction(
    lambda t: np.array([1.6 * np.cos(t), 1.6 * np.sin(t), 0]),
    t_range=[0, TAU, 0.01], color=BLUE_C,
)
self.play(Create(curve), run_time=2)
```

**Pitfall**: `t_range` must include a step (third element) for accurate sampling; default is too coarse for fast oscillations.
