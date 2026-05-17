---
id: vector
category: primitive
name: Vector (origin-anchored arrow)
topic_keywords: [vector, magnitude direction, force, velocity, basis, coordinates]
manim_primitives: [Vector, NumberPlane, GrowArrow, MathTex]
duration_s: 7
narrative_pattern: foundational
pedagogical_role: primitive
---

# Vector (origin-anchored arrow)

**When to use**: Mathematical vectors anchored at the origin — basis vectors î/ĵ, displacement, velocity, force diagrams, anything with magnitude AND direction. `Vector(direction)` is shorthand for `Arrow(ORIGIN, direction)`.

**Pairs well with**: NumberPlane (coordinate context), GrowArrow (reveal), MathTex `\vec{a}` labels, `vec.coords_to_point` for tail-to-tip placement.

**Snippet for prompt injection**:
```python
plane = NumberPlane(x_range=[-3.5, 3.5, 1], y_range=[-2.5, 2.5, 1])
v1 = Vector([2, 1.5], color=BLUE_C).shift(plane.get_center())
label = MathTex(r"\vec{a} = (2, 1.5)", color=BLUE_C).next_to(v1.get_end(), UR)
self.play(Create(plane), GrowArrow(v1), Write(label))
```

**Pitfall**: `Vector(direction)` anchors at the SCENE origin (0,0,0), not the plane's. If your plane is shifted, also `.shift(plane.get_center())`. For tail-to-tail addition use `Arrow(plane.c2p(0,0), plane.c2p(2,1.5))`.
