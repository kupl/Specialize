from __future__ import annotations

import copy
from pathlib import Path
import unittest

from tools.cpython_specialize.guard_cegis_evaluation import (
    GuardCEGISEvaluationError,
    build_guard_cegis_evaluation,
    validate_guard_cegis_evaluation,
)
from tools.cpython_specialize.guard_ir import build_guard_lattice


PROJECT_ROOT = Path(__file__).resolve().parents[3]


class GuardCEGISEvaluationTests(unittest.TestCase):
    def _guard_report(self) -> dict[str, object]:
        conjunct = {
            "predicate": "! _PyLong_CheckExactAndCompact ( value_o )",
            "semantic_helper": "_PyLong_CheckExactAndCompact",
        }
        lattice = build_guard_lattice(conjunct)
        candidate_ids = [item.semantic_sha256 for item in lattice.relaxations]
        return {
            "report_id": "a" * 64,
            "source_version": "test",
            "source_commit": "b" * 40,
            "guard_conjunct_count": 1,
            "mutation_excluded_conjunct_count": 0,
            "guard_cegis_searches": [
                {
                    "lattice": lattice.to_dict(),
                    "complete_for_finite_lattice": True,
                    "maximal_safe_candidate_ids": candidate_ids[:2],
                    "steps": [
                        {"action": "query-oracle"},
                        {"action": "query-oracle"},
                        {"action": "eliminate-by-counterexample"},
                    ],
                }
            ],
            "mutations": [
                {
                    "status": status,
                    "evidence": {"adapter_kind": adapter},
                }
                for status, adapter in (
                    ("safe-relaxation", "truthiness-compactness"),
                    ("safe-relaxation", "truthiness-subtype"),
                    ("guard-necessary", "truthiness-full-deletion"),
                )
            ],
            "safe_generalization_recommendations": [
                {
                    "finite_lattice_maximality_status": "complete",
                    "maximal_proven_relaxations": [
                        {"guard_ir_relaxation_id": candidate_ids[0]},
                        {"guard_ir_relaxation_id": candidate_ids[1]},
                    ],
                }
            ],
        }

    def test_builds_quantitative_identity_independent_report(self) -> None:
        report = build_guard_cegis_evaluation(
            self._guard_report(), project_root=PROJECT_ROOT
        )
        metrics = report["metrics"]
        self.assertEqual(metrics["lattices"], 1)
        self.assertEqual(metrics["candidates"], 3)
        self.assertEqual(metrics["complete_searches"], 1)
        self.assertEqual(metrics["multi_maximal_frontiers"], 1)
        self.assertEqual(metrics["published_patch_candidates"], 2)
        self.assertEqual(metrics["oracle_queries"], 2)
        self.assertEqual(metrics["counterexample_eliminations"], 1)
        self.assertAlmostEqual(metrics["query_avoidance_rate"], 1 / 3)
        self.assertEqual(
            report["identity_independence_audit"]["status"], "passed"
        )
        validate_guard_cegis_evaluation(report, project_root=PROJECT_ROOT)

    def test_content_or_generator_drift_fails_closed(self) -> None:
        report = build_guard_cegis_evaluation(
            self._guard_report(), project_root=PROJECT_ROOT
        )
        tampered = copy.deepcopy(report)
        tampered["metrics"]["candidates"] = 100
        with self.assertRaises(GuardCEGISEvaluationError):
            validate_guard_cegis_evaluation(tampered, project_root=PROJECT_ROOT)


if __name__ == "__main__":
    unittest.main()
