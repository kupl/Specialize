from __future__ import annotations

from copy import deepcopy
import inspect
import json
import os
from pathlib import Path
import unittest

from tools.cpython_specialize.rq3_guard_repair_expanded_evaluation import (
    RQ3ExpandedEvaluationError,
    _identity,
    _semantic_candidates,
    build_rq3_expanded_evaluation,
    validate_rq3_expanded_evaluation,
)


class RQ3ExpandedEvaluationTests(unittest.TestCase):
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
        cls.report, cls.artifacts = build_rq3_expanded_evaluation(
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

    def test_development_and_heldout_corpora_are_separated(self) -> None:
        metrics = self.report["metrics"]
        self.assertEqual(metrics["case_count"], 25)
        self.assertEqual(metrics["guard_repair_target_count"], 15)
        self.assertEqual(metrics["unique_physical_source_site_count"], 15)
        self.assertEqual(metrics["fault_class_count"], 2)
        development = metrics["by_partition"]["development"]
        heldout = metrics["by_partition"]["held-out"]
        self.assertEqual(development["target_count"], 10)
        self.assertEqual(heldout["target_count"], 5)
        for key in (
            "detection",
            "kernel_negative_witness",
            "diagnosis",
            "candidate_generation",
            "frozen_kernel_proof_binding_replay",
            "exact_source_recovery",
        ):
            self.assertEqual(development[key]["rate"], 1.0, key)
        self.assertEqual(development["human_intervention"]["rate"], 0.0)
        self.assertEqual(
            development["candidate_count"],
            sum(
                case["candidate_count"]
                for case in self.report["cases"]
                if case.get("partition") == "development"
            ),
        )
        for key in ("detection", "kernel_negative_witness", "diagnosis"):
            self.assertEqual(heldout[key]["rate"], 1.0, key)
        for key in (
            "candidate_generation",
            "frozen_kernel_proof_binding_replay",
            "exact_source_recovery",
        ):
            self.assertEqual(heldout[key]["numerator"], 4, key)
            self.assertEqual(heldout[key]["denominator"], 5, key)
        self.assertEqual(heldout["human_intervention"]["numerator"], 1)
        self.assertEqual(
            metrics["candidate_count"],
            sum(
                case["candidate_count"]
                for case in self.report["cases"]
                if case.get("role") == "guard-repair-target"
            ),
        )
        self.assertEqual(metrics["published_patch_count"], 14)
        self.assertEqual(
            metrics["non_guard_correct_abstention"]["rate"], 1.0
        )
        self.assertEqual(
            metrics["semantic_control_false_positive"]["rate"], 0.0
        )
        self.assertTrue(
            self.report["evaluation_protocol"][
                "repair_grammar_frozen_before_heldout"
            ]
        )

    def test_development_classes_remain_balanced(self) -> None:
        groups = self.report["metrics"]["by_fault_class"]
        self.assertEqual(
            set(groups),
            {
                "recursion-guard-deletion",
                "callable-type-guard-deletion",
            },
        )
        development = [
            case
            for case in self.report["cases"]
            if case.get("partition") == "development"
        ]
        heldout = [
            case
            for case in self.report["cases"]
            if case.get("partition") == "held-out"
        ]
        self.assertEqual(len(development), 10)
        self.assertEqual(len(heldout), 5)
        self.assertEqual(
            self.report["metrics"]["by_partition"]["development"][
                "by_fault_class"
            ],
            {
                "callable-type-guard-deletion": 5,
                "recursion-guard-deletion": 5,
            },
        )
        self.assertEqual(
            self.report["metrics"]["by_partition"]["held-out"][
                "by_fault_class"
            ],
            {
                "callable-type-guard-deletion": 4,
                "recursion-guard-deletion": 1,
            },
        )
        self.assertTrue(
            all(
                case["proof_passed_candidate_count"] == 1
                for case in development
            )
        )
        failed = [
            case
            for case in heldout
            if case["repair_resolution"] != "proof-replayed-repair"
        ]
        self.assertEqual(len(failed), 1)
        self.assertEqual(
            failed[0]["mutation_id"], "recursion-call-alloc-enter-init"
        )
        self.assertIn(
            "no unique state-counter transfer",
            failed[0]["candidate_generation_error"]["message"],
        )

    def test_candidate_generators_cannot_receive_hidden_oracle_fields(
        self,
    ) -> None:
        for generator in (_semantic_candidates,):
            parameters = inspect.signature(generator).parameters
            for forbidden in (
                "original_source",
                "deleted_guard_uop",
                "positive_proof_binding",
                "mutation_diff",
            ):
                self.assertNotIn(forbidden, parameters)
        self.assertEqual(
            len(self.artifacts),
            self.report["metrics"]["published_patch_count"],
        )

    def test_report_tampering_fails_closed(self) -> None:
        changed = deepcopy(self.report)
        changed["metrics"]["guard_repair_target_count"] = 3
        with self.assertRaisesRegex(
            RQ3ExpandedEvaluationError, "identity"
        ):
            validate_rq3_expanded_evaluation(changed)

        changed = deepcopy(self.report)
        target = changed["cases"][0]
        proved = next(
            candidate
            for candidate in target["candidates"]
            if candidate["proof_replay"]["status"] == "passed"
        )
        proved["patch_published"] = False
        changed["evaluation_id"] = ""
        changed["evaluation_id"] = _identity(changed)
        with self.assertRaisesRegex(
            RQ3ExpandedEvaluationError, "unproved patch"
        ):
            validate_rq3_expanded_evaluation(changed)


if __name__ == "__main__":
    unittest.main()
