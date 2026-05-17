"""Tests for the remaining smaller modules."""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from inteliboard.schema import (
    MANIFEST_ROLES,
    NARRATIVE_ARCS,
    PLAN_SCHEMA,
    SECTION_ROLES,
)
from inteliboard.semantic_qa import (
    FRAMES_PER_SECTION,
    SEMANTIC_PASS_THRESHOLD,
    identify_key_sections,
)
from inteliboard.viz_catalog import (
    PATTERN_VOCAB,
    ROLE_VOCAB,
    SYNONYMS,
    compositions_index_for_planning,
    index_for_prompt,
    scan_catalog,
)


class TestSchema(unittest.TestCase):
    def test_narrative_arcs_present(self):
        self.assertGreaterEqual(len(NARRATIVE_ARCS), 5)
        self.assertIn("question-answer", NARRATIVE_ARCS)
        self.assertIn("before-after", NARRATIVE_ARCS)

    def test_section_roles_present(self):
        self.assertIn("hook", SECTION_ROLES)
        self.assertIn("reveal", SECTION_ROLES)

    def test_plan_schema_required_fields(self):
        required = PLAN_SCHEMA["schema"]["required"]
        self.assertIn("aha_moment", required)
        self.assertIn("narrative_arc", required)
        self.assertIn("approaches", required)

    def test_manifest_roles(self):
        self.assertEqual(set(MANIFEST_ROLES), {"subject", "reference", "label", "annotation"})


class TestSemanticQA(unittest.TestCase):
    def test_frames_per_section_tuned_for_budget(self):
        # 2 frames/section: early-mid + late. Whole-video overlap sweep
        # covers the in-betweens. Keeps Gemini Pro QA spend bounded.
        self.assertEqual(FRAMES_PER_SECTION, 2)

    def test_pass_threshold(self):
        # 7/10 — anything below means materially wrong shape.
        self.assertEqual(SEMANTIC_PASS_THRESHOLD, 7)

    def test_identify_key_sections_insight_beat(self):
        plan = {"plan": {"sections": [
            {"role": "hook", "insight_beat": False},
            {"role": "reveal", "insight_beat": True, "narration": "x" * 200},
        ]}}
        self.assertEqual(identify_key_sections(plan), [1])

    def test_identify_key_sections_with_axes(self):
        plan = {"plan": {"sections": [
            {"role": "build", "primitive_manifest": [{"mobject": "Axes"}]},
        ]}}
        self.assertEqual(identify_key_sections(plan), [0])

    def test_identify_key_sections_with_external_graphics(self):
        plan = {"plan": {"sections": [
            {"role": "setup", "external_graphics": [{"kind": "stock_image"}]},
        ]}}
        self.assertEqual(identify_key_sections(plan), [0])

    def test_empty_plan(self):
        self.assertEqual(identify_key_sections({}), [])
        self.assertEqual(identify_key_sections({"plan": {"sections": []}}), [])


class TestCatalog(unittest.TestCase):
    def test_scan_returns_entries(self):
        entries = scan_catalog()
        self.assertGreater(len(entries), 30)

    def test_compositions_present(self):
        entries = scan_catalog()
        comps = [e for e in entries if e.category == "composition"]
        self.assertGreaterEqual(len(comps), 12)

    def test_options_payoff_indexed(self):
        entries = scan_catalog()
        names = {e.id for e in entries}
        self.assertIn("options-payoff", names)

    def test_planner_block_format(self):
        block = compositions_index_for_planning("Explain the Pythagorean theorem")
        self.assertIn("PRE-VALIDATED COMPOSITION TEMPLATES", block)
        self.assertIn("pythagorean-squares", block)
        self.assertIn("match-score:", block)

    def test_coder_block_format(self):
        block = index_for_prompt("Pythagorean theorem")
        self.assertIn("VISUALIZATION CATALOG", block)
        self.assertIn("PRIMITIVES", block)

    def test_synonyms_present(self):
        self.assertIn("derivative", SYNONYMS)
        self.assertIn("integral", SYNONYMS)

    def test_pattern_vocab(self):
        self.assertIn("morph-equivalence", PATTERN_VOCAB)
        self.assertIn("foundational", PATTERN_VOCAB)


class TestImports(unittest.TestCase):
    def test_all_modules_import(self):
        """Every module imports without errors. This catches typo regressions."""
        import importlib
        modules = [
            "inteliboard", "inteliboard.llm", "inteliboard._call",
            "inteliboard.renderer", "inteliboard.tts", "inteliboard.section_mux",
            "inteliboard.questions", "inteliboard.schema", "inteliboard.planning",
            "inteliboard.viz_catalog", "inteliboard.graphics", "inteliboard.prompts",
            "inteliboard.precheck", "inteliboard.qa", "inteliboard.semantic_qa",
            "inteliboard.overlap_check", "inteliboard.sync_check",
            "inteliboard.pipeline",
        ]
        for m in modules:
            importlib.import_module(m)

    def test_pipeline_no_longer_imports_dropped_symbols(self):
        """Ensure refactor really dropped the dead imports."""
        from inteliboard import pipeline as p
        # These should NOT be exported anymore.
        self.assertFalse(hasattr(p, "self_critique_plan"))
        self.assertFalse(hasattr(p, "narrative_integrity_check"))
        self.assertFalse(hasattr(p, "semantic_check"))
        self.assertFalse(hasattr(p, "check_aha_frame"))
        self.assertFalse(hasattr(p, "MAX_PLAN_INTEGRITY_RETRIES"))

    def test_precheck_no_longer_has_text_llm_checks(self):
        from inteliboard import precheck
        self.assertFalse(hasattr(precheck, "semantic_check"))
        self.assertFalse(hasattr(precheck, "narrative_integrity_check"))

    def test_planning_no_longer_has_self_critique(self):
        from inteliboard import planning
        self.assertFalse(hasattr(planning, "self_critique_plan"))

    def test_sync_check_no_longer_has_aha_frame(self):
        from inteliboard import sync_check
        self.assertFalse(hasattr(sync_check, "check_aha_frame"))

    def test_qa_module_exports_facade(self):
        from inteliboard import qa
        self.assertTrue(hasattr(qa, "run_visual_qa"))
        self.assertTrue(hasattr(qa, "UnifiedQAReport"))


class TestJudge(unittest.TestCase):
    """Smoke tests for the best-of-N orchestrator. Doesn't actually call
    the LLM or render; verifies the wrapper's short-circuits and
    failure modes."""

    def test_n_equals_1_short_circuits_to_single_render(self):
        from unittest.mock import MagicMock
        from inteliboard.judge import run_best_of_n
        client = MagicMock()
        called = []
        def fake_pipeline(i):
            called.append(i)
            return Path(f"/tmp/fake_{i}.mp4")
        result = run_best_of_n(
            client, concept="hello",
            n_parallel=1, pipeline_call=fake_pipeline,
            work_dir=Path("/tmp/test_judge"),
        )
        self.assertEqual(called, [0])
        self.assertEqual(len(result.ordered_paths), 1)
        self.assertFalse(result.judge_used)

    def test_all_candidates_fail_returns_empty(self):
        from unittest.mock import MagicMock
        from inteliboard.judge import run_best_of_n
        client = MagicMock()
        def fake_pipeline(i):
            raise RuntimeError(f"render {i} failed")
        result = run_best_of_n(
            client, concept="hello",
            n_parallel=2, pipeline_call=fake_pipeline,
            work_dir=Path("/tmp/test_judge"),
            use_judge=False,
        )
        self.assertEqual(result.ordered_paths, [])
        self.assertIn("failed", result.summary)

    def test_partial_failure_returns_survivors(self):
        from unittest.mock import MagicMock
        from inteliboard.judge import run_best_of_n
        client = MagicMock()
        def fake_pipeline(i):
            if i == 1:
                raise RuntimeError("render 1 failed")
            return Path(f"/tmp/fake_{i}.mp4")
        result = run_best_of_n(
            client, concept="hello",
            n_parallel=3, pipeline_call=fake_pipeline,
            work_dir=Path("/tmp/test_judge"),
            use_judge=False,
        )
        # 2 survivors, judge skipped
        self.assertEqual(len(result.ordered_paths), 2)
        self.assertFalse(result.judge_used)

    def test_n_equals_1_with_error_returns_empty(self):
        from unittest.mock import MagicMock
        from inteliboard.judge import run_best_of_n
        client = MagicMock()
        def fake_pipeline(i):
            raise RuntimeError("boom")
        result = run_best_of_n(
            client, concept="hello",
            n_parallel=1, pipeline_call=fake_pipeline,
            work_dir=Path("/tmp/test_judge"),
        )
        self.assertEqual(result.ordered_paths, [])


class TestCostEstimate(unittest.TestCase):
    """Cost-estimate sanity tests — pin the modest-tier preview at
    ~$0.10 and confirm best-of-N stays under $0.30."""

    def test_modest_single_under_15c(self):
        from inteliboard.cost_estimate import estimate
        b = estimate(
            codegen_model="deepseek/deepseek-v3.2",
            planning_model="deepseek/deepseek-v3.2",
            repair_model="anthropic/claude-haiku-4.5",
            vision_model="google/gemini-2.5-flash",
        )
        self.assertLess(b.total_with_repair, 0.15)

    def test_best_of_3_modest_under_30c(self):
        from inteliboard.cost_estimate import estimate
        b = estimate(
            codegen_model="deepseek/deepseek-v3.2",
            planning_model="deepseek/deepseek-v3.2",
            repair_model="anthropic/claude-haiku-4.5",
            vision_model="google/gemini-2.5-flash",
            n_parallel=3, use_judge=True, enable_keyframe_check=True,
        )
        self.assertLess(b.total_with_repair, 0.30)

    def test_premium_single_high(self):
        # Sonnet + Pro should be flagged as ~$0.50+ so user knows it's premium.
        from inteliboard.cost_estimate import estimate
        b = estimate(
            codegen_model="anthropic/claude-sonnet-4.6",
            planning_model="anthropic/claude-sonnet-4.6",
            repair_model="anthropic/claude-sonnet-4.6",
            vision_model="google/gemini-2.5-pro",
        )
        self.assertGreater(b.total_with_repair, 0.40)

    def test_unknown_model_falls_back_safely(self):
        from inteliboard.cost_estimate import estimate
        b = estimate(
            codegen_model="some/unknown-model",
            planning_model="some/unknown-model",
            repair_model="some/unknown-model",
            vision_model="some/unknown-model",
        )
        # Should not crash; fallback assumes Sonnet pricing.
        self.assertGreater(b.total_with_repair, 0)


if __name__ == "__main__":
    unittest.main()
