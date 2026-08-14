"""Freeze the prover and preserve an immutable held-out first run."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from ..extractor import (
    ExtractionError,
    cpython_source_identity,
)
from .evaluation import (
    EvaluationError,
    build_run_failure_evaluation,
    build_held_out_evaluation,
    build_adapted_registry_freeze,
    build_registry_freeze,
    held_out_evaluation_errors,
    registry_freeze_errors,
    run_failure_evaluation_errors,
)


def _render(value: object) -> str:
    return json.dumps(value, indent=2, sort_keys=True) + "\n"


def _evaluation_summary(evaluation: dict[str, object]) -> str:
    metrics = evaluation["metrics"]
    assert isinstance(metrics, dict)
    evaluation_id = evaluation["evaluation_id"]
    if evaluation["adaptation_kind"] == "zero-touch":
        return (
            "held-out zero-touch first run preserved: "
            f"{evaluation_id} "
            f"({metrics['zero_touch_proved_count']}/"
            f"{metrics['zero_touch_denominator']} changed/new proved)"
        )
    summary = (
        "held-out assisted evaluation preserved: "
        f"{evaluation_id} "
        f"({metrics['assisted_proved_count']}/"
        f"{metrics['eligible_changed_or_new_denominator']} changed/new proved)"
    )
    recovered = metrics.get("parent_outcome_recovered_to_proved_count")
    if recovered is not None:
        summary += f"; {recovered} parent outcomes recovered to proved"
    return summary


def _load(path: Path, label: str) -> dict[str, object]:
    try:
        value = json.loads(path.read_text())
    except (OSError, json.JSONDecodeError) as error:
        raise EvaluationError(f"cannot read {label}: {error}") from error
    if not isinstance(value, dict):
        raise EvaluationError(f"{label} must be a JSON object")
    return value


def _preflight_outputs(paths: tuple[Path, ...], check: bool) -> None:
    if check:
        missing = tuple(path for path in paths if not path.is_file())
        if missing:
            raise EvaluationError(
                "missing frozen evaluation artifact: "
                + ", ".join(str(path) for path in missing)
            )
        return
    existing = tuple(path for path in paths if path.exists())
    if existing:
        raise EvaluationError(
            "refusing to overwrite immutable first-run artifact: "
            + ", ".join(str(path) for path in existing)
        )


def _preflight_evaluation_outputs(
    rule_outputs: tuple[Path, ...], evaluation_out: Path, check: bool
) -> None:
    if not check:
        _preflight_outputs((*rule_outputs, evaluation_out), check=False)
        return
    if not evaluation_out.is_file():
        raise EvaluationError(
            f"missing frozen evaluation artifact: {evaluation_out}"
        )
    expected = _load(evaluation_out, "frozen evaluation")
    if expected.get("status") == "pipeline-failure":
        partial = tuple(path for path in rule_outputs if path.exists())
        if partial:
            raise EvaluationError(
                "run failure evaluation has unexpected rule artifacts: "
                + ", ".join(str(path) for path in partial)
            )
        return
    missing = tuple(path for path in rule_outputs if not path.is_file())
    if missing:
        raise EvaluationError(
            "missing frozen evaluation artifact: "
            + ", ".join(str(path) for path in missing)
        )


def _write_immutable(path: Path, content: str, check: bool) -> None:
    if check:
        try:
            existing = path.read_text()
        except FileNotFoundError as error:
            raise EvaluationError(
                f"missing frozen evaluation artifact: {path}"
            ) from error
        if existing != content:
            raise EvaluationError(f"frozen evaluation artifact drifted: {path}")
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with path.open("x") as output:
            output.write(content)
    except FileExistsError as error:
        raise EvaluationError(
            f"refusing to overwrite immutable first-run artifact: {path}"
        ) from error


def _freeze(args: argparse.Namespace) -> int:
    report = _load(args.development_report, "development report")
    freeze = build_registry_freeze(
        development_report=report,
        development_report_path=args.development_report,
        project_root=args.project_root,
    )
    _preflight_outputs((args.freeze_out,), args.check)
    _write_immutable(args.freeze_out, _render(freeze), args.check)
    print(f"registry freeze verified: {freeze['freeze_id']}")
    return 0


def _adapt_freeze(args: argparse.Namespace) -> int:
    development = _load(args.development_report, "development report")
    parent_freeze = _load(args.parent_freeze, "parent registry freeze")
    parent_evaluation = _load(args.parent_evaluation, "parent evaluation")
    parent_held_out_report = (
        None
        if args.parent_held_out_report is None
        else _load(args.parent_held_out_report, "parent held-out report")
    )
    freeze = build_adapted_registry_freeze(
        development_report=development,
        development_report_path=args.development_report,
        project_root=args.project_root,
        parent_freeze=parent_freeze,
        parent_evaluation=parent_evaluation,
        adaptation_kind=args.adaptation_kind,
        adaptation_summary=args.adaptation_summary,
        changed_files=tuple(args.changed_file),
        parent_held_out_report=parent_held_out_report,
        parent_held_out_report_path=args.parent_held_out_report,
    )
    _preflight_outputs((args.freeze_out,), args.check)
    _write_immutable(args.freeze_out, _render(freeze), args.check)
    print(f"adapted registry freeze verified: {freeze['freeze_id']}")
    return 0


def _evaluate(args: argparse.Namespace) -> int:
    freeze = _load(args.freeze, "registry freeze")
    development = _load(args.development_report, "development report")
    errors = registry_freeze_errors(
        freeze=freeze,
        development_report=development,
        development_report_path=args.development_report,
        project_root=args.project_root,
    )
    if errors:
        raise EvaluationError("frozen registry check failed:\n" + "\n".join(errors))
    rule_outputs = (
        args.held_out_report_out,
        args.held_out_plans_out,
        args.held_out_run_manifest_out,
        args.held_out_tcb_out,
    )
    _preflight_evaluation_outputs(
        rule_outputs, args.evaluation_out, args.check
    )
    with tempfile.TemporaryDirectory(prefix="cpython-held-out-first-run-") as temp:
        temporary = Path(temp)
        failure_event_path = temporary / "pipeline-failure.json"
        command = (
            sys.executable,
            "-m",
            "tools.cpython_specialize.templates.cli",
            "--cpython-root",
            str(args.held_out_cpython_root.resolve()),
            "--all-discovered",
            "--proof-plan-out",
            str(temporary / "plans.json"),
            "--report-out",
            str(temporary / "report.json"),
            "--run-manifest-out",
            str(temporary / "run.json"),
            "--tcb-inventory-out",
            str(temporary / "tcb.json"),
            "--rocq-root",
            str(args.project_root.resolve()),
            "--frozen-policy",
            str(args.freeze.resolve()),
            "--kernel-check",
            "--run-failure-out",
            str(failure_event_path),
        )
        result = subprocess.run(command, cwd=args.project_root, check=False)
        temporary_outputs = {
            args.held_out_report_out: temporary / "report.json",
            args.held_out_plans_out: temporary / "plans.json",
            args.held_out_run_manifest_out: temporary / "run.json",
            args.held_out_tcb_out: temporary / "tcb.json",
        }
        output_presence = {
            "report": (temporary / "report.json").is_file(),
            "plans": (temporary / "plans.json").is_file(),
            "run_manifest": (temporary / "run.json").is_file(),
            "tcb_inventory": (temporary / "tcb.json").is_file(),
        }
        missing = tuple(
            name for name, present in output_presence.items() if not present
        )
        errors = registry_freeze_errors(
            freeze=freeze,
            development_report=development,
            development_report_path=args.development_report,
            project_root=args.project_root,
        )
        if errors:
            raise EvaluationError(
                "registry changed during held-out run:\n" + "\n".join(errors)
            )
        if missing:
            if failure_event_path.is_file():
                pipeline_failure = _load(
                    failure_event_path, "pipeline failure event"
                )
            else:
                try:
                    source_version, source_commit = cpython_source_identity(
                        args.held_out_cpython_root
                    )
                except (
                    ExtractionError,
                    OSError,
                    subprocess.SubprocessError,
                ) as identity_error:
                    raise EvaluationError(
                        "held-out pipeline produced no report and its source "
                        f"identity is unavailable: {identity_error}"
                    ) from identity_error
                pipeline_failure = {
                    "stage": "report-emission",
                    "provider_id": None,
                    "exception_type": "MissingPipelineArtifact",
                    "diagnostic": (
                        "pipeline did not produce: " + ", ".join(missing)
                    ),
                    "diagnostic_source": "templates.evaluation_cli:_evaluate",
                    "selection_mode": "all-discovered",
                    "source_version": source_version,
                    "source_commit": source_commit,
                }
            if not pipeline_failure.get("source_version") or not pipeline_failure.get(
                "source_commit"
            ):
                source_version, source_commit = cpython_source_identity(
                    args.held_out_cpython_root
                )
                pipeline_failure["source_version"] = source_version
                pipeline_failure["source_commit"] = source_commit
            stable_command = (
                "python",
                "-m",
                "tools.cpython_specialize.templates.cli",
                "--all-discovered",
                "--kernel-check",
            )
            evaluation = build_run_failure_evaluation(
                freeze=freeze,
                development_report=development,
                pipeline_failure=pipeline_failure,
                pipeline_exit_code=result.returncode,
                command=stable_command,
                output_presence=output_presence,
            )
            errors = run_failure_evaluation_errors(evaluation, freeze)
            if errors:
                raise EvaluationError("\n".join(errors))
            _write_immutable(
                args.evaluation_out, _render(evaluation), args.check
            )
            failure = evaluation["pipeline_failure"]
            assert isinstance(failure, dict)
            print(
                "held-out run-level failure preserved: "
                f"{evaluation['evaluation_id']} "
                f"({failure['stage']}: {failure['exception_type']})",
                file=sys.stderr,
            )
            return result.returncode if result.returncode != 0 else 2
        for output, generated in temporary_outputs.items():
            _write_immutable(output, generated.read_text(), args.check)
    held_out = _load(args.held_out_report_out, "held-out report")
    parent_held_out_report_path = args.parent_held_out_report
    if (
        freeze.get("parent_outcome_comparison_required") is True
        and parent_held_out_report_path is None
    ):
        parent_name = freeze.get("parent_held_out_report")
        if not isinstance(parent_name, str) or not parent_name:
            raise EvaluationError(
                "adapted registry freeze lacks parent held-out report name"
            )
        parent_held_out_report_path = args.freeze.parent / parent_name
    parent_held_out_report = (
        None
        if parent_held_out_report_path is None
        else _load(parent_held_out_report_path, "parent held-out report")
    )
    evaluation = build_held_out_evaluation(
        freeze=freeze,
        development_report=development,
        held_out_report=held_out,
        held_out_report_path=args.held_out_report_out,
        pipeline_exit_code=result.returncode,
        parent_held_out_report=parent_held_out_report,
        parent_held_out_report_path=parent_held_out_report_path,
    )
    errors = held_out_evaluation_errors(
        evaluation,
        freeze,
        parent_held_out_report=parent_held_out_report,
        held_out_report=held_out,
    )
    if errors:
        raise EvaluationError("\n".join(errors))
    _write_immutable(args.evaluation_out, _render(evaluation), args.check)
    print(_evaluation_summary(evaluation))
    return result.returncode


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Freeze registries and preserve held-out first-run evidence."
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    freeze = subparsers.add_parser("freeze")
    freeze.add_argument("--development-report", required=True, type=Path)
    freeze.add_argument("--freeze-out", required=True, type=Path)
    freeze.add_argument(
        "--project-root",
        type=Path,
        default=Path(__file__).resolve().parents[3],
    )
    freeze.add_argument("--check", action="store_true")
    freeze.set_defaults(handler=_freeze)

    adapt = subparsers.add_parser("adapt")
    adapt.add_argument("--development-report", required=True, type=Path)
    adapt.add_argument("--parent-freeze", required=True, type=Path)
    adapt.add_argument("--parent-evaluation", required=True, type=Path)
    adapt.add_argument("--parent-held-out-report", type=Path)
    adapt.add_argument(
        "--adaptation-kind",
        required=True,
        choices=(
            "extractor-assisted",
            "infrastructure-assisted",
            "contract-assisted",
            "template-assisted",
        ),
    )
    adapt.add_argument("--adaptation-summary", required=True)
    adapt.add_argument("--changed-file", action="append", default=[])
    adapt.add_argument("--freeze-out", required=True, type=Path)
    adapt.add_argument(
        "--project-root",
        type=Path,
        default=Path(__file__).resolve().parents[3],
    )
    adapt.add_argument("--check", action="store_true")
    adapt.set_defaults(handler=_adapt_freeze)

    evaluate = subparsers.add_parser("evaluate")
    evaluate.add_argument("--freeze", required=True, type=Path)
    evaluate.add_argument("--development-report", required=True, type=Path)
    evaluate.add_argument("--held-out-cpython-root", required=True, type=Path)
    evaluate.add_argument("--parent-held-out-report", type=Path)
    evaluate.add_argument("--held-out-report-out", required=True, type=Path)
    evaluate.add_argument("--held-out-plans-out", required=True, type=Path)
    evaluate.add_argument("--held-out-run-manifest-out", required=True, type=Path)
    evaluate.add_argument("--held-out-tcb-out", required=True, type=Path)
    evaluate.add_argument("--evaluation-out", required=True, type=Path)
    evaluate.add_argument(
        "--project-root",
        type=Path,
        default=Path(__file__).resolve().parents[3],
    )
    evaluate.add_argument("--check", action="store_true")
    evaluate.set_defaults(handler=_evaluate)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.handler(args)
    except (EvaluationError, OSError, subprocess.SubprocessError) as error:
        print(error, file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
