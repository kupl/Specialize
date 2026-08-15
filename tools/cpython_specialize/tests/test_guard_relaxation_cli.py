from __future__ import annotations

from copy import deepcopy
import json
from pathlib import Path
import unittest

from tools.cpython_specialize.guard_ab_evaluation import (
    GuardABEvaluationError,
    materialize_guard_patch,
)
from tools.cpython_specialize.guard_relaxation_cli import (
    recommended_mutation_ids,
    verify_relaxation_proof_artifacts,
)


PROJECT_ROOT = Path(__file__).resolve().parents[3]
BASELINE_ROOT = PROJECT_ROOT.parent / "cpython-callkw-315b4"
GUARD_REPORT = (
    PROJECT_ROOT
    / "tools/cpython_specialize/generated/evaluation/CPython315GuardAdequacyMinimality.json"
)


class GuardRelaxationCliTests(unittest.TestCase):
    def test_collects_all_maximal_recommendations(self) -> None:
        report = {
            "safe_generalization_recommendations": [
                {
                    "finite_lattice_maximality_status": "complete",
                    "cegis_search_id": "c" * 64,
                    "maximal_proven_relaxations": [
                        {
                            "mutation_id": "b" * 64,
                            "guard_ir_relaxation_id": "d" * 64,
                        }
                    ],
                },
                {
                    "finite_lattice_maximality_status": "complete",
                    "cegis_search_id": "e" * 64,
                    "maximal_proven_relaxations": [
                        {
                            "mutation_id": "a" * 64,
                            "guard_ir_relaxation_id": "f" * 64,
                        }
                    ],
                },
            ]
        }
        self.assertEqual(recommended_mutation_ids(report), ["a" * 64, "b" * 64])

    def test_rejects_duplicate_recommendation(self) -> None:
        report = {
            "safe_generalization_recommendations": [
                {
                    "finite_lattice_maximality_status": "complete",
                    "cegis_search_id": "b" * 64,
                    "maximal_proven_relaxations": [
                        {
                            "mutation_id": "a" * 64,
                            "guard_ir_relaxation_id": "c" * 64,
                        }
                    ],
                },
                {
                    "finite_lattice_maximality_status": "complete",
                    "cegis_search_id": "d" * 64,
                    "maximal_proven_relaxations": [
                        {
                            "mutation_id": "a" * 64,
                            "guard_ir_relaxation_id": "e" * 64,
                        }
                    ],
                },
            ]
        }
        with self.assertRaises(GuardABEvaluationError):
            recommended_mutation_ids(report)

    def test_rejects_candidate_from_an_open_frontier(self) -> None:
        report = {
            "safe_generalization_recommendations": [
                {
                    "finite_lattice_maximality_status": "open-obligation",
                    "cegis_search_id": "b" * 64,
                    "maximal_proven_relaxations": [
                        {
                            "mutation_id": "a" * 64,
                            "guard_ir_relaxation_id": "c" * 64,
                        }
                    ],
                }
            ]
        }
        with self.assertRaisesRegex(
            GuardABEvaluationError, "frontier is not complete"
        ):
            recommended_mutation_ids(report)


@unittest.skipUnless(BASELINE_ROOT.is_dir(), "CPython 3.15 baseline checkout unavailable")
class GuardRelaxationIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = json.loads(GUARD_REPORT.read_text())

    def test_all_current_recommendations_materialize_and_bind_proofs(self) -> None:
        mutation_ids = recommended_mutation_ids(self.report)
        self.assertEqual(len(mutation_ids), 21)
        patches: set[str] = set()
        for mutation_id in mutation_ids:
            manifest, patch = materialize_guard_patch(
                self.report, mutation_id, BASELINE_ROOT
            )
            verify_relaxation_proof_artifacts(
                PROJECT_ROOT, self.report, mutation_id, manifest
            )
            self.assertTrue(patch.startswith("--- a/"))
            self.assertEqual(
                manifest["status"], "materialized-not-runtime-validated"
            )
            self.assertFalse(manifest["upstream_ready"])
            patches.add(patch)
        self.assertEqual(len(patches), 21)

    def test_proof_source_tampering_fails_closed(self) -> None:
        mutation_id = recommended_mutation_ids(self.report)[0]
        manifest, _ = materialize_guard_patch(
            self.report, mutation_id, BASELINE_ROOT
        )
        changed = deepcopy(self.report)
        mutation = next(
            item
            for item in changed["mutations"]
            if item["mutation_id"] == mutation_id
        )
        mutation["evidence"]["source_sha256"] = "0" * 64
        with self.assertRaisesRegex(
            GuardABEvaluationError, "proof source hash mismatch"
        ):
            verify_relaxation_proof_artifacts(
                PROJECT_ROOT, changed, mutation_id, manifest
            )


if __name__ == "__main__":
    unittest.main()
