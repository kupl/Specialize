from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from .manifest import sha256_file
from .policy import (
    ReportPolicy,
    evaluate_report_policy,
    policy_result_id,
    validate_policy_result,
)


def _load(path: Path) -> dict[str, object]:
    payload = json.loads(path.read_text())
    if not isinstance(payload, dict):
        raise ValueError(f"{path}: expected a JSON object")
    return payload


def _render(payload: object) -> str:
    return json.dumps(payload, indent=2, sort_keys=True) + "\n"


def _check_or_write(path: Path, content: str, check: bool) -> bool:
    if check:
        try:
            existing = path.read_text()
        except FileNotFoundError:
            print(f"missing policy result: {path}", file=sys.stderr)
            return False
        if existing != content:
            print(f"stale policy result: {path}", file=sys.stderr)
            return False
        return True
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.name}.tmp-{os.getpid()}")
    temporary.write_text(content)
    os.replace(temporary, path)
    return True


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Apply a typed CI acceptance policy to an exhaustive, "
            "kernel-checked CPython specialization report."
        )
    )
    parser.add_argument("--report", required=True, type=Path)
    parser.add_argument(
        "--policy",
        required=True,
        choices=tuple(policy.value for policy in ReportPolicy),
    )
    parser.add_argument("--baseline", type=Path)
    parser.add_argument("--result-out", required=True, type=Path)
    parser.add_argument("--check", action="store_true")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    policy = ReportPolicy(args.policy)
    report: dict[str, object]
    baseline: dict[str, object] | None = None
    try:
        report = _load(args.report)
        if args.baseline is not None:
            baseline = _load(args.baseline)
        result = evaluate_report_policy(
            report,
            policy,
            baseline=baseline,
            report_sha256=sha256_file(args.report),
            baseline_sha256=(
                sha256_file(args.baseline) if args.baseline is not None else None
            ),
        )
    except (OSError, ValueError, json.JSONDecodeError) as error:
        # A malformed/missing input cannot supply a trustworthy denominator.
        result = evaluate_report_policy(
            {},
            policy,
            report_sha256=None,
            baseline_sha256=None,
        )
        result["violations"] = [
            {
                "code": "input-error",
                "message": f"{type(error).__name__}: {error}",
                "opcode": None,
                "baseline_opcode": None,
                "nsir_fingerprint": None,
                "proof_status": None,
                "baseline_proof_status": None,
                "match_kind": None,
            }
        ]
        result["violation_count"] = 1
        # Re-evaluate the content address after replacing the diagnostics.
        result["result_id"] = policy_result_id(result)
    result_errors = validate_policy_result(result)
    if result_errors:
        print("; ".join(result_errors), file=sys.stderr)
        return 2
    if not _check_or_write(args.result_out, _render(result), args.check):
        return 1
    for violation in result["violations"]:
        assert isinstance(violation, dict)
        opcode = violation.get("opcode")
        prefix = f"{opcode}: " if opcode else ""
        print(
            f"{prefix}{violation['code']}: {violation['message']}",
            file=sys.stderr,
        )
    return int(result["exit_code"])


if __name__ == "__main__":
    raise SystemExit(main())
