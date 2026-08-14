from __future__ import annotations

import json
import subprocess
import tempfile
from dataclasses import replace
from pathlib import Path
import unittest
from unittest.mock import patch

from tools.cpython_specialize.templates.evaluation import (
    EvaluationError as EvaluationModelError,
    build_adapted_registry_freeze,
    build_run_failure_evaluation,
    build_held_out_evaluation,
    build_parent_outcome_comparison,
    held_out_evaluation_errors,
    run_failure_evaluation_errors,
)
from tools.cpython_specialize.templates.manifest import sha256_file
from tools.cpython_specialize.templates.evaluation_cli import (
    EvaluationError,
    _evaluation_summary,
    _write_immutable,
    main as evaluation_cli_main,
)


def _plan(
    opcode: str,
    semantic: str,
    proof: str,
    *,
    kernel: str = "passed",
) -> dict[str, object]:
    return {
        "opcode": opcode,
        "nsir_fingerprint": f"nsir-{semantic}",
        "template_bindings": [],
        "contracts": [],
        "claim_kind": "conditional-contextual-refinement",
        "positive_proof_binding": {"nsir_semantic_sha256": semantic},
        "extraction_status": "ok",
        "match_status": "unique",
        "proof_status": proof,
        "trust_status": "trusted-contracts-used",
        "kernel_check_status": kernel,
    }


def _report(
    run_id: str, version: str, plans: list[dict[str, object]]
) -> dict[str, object]:
    names = [str(plan["opcode"]) for plan in plans]
    return {
        "run_manifest": {
            "run_id": run_id,
            "source_version": version,
            "source_commit": run_id * 8,
        },
        "discovery": {
            "source_complete": True,
            "discovered_total": len(plans),
        },
        "plans": plans,
        "total": len(plans),
        "reported": names,
    }


class HeldOutEvaluationTests(unittest.TestCase):
    def test_run_failure_has_no_proof_denominator_and_is_content_addressed(
        self,
    ) -> None:
        development = _report("dev", "3.dev", [_plan("A", "a", "proved")])
        freeze = {"freeze_id": "freeze-test"}
        failure = {
            "stage": "installation-analysis",
            "provider_id": "installation-analysis",
            "exception_type": "ExtractionError",
            "diagnostic": "injected common-provider failure",
            "diagnostic_source": "test",
            "selection_mode": "all-discovered",
            "source_version": "3.held",
            "source_commit": "a" * 40,
        }
        evaluation = build_run_failure_evaluation(
            freeze=freeze,
            development_report=development,
            pipeline_failure=failure,
            pipeline_exit_code=2,
            command=("python", "-m", "template-cli"),
            output_presence={
                "plans": False,
                "report": False,
                "run_manifest": False,
                "tcb_inventory": False,
            },
        )
        metrics = evaluation["metrics"]
        assert isinstance(metrics, dict)
        self.assertEqual(evaluation["status"], "pipeline-failure")
        self.assertFalse(evaluation["auditable_report_produced"])
        self.assertIsNone(metrics["zero_touch_denominator"])
        self.assertIsNone(metrics["zero_touch_proof_rate"])
        self.assertEqual(metrics["zero_touch_proved_count"], 0)
        self.assertEqual(run_failure_evaluation_errors(evaluation, freeze), ())

        changed = json.loads(json.dumps(evaluation))
        changed["metrics"]["zero_touch_proof_rate"] = 0.0
        self.assertTrue(
            any(
                "evaluation id" in error
                for error in run_failure_evaluation_errors(changed, freeze)
            )
        )
        self.assertTrue(
            any(
                "proof rate" in error
                for error in run_failure_evaluation_errors(changed, freeze)
            )
        )

    def test_new_changed_and_unchanged_cohorts_are_separate(self) -> None:
        development = _report(
            "dev",
            "3.dev",
            [_plan("SAME", "same", "proved"), _plan("CHANGED", "old", "proved")],
        )
        held_out = _report(
            "held",
            "3.held",
            [
                _plan("SAME", "same", "proved"),
                _plan("CHANGED", "new", "open-obligation", kernel="not-run"),
                _plan("NEW", "brand-new", "proved"),
            ],
        )
        freeze = {"freeze_id": "freeze-test"}
        with tempfile.TemporaryDirectory() as temporary:
            report_path = Path(temporary) / "held-out.json"
            report_path.write_text(json.dumps(held_out))
            evaluation = build_held_out_evaluation(
                freeze=freeze,
                development_report=development,
                held_out_report=held_out,
                held_out_report_path=report_path,
                pipeline_exit_code=0,
            )

        cohorts = evaluation["cohorts"]
        metrics = evaluation["metrics"]
        assert isinstance(cohorts, dict)
        assert isinstance(metrics, dict)
        self.assertEqual(cohorts["new"], ["NEW"])
        self.assertEqual(cohorts["changed"], ["CHANGED"])
        self.assertEqual(cohorts["unchanged"], ["SAME"])
        self.assertEqual(cohorts["zero_touch_proved"], ["NEW"])
        self.assertEqual(metrics["zero_touch_denominator"], 2)
        self.assertEqual(metrics["zero_touch_proved_count"], 1)
        self.assertEqual(metrics["zero_touch_proof_rate"], 0.5)
        self.assertEqual(metrics["triage_oracle_status"], "unreviewed")
        self.assertEqual(
            held_out_evaluation_errors(
                evaluation, freeze, held_out_report=held_out
            ),
            (),
        )

    def test_evaluation_identity_mutation_fails_closed(self) -> None:
        development = _report("dev", "3.dev", [_plan("A", "a", "proved")])
        held_out = _report("held", "3.held", [_plan("A", "a", "proved")])
        freeze = {"freeze_id": "freeze-test"}
        with tempfile.TemporaryDirectory() as temporary:
            report_path = Path(temporary) / "held-out.json"
            report_path.write_text(json.dumps(held_out))
            evaluation = build_held_out_evaluation(
                freeze=freeze,
                development_report=development,
                held_out_report=held_out,
                held_out_report_path=report_path,
                pipeline_exit_code=0,
            )
        changed = dict(evaluation)
        changed["pipeline_exit_code"] = 2
        self.assertTrue(
            any(
                "evaluation id" in error
                for error in held_out_evaluation_errors(changed, freeze)
            )
        )

    def test_assisted_summary_uses_assisted_metrics(self) -> None:
        evaluation = {
            "adaptation_kind": "template-assisted",
            "evaluation_id": "evaluation-test",
            "metrics": {
                "assisted_proved_count": 6,
                "eligible_changed_or_new_denominator": 81,
                "zero_touch_proved_count": 0,
                "zero_touch_denominator": None,
            },
        }
        self.assertEqual(
            _evaluation_summary(evaluation),
            "held-out assisted evaluation preserved: evaluation-test "
            "(6/81 changed/new proved)",
        )

    def test_parent_outcome_recovery_is_distinct_from_semantic_cohort(self) -> None:
        development = _report(
            "dev", "3.dev", [_plan("RECOVERED", "same", "proved")]
        )
        parent = _report(
            "parent",
            "3.held",
            [_plan("RECOVERED", "", "not-run", kernel="not-run")],
        )
        current = _report(
            "current",
            "3.held",
            [_plan("RECOVERED", "same", "proved")],
        )
        parent["run_manifest"]["source_commit"] = "a" * 40
        current["run_manifest"]["source_commit"] = "a" * 40
        with tempfile.TemporaryDirectory() as temporary:
            parent_path = Path(temporary) / "parent.json"
            current_path = Path(temporary) / "current.json"
            parent_path.write_text(json.dumps(parent))
            current_path.write_text(json.dumps(current))
            freeze = {
                "freeze_id": "freeze-assisted",
                "adaptation_kind": "template-assisted",
                "parent_evaluation_id": "evaluation-parent",
                "parent_outcome_comparison_required": True,
                "parent_held_out_report_sha256": sha256_file(parent_path),
            }
            evaluation = build_held_out_evaluation(
                freeze=freeze,
                development_report=development,
                held_out_report=current,
                held_out_report_path=current_path,
                pipeline_exit_code=0,
                parent_held_out_report=parent,
                parent_held_out_report_path=parent_path,
            )

        metrics = evaluation["metrics"]
        comparison = evaluation["parent_outcome_comparison"]
        assert isinstance(metrics, dict)
        assert isinstance(comparison, dict)
        self.assertEqual(metrics["eligible_changed_or_new_denominator"], 0)
        self.assertEqual(metrics["assisted_proved_count"], 0)
        self.assertEqual(metrics["parent_outcome_recovered_to_proved_count"], 1)
        self.assertEqual(comparison["recovered_to_proved"], ["RECOVERED"])
        self.assertEqual(
            held_out_evaluation_errors(
                evaluation,
                freeze,
                parent_held_out_report=parent,
                held_out_report=current,
            ),
            (),
        )
        self.assertEqual(
            _evaluation_summary(evaluation),
            "held-out assisted evaluation preserved: "
            f"{evaluation['evaluation_id']} (0/0 changed/new proved); "
            "1 parent outcomes recovered to proved",
        )

        changed = json.loads(json.dumps(evaluation))
        changed["parent_outcome_comparison"]["recovered_to_proved"] = []
        changed["evaluation_id"] = ""
        errors = held_out_evaluation_errors(
            changed,
            freeze,
            parent_held_out_report=parent,
            held_out_report=current,
        )
        self.assertTrue(any("comparison is inconsistent" in error for error in errors))

    def test_parent_outcome_comparison_rejects_different_source(self) -> None:
        parent = _report("parent", "3.parent", [_plan("A", "a", "proved")])
        current = _report("current", "3.current", [_plan("A", "a", "proved")])
        with self.assertRaisesRegex(
            EvaluationModelError, "same held-out source commit"
        ):
            build_parent_outcome_comparison(
                parent_held_out_report=parent,
                held_out_report=current,
            )

    def test_adapted_freeze_binds_parent_held_out_report(self) -> None:
        development = _report("dev", "3.dev", [_plan("A", "a", "proved")])
        parent_report = _report(
            "parent", "3.held", [_plan("A", "a", "not-run", kernel="not-run")]
        )
        with tempfile.TemporaryDirectory() as temporary:
            parent_path = Path(temporary) / "parent-report.json"
            parent_path.write_text(json.dumps(parent_report))
            parent_evaluation = {
                "freeze_id": "parent-freeze",
                "evaluation_id": "parent-evaluation",
                "held_out_run_id": "parent",
                "held_out_report_sha256": sha256_file(parent_path),
            }
            with (
                patch(
                    "tools.cpython_specialize.templates.evaluation."
                    "build_registry_freeze",
                    return_value={
                        "schema_version": 1,
                        "freeze_id": "base-freeze",
                        "proof_implementation_sha256": "1" * 64,
                    },
                ),
                patch(
                    "tools.cpython_specialize.templates.evaluation."
                    "registry_freeze_errors",
                    return_value=(),
                ),
            ):
                freeze = build_adapted_registry_freeze(
                    development_report=development,
                    development_report_path=Path(temporary) / "development.json",
                    project_root=Path(temporary),
                    parent_freeze={"freeze_id": "parent-freeze"},
                    parent_evaluation=parent_evaluation,
                    adaptation_kind="template-assisted",
                    adaptation_summary="test",
                    changed_files=("template.py",),
                    parent_held_out_report=parent_report,
                    parent_held_out_report_path=parent_path,
                )

        self.assertTrue(freeze["parent_outcome_comparison_required"])
        self.assertEqual(freeze["parent_held_out_run_id"], "parent")
        self.assertEqual(
            freeze["parent_held_out_report_sha256"],
            parent_evaluation["held_out_report_sha256"],
        )

    def test_zero_touch_summary_uses_zero_touch_metrics(self) -> None:
        evaluation = {
            "adaptation_kind": "zero-touch",
            "evaluation_id": "evaluation-test",
            "metrics": {
                "assisted_proved_count": 0,
                "eligible_changed_or_new_denominator": 2,
                "zero_touch_proved_count": 1,
                "zero_touch_denominator": 2,
            },
        }
        self.assertEqual(
            _evaluation_summary(evaluation),
            "held-out zero-touch first run preserved: evaluation-test "
            "(1/2 changed/new proved)",
        )

    def test_first_run_artifact_cannot_be_overwritten(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "first-run.json"
            _write_immutable(path, "first\n", check=False)
            with self.assertRaisesRegex(EvaluationError, "refusing to overwrite"):
                _write_immutable(path, "second\n", check=False)
            _write_immutable(path, "first\n", check=True)
            with self.assertRaisesRegex(EvaluationError, "drifted"):
                _write_immutable(path, "second\n", check=True)

    def test_evaluation_cli_preserves_and_rechecks_child_pipeline_failure(
        self,
    ) -> None:
        development = _report("dev", "3.dev", [_plan("A", "a", "proved")])
        freeze = {"freeze_id": "freeze-test"}

        def fail_pipeline(
            command: tuple[str, ...], **_: object
        ) -> subprocess.CompletedProcess[str]:
            failure_index = command.index("--run-failure-out") + 1
            failure_path = Path(command[failure_index])
            failure_path.write_text(
                json.dumps(
                    {
                        "schema_version": 1,
                        "status": "pipeline-failure",
                        "stage": "installation-analysis",
                        "provider_id": "installation-analysis",
                        "exception_type": "ExtractionError",
                        "diagnostic": "injected child failure",
                        "diagnostic_source": "test",
                        "selection_mode": "all-discovered",
                        "source_version": "3.held",
                        "source_commit": "b" * 40,
                    }
                )
            )
            return subprocess.CompletedProcess(command, 2)

        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            freeze_path = root / "freeze.json"
            development_path = root / "development.json"
            evaluation_path = root / "failure-evaluation.json"
            freeze_path.write_text(json.dumps(freeze))
            development_path.write_text(json.dumps(development))
            arguments = [
                "evaluate",
                "--freeze",
                str(freeze_path),
                "--development-report",
                str(development_path),
                "--held-out-cpython-root",
                str(root / "cpython"),
                "--held-out-report-out",
                str(root / "report.json"),
                "--held-out-plans-out",
                str(root / "plans.json"),
                "--held-out-run-manifest-out",
                str(root / "run.json"),
                "--held-out-tcb-out",
                str(root / "tcb.json"),
                "--evaluation-out",
                str(evaluation_path),
                "--project-root",
                str(root),
            ]
            with (
                patch(
                    "tools.cpython_specialize.templates.evaluation_cli."
                    "registry_freeze_errors",
                    return_value=(),
                ),
                patch(
                    "tools.cpython_specialize.templates.evaluation_cli."
                    "subprocess.run",
                    side_effect=fail_pipeline,
                ),
            ):
                self.assertEqual(evaluation_cli_main(arguments), 2)
                self.assertEqual(
                    evaluation_cli_main([*arguments, "--check"]), 2
                )

            self.assertTrue(evaluation_path.is_file())
            self.assertFalse((root / "report.json").exists())
            self.assertFalse((root / "plans.json").exists())
            evaluation = json.loads(evaluation_path.read_text())
            self.assertEqual(evaluation["status"], "pipeline-failure")
            self.assertEqual(
                evaluation["pipeline_failure"]["stage"],
                "installation-analysis",
            )
            self.assertIsNone(
                evaluation["metrics"]["zero_touch_denominator"]
            )


if __name__ == "__main__":
    unittest.main()
