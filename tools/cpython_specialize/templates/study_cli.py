from __future__ import annotations

import argparse
import json
from pathlib import Path

from .study import StudyError, build_manual_audit, build_study_report


def _load(path: Path) -> dict[str, object]:
    try:
        value = json.loads(path.read_text())
    except (OSError, json.JSONDecodeError) as error:
        raise StudyError(f"cannot read {path}: {error}") from error
    if not isinstance(value, dict):
        raise StudyError(f"{path} must contain a JSON object")
    return value


def _render(value: object) -> str:
    return json.dumps(value, indent=2, sort_keys=True) + "\n"


def _put(path: Path, content: str, check: bool) -> None:
    if check:
        if not path.is_file() or path.read_text() != content:
            raise StudyError(f"study artifact is stale: {path}")
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="build auditable study tables")
    parser.add_argument("--held-out-report", required=True, type=Path)
    parser.add_argument("--evaluation", required=True, type=Path)
    parser.add_argument("--cpython-root", required=True, type=Path)
    parser.add_argument("--audit-oracle", required=True, type=Path)
    parser.add_argument("--effort-ledger", required=True, type=Path)
    parser.add_argument("--mutation-evaluation", required=True, type=Path)
    parser.add_argument("--freeze-dir", required=True, type=Path)
    parser.add_argument("--audit-out", required=True, type=Path)
    parser.add_argument("--study-out", required=True, type=Path)
    parser.add_argument("--check", action="store_true")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        held_out = _load(args.held_out_report)
        evaluation = _load(args.evaluation)
        oracle = _load(args.audit_oracle)
        effort = _load(args.effort_ledger)
        mutation = _load(args.mutation_evaluation)
        freezes = [
            _load(path)
            for path in sorted(args.freeze_dir.glob("*Freeze.json"))
        ]
        audit = build_manual_audit(
            oracle=oracle,
            report=held_out,
            cpython_root=args.cpython_root,
        )
        study = build_study_report(
            held_out_report=held_out,
            held_out_report_path=args.held_out_report,
            evaluation=evaluation,
            evaluation_path=args.evaluation,
            manual_audit=audit,
            mutation_evaluation=mutation,
            mutation_evaluation_path=args.mutation_evaluation,
            freezes=freezes,
            effort_ledger=effort,
        )
        _put(args.audit_out, _render(audit), args.check)
        _put(args.study_out, _render(study), args.check)
    except StudyError as error:
        print(error)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
