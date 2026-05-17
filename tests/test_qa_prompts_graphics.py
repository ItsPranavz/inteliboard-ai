"""Unit tests for inteliboard.qa + inteliboard.prompts + inteliboard.graphics."""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock

from inteliboard.prompts import build_messages
from inteliboard.qa import UnifiedQAReport, run_visual_qa
from inteliboard.graphics import (
    GraphicsAsset,
    fetch_iconify_svg,
    fetch_pollinations_image,
    format_assets_for_codegen,
    generate_chart,
)


class TestBuildMessages(unittest.TestCase):
    def test_initial_messages_have_system_few_shot_user(self):
        msgs = build_messages("Explain the Pythagorean theorem")
        # system + few-shot user + few-shot assistant + user
        self.assertGreaterEqual(len(msgs), 4)
        self.assertEqual(msgs[0]["role"], "system")
        self.assertEqual(msgs[-1]["role"], "user")

    def test_no_latex_constraint_injects_preamble(self):
        msgs = build_messages("hello", has_latex=False)
        sys_content = msgs[0]["content"]
        self.assertIn("CRITICAL ENVIRONMENT CONSTRAINT", sys_content)
        self.assertIn("MathTex", sys_content)

    def test_latex_available_no_preamble(self):
        msgs = build_messages("hello", has_latex=True)
        sys_content = msgs[0]["content"]
        self.assertNotIn("CRITICAL ENVIRONMENT CONSTRAINT", sys_content)

    def test_repair_branch_stderr(self):
        msgs = build_messages(
            "hello",
            repair_context={
                "broken_code": "from manim import *\n",
                "broken_narration": "",
                "stderr": "ImportError: bad module",
            },
        )
        # Last user message should mention the stderr branch language.
        last = msgs[-1]
        content = last["content"] if isinstance(last["content"], str) else last["content"][0]["text"]
        self.assertIn("FAILED TO RENDER", content)
        self.assertIn("ImportError", content)

    def test_repair_branch_precheck(self):
        msgs = build_messages(
            "hello",
            repair_context={
                "broken_code": "x = 1",
                "broken_narration": "",
                "precheck_summary": "section §2 too short",
            },
        )
        last = msgs[-1]
        content = last["content"] if isinstance(last["content"], str) else last["content"][0]["text"]
        self.assertIn("pre-render checks", content)
        self.assertIn("section §2 too short", content)

    def test_repair_branch_qa_issues_with_frames(self):
        with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as f:
            # Minimal valid PNG header (1x1 transparent pixel)
            f.write(
                b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01"
                b"\x08\x06\x00\x00\x00\x1f\x15\xc4\x89\x00\x00\x00\rIDATx\x9cc\xf8\xcf"
                b"\xc0\x00\x00\x00\x03\x00\x01\xc4\xc8\x84\x84\x00\x00\x00\x00IEND\xaeB`\x82"
            )
            frame_path = f.name
        try:
            msgs = build_messages(
                "hello",
                repair_context={
                    "broken_code": "x = 1",
                    "broken_narration": "",
                    "qa_issues": "section §3 shows wrong shape",
                },
                repair_frames=[("test frame", frame_path)],
            )
            # The qa_issues branch + multimodal attachment means the LAST user
            # message has list-of-parts content (text + image).
            last = msgs[-1]
            self.assertIsInstance(last["content"], list)
            # Should have at least 3 parts: text + frame caption + image url
            self.assertGreaterEqual(len(last["content"]), 3)
            # First part is text including qa_issues
            self.assertEqual(last["content"][0]["type"], "text")
            self.assertIn("VISUAL QA", last["content"][0]["text"])
            # An image part should be present
            self.assertTrue(any(p["type"] == "image_url" for p in last["content"]))
        finally:
            Path(frame_path).unlink(missing_ok=True)


class TestRunVisualQa(unittest.TestCase):
    def test_run_with_all_checks_disabled_returns_clean(self):
        # When all three flags are False, run_visual_qa should return clean.
        client = MagicMock()
        rep = run_visual_qa(
            client, Path("/tmp/nonexistent.mp4"),
            plan_obj=None, narration="", word_times=None, section_mp4s=None,
            enable_overlap=False, enable_sync=False, enable_semantic=False,
        )
        self.assertTrue(rep.clean)
        self.assertEqual(rep.overlap_majors, 0)
        self.assertEqual(rep.sync_majors, 0)
        self.assertEqual(rep.semantic_fails, 0)

    def test_report_dataclass(self):
        rep = UnifiedQAReport(clean=True, summary="all good")
        self.assertEqual(rep.repair_text, "")
        self.assertEqual(rep.repair_frames, [])
        self.assertEqual(rep.passing_section_indices, set())


class TestStructuredFrameVerdict(unittest.TestCase):
    """The overlap + sync verdicts now carry structured fields (pattern,
    elements, fix_hint / expected_referent) that surface in the repair
    prompt. Verify the dataclasses default cleanly."""

    def test_overlap_frame_verdict_defaults(self):
        from inteliboard.overlap_check import FrameVerdict
        v = FrameVerdict(
            frame=Path("/tmp/x.png"),
            has_overlap=False, severity="none",
            description="", confidence=0.0,
        )
        self.assertEqual(v.pattern, "none")
        self.assertEqual(v.elements, "")
        self.assertEqual(v.fix_hint, "")

    def test_sync_sentence_verdict_defaults(self):
        from inteliboard.sync_check import SentenceVerdict
        v = SentenceVerdict(
            sentence="hello", midpoint_s=0.0,
            frame=Path("/tmp/x.png"),
            matches=True, what_is_on_screen="",
            issue="", confidence=0.0,
        )
        self.assertEqual(v.expected_referent, "")
        self.assertEqual(v.fix_hint, "")


class TestGraphics(unittest.TestCase):
    def test_chart_generation_offline(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "test.png"
            path = generate_chart(
                {
                    "type": "bar",
                    "data": {"labels": ["A", "B"], "values": [3, 5]},
                    "title": "T",
                },
                out,
            )
            self.assertIsNotNone(path)
            self.assertTrue(path.is_file())
            self.assertGreater(path.stat().st_size, 1000)

    def test_chart_invalid_type_returns_none(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "bad.png"
            path = generate_chart({"type": "nonexistent"}, out)
            self.assertIsNone(path)

    def test_format_assets_for_codegen_empty(self):
        self.assertEqual(format_assets_for_codegen([]), "")

    def test_format_assets_for_codegen(self):
        asset = GraphicsAsset(
            kind="chart",
            path=Path("/tmp/x.png"),
            query_or_spec="bar chart",
        )
        setattr(asset, "section_idx", 1)
        out = format_assets_for_codegen([asset])
        self.assertIn("EXTERNAL GRAPHICS", out)
        self.assertIn("ImageMobject", out)
        self.assertIn("/tmp/x.png", out)


if __name__ == "__main__":
    unittest.main()
