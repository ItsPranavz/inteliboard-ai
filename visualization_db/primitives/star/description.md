---
id: star
category: primitive
name: Star (n-pointed)
topic_keywords: [star, accent, rating, focal marker, badge, special highlight]
manim_primitives: [Star, SpinInFromNothing, Indicate]
duration_s: 6
narrative_pattern: foundational
pedagogical_role: primitive
---

# Star

**When to use**: Accent / focal markers, ratings (5-point), special highlights, distinguishing one node in a diagram. Adjustable point count via `n=`.

**Pairs well with**: SpinInFromNothing (spinning reveal), Indicate (pulse), Flash (radiate emphasis lines), VGroup of stars for "rating" displays.

**Snippet for prompt injection**:
```python
s = Star(n=5, outer_radius=1.0, color=YELLOW_D, fill_opacity=0.7)
self.play(SpinInFromNothing(s))
self.play(Indicate(s, scale_factor=1.3, color=YELLOW_D))
```

**Pitfall**: `outer_radius` controls the spike length; the inner radius (concavity) is controlled by `density` parameter (default `density=2`). For very pointy stars use `density=2`; for chunky ones use `density=1.4`.
