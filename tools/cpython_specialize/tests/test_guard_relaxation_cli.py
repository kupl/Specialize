from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import unittest

from tools.cpython_specialize.guard_ab_evaluation import (
    GuardABEvaluationError,
    materialize_guard_patch,
    validate_guard_patch_manifest,
)
from tools.cpython_specialize.guard_relaxation_cli import (
    recommended_mutation_ids,
)


PROJECT_ROOT = Path(__file__).resolve().parents[3]
BASELINE_ROOT = PROJECT_ROOT.parent / "cpython-callkw-315b4"
GUARD_REPORT = (
    PROJECT_ROOT
    / "tools/cpython_specialize/generated/evaluation/CPython315GuardAdequacyMinimality.json"
)
CURRENT_BUNDLE = (
    PROJECT_ROOT
    / "tools/cpython_specialize/generated/evaluation/"
    "current_guard_source_suggestions"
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
        cls.bundle = json.loads((CURRENT_BUNDLE / "index.json").read_text())

    def test_current_extractor_bundle_has_21_proof_bound_relaxations(self) -> None:
        relaxations = self.bundle["safe_relaxations"]
        self.assertEqual(len(relaxations), 21)
        patches: set[str] = set()
        for entry in relaxations:
            manifest = json.loads(
                (CURRENT_BUNDLE / entry["manifest"]).read_text()
            )
            patch = (CURRENT_BUNDLE / entry["patch"]).read_text()
            validate_guard_patch_manifest(manifest, patch=patch)
            self.assertTrue(patch.startswith("--- a/"))
            self.assertEqual(
                manifest["status"], "materialized-not-runtime-validated"
            )
            self.assertFalse(manifest["upstream_ready"])
            kernel = PROJECT_ROOT / manifest["proof"]["kernel_artifact"]
            self.assertTrue(kernel.is_file())
            self.assertEqual(
                sha256(kernel.read_bytes()).hexdigest(),
                manifest["proof"]["kernel_artifact_sha256"],
            )
            patches.add(patch)
        self.assertEqual(len(patches), 21)

    def test_archived_pre_effectir_report_fails_closed(self) -> None:
        """A frozen report is evidence, not a current materialization input."""
        mutation_id = recommended_mutation_ids(self.report)[0]
        with self.assertRaisesRegex(
            GuardABEvaluationError,
            "regenerate the proof inventory and guard analysis",
        ):
            materialize_guard_patch(
                self.report, mutation_id, BASELINE_ROOT
            )

    def test_current_manifest_tampering_fails_closed(self) -> None:
        entry = self.bundle["safe_relaxations"][0]
        manifest = json.loads(
            (CURRENT_BUNDLE / entry["manifest"]).read_text()
        )
        patch = (CURRENT_BUNDLE / entry["patch"]).read_text()
        changed = deepcopy(manifest)
        changed["proof"]["kernel_artifact_sha256"] = "0" * 64
        with self.assertRaisesRegex(
            GuardABEvaluationError, "identity mismatch"
        ):
            validate_guard_patch_manifest(changed, patch=patch)


if __name__ == "__main__":
    unittest.main()
