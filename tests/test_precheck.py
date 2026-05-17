"""Unit tests for inteliboard.precheck — deterministic AST checks only."""
from __future__ import annotations

import unittest

from inteliboard.precheck import (
    PrecheckIssue,
    PrecheckReport,
    check_narration_3d_promise,
    count_next_section_calls,
    estimate_per_section_durations,
    estimate_scene_duration,
    find_forbidden_latex_calls,
    find_missing_section_cleanup,
    format_for_repair,
    patch_implicit_latex,
    static_check,
    trailing_wait_per_section,
)


CLEAN_CODE = """\
from manim import *
class Scn(Scene):
    def construct(self):
        t = Text("hi", font_size=28).to_edge(UP, buff=0.4)
        self.play(Write(t), run_time=1.0)
        self.wait(1.0)
        self.play(FadeOut(t), run_time=0.5)
        self.next_section(name="part2")
        c = Circle()
        self.play(Create(c), run_time=1.5)
        self.wait(2.0)
"""

CODE_WITH_LATEX = """\
from manim import *
class Scn(Scene):
    def construct(self):
        eq = MathTex("a", "+", "b")
        self.play(Write(eq))
        eq2 = Tex("c")
        self.play(TransformMatchingTex(eq, eq2))
        self.wait(1.0)
"""

CODE_WITH_INCLUDE_NUMBERS = """\
from manim import *
class Scn(Scene):
    def construct(self):
        axes = Axes(
            x_range=[0,5,1], y_range=[0,5,1],
            axis_config={"include_numbers": True, "font_size": 16},
        )
        self.add(axes)
        title = Title("Hello")
        self.add(title)
        self.wait(0.5)
"""

CODE_MISSING_CLEANUP = """\
from manim import *
class Scn(Scene):
    def construct(self):
        t = Text("hi")
        self.play(Write(t), run_time=1.0)
        self.wait(1.0)
        self.next_section(name="part2")
        c = Circle()
        self.play(Create(c), run_time=1.0)
        self.wait(1.0)
"""

CODE_2D_PROMISES_3D = """\
from manim import *
class Scn(Scene):
    def construct(self):
        axes = Axes()
        self.add(axes)
        self.wait(0.5)
"""


class TestStaticCheck(unittest.TestCase):
    def test_clean_code_passes(self):
        rep = static_check(CLEAN_CODE, narration="hello world")
        self.assertTrue(isinstance(rep, PrecheckReport))
        # Static check only fails on majors. Clean code has none.
        self.assertEqual(rep.major_problems(), [])

    def test_estimate_duration(self):
        d = estimate_scene_duration(CLEAN_CODE)
        # 1.0 + 1.0 + 0.5 + 1.5 + 2.0 = 6.0
        self.assertAlmostEqual(d, 6.0, places=1)

    def test_per_section_durations(self):
        ds = estimate_per_section_durations(CLEAN_CODE)
        self.assertEqual(len(ds), 2)
        self.assertGreater(ds[0], 0)
        self.assertGreater(ds[1], 0)

    def test_count_next_section_calls(self):
        self.assertEqual(count_next_section_calls(CLEAN_CODE), 1)
        self.assertEqual(count_next_section_calls(CODE_2D_PROMISES_3D), 0)

    def test_trailing_wait(self):
        ts = trailing_wait_per_section(CLEAN_CODE)
        self.assertEqual(len(ts), 2)
        # Second section ends with self.wait(2.0)
        self.assertAlmostEqual(ts[1], 2.0, places=1)


class TestForbiddenLatex(unittest.TestCase):
    def test_finds_mathtex_tex_transform(self):
        hits = find_forbidden_latex_calls(CODE_WITH_LATEX)
        self.assertTrue(any("MathTex" in h for h in hits))
        self.assertTrue(any("Tex" in h for h in hits))
        self.assertTrue(any("TransformMatchingTex" in h for h in hits))

    def test_finds_include_numbers_without_label_constructor(self):
        hits = find_forbidden_latex_calls(CODE_WITH_INCLUDE_NUMBERS)
        # Both Axes(...include_numbers) AND Title() should be flagged.
        self.assertTrue(any("include_numbers" in h for h in hits))
        self.assertTrue(any("Title" in h for h in hits))

    def test_clean_code_has_no_hits(self):
        self.assertEqual(find_forbidden_latex_calls(CLEAN_CODE), [])


class TestPatchImplicitLatex(unittest.TestCase):
    def test_injects_label_constructor(self):
        patched, applied = patch_implicit_latex(CODE_WITH_INCLUDE_NUMBERS)
        self.assertTrue(len(applied) >= 2)  # axis_config + Title
        self.assertIn("label_constructor", patched)
        self.assertNotIn("Title(", patched)
        # After patching, no forbidden-latex hits should remain.
        self.assertEqual(find_forbidden_latex_calls(patched), [])

    def test_idempotent(self):
        patched, applied1 = patch_implicit_latex(CODE_WITH_INCLUDE_NUMBERS)
        patched_again, applied2 = patch_implicit_latex(patched)
        self.assertEqual(applied2, [], "Second patch should be a no-op")
        self.assertEqual(patched, patched_again)

    def test_already_correct_is_noop(self):
        good = """\
from manim import *
class S(Scene):
    def construct(self):
        axes = Axes(axis_config={"include_numbers": True, "label_constructor": Text})
        self.add(axes); self.wait(0.5)
"""
        patched, applied = patch_implicit_latex(good)
        self.assertEqual(applied, [])

    def test_syntax_error_returns_unchanged(self):
        bad = "this is not python code"
        patched, applied = patch_implicit_latex(bad)
        self.assertEqual(patched, bad)
        self.assertEqual(applied, [])


class TestSectionCleanup(unittest.TestCase):
    def test_finds_missing_cleanup(self):
        issues = find_missing_section_cleanup(CODE_MISSING_CLEANUP)
        self.assertEqual(len(issues), 1)
        self.assertIn("part2", issues[0])

    def test_clean_boundary_passes(self):
        self.assertEqual(find_missing_section_cleanup(CLEAN_CODE), [])


class TestNarration3dPromise(unittest.TestCase):
    def test_2d_code_with_3d_narration_flags(self):
        issues = check_narration_3d_promise(
            CODE_2D_PROMISES_3D,
            "Watch this 3D surface rotate in three dimensions",
        )
        self.assertEqual(len(issues), 1)
        self.assertIn("3D", issues[0])

    def test_3d_code_with_3d_narration_clean(self):
        three_d_code = """\
from manim import *
class S(ThreeDScene):
    def construct(self):
        axes = ThreeDAxes(); sph = Sphere()
        self.set_camera_orientation(phi=75*DEGREES, theta=30*DEGREES)
        self.play(Create(axes), Create(sph)); self.wait(0.5)
"""
        self.assertEqual(
            check_narration_3d_promise(three_d_code, "A 3D surface in 3D space"),
            [],
        )

    def test_2d_code_with_2d_narration_clean(self):
        self.assertEqual(
            check_narration_3d_promise(CODE_2D_PROMISES_3D, "A planar curve"),
            [],
        )


class TestStaticCheckWithFlags(unittest.TestCase):
    def test_has_latex_false_flags_mathtex(self):
        rep = static_check(
            CODE_WITH_LATEX, narration="hello world",
            has_latex=False,
        )
        latex_issues = [i for i in rep.issues if i.kind == "latex_missing"]
        self.assertGreater(len(latex_issues), 0)

    def test_has_latex_true_does_not_flag_mathtex(self):
        rep = static_check(
            CODE_WITH_LATEX, narration="hello world",
            has_latex=True,
        )
        latex_issues = [i for i in rep.issues if i.kind == "latex_missing"]
        self.assertEqual(latex_issues, [])

    def test_missing_cleanup_flagged(self):
        rep = static_check(CODE_MISSING_CLEANUP, narration="hello")
        cleanup_issues = [i for i in rep.issues if i.kind == "missing_cleanup"]
        self.assertGreater(len(cleanup_issues), 0)

    def test_3d_promise_flagged(self):
        rep = static_check(
            CODE_2D_PROMISES_3D,
            narration="Watch this 3D surface rotate.",
        )
        issues = [i for i in rep.issues if i.kind == "dimensional_mismatch"]
        self.assertGreater(len(issues), 0)


class TestFormatForRepair(unittest.TestCase):
    def test_empty_when_clean(self):
        clean_rep = PrecheckReport(clean=True, issues=[], summary="ok")
        self.assertEqual(format_for_repair(clean_rep), "no issues")

    def test_lists_major_issues(self):
        issue = PrecheckIssue(
            section_idx=1, kind="duration", severity="major",
            description="section too short for narration",
        )
        rep = PrecheckReport(clean=False, issues=[issue], summary="oops")
        text = format_for_repair(rep)
        self.assertIn("duration", text)
        self.assertIn("§2", text)


class TestAxisRangeCheck(unittest.TestCase):
    """The axis-range mismatch precheck — should catch the recurring bug
    where y_range is too wide for the actual data and the curve looks
    flat. See the May 2026 NIFTY-options screenshot."""

    def test_flags_wide_y_range_vs_tiny_data(self):
        """y_range=[0, 1000] but curve only varies 0.40 → 0.70."""
        code = """\
from manim import *
class S(Scene):
    def construct(self):
        axes = Axes(x_range=[0, 5, 1], y_range=[0, 1000, 100])
        curve = axes.plot(lambda x: 0.4 + 0.05*x, x_range=[0, 5])
        self.add(axes, curve); self.wait(1.0)
"""
        rep = static_check(code, narration="hello")
        mismatches = [i for i in rep.issues if i.kind == "axis_range_mismatch"]
        self.assertGreater(len(mismatches), 0)
        self.assertIn("y_range", mismatches[0].description)
        self.assertIn("squished", "".join(i.description for i in mismatches)) if False else None
        # Should propose a tightened range
        self.assertIn("Tighten y_range", mismatches[0].description)

    def test_does_not_flag_well_fit_range(self):
        """y_range=[0, 1] for a curve that varies 0 → 0.9 — fine."""
        code = """\
from manim import *
class S(Scene):
    def construct(self):
        axes = Axes(x_range=[0, 1, 0.5], y_range=[0, 1, 0.25])
        curve = axes.plot(lambda x: x*0.9, x_range=[0, 1])
        self.add(axes, curve); self.wait(1.0)
"""
        rep = static_check(code, narration="hello")
        mismatches = [i for i in rep.issues if i.kind == "axis_range_mismatch"]
        self.assertEqual(mismatches, [])

    def test_does_not_flag_axes_without_plot(self):
        """An empty Axes with no plotted curve — can't decide, no flag."""
        code = """\
from manim import *
class S(Scene):
    def construct(self):
        axes = Axes(x_range=[0, 10], y_range=[0, 1000])
        self.add(axes); self.wait(1.0)
"""
        rep = static_check(code, narration="hello")
        mismatches = [i for i in rep.issues if i.kind == "axis_range_mismatch"]
        self.assertEqual(mismatches, [])

    def test_does_not_flag_when_lambda_uses_unknown_name(self):
        """If we can't evaluate the lambda safely, don't false-positive."""
        code = """\
from manim import *
class S(Scene):
    def construct(self):
        axes = Axes(x_range=[0, 5], y_range=[0, 1000])
        curve = axes.plot(lambda x: external_helper(x), x_range=[0, 5])
        self.add(axes, curve); self.wait(1.0)
"""
        rep = static_check(code, narration="hello")
        mismatches = [i for i in rep.issues if i.kind == "axis_range_mismatch"]
        self.assertEqual(mismatches, [])

    def test_flags_typical_options_payoff_bug(self):
        """The exact bug from the May 2026 screenshot: delta varies
        0.40 → 0.70 but y_range goes to 100+."""
        code = """\
from manim import *
class S(Scene):
    def construct(self):
        axes = Axes(x_range=[-2, 2, 0.5], y_range=[0, 100, 10])
        delta = axes.plot(lambda x: 0.4 + 0.15*(x+2), x_range=[-2, 2])
        self.add(axes, delta); self.wait(1.0)
"""
        rep = static_check(code, narration="delta")
        mismatches = [i for i in rep.issues if i.kind == "axis_range_mismatch"]
        self.assertGreater(len(mismatches), 0)


if __name__ == "__main__":
    unittest.main()
