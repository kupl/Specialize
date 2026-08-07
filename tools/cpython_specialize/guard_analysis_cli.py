"""Command line interface for exhaustive guard mutation analysis."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .guard_analysis import (
    GuardAnalysisError,
    build_guard_analysis_report,
    check_guard_analysis_report,
    replay_guard_analysis_report,
    validate_guard_analysis_report,
    write_guard_analysis_report,
)
from .templates.manifest import canonical_json, sha256_file, sha256_text


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)

    generate = sub.add_parser("generate")
    generate.add_argument("--report", type=Path, required=True)
    generate.add_argument("--out", type=Path, required=True)
    generate.add_argument("--project-root", type=Path, default=Path("."))
    generate.add_argument("--kernel-check", action="store_true")
    generate.add_argument("--runtime-python", type=Path)
    generate.add_argument("--check", action="store_true")

    check = sub.add_parser("check")
    check.add_argument("--report", type=Path, required=True)
    check.add_argument("--project-root", type=Path, default=Path("."))

    replay = sub.add_parser("replay")
    replay.add_argument("--report", type=Path, required=True)
    replay.add_argument("--project-root", type=Path, default=Path("."))
    replay.add_argument("--runtime-python", type=Path)
    replay.add_argument("--result-out", type=Path)
    replay.add_argument("--check-result", action="store_true")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    project_root = args.project_root.resolve()
    try:
        if args.command == "generate":
            report = build_guard_analysis_report(
                args.report,
                project_root=project_root,
                kernel_check=args.kernel_check,
                runtime_python=args.runtime_python,
            )
            if args.check:
                expected = json.loads(args.out.read_text())
                if report != expected:
                    raise GuardAnalysisError("guard analysis report drift")
                errors = validate_guard_analysis_report(
                    expected, project_root=project_root
                )
                if errors:
                    raise GuardAnalysisError("; ".join(errors))
                print(f"guard analysis preserved: {expected['report_id']}")
            else:
                write_guard_analysis_report(args.out, report)
                errors = validate_guard_analysis_report(
                    report, project_root=project_root
                )
                if errors:
                    raise GuardAnalysisError("; ".join(errors))
                print(f"guard analysis generated: {report['report_id']}")
            return 0
        if args.command == "check":
            check_guard_analysis_report(args.report, project_root=project_root)
            report = json.loads(args.report.read_text())
            print(f"guard analysis valid: {report['report_id']}")
            return 0
        if args.command == "replay":
            report_id = replay_guard_analysis_report(
                args.report,
                project_root=project_root,
                runtime_python=args.runtime_python,
            )
            if args.result_out is not None:
                stored = json.loads(args.report.read_text())
                result: dict[str, object] = {
                    "schema_version": 1,
                    "result_id": "",
                    "status": "verified",
                    "guard_analysis_report_id": report_id,
                    "source_commit": stored.get("source_commit"),
                    "proof_implementation_sha256": stored.get(
                        "proof_implementation_sha256"
                    ),
                    "report": args.report.as_posix(),
                    "report_sha256": sha256_file(args.report),
                }
                result["result_id"] = sha256_text(canonical_json(result))
                serialized = json.dumps(result, indent=2, sort_keys=True) + "\n"
                if args.check_result:
                    if args.result_out.read_text() != serialized:
                        raise GuardAnalysisError("guard strict replay result drift")
                else:
                    args.result_out.parent.mkdir(parents=True, exist_ok=True)
                    args.result_out.write_text(serialized)
            print(f"guard analysis replay verified: {report_id}")
            return 0
    except (GuardAnalysisError, OSError, ValueError, json.JSONDecodeError) as error:
        print(f"guard analysis failed: {error}")
        return 1
    raise AssertionError(args.command)


if __name__ == "__main__":
    raise SystemExit(main())
