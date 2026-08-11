from __future__ import annotations

from copy import deepcopy
import inspect
import json
import os
from pathlib import Path
import unittest

from tools.cpython_specialize.rq3_guard_repair_evaluation import (
    RQ3GuardRepairEvaluationError,
    build_rq3_guard_repair_evaluation,
    validate_rq3_guard_repair_evaluation,
)


class RQ3GuardRepairEvaluationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.project_root = Path(__file__).resolve().parents[3]
        default = cls.project_root.parent / "cpython-callkw-315b4"
        cls.cpython_root = Path(os.environ.get("CPYTHON_ROOT", default))
        if not cls.cpython_root.is_dir():
            raise unittest.SkipTest(
                f"CPython checkout not found: {cls.cpython_root}"
            )
        generated = (
            cls.project_root / "tools" / "cpython_specialize" / "generated"
        )
        load = lambda path: json.loads(path.read_text())
        cls.report, cls.artifacts = build_rq3_guard_repair_evaluation(
            cls.cpython_root,
            cls.project_root,
            load(
                generated
                / "evaluation"
                / "CPython315SourceMutationEvaluation.json"
            ),
            load(
                generated
                / "evaluation"
                / "CPython315GuardAdequacyMinimality.json"
            ),
            load(generated / "CPython315TemplateInventory.json"),
        )

    def test_frozen_pilot_measures_three_successful_guard_repairs(self) -> None:
        metrics = self.report["metrics"]
        self.assertEqual(metrics["case_count"], 8)
        self.assertEqual(metrics["guard_repair_target_count"], 3)
        for key in (
            "detection",
            "kernel_negative_witness",
            "diagnosis",
            "candidate_generation",
            "source_preflight",
            "frozen_kernel_proof_binding_replay",
            "exact_source_recovery",
            "semantically_equivalent_recovery",
            "non_guard_correct_abstention",
        ):
            self.assertEqual(metrics[key]["rate"], 1.0, key)
        self.assertEqual(metrics["human_intervention"]["rate"], 0.0)
        self.assertEqual(
            metrics["semantic_control_false_positive"]["rate"], 0.0
        )
        self.assertEqual(metrics["candidate_count"], 25)
        self.assertEqual(metrics["published_patch_count"], 3)

    def test_search_enumerates_and_proof_gate_selects_only_one_load_attr_guard(
        self,
    ) -> None:
        load_attr = next(
            case
            for case in self.report["cases"]
            if case["mutation_id"] == "load-attr-delete-type-version-guard"
        )
        self.assertEqual(load_attr["candidate_count"], 23)
        passed = [
            candidate
            for candidate in load_attr["candidates"]
            if candidate["proof_replay"]["status"] == "passed"
        ]
        self.assertEqual(len(passed), 1)
        self.assertEqual(
            passed[0]["generation"]["guard_uop"], "_GUARD_TYPE_VERSION"
        )
        self.assertTrue(passed[0]["exact_source_recovery"])

    def test_generator_records_original_source_noninterference(self) -> None:
        from tools.cpython_specialize.rq3_guard_repair_evaluation import (
            _generate_repair_candidates,
        )

        parameters = inspect.signature(
            _generate_repair_candidates
        ).parameters
        self.assertNotIn("original_source", parameters)
        self.assertNotIn("mutation_spec", parameters)
        self.assertNotIn("positive_proof_binding", parameters)
        for case in self.report["cases"]:
            for candidate in case["candidates"]:
                generation = candidate["generation"]
                self.assertFalse(generation["original_source_consulted"])
                self.assertFalse(generation["mutation_diff_consulted"])
        self.assertEqual(len(self.artifacts), 3)
        self.assertTrue(
            all(path.startswith("repairs/") for path in self.artifacts)
        )

    def test_identity_and_publication_tampering_fail_closed(self) -> None:
        changed = deepcopy(self.report)
        changed["metrics"]["candidate_count"] = 0
        with self.assertRaisesRegex(
            RQ3GuardRepairEvaluationError, "identity"
        ):
            validate_rq3_guard_repair_evaluation(changed)

        changed = deepcopy(self.report)
        target = next(
            case for case in changed["cases"] if case["candidates"]
        )
        target["candidates"][0]["patch_published"] = not target[
            "candidates"
        ][0]["patch_published"]
        changed["evaluation_id"] = ""
        from tools.cpython_specialize.rq3_guard_repair_evaluation import _identity

        changed["evaluation_id"] = _identity(changed)
        with self.assertRaisesRegex(
            RQ3GuardRepairEvaluationError, "publication"
        ):
            validate_rq3_guard_repair_evaluation(changed)


if __name__ == "__main__":
    unittest.main()
