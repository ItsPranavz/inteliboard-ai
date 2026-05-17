"""Unit tests for pipeline-level helpers + integration via mocks.

We don't run the actual LLM/render — every external dependency is mocked.
The goal is to verify the orchestration: that each stage of `run_pipeline`
calls the next correctly, that errors bubble up where expected, and that
the model routing / repair loops execute the right number of times.
"""
from __future__ import annotations

import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from inteliboard.pipeline import (
    DEFAULT_MAX_RETRIES,
    MAX_PRE_RENDER_ITERS,
    RenderFailedError,
    _build_planner_extra,
    _detect_graphics_triggers,
)


class TestGraphicsTriggers(unittest.TestCase):
    def test_image_trigger(self):
        out = _detect_graphics_triggers("Show an image of a neuron")
        self.assertIn("an image", out)
        self.assertIn("neuron", out)

    def test_chart_trigger(self):
        out = _detect_graphics_triggers("Make a bar chart of GDP growth in BRICS")
        self.assertIn("bar chart", out)

    def test_no_triggers_for_math(self):
        out = _detect_graphics_triggers("Explain the Pythagorean theorem")
        self.assertEqual(out, [])

    def test_fourier_trigger(self):
        out = _detect_graphics_triggers("Fourier transform of an image")
        self.assertIn("fourier transform of an image", out)


class TestBuildPlannerExtra(unittest.TestCase):
    def test_latex_unavailable_adds_directive(self):
        result = _build_planner_extra(
            "", latex_available=False, enable_graphics=False,
            user_prompt="Pythagorean theorem",
        )
        self.assertIn("ENVIRONMENT", result)
        self.assertIn("latex", result)

    def test_graphics_enabled_no_trigger(self):
        result = _build_planner_extra(
            "", latex_available=True, enable_graphics=True,
            user_prompt="Pythagorean theorem",
        )
        self.assertIn("EXTERNAL GRAPHICS", result)
        # New directive uses "SHOULD populate" (default-ON policy)
        self.assertIn("SHOULD populate", result)

    def test_graphics_enabled_with_trigger_says_mandatory(self):
        result = _build_planner_extra(
            "", latex_available=True, enable_graphics=True,
            user_prompt="Show an image of a neuron",
        )
        self.assertIn("MANDATORY", result)
        self.assertIn("neuron", result)

    def test_passthrough_of_user_extra(self):
        result = _build_planner_extra(
            "user said hi", latex_available=True, enable_graphics=False,
            user_prompt="hello",
        )
        self.assertIn("user said hi", result)


class TestConstants(unittest.TestCase):
    def test_defaults_fit_budget(self):
        # Tight retry budgets → sub-1-minute typical generation on
        # 480p15, ~$0.10 per render with the deepseek + flash defaults.
        self.assertLessEqual(DEFAULT_MAX_RETRIES, 1)
        self.assertLessEqual(MAX_PRE_RENDER_ITERS, 1)


class TestRenderFailedError(unittest.TestCase):
    def test_carries_stderr_and_path(self):
        e = RenderFailedError("boom\nTraceback: something", Path("/tmp/x.py"))
        self.assertEqual(e.scene_file, Path("/tmp/x.py"))
        self.assertIn("boom", str(e))


class TestPipelineWiring(unittest.TestCase):
    """Smoke-test that run_pipeline can be imported and its key helpers run.

    The full pipeline requires OpenAI client + Manim subprocess + edge-tts,
    none of which we want to invoke in unit tests. We just confirm imports
    + helper functions work in isolation.
    """

    def test_run_pipeline_import(self):
        from inteliboard.pipeline import run_pipeline
        # Just confirm it's callable with the right signature.
        import inspect
        sig = inspect.signature(run_pipeline)
        params = list(sig.parameters)
        self.assertIn("user_prompt", params)
        self.assertIn("max_retries", params)
        self.assertIn("narrate", params)
        self.assertIn("enable_graphics", params)
        # self_critique is back-compat-accepted but ignored
        self.assertIn("self_critique", params)


class TestPipelineCallsPlanThenCodeGen(unittest.TestCase):
    """Mock-driven test that the pipeline executes its main stages in order."""

    def test_skip_planning_path(self):
        """With skip_planning=True we shouldn't call make_plan at all."""
        from inteliboard.pipeline import run_pipeline

        mock_client = MagicMock()
        mock_result = MagicMock()
        mock_result.success = True
        mock_result.mp4_path = Path("/tmp/fake.mp4")
        mock_result.section_mp4_paths = []
        mock_result.scene_file = Path("/tmp/fake.py")
        mock_result.stderr = ""

        with (
            patch("inteliboard.pipeline.make_client", return_value=mock_client),
            patch("inteliboard.pipeline.has_latex", return_value=True),
            patch("inteliboard.pipeline.make_plan") as m_plan,
            patch("inteliboard.pipeline.generate_scene", return_value={
                "scene_name": "Test", "python_code": "from manim import *\nclass Test(Scene):\n    def construct(self):\n        self.wait(1)\n", "narration": "",
            }),
            patch("inteliboard.pipeline.static_check") as m_static,
            patch("inteliboard.pipeline.render_scene", return_value=mock_result),
            patch("inteliboard.pipeline.run_visual_qa") as m_qa,
        ):
            from inteliboard.precheck import PrecheckReport
            m_static.return_value = PrecheckReport(clean=True, issues=[], summary="ok")
            m_qa.return_value = MagicMock(
                clean=True, summary="ok", repair_text="", repair_frames=[],
                passing_section_indices=set(),
            )

            with patch("pathlib.Path.mkdir"):
                out = run_pipeline(
                    "test", skip_planning=True, narrate=False,
                    output_dir="/tmp/test_out",
                )

            m_plan.assert_not_called()  # skip_planning works
            self.assertEqual(out, Path("/tmp/fake.mp4"))


if __name__ == "__main__":
    unittest.main()
