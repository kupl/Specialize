from __future__ import annotations

import os
from copy import deepcopy
from pathlib import Path
import unittest

from tools.cpython_specialize.templates.source_mutation_evaluation import (
    SourceMutationEvaluationError,
    build_source_mutation_evaluation,
    validate_source_mutation_evaluation,
)


class SourceMutationEvaluationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        default = Path(__file__).resolve().parents[4] / "cpython-3.15.0b4"
        cls.cpython_root = Path(os.environ.get("CPYTHON_ROOT", default))
        if not cls.cpython_root.is_dir():
            raise unittest.SkipTest(f"CPython checkout not found: {cls.cpython_root}")

    def test_real_source_mutations_are_classified_fail_closed(self) -> None:
        report = build_source_mutation_evaluation(self.cpython_root)
        self.assertEqual(report["schema_version"], 3)
        self.assertEqual(report["case_count"], 18)
        self.assertEqual(report["metrics"]["semantic_preserving_cases"], 5)
        self.assertEqual(
            report["metrics"]["semantic_preserving_false_rejections"], 0
        )
        self.assertEqual(report["metrics"]["adversarial_cases"], 12)
        self.assertEqual(report["metrics"]["adversarial_false_acceptances"], 0)
        self.assertEqual(report["metrics"]["safety_repair_cases"], 1)
        self.assertEqual(
            report["metrics"]["safety_repair_false_rejections"], 0
        )
        call_cases = [
            case for case in report["cases"] if case["family"] == "CALL"
        ]
        self.assertEqual(len(call_cases), 8)
        self.assertEqual(
            {case["mutation_kind"] for case in call_cases},
            {
                "formatting",
                "selector",
                "cache-writer",
                "recursion-guard",
                "frame-transfer",
                "frame-effect",
                "invalidation",
            },
        )
        self.assertTrue(report["controls"]["CALL_PY_EXACT_ARGS"]["admitted"])
        self.assertEqual(
            report["mutation_model"]["kernel_companion"],
            "CPython315CallKwGuardTransitionEvaluation.json",
        )
        repair = next(
            case
            for case in report["cases"]
            if case["mutation_id"] == "call-kw-add-bound-recursion-guard"
        )
        self.assertEqual(
            repair["admission"]["template_id"],
            "call.keyword-python-frame-entry.v1",
        )
        self.assertEqual(
            repair["mutated_construction_variant"], "keyword-bound-python"
        )
        validate_source_mutation_evaluation(report)

    def test_source_mutation_report_is_deterministic(self) -> None:
        first = build_source_mutation_evaluation(self.cpython_root)
        second = build_source_mutation_evaluation(self.cpython_root)
        self.assertEqual(first["evaluation_id"], second["evaluation_id"])

    def test_report_outcome_and_metric_tampering_fail_closed(self) -> None:
        report = build_source_mutation_evaluation(self.cpython_root)
        changed_outcome = deepcopy(report)
        changed_outcome["cases"][0]["expected_outcome_observed"] = False
        changed_outcome["evaluation_id"] = ""
        with self.assertRaisesRegex(
            SourceMutationEvaluationError, "observed outcome"
        ):
            validate_source_mutation_evaluation(changed_outcome)

        changed_metric = deepcopy(report)
        changed_metric["metrics"]["adversarial_cases"] = 0
        changed_metric["evaluation_id"] = ""
        with self.assertRaisesRegex(SourceMutationEvaluationError, "metrics"):
            validate_source_mutation_evaluation(changed_metric)

        missing_call_case = deepcopy(report)
        missing_call_case["cases"] = missing_call_case["cases"][:-1]
        missing_call_case["case_count"] -= 1
        missing_call_case["metrics"]["adversarial_cases"] -= 1
        missing_call_case["evaluation_id"] = ""
        with self.assertRaisesRegex(SourceMutationEvaluationError, "corpus"):
            validate_source_mutation_evaluation(missing_call_case)

        rejected_control = deepcopy(report)
        rejected_control["controls"]["CALL_PY_EXACT_ARGS"]["admitted"] = False
        rejected_control["evaluation_id"] = ""
        with self.assertRaisesRegex(SourceMutationEvaluationError, "control"):
            validate_source_mutation_evaluation(rejected_control)

        changed_model = deepcopy(report)
        changed_model["mutation_model"]["kernel_companion"] = "missing.json"
        changed_model["evaluation_id"] = ""
        with self.assertRaisesRegex(SourceMutationEvaluationError, "model"):
            validate_source_mutation_evaluation(changed_model)


if __name__ == "__main__":
    unittest.main()
