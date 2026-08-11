from __future__ import annotations

from collections import Counter
from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest

from tools.cpython_specialize.templates.policy import (
    ReportPolicy,
    authoritative_report_errors,
    evaluate_report_policy,
    validate_policy_result,
)
from tools.cpython_specialize.templates.policy_cli import main as policy_cli_main
from tools.cpython_specialize.templates.validation import REPORT_SCHEMA_VERSION
from tools.cpython_specialize.templates.manifest import canonical_json, sha256_text
from tools.cpython_specialize.templates.template_soundness import (
    TEMPLATE_SOUNDNESS_SCHEMA_VERSION,
)


def _plan(
    opcode: str,
    proof: str = "proved",
    *,
    fingerprint: str | None = None,
) -> dict[str, object]:
    plan: dict[str, object] = {
        "opcode": opcode,
        "template_id": f"template.{opcode.lower()}",
        "nsir_fingerprint": fingerprint or f"nsir-{opcode.lower()}",
        "extraction_status": "ok",
        "match_status": "unique",
        "proof_status": proof,
        "trust_status": "source-derived",
        "kernel_check_status": "passed",
        "kernel_binding_validation_status": "passed",
        "claim_kind": "refinement",
        "positive_binding_validation_status": "passed",
        "failure_binding_validation_status": "not-run",
    }
    if proof == "verification-failure-region":
        plan.update(
            claim_kind="refinement-refutation",
            positive_binding_validation_status="not-run",
            failure_binding_validation_status="passed",
        )
    elif proof == "open-obligation":
        plan.update(
            trust_status="trusted-contract-required",
            kernel_check_status="not-run",
            kernel_binding_validation_status="not-run",
            claim_kind="not-applicable",
            positive_binding_validation_status="not-run",
        )
    return plan


def _unsupported(opcode: str, fingerprint: str) -> dict[str, object]:
    plan = _plan(opcode, fingerprint=fingerprint)
    plan.update(
        match_status="unsupported-pattern",
        proof_status="not-run",
        trust_status="not-applicable",
        kernel_check_status="not-run",
        kernel_binding_validation_status="not-run",
        claim_kind="not-applicable",
        positive_binding_validation_status="not-run",
    )
    return plan


def _extraction_failure(opcode: str) -> dict[str, object]:
    plan = _unsupported(opcode, "")
    plan.update(
        nsir_fingerprint="",
        extraction_status="extraction-failure",
        match_status="not-run",
    )
    return plan


def _report(
    plans: list[dict[str, object]],
    *,
    run_id: str = "run-current",
) -> dict[str, object]:
    names = [str(plan["opcode"]) for plan in plans]

    def counts(field: str) -> dict[str, int]:
        return dict(sorted(Counter(str(plan[field]) for plan in plans).items()))

    discovery = {
        "schema_version": 1,
        "status": "ok",
        "selection_mode": "all-discovered",
        "source_version": "3.test",
        "source_commit": "a" * 40,
        "discovered_total": len(names),
        "selected_total": len(names),
        "reported_total": len(names),
        "selection_complete": True,
        "source_complete": True,
        "discovered": names,
        "selected": names,
        "reported": names,
        "missing_selected": [],
        "unexpected_reported": [],
        "duplicate_reported": [],
        "diagnostic": None,
    }
    soundness_payload = {
        "schema_version": TEMPLATE_SOUNDNESS_SCHEMA_VERSION,
        "entries": [
            {
                "template_id": template_id,
                "validation_status": "valid",
            }
            for template_id in sorted(
                {
                    str(plan["template_id"])
                    for plan in plans
                    if plan.get("template_id")
                }
            )
        ],
    }
    return {
        "schema_version": REPORT_SCHEMA_VERSION,
        "run_manifest": {
            "run_id": run_id,
            "selection_mode": "all-discovered",
            "kernel_check_requested": True,
            "source_version": "3.test",
            "source_commit": "a" * 40,
        },
        "tcb_inventory": {
            "schema_version": 1,
            "run_id": run_id,
            "inventory_id": f"tcb-{run_id}",
        },
        "template_soundness": {
            **soundness_payload,
            "report_id": sha256_text(canonical_json(soundness_payload)),
        },
        "evidence_providers": [],
        "discovery": discovery,
        "total": len(plans),
        "extraction_status": counts("extraction_status"),
        "match_status": counts("match_status"),
        "proof_status": counts("proof_status"),
        "trust_status": counts("trust_status"),
        "false_acceptance_policy": "fail-closed",
        "plans": plans,
    }


class ReportPolicyTests(unittest.TestCase):
    def test_final_claim_requires_a_valid_template_soundness_entry(self) -> None:
        report = _report([_plan("PROVED")])
        changed = deepcopy(report)
        changed["template_soundness"]["entries"][0][
            "validation_status"
        ] = "invalid"
        payload = {
            "schema_version": changed["template_soundness"]["schema_version"],
            "entries": changed["template_soundness"]["entries"],
        }
        changed["template_soundness"]["report_id"] = sha256_text(
            canonical_json(payload)
        )
        errors = authoritative_report_errors(changed)
        self.assertTrue(
            any("uses an invalid template theorem" in error for error in errors),
            errors,
        )

    def test_triage_complete_accepts_each_final_fail_closed_class(self) -> None:
        report = _report(
            [
                _plan("PROVED"),
                _plan("COUNTEREXAMPLE", "verification-failure-region"),
                _plan("CONTRACT", "open-obligation"),
                _unsupported("NEW_SHAPE", "shape-new"),
                _extraction_failure("NEW_SYNTAX"),
            ]
        )
        self.assertEqual(authoritative_report_errors(report), ())
        triage = evaluate_report_policy(report, ReportPolicy.TRIAGE_COMPLETE)
        self.assertEqual(triage["status"], "passed")
        self.assertEqual(triage["exit_code"], 0)
        self.assertEqual(triage["proved"], 1)
        self.assertEqual(triage["non_success"], 4)
        self.assertEqual(validate_policy_result(triage), ())

        strict = evaluate_report_policy(report, ReportPolicy.ALL_PROVED)
        self.assertEqual(strict["status"], "failed")
        self.assertEqual(strict["exit_code"], 3)
        self.assertEqual(strict["violation_count"], 4)
        self.assertEqual(validate_policy_result(strict), ())

    def test_authoritative_denominator_rejects_partial_or_incomplete_run(self) -> None:
        partial = _report([_plan("A")])
        partial["run_manifest"]["selection_mode"] = "all-supported"
        partial["discovery"]["selection_mode"] = "all-supported"
        partial["discovery"]["source_complete"] = False
        result = evaluate_report_policy(partial, ReportPolicy.TRIAGE_COMPLETE)
        self.assertEqual(result["status"], "invalid-report")
        self.assertEqual(result["exit_code"], 2)
        self.assertFalse(result["authoritative_denominator"])

        incomplete = _report([_plan("A")])
        incomplete["discovery"]["selection_complete"] = False
        result = evaluate_report_policy(incomplete, ReportPolicy.TRIAGE_COMPLETE)
        self.assertEqual(result["status"], "invalid-report")

    def test_no_new_non_success_uses_stable_name_and_structural_rename(self) -> None:
        baseline = _report(
            [
                _unsupported("OLD_NAME", "rename-shape"),
                _unsupported("CHANGING", "old-shape"),
                _plan("STABLE", fingerprint="stable-shape"),
            ],
            run_id="run-baseline",
        )
        accepted = _report(
            [
                _unsupported("RENAMED", "rename-shape"),
                _unsupported("CHANGING", "old-shape"),
                _plan("STABLE", fingerprint="stable-shape"),
                _plan("NEW_PROVED", fingerprint="new-proved"),
            ]
        )
        result = evaluate_report_policy(
            accepted, ReportPolicy.NO_NEW_NON_SUCCESS, baseline=baseline
        )
        self.assertEqual(result["status"], "passed")

        changed = _report(
            [
                _unsupported("RENAMED", "rename-shape"),
                _unsupported("CHANGING", "changed-shape"),
                _unsupported("NEW_UNSUPPORTED", "brand-new-shape"),
                _unsupported("STABLE", "stable-shape"),
            ]
        )
        result = evaluate_report_policy(
            changed, ReportPolicy.NO_NEW_NON_SUCCESS, baseline=baseline
        )
        self.assertEqual(result["status"], "failed")
        codes = {item["code"] for item in result["violations"]}
        self.assertEqual(
            codes,
            {
                "changed-rule-not-proved",
                "new-rule-not-proved",
                "proved-rule-regressed",
            },
        )

    def test_baseline_compatible_rejects_removed_and_weaker_evidence(self) -> None:
        baseline = _report(
            [_plan("KEEP", fingerprint="keep"), _plan("REMOVE", fingerprint="gone")],
            run_id="run-baseline",
        )
        current = _report([_unsupported("KEEP", "keep"), _plan("NEW")])
        result = evaluate_report_policy(
            current, ReportPolicy.BASELINE_COMPATIBLE, baseline=baseline
        )
        self.assertEqual(result["status"], "failed")
        self.assertEqual(
            {item["code"] for item in result["violations"]},
            {"baseline-evidence-regressed", "baseline-rule-missing"},
        )

    def test_cli_exit_matrix_and_machine_readable_artifacts(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)

            def invoke(
                name: str, report: dict[str, object], policy: str
            ) -> tuple[int, dict[str, object]]:
                report_path = root / f"{name}-report.json"
                result_path = root / f"{name}-result.json"
                report_path.write_text(json.dumps(report))
                exit_code = policy_cli_main(
                    [
                        "--report",
                        str(report_path),
                        "--policy",
                        policy,
                        "--result-out",
                        str(result_path),
                    ]
                )
                return exit_code, json.loads(result_path.read_text())

            pre_report = {
                "schema_version": 1,
                "status": "pipeline-failure",
                "stage": "source-discovery",
            }
            code, result = invoke(
                "pre-report", pre_report, "triage-complete"
            )
            self.assertEqual((code, result["status"]), (2, "invalid-report"))

            incomplete = _report([_plan("A")])
            incomplete["discovery"]["selection_complete"] = False
            code, result = invoke(
                "incomplete", incomplete, "triage-complete"
            )
            self.assertEqual((code, result["status"]), (2, "invalid-report"))

            non_success = _report([_plan("A"), _unsupported("B", "b")])
            code, result = invoke(
                "valid-triage", non_success, "triage-complete"
            )
            self.assertEqual((code, result["status"]), (0, "passed"))
            code, result = invoke("strict-fail", non_success, "all-proved")
            self.assertEqual((code, result["status"]), (3, "failed"))
            self.assertEqual(result["violations"][0]["opcode"], "B")

            all_proved = _report([_plan("A"), _plan("B")])
            code, result = invoke("strict-pass", all_proved, "all-proved")
            self.assertEqual((code, result["status"]), (0, "passed"))
            self.assertEqual(validate_policy_result(result), ())


if __name__ == "__main__":
    unittest.main()
