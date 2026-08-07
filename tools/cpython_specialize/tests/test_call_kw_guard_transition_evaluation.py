from __future__ import annotations

from copy import deepcopy
import os
from pathlib import Path
import unittest

from tools.cpython_specialize.templates.call_kw_guard_transition_evaluation import (
    CallKwGuardTransitionEvaluationError,
    build_call_kw_guard_transition_evaluation,
    validate_call_kw_guard_transition_evaluation,
)


class CallKwGuardTransitionEvaluationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.project_root = Path(__file__).resolve().parents[3]
        default = cls.project_root.parent / "cpython-3.15.0b4"
        cls.cpython_root = Path(os.environ.get("CPYTHON_ROOT", default))
        if not cls.cpython_root.is_dir():
            raise unittest.SkipTest(
                f"CPython checkout not found: {cls.cpython_root}"
            )
        cls.report = build_call_kw_guard_transition_evaluation(
            cls.cpython_root, project_root=cls.project_root
        )

    def test_guard_addition_switches_to_kernel_checked_refinement(self) -> None:
        self.assertEqual(
            self.report["before"]["claim_kind"], "refinement-refutation"
        )
        self.assertEqual(self.report["after"]["claim_kind"], "refinement")
        self.assertEqual(
            self.report["after"]["construction_variant"],
            "keyword-bound-python",
        )
        self.assertEqual(self.report["kernel_check_status"], "passed")
        self.assertEqual(len(self.report["compiled_modules"]), 3)
        validate_call_kw_guard_transition_evaluation(self.report)

    def test_transition_report_tampering_fails_closed(self) -> None:
        changed = deepcopy(self.report)
        changed["after"]["construction_variant"] = (
            "keyword-bound-missing-recursion"
        )
        changed["evaluation_id"] = ""
        with self.assertRaisesRegex(
            CallKwGuardTransitionEvaluationError, "positive endpoint"
        ):
            validate_call_kw_guard_transition_evaluation(changed)

        malformed_path = deepcopy(self.report)
        malformed_path["compiled_modules"][0]["source"] = None
        malformed_path["evaluation_id"] = ""
        with self.assertRaisesRegex(
            CallKwGuardTransitionEvaluationError, "binding is malformed"
        ):
            validate_call_kw_guard_transition_evaluation(malformed_path)

        wrong_kernel = deepcopy(self.report)
        wrong_kernel["compiled_modules"][0]["kernel_artifact"] = (
            wrong_kernel["compiled_modules"][1]["kernel_artifact"]
        )
        wrong_kernel["evaluation_id"] = ""
        with self.assertRaisesRegex(
            CallKwGuardTransitionEvaluationError, "binding is malformed"
        ):
            validate_call_kw_guard_transition_evaluation(wrong_kernel)


if __name__ == "__main__":
    unittest.main()
