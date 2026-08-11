from __future__ import annotations

from copy import deepcopy
import inspect
import json
import os
from pathlib import Path
import unittest

from tools.cpython_specialize.rq3_guard_repair_v2_generalization import (
    RQ3V21GeneralizationError,
    _guard_position_candidates,
    _identity,
    build_rq3_v21_generalization_evaluation,
    validate_rq3_v21_generalization_evaluation,
)


class RQ3V21GeneralizationTests(unittest.TestCase):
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
        cls.report, cls.artifacts = build_rq3_v21_generalization_evaluation(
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
            load(
                generated
                / "evaluation"
                / "rq3_guard_repair_expanded"
                / "rq3-guard-repair-expanded-evaluation.json"
            ),
            load(
                generated
                / "evaluation"
                / "rq3_guard_repair_v2"
                / "rq3-guard-repair-v2-followup.json"
            ),
        )

    def test_frozen_first_run_is_two_of_seven(self) -> None:
        metrics = self.report["metrics"]
        self.assertEqual(metrics["target_count"], 7)
        self.assertEqual(metrics["unique_macro_count"], 7)
        self.assertEqual(metrics["detection_count"], 7)
        self.assertEqual(metrics["negative_witness_count"], 7)
        self.assertEqual(metrics["diagnosis_count"], 2)
        self.assertEqual(metrics["candidate_generation_count"], 2)
        self.assertEqual(metrics["proof_repair_count"], 2)
        self.assertEqual(metrics["exact_source_recovery_count"], 2)
        self.assertEqual(metrics["human_intervention_count"], 5)
        self.assertEqual(metrics["candidate_count"], 17)
        self.assertEqual(metrics["published_patch_count"], 2)
        self.assertEqual(len(self.artifacts), 2)

    def test_recursion_generalizes_but_pep523_does_not(self) -> None:
        recursion = [
            case
            for case in self.report["cases"]
            if case["fault_class"] == "recursion-limit-guard-deletion"
        ]
        pep523 = [
            case
            for case in self.report["cases"]
            if case["fault_class"] == "pep523-guard-deletion"
        ]
        self.assertEqual(len(recursion), 2)
        self.assertTrue(
            all(
                case["repair_resolution"] == "proof-replayed-repair"
                and case["exact_source_recovery"]
                for case in recursion
            )
        )
        self.assertEqual(len(pep523), 5)
        self.assertTrue(
            all(
                case["repair_resolution"] == "open"
                and case["candidate_count"] == 0
                and case["diagnosis"]["kind"] == "missing-state-guard"
                for case in pep523
            )
        )

    def test_repeated_source_occurrences_are_distinct(self) -> None:
        method_o = next(
            case
            for case in self.report["cases"]
            if case["opcode"] == "CALL_METHOD_DESCRIPTOR_O"
        )
        pop_positions = [
            position["position_id"]
            for position in method_o["source_positions"]
            if position["anchor_uop"] == "POP_TOP"
        ]
        self.assertEqual(pop_positions, ["POP_TOP#0", "POP_TOP#1", "POP_TOP#2"])
        passed = next(
            candidate
            for candidate in method_o["candidates"]
            if candidate["proof_replay"]["status"] == "passed"
        )
        self.assertEqual(
            passed["generation"]["anchor_uop"],
            "_CALL_METHOD_DESCRIPTOR_O",
        )

    def test_generator_has_no_oracle_parameters(self) -> None:
        parameters = inspect.signature(_guard_position_candidates).parameters
        for forbidden in (
            "original_source",
            "deleted_guard_uop",
            "positive_proof_binding",
            "mutation_diff",
        ):
            self.assertNotIn(forbidden, parameters)

    def test_tampering_fails_closed(self) -> None:
        changed = deepcopy(self.report)
        changed["metrics"]["proof_repair_count"] = 7
        with self.assertRaisesRegex(RQ3V21GeneralizationError, "identity"):
            validate_rq3_v21_generalization_evaluation(changed)

        changed = deepcopy(self.report)
        proved = next(
            candidate
            for case in changed["cases"]
            for candidate in case["candidates"]
            if candidate["proof_replay"]["status"] == "passed"
        )
        proved["patch_published"] = False
        changed["evaluation_id"] = ""
        changed["evaluation_id"] = _identity(changed)
        with self.assertRaisesRegex(
            RQ3V21GeneralizationError, "unproved patch"
        ):
            validate_rq3_v21_generalization_evaluation(changed)


if __name__ == "__main__":
    unittest.main()
