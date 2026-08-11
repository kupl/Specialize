from __future__ import annotations

from copy import deepcopy
import json
from pathlib import Path
import unittest

from tools.cpython_specialize.counterexample_repair_search import (
    CounterexampleRepairSearchError,
    _abstract_proposals,
    _classification,
    _existing_guard_proposals,
    _guard_catalog,
    _rank,
    build_counterexample_repair_search,
    validate_counterexample_repair_search,
)
from tools.cpython_specialize.extractor import (
    analyze_cpython,
    extract_from_session,
)


PROJECT_ROOT = Path(__file__).resolve().parents[3]
BASELINE_ROOT = PROJECT_ROOT.parent / "cpython-callkw-315b4"
PROOF_INVENTORY = (
    PROJECT_ROOT
    / "tools/cpython_specialize/generated/CPython315TemplateInventory.json"
)
GUARD_REPORT = (
    PROJECT_ROOT
    / "tools/cpython_specialize/generated/evaluation/"
    "CPython315GuardAdequacyMinimality.json"
)


@unittest.skipUnless(BASELINE_ROOT.is_dir(), "CPython 3.15 baseline unavailable")
class CounterexampleRepairSearchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.inventory = json.loads(PROOF_INVENTORY.read_text())
        cls.guard_report = json.loads(GUARD_REPORT.read_text())
        cls.report, cls.artifacts = build_counterexample_repair_search(
            cls.inventory,
            cls.guard_report,
            project_root=PROJECT_ROOT,
            baseline_root=BASELINE_ROOT,
        )

    def test_current_counterexamples_are_classified_and_proof_gated(self) -> None:
        self.assertEqual(
            self.report["summary"],
            {
                "counterexamples": 2,
                "resolved": 2,
                "open_obligations": 0,
                "candidates": 4,
                "candidate_statuses": {
                    "materialized-not-runtime-validated": 2,
                    "proof-required": 2,
                },
                "classifications": {"missing-state-guard": 2},
                "published_proved_artifacts": 4,
            },
        )
        validate_counterexample_repair_search(
            self.report, artifacts=self.artifacts
        )
        for counterexample in self.report["counterexamples"]:
            candidates = {
                candidate["mutation_kind"]: candidate
                for candidate in counterexample["candidates"]
            }
            insertion = candidates["insert-existing-guard"]
            fallback = candidates["deopt-on-witness-region"]
            self.assertEqual(insertion["proof"]["status"], "passed")
            self.assertEqual(
                insertion["source_validation"]["status"], "passed"
            )
            self.assertIsNotNone(insertion["materialization"])
            self.assertTrue(
                insertion["ranking"]["eligible_for_runtime_evaluation"]
            )
            self.assertFalse(
                insertion["ranking"]["eligible_for_application"]
            )
            self.assertEqual(fallback["status"], "proof-required")
            self.assertIsNone(fallback["materialization"])

    def test_unregistered_opcode_gets_preflight_but_no_unproved_patch(self) -> None:
        source_plan = next(
            plan
            for plan in self.inventory["plans"]
            if plan.get("opcode") == "CALL_EX_PY"
            and plan.get("proof_status") == "verification-failure-region"
        )
        synthetic = deepcopy(source_plan)
        synthetic["opcode"] = "FOR_ITER_GEN"
        synthetic["failure_witness_binding"]["opcode"] = "FOR_ITER_GEN"
        inventory = {"plans": [synthetic]}
        report, artifacts = build_counterexample_repair_search(
            inventory,
            self.guard_report,
            project_root=PROJECT_ROOT,
            baseline_root=BASELINE_ROOT,
        )
        self.assertEqual(report["summary"]["resolved"], 0)
        self.assertEqual(report["summary"]["open_obligations"], 1)
        counterexample = report["counterexamples"][0]
        insertion = next(
            candidate
            for candidate in counterexample["candidates"]
            if candidate["mutation_kind"] == "insert-existing-guard"
        )
        self.assertEqual(insertion["status"], "proof-required")
        self.assertEqual(
            insertion["source_validation"]["status"], "passed"
        )
        self.assertEqual(
            insertion["source_validation"]["preflight"]["source_synthesis"][
                "anchor_uop"
            ],
            "_FOR_ITER_GEN_FRAME",
        )
        self.assertFalse(
            insertion["source_validation"]["unproved_patch_emitted"]
        )
        self.assertIsNone(insertion["materialization"])
        self.assertEqual(artifacts, {})

    def test_structured_witness_classifies_weak_guard_and_stale_cache(self) -> None:
        session = analyze_cpython(BASELINE_ROOT)
        rule = extract_from_session(session, "BINARY_OP_ADD_INT")
        base = {
            "failure_state_predicate": "",
            "failure_witness_binding": {
                "state_predicate": "subclass input accepted by current guard",
                "generic_observation": "generic dispatch",
                "specialized_observation": "wrong exact-int result",
                "guard_conditions": ["PyLong_CheckExact(left)"],
            },
        }
        weak = _classification(base, rule)
        self.assertEqual(weak["kind"], "insufficient-existing-guard")

        cached = deepcopy(base)
        cached["failure_witness_binding"]["state_predicate"] = (
            "cache is stale and function_version != cached_function_version"
        )
        stale = _classification(cached, rule)
        self.assertEqual(stale["kind"], "stale-cache-version")
        cache_candidates = _existing_guard_proposals(
            counterexample_id="0" * 64,
            opcode=rule.name,
            rule=rule,
            classification=stale,
            catalog=_guard_catalog(session),
        )
        self.assertTrue(cache_candidates)
        self.assertTrue(
            all(
                candidate["mutation_kind"]
                == "insert-cache-version-guard"
                for candidate in cache_candidates
            )
        )
        weak_candidates = _abstract_proposals(
            counterexample_id="0" * 64,
            opcode=rule.name,
            rule=rule,
            classification=weak,
        )
        self.assertEqual(
            {
                candidate["mutation_kind"]
                for candidate in weak_candidates
            },
            {
                "strengthen-guard-condition",
                "deopt-on-witness-region",
            },
        )

    def test_runtime_correctness_and_performance_affect_ranking(self) -> None:
        proposal = {
            "mutation_kind": "insert-existing-guard",
        }
        baseline = _rank(
            proposal,
            proof_status="passed",
            source_status="passed",
            source_changed_lines=1,
            runtime=None,
        )
        passed = _rank(
            proposal,
            proof_status="passed",
            source_status="passed",
            source_changed_lines=1,
            runtime={"correctness": "passed", "throughput_ratio": 1.05},
        )
        failed = _rank(
            proposal,
            proof_status="passed",
            source_status="passed",
            source_changed_lines=1,
            runtime={"correctness": "failed", "throughput_ratio": 1.20},
        )
        self.assertGreater(passed["score"], baseline["score"])
        self.assertTrue(passed["eligible_for_application"])
        self.assertFalse(failed["eligible_for_application"])
        self.assertLess(failed["score"], baseline["score"])

    def test_runtime_result_is_bound_to_candidate_and_reorders_report(self) -> None:
        insertion = next(
            candidate
            for candidate in self.report["counterexamples"][0]["candidates"]
            if candidate["mutation_kind"] == "insert-existing-guard"
        )
        runtime_results = {
            "schema_version": 1,
            "results": [
                {
                    "candidate_id": insertion["candidate_id"],
                    "correctness": "passed",
                    "throughput_ratio": 1.03,
                }
            ],
        }
        report, _ = build_counterexample_repair_search(
            self.inventory,
            self.guard_report,
            project_root=PROJECT_ROOT,
            baseline_root=BASELINE_ROOT,
            runtime_results=runtime_results,
        )
        rebound = next(
            candidate
            for counterexample in report["counterexamples"]
            for candidate in counterexample["candidates"]
            if candidate["candidate_id"] == insertion["candidate_id"]
        )
        self.assertEqual(
            rebound["runtime_evaluation"]["correctness"], "passed"
        )
        self.assertTrue(
            rebound["ranking"]["eligible_for_application"]
        )
        self.assertRegex(
            report["runtime_results_sha256"],
            r"^[0-9a-f]{64}$",
        )

    def test_report_tampering_fails_closed(self) -> None:
        changed = deepcopy(self.report)
        changed["safety"]["unproved_patch_publication"] = True
        with self.assertRaisesRegex(
            CounterexampleRepairSearchError, "identity mismatch"
        ):
            validate_counterexample_repair_search(changed)


if __name__ == "__main__":
    unittest.main()
