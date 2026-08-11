from __future__ import annotations

from copy import deepcopy
import inspect
import json
import os
from pathlib import Path
import unittest

from tools.cpython_specialize.rq3_guard_repair_v2_evaluation import (
    RQ3GuardRepairV2Error,
    _identity,
    _state_position_candidates,
    build_rq3_guard_repair_v2_evaluation,
    validate_rq3_guard_repair_v2_evaluation,
)


class RQ3GuardRepairV2Tests(unittest.TestCase):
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
        cls.report, cls.artifacts = build_rq3_guard_repair_v2_evaluation(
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
        )

    def test_seven_positions_are_enumerated_and_one_is_proved(self) -> None:
        case = self.report["case"]
        self.assertEqual(case["candidate_count"], 7)
        self.assertEqual(case["proof_passed_candidate_count"], 1)
        self.assertEqual(case["repair_resolution"], "proof-replayed-repair")
        self.assertTrue(case["exact_source_recovery"])
        self.assertFalse(case["human_intervention_required"])
        passed = [
            candidate
            for candidate in case["candidates"]
            if candidate["proof_replay"]["status"] == "passed"
        ]
        self.assertEqual(
            passed[0]["generation"]["guard_uop"],
            "_CHECK_RECURSION_REMAINING",
        )
        self.assertEqual(
            passed[0]["generation"]["anchor_uop"], "_ALLOCATE_OBJECT"
        )
        self.assertEqual(len(self.artifacts), 1)

    def test_v1_failure_is_preserved_as_predecessor(self) -> None:
        self.assertEqual(
            self.report["study_partition"],
            "post-heldout-followup-development",
        )
        self.assertEqual(
            self.report["case"]["predecessor_v1_outcome"],
            {"repair_resolution": "open", "candidate_count": 0},
        )
        self.assertIn(
            "unbiased held-out performance for grammar v2",
            self.report["claims"]["not_supported"],
        )

    def test_generator_has_no_oracle_parameters(self) -> None:
        parameters = inspect.signature(_state_position_candidates).parameters
        for forbidden in (
            "original_source",
            "deleted_guard_uop",
            "positive_proof_binding",
            "mutation_diff",
        ):
            self.assertNotIn(forbidden, parameters)

    def test_identity_and_publication_tampering_fail_closed(self) -> None:
        changed = deepcopy(self.report)
        changed["metrics"]["candidate_count"] = 1
        with self.assertRaisesRegex(RQ3GuardRepairV2Error, "identity"):
            validate_rq3_guard_repair_v2_evaluation(changed)

        changed = deepcopy(self.report)
        passed = next(
            candidate
            for candidate in changed["case"]["candidates"]
            if candidate["proof_replay"]["status"] == "passed"
        )
        passed["patch_published"] = False
        changed["evaluation_id"] = ""
        changed["evaluation_id"] = _identity(changed)
        with self.assertRaisesRegex(RQ3GuardRepairV2Error, "unproved patch"):
            validate_rq3_guard_repair_v2_evaluation(changed)


if __name__ == "__main__":
    unittest.main()
