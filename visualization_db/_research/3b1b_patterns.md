# 3Blue1Brown Visualization Patterns & Primitives Database

**Author Note**: This catalog extracts reusable visualization patterns and primitive patterns from Grant Sanderson's 3Blue1Brown video repository (https://github.com/3b1b/videos). These are primarily ManimGL patterns; many are translatable to ManimCE with minor API adjustments.

**Target Use**: LLM-driven Manim animation generation for explaining mathematical concepts.

---

## Section A: Topic → Visualization Mappings

A comprehensive table of what visualization technique 3b1b uses to explain each mathematical concept. Each row includes the specific Manim primitives and animations employed.

| Concept | Best Visualization | Manim Primitives | Source File |
|---|---|---|---|
| Linear transformation (2D) | Grid plane + basis vectors morphing | `NumberPlane`, `ApplyFunction`, `Arrow`, `Transform` with `path_func` | `_2015/matrix_as_transform_2d.py` |
| Matrix as transformation | Grid deformation + tracked basis vectors (i, j) | `NumberPlane`, `ApplyPointwiseFunction`, `Arrow.remove_tip()/.add_tip()`, `Mobject.align_data_and_family()` | `_2015/matrix_as_transform_2d.py` |
| Eigenvector/Eigenvalue | Grid transform + highlighted diagonal/off-diagonal with colored rectangles | `NumberPlane`, `SurroundingRectangle`, `VShowPassingFlash` for determinant path | `_2021/quick_eigen.py` |
| Determinant visualization | Parallelogram area animation + path flash through matrix entries | `ApplyPointwiseFunction`, `VShowPassingFlash`, colored entry highlighting | `_2021/quick_eigen.py` |
| Circle area = πr² | Ring unwrapping + concentric circles with labeled dr | `Circle`, `get_ring()`, `Brace`, `LaggedStartMap`, color gradients | `_2017/eoc/chapter1.py` |
| Derivative as slope | Tangent line tracking parametric curve + zoomed view of instantaneous rate | `ParametricFunction`, `Line`, `Tangent` line animation, zoom regions | `_2017/eoc/chapter2.py` |
| Fourier transform | Time-domain graph → frequency-domain peaks via FFT visualization | `FunctionGraph`, `Axes`, `VMobject.set_points_smoothly()` for curve fitting | `_2018/fourier.py` |
| Vector field flow lines | Streamlines + arrows showing vector at each point, colored by magnitude | Vector field function, `Arrow` arrays, adaptive stroke widths by magnitude | `_2018/div_curl.py` |
| Divergence (sources/sinks) | Vector field with expanding/contracting circle of arrows | `negative_gradient()`, custom field functions, radial arrow patterns | `_2018/div_curl.py` |
| Curl (circulation) | Rotating vector field with circular flow arrows | `two_d_curl()` helper, circular arrow patterns around point | `_2018/div_curl.py` |
| Matrix-vector product | Row-by-row dot product highlighting with animated entry updates | `SurroundingRectangle`, `ShowIncreasingSubsets`, `UpdateFromAlphaFunc` | `_2024/transformers/helpers.py` |
| Attention mechanism | Words → context rectangles → embeddings → connection lines (weighted) | `SurroundingRectangle`, `Arrow` with custom path_arc and variable stroke | `_2024/transformers/attention.py` |
| Neural network layer | Stacked embedding vectors → dense block cube → next layer | `NumericEmbedding` (custom), `Cube` with `set_shading()`, `set_floor_plane()` | `_2024/transformers/network_flow.py` |
| Embedding dimension | Numeric vector → collapsed symbol with dimension label | `VGroup`, `CountInFrom`, `bake_mobject_into_vector_entries()` animation | `_2024/transformers/attention.py` |
| Probability distribution | Pie chart or stacked bars colored by probability, animated from uniform | Colored rectangles, `LaggedStartMap`, height-based probability encoding | `_2018/eop/bayes.py` |
| Sample space | Organized grid/table of outcomes with subsets highlighted | VGroup arrangement, `SurroundingRectangle` for subsets, selective coloring | `_2018/eop/bayes.py` |
| Playing cards (discrete objects) | Scaled-down cards in deck, dealt with staggered timing to positions | `PlayingCard` (custom), `generate_target()`, `MoveToTarget`, lag_ratio | `_2018/eop/bayes.py` |
| Sequence animation reveal | Items fade/grow one by one with sequential timing | `LaggedStartMap`, `LaggedStart`, `lag_ratio` parameter | Multiple files |
| Equation step-through | Highlight parts of equation as they're discussed/transformed | `tex_to_color_map`, `set_color_by_tex()` via slicing, `Transform` between versions | `_2021/quick_eigen.py` |
| Nonlinear transformation | Curved grid lines showing deviation from linearity | `ApplyPointwiseFunction` with sinusoidal/custom functions, line curvature | `_2015/matrix_as_transform_2d.py` |
| Geometric construction (ring cross-section) | Unwrap ring into rectangle, compute area formula | `get_ring()`, polygon decomposition, dimensional annotation | `_2017/eoc/chapter1.py` |
| Pi creature conversation | Characters with speech bubbles, expressions, and looks | `PiCreatureScene`, `student_says()`, `teacher_says()`, `.change_mode()` | `_2017/eoc/chapter*.py` |
| Text annotation on mobject | Label floating/attached to moving object via updater | `next_to()`, positioning relative to mobject, custom `always_redraw` | `_2017/eoc/chapter1.py` |
| Parameter tracking with slider | Variable updates numberline/graph in real-time as parameter changes | `ValueTracker`, updater lambda, `always_redraw` VMobject | Standard pattern |
| Brace + label for dimension | Dimension line with curly brace and adjacent label | `Brace()`, `get_text()`, height/width matching | `_2017/eoc/chapter1.py` |
| Polygon with 3D depth effect | Prism: front polygon + side faces + back polygon | `Polygon`, `shift()` by depth vector, stacked z-ordering, `apply_depth_test()` | `_2021/quick_eigen.py` |
| Background rectangle for text | Solid/semi-transparent rectangle behind text for readability | `add_background_rectangle()`, `BackgroundRectangle()` with fill_opacity | `_2021/quick_eigen.py` |
| Shadow/glow effect | Concentric strokes of decreasing width around object | Multiple `copy()` with scaled stroke widths, opacity blending | `_2021/quick_eigen.py` |
| Network diagram (fully connected) | Nodes with all-to-all lines, widths/colors by weight | `VGroup` of `Circle` nodes + `Line` segments with random/computed stroke | `_2024/transformers/attention.py` |
| 3D camera animation | Frame reorientation with euler angles | `frame.animate.reorient()`, euler angle tuples, camera light source | `_2024/transformers/network_flow.py` |
| Interactive scene (click to reveal) | Scene responds to user input/time with progressive animation | `InteractiveScene`, frame manipulation, conditional rendering | `_2024/transformers/` series |
| Complex number rotation | Multiply by unit complex → rotate arrow on argand diagram | Complex multiplication as 2D rotation, `ApplyFunction`, angle_of_vector | Referenced in codebase |
| Taylor series accumulation | Add terms one by one to approximate function | Successively drawn `VMobject` graphs, `LaggedStart`, color coding by term | Recommended use case |

---

## Section B: Recurring Primitive Patterns

Code-level patterns 3b1b uses repeatedly across the codebase. Each includes when to use it and a code excerpt or paraphrase.

### 1. **ApplyFunction for Grid Transformation**
**When to use**: Animate a coordinate grid under a custom function (linear or nonlinear).

**Code Pattern** (`_2015/matrix_as_transform_2d.py` lines 234-236):
```python
def func(mobject):
    mobject.get_points()[:, :2] = np.dot(mobject.get_points()[:, :2], np.transpose(matrix))
    return mobject
self.play(ApplyFunction(func, self.number_plane, run_time=2.0, path_func=self.get_path_func(matrix)))
```
**Key point**: Modify raw point coordinates via NumPy; `path_func` smooths the rotation component.

---

### 2. **LaggedStartMap for Sequenced Reveals**
**When to use**: Animate a group of objects with staggered timing for dramatic effect.

**Code Pattern** (`_2024/transformers/attention.py` lines 24-25):
```python
self.play(LaggedStartMap(FadeIn, word_mobs, shift=0.5 * UP, lag_ratio=0.25))
```
**Key point**: `lag_ratio` controls delay between items (0.25 = each item starts 25% of animation after previous).

---

### 3. **SurroundingRectangle for Emphasis**
**When to use**: Draw a rectangle around a mobject to highlight it without modifying the original.

**Code Pattern** (`_2024/transformers/attention.py` lines 31-36):
```python
rect = SurroundingRectangle(word2mob[word])
rect.set_height(phrase_mob.get_height() + SMALL_BUFF, stretch=True)
rect.match_y(phrase_mob)
rect.set_stroke(GREY, 2)
rect.set_fill(GREY, 0.2)
```
**Key point**: Use `stretch=True` to preserve aspect ratio when resizing; `match_y()` aligns to parent.

---

### 4. **set_color_by_tex for Selective LaTeX Coloring**
**When to use**: Color specific parts of an equation without retyping; preserves mathematical rendering.

**Code Pattern** (`_2021/quick_eigen.py` lines 160-165):
```python
kw = {
    "tex_to_color_map": {
        "\\lambda_1": EIGEN_COLORS[0],
        "\\lambda_2": EIGEN_COLORS[1],
    }
}
equation = OldTex("...", **kw)
```
**Key point**: Pass `tex_to_color_map` dict at creation time or use `[slice].set_color()` post-creation.

---

### 5. **VGroup.arrange() for Aligned Layout**
**When to use**: Position a group of objects in a grid, line, or custom pattern.

**Code Pattern** (`_2018/eoc/bayes.py` lines 38-39):
```python
community_cards.arrange(RIGHT)
community_cards.move_to(self.community_cards_center)
```
**Key point**: `arrange(direction, buff=..., aligned_edge=...)` handles spacing; chain with `move_to()` for final position.

---

### 6. **save_state() and Restore for Reversible Animations**
**When to use**: Animate an object back to its original appearance without manually tracking changes.

**Code Pattern** (`_2018/eop/bayes.py` lines 68-69, 111):
```python
you.hand.save_state()
# ... animate hand changes ...
self.play(you.hand.restore)  # Animates back to saved state
```
**Key point**: Pairs with `.restore` animation or `Restore(mob)` animation group.

---

### 7. **NumberPlane.apply_matrix for Grid Transformation**
**When to use**: Apply a 2×2 linear transformation directly to a number grid.

**Code Pattern** (`_2021/quick_eigen.py` lines 95-97):
```python
grid = NumberPlane(faded_line_ratio=0)
grid.apply_matrix([[3, 1], [0, 2]])
grid.set_opacity(0.5)
```
**Key point**: Direct matrix application; faster than ApplyFunction for static scenes.

---

### 8. **Brace + Brace.get_text() for Labeled Dimensions**
**When to use**: Add dimension lines with text labels to diagrams.

**Code Pattern** (`_2017/eoc/chapter1.py` lines 94-95):
```python
self.radius_brace = Brace(self.radius_line, buff=SMALL_BUFF)
self.radius_label = self.radius_brace.get_text("$R$", buff=SMALL_BUFF)
```
**Key point**: Brace automatically orients perpendicular to mobject; chain `.get_text()` for labels.

---

### 9. **FadeTransform for Morphing Between Representations**
**When to use**: Fade out one representation while simultaneously fading in another (e.g., embedding → symbol).

**Code Pattern** (`_2024/transformers/attention.py` lines 205-207):
```python
LaggedStart(
    (FadeTransform(entry, sym) for entry in embedding.get_columns()[0]),
    lag_ratio=0.01,
)
```
**Key point**: More elegant than separate FadeOut + FadeIn; preserves position correspondence.

---

### 10. **VShowPassingFlash for Attention-Drawing Animation**
**When to use**: Highlight a path or region by flashing a bright color across it.

**Code Pattern** (`_2021/quick_eigen.py` lines 12-23):
```python
def det_path_anim(matrix, run_time=2):
    path = VMobject()
    path.set_points_smoothly([matrix.get_corner(UL), ...])
    path.set_stroke(BLUE, 3)
    return VShowPassingFlash(path, time_width=1, run_time=run_time, rate_function=linear)
```
**Key point**: `time_width` controls how long the flash "lingers"; great for showing calculation order.

---

### 11. **Indicate / Circumscribe for Object Emphasis**
**When to use**: Temporarily highlight a mobject with an animated border or enclosure.

**Code Pattern** (Referenced, not directly in excerpt):
```python
# ManimGL has Indicate and Circumscribe
# ManimCE has Circumscribe but Indicate may be named differently
self.play(Indicate(mobject, scale_factor=1.2, color=YELLOW))
```
**Key point**: Useful for drawing attention without permanent visual clutter.

---

### 12. **tex_to_color_map in Construction for Persistent Coloring**
**When to use**: Keep equation coloring consistent across multiple scenes/references.

**Code Pattern** (`_2021/quick_eigen.py` lines 55-66):
```python
t2c["\\lambda"] = EIGEN_COLORS[1]
mod_mat = Matrix(
    [["\\lambda", "..."], ...],
    element_to_mobject_config={"tex_to_color_map": t2c},
)
```
**Key point**: Propagate color mapping through nested mobject creation.

---

### 13. **LaggedStart for Grouped Sequential Animation**
**When to use**: Animate a sequence of related animations with delays (similar to LaggedStartMap but for heterogeneous animations).

**Code Pattern** (`_2024/transformers/attention.py` lines 127-134):
```python
self.play(
    LaggedStart(
        (self.bake_mobject_into_vector_entries(image, vect, group_type=Group)
         for image, vect in zip(images, image_vects)),
        group_type=Group,
        lag_ratio=0.2,
        run_time=4,
        remover=True
    ),
)
```
**Key point**: Generator expression allows custom animation per item; `remover=True` auto-removes animations.

---

### 14. **generate_target() + MoveToTarget for Staged Positioning**
**When to use**: Plan complex positions without immediately moving objects.

**Code Pattern** (`_2018/eop/bayes.py` lines 69-71):
```python
you.hand.generate_target()
for card in you.hand.target:
    card.set_height(community_cards.get_height())
self.play(MoveToTarget(you.hand))
```
**Key point**: Separates planning from execution; allows arbitrary modifications to `.target` before animation.

---

### 15. **always_redraw for Dynamic Label Following**
**When to use**: Keep a label or annotation attached to a moving object in real-time.

**Code Pattern** (Implicit in many scenes; explicit in updater patterns):
```python
# Via updater (ManimCE style):
label = Text("Value").add_updater(lambda m: m.next_to(tracked_mob, UP))
```
**Key point**: Use `add_updater()` in ManimCE or `always_redraw()` in ManimGL for continuous tracking.

---

### 16. **DrawBorderThenFill for Rectangle Reveal**
**When to use**: Draw a rectangle border before filling it (more visual impact than instant appearance).

**Code Pattern** (`_2024/transformers/attention.py` lines 62-64):
```python
self.play(
    LaggedStartMap(DrawBorderThenFill, adj_rects),
    Animation(adj_mobs),
)
```
**Key point**: Combines border stroke + fill animation; perfect for emphasis.

---

### 17. **Mobject.align_data_and_family() for Transform Compatibility**
**When to use**: Ensure two mobjects have identical structure before Transform animation.

**Code Pattern** (`_2015/matrix_as_transform_2d.py` lines 254-256):
```python
new_arrow = Arrow(..., color=arrow.get_color())
arrow.remove_tip()
new_arrow.remove_tip()
Mobject.align_data_and_family(arrow, new_arrow)
arrow.add_tip()
new_arrow.add_tip()
anims.append(Transform(arrow, new_arrow))
```
**Key point**: Required when arrow tips or compound mobjects must morph smoothly.

---

### 18. **FunctionGraph for Smooth Function Visualization**
**When to use**: Plot a function as a continuous curve (preferred over discrete scatter).

**Code Pattern** (`_2018/fourier.py` lines 72-77):
```python
func = lambda t : np.cos(2*TAU*t) + np.cos(3*TAU*t)
graph = FunctionGraph(func, x_min=0, x_max=5)
graph.stretch(0.25, 1)  # Compress y-axis for visual spacing
graph.set_color(BLUE)
```
**Key point**: LaTeX rendering with `stretch()` allows custom aspect ratios.

---

### 19. **ApplyPointwiseFunction for Nonlinear Transformations**
**When to use**: Apply a position-dependent function to every point in a mobject (nonlinear deformations).

**Code Pattern** (`_2015/matrix_as_transform_2d.py` lines 126-137):
```python
def squiggle(x_y_z):
    (x, y, z) = x_y_z
    return (x + np.sin(y), y + np.cos(x), z)

self.play(
    ApplyPointwiseFunction(squiggle, number_plane),
    *[ApplyMethod(mob.shift, squiggle(mob.get_center()) - mob.get_center())
      for mob in labels]
)
```
**Key point**: Must manually track and animate label positions separately.

---

### 20. **color_gradient() for Multi-Tone Coloring**
**When to use**: Create a smooth color transition across a group of objects.

**Code Pattern** (`_2017/eoc/chapter1.py` lines 187-189):
```python
colors = color_gradient(self.ring_colors, len(radii))
rings = VGroup(*[
    self.get_ring(radius, dR=dR, color=color)
    for radius, color in zip(radii, colors)
])
```
**Key point**: `color_gradient(color_list, num_steps)` produces interpolated palette.

---

### 21. **Integer / DecimalNumber with Updater for Live Value Display**
**When to use**: Show a numeric value that updates in real-time as parameters change.

**Code Pattern** (`_2024/transformers/attention.py` lines 105-107):
```python
dim_value = Integer(12288)
dim_value.next_to(brace, LEFT)
dim_value.set_color(YELLOW)
self.play(CountInFrom(dim_value, 0))  # Count up from 0
```
**Key point**: `Integer` is discrete; `DecimalNumber` shows fractional values. Both support `add_updater()`.

---

### 22. **Polygon / Polygon.append_vectorized_mobject() for Complex Shapes**
**When to use**: Construct compound polygonal shapes (e.g., rings as filled annuli).

**Code Pattern** (`_2021/quick_eigen.py` lines 37-52):
```python
def get_prism(verts, depth=2):
    result = VGroup()
    result.add(Polygon(*verts))
    zv = depth * OUT
    for v1, v2 in zip(verts, [*verts[1:], verts[0]]):
        result.add(Polygon(v1, v2, v2 + zv, v1 + zv))
    result.add(Polygon(*verts).shift(zv))
    for mob in list(result):
        m2 = mob.copy()
        m2.reverse_points()
        result.add(m2)  # For two-sided rendering
    return result
```
**Key point**: Explicit polygon construction for 3D depth; `reverse_points()` ensures both sides render.

---

### 23. **position_tex_mobject via next_to() for Equation Layout**
**When to use**: Position equation components relative to each other.

**Code Pattern** (`_2024/transformers/attention.py` lines 166-174):
```python
template = Tex(R"\vec{\textbf{E}}_{0}")
template[0].scale(1.5, about_edge=DOWN)
dec = template.make_number_changeable(0)
for n, rect in enumerate(all_rects, start=1):
    dec.set_value(n)
    sym = template.copy()
    sym.next_to(rect, DOWN, buff=0.75)
```
**Key point**: `next_to()` with `buff` parameter; `make_number_changeable()` for templating.

---

### 24. **Axes with coords_to_point() / point_to_number() for Coordinate Mapping**
**When to use**: Convert between data coordinates and screen positions (bidirectional).

**Code Pattern** (`_2018/fourier.py` lines 29-41):
```python
graph.set_points_smoothly([
    axes.coords_to_point(x, complex_to_real_func(y) / n_samples)
    for x, y in zip(frequencies, fft_output[:n_samples//2])
])
graph.underlying_function = lambda f: axes.y_axis.point_to_number(
    graph.point_from_proportion((f - f_min) / (f_max - f_min))
)
```
**Key point**: Decouples visual layout from data; reversible with `point_to_number()`.

---

### 25. **Cube and 3D Depth Rendering**
**When to use**: Visualize layers in 3D (common in neural network diagrams).

**Code Pattern** (`_2024/transformers/network_flow.py` lines 143-150):
```python
body = Cube(color=color, opacity=opacity)
body.deactivate_depth_test()
body.set_shape(width + size_buff, height + size_buff, depth)
body.set_shading(0.5, 0.5, 0.0)  # Shading factors: (x, y, z)
body.next_to(layer, OUT, buff=buff)
body.sort(lambda p: np.dot(p, [-1, 1, 1]))  # z-order sort
```
**Key point**: `deactivate_depth_test()` allows manual z-sorting; `set_shading()` adds 3D appearance.

---

### 26. **InteractiveScene for Frame Manipulation**
**When to use**: Respond to user interaction or animate camera movements in 3D.

**Code Pattern** (`_2024/transformers/network_flow.py` lines 40-44):
```python
def setup(self):
    super().setup()
    self.set_floor_plane("xz")
    self.camera.light_source.move_to([-10, 10, 15])
    self.camera.light_source.add_updater(lambda m: m.set_z(self.frame.get_z() + 10))
```
**Key point**: `self.frame` is camera; `set_floor_plane()` orients the ground plane; light source updater for dynamic shadows.

---

### 27. **VGroup.sort() for Z-ordering**
**When to use**: Control which mobjects appear in front/back by sorting points.

**Code Pattern** (`_2024/transformers/network_flow.py` line 149):
```python
body.sort(lambda p: np.dot(p, [-1, 1, 1]))
```
**Key point**: Sort by dot product with vector; higher values = drawn last (appear on top).

---

### 28. **AddUpdater for Continuous Synchronization**
**When to use**: Keep one mobject in sync with another as parameters change.

**Code Pattern** (General pattern, used throughout):
```python
label.add_updater(lambda m: m.next_to(tracked_object, UP))
```
**Key point**: Updater runs every frame; remove with `.remove_updater()` when done.

---

### 29. **Text() vs OldTexText for Language Flexibility**
**When to use**: 
- `Text()` for plain English, numbers, symbols.
- `OldTexText()` for LaTeX equations and complex math formatting.

**Code Pattern** (`_2024/transformers/attention.py` line 14):
```python
Text(phrase)  # Plain text
OldTex("$x^2$")  # LaTeX formula
OldTexText("Bold \\textbf{text}")  # Mixed text and LaTeX
```
**Key point**: `Text()` uses system fonts; `OldTex` uses LaTeX rendering (slower but higher quality for math).

---

### 30. **AnimationGroup and LaggedStart for Composite Animations**
**When to use**: Animate multiple sub-animations with synchronization.

**Code Pattern** (`_2024/transformers/attention.py` lines 203-215):
```python
LaggedStart(
    (AnimationGroup(
        LaggedStart(
            (FadeTransform(entry, sym) for entry in embedding.get_columns()[0]),
            lag_ratio=0.01,
            group_type=Group
        ),
        MoveToTarget(brackets),
        group_type=Group,
    )
    for sym, embedding, brackets in zip(...)),
    group_type=Group
)
```
**Key point**: Nest AnimationGroups for hierarchical timing control; `group_type=Group` for non-animation objects.

---

## Summary: Key Takeaways for LLM-Driven Generation

1. **Grid Transformations**: Use `ApplyFunction` + `path_func` for smooth, visually accurate matrix morphing. Pre-compute rotation components.

2. **Sequential Reveals**: Always use `LaggedStartMap` or `LaggedStart` with `lag_ratio` around 0.1–0.25 for paced, engaging reveals.

3. **Equation Coloring**: Leverage `tex_to_color_map` at creation time; avoid post-hoc slicing when possible.

4. **3D Scenes**: Use `InteractiveScene` + `self.frame.animate.reorient()` for camera movement; manually sort z-order with `VGroup.sort()`.

5. **Dynamic Labels**: Always use updaters (`add_updater()`) rather than static positioning for labels that track moving objects.

6. **Emphasis Rectangles**: `SurroundingRectangle` is faster and cleaner than drawing custom rectangles; chain with `match_*()` methods.

7. **Vector Fields**: Helper functions (`negative_gradient`, `divergence`, `two_d_curl`) are pre-built; adapt the pattern for custom fields.

8. **Embedding/Matrix Display**: Use custom `NumericEmbedding` classes (from transformers helpers) for modern neural-network visuals; fall back to `Matrix` for simpler grids.

9. **Color Consistency**: Pre-define color palettes (e.g., `EIGEN_COLORS = [TEAL_A, TEAL_D]`) and reference throughout for visual cohesion.

10. **Save/Restore for Reversals**: Use `.save_state()` + `.restore` for animations that need to undo to original state; avoids manual state tracking.

---

**Document compiled from 25+ scene files across _2015–_2024 repositories.**

**Note on ManimCE vs ManimGL**: This document primarily reflects ManimGL APIs (3b1b's framework). Translating to ManimCE requires:
- `ApplyFunction` → `ApplyFunction` (same)
- `always_redraw` → `add_updater` (different API)
- `camera.frame` → `camera` object (slightly different)
- 3D rendering (`Cube`, `set_floor_plane`) → requires `ThreeDScene` in ManimCE
- `OldTex` / `OldTexText` → `Tex` / `TexText` (naming)

Consult [ManimCE docs](https://docs.manim.community/) for equivalents.
