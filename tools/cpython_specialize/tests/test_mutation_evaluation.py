from __future__ import annotations

import os
import unittest
from pathlib import Path

from tools.cpython_specialize.templates.mutation_evaluation import (
    MutationEvaluationError,
    build_mutation_evaluation,
    validate_mutation_evaluation,
)


class MutationEvaluationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        default = Path(__file__).resolve().parents[4] / "cpython-3.15.0b4"
        cls.cpython_root = Path(os.environ.get("CPYTHON_ROOT", default))
        if not cls.cpython_root.is_dir():
            raise unittest.SkipTest(
                f"CPython checkout not found: {cls.cpython_root}"
            )

    def test_baseline_rejects_and_ablations_expose_their_target(self) -> None:
        report = build_mutation_evaluation(self.cpython_root)
        self.assertEqual(report["mutant_count"], 11)
        self.assertEqual(report["baseline"]["false_acceptances"], 0)
        self.assertEqual(
            set(report["valid_controls"]),
            {"pure-binary", "hybrid-getitem", "load-attr-direct"},
        )
        for metric in report["ablations"].values():
            self.assertGreater(metric["applicable_mutants"], 0)
            self.assertEqual(
                metric["false_acceptances"], metric["applicable_mutants"]
            )

    def test_report_identity_is_deterministic(self) -> None:
        first = build_mutation_evaluation(self.cpython_root)
        second = build_mutation_evaluation(self.cpython_root)
        self.assertEqual(first["evaluation_id"], second["evaluation_id"])
        validate_mutation_evaluation(first)
        first["evaluation_id"] = "0" * 64
        with self.assertRaisesRegex(MutationEvaluationError, "identity mismatch"):
            validate_mutation_evaluation(first)


if __name__ == "__main__":
    unittest.main()
