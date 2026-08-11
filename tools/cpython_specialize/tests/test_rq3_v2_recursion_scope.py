from __future__ import annotations

from copy import deepcopy
import json
from pathlib import Path
import unittest

from tools.cpython_specialize.rq3_v2_recursion_scope import (
    RQ3V2RecursionScopeError,
    _identity,
    build_rq3_v2_recursion_scope,
    validate_rq3_v2_recursion_scope,
)


class RQ3V2RecursionScopeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        root = Path(__file__).resolve().parents[3]
        path = (
            root
            / "tools"
            / "cpython_specialize"
            / "generated"
            / "evaluation"
            / "rq3_guard_repair_v2_generalization"
            / "rq3-v2.1-generalization-evaluation.json"
        )
        cls.report = build_rq3_v2_recursion_scope(
            json.loads(path.read_text())
        )

    def test_scope_contains_only_two_successful_recursion_cases(self) -> None:
        self.assertEqual(len(self.report["cases"]), 2)
        self.assertTrue(
            all(
                case["fault_class"] == "recursion-limit-guard-deletion"
                and case["exact_source_recovery"]
                for case in self.report["cases"]
            )
        )
        metrics = self.report["metrics"]
        for key in (
            "detection_count",
            "negative_witness_count",
            "diagnosis_count",
            "candidate_generation_count",
            "proof_repair_count",
            "exact_source_recovery_count",
            "published_patch_count",
        ):
            self.assertEqual(metrics[key], 2, key)
        self.assertEqual(metrics["human_intervention_count"], 0)
        self.assertEqual(metrics["candidate_count"], 17)

    def test_pep523_results_are_linked_not_deleted(self) -> None:
        scope = self.report["scope_contract"]
        self.assertEqual(scope["excluded_from_primary_scope"], "PEP-523 guard deletion")
        self.assertTrue(scope["excluded_results_preserved_in_parent"])

    def test_tampering_fails_closed(self) -> None:
        changed = deepcopy(self.report)
        changed["metrics"]["proof_repair_count"] = 0
        with self.assertRaisesRegex(RQ3V2RecursionScopeError, "identity"):
            validate_rq3_v2_recursion_scope(changed)

        changed = deepcopy(self.report)
        changed["cases"][0]["fault_class"] = "pep523-guard-deletion"
        changed["evaluation_id"] = ""
        changed["evaluation_id"] = _identity(changed)
        with self.assertRaisesRegex(RQ3V2RecursionScopeError, "out-of-scope"):
            validate_rq3_v2_recursion_scope(changed)


if __name__ == "__main__":
    unittest.main()
