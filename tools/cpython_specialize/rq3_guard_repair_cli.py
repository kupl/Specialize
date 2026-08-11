"""CLI for the frozen RQ3 guard-repair pilot."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .rq3_guard_repair_evaluation import (
    RQ3GuardRepairEvaluationError,
    build_rq3_guard_repair_evaluation,
)


def _load_object(path: Path, *, label: str) -> dict[str, object]:
    value = json.loads(path.read_text())
    if not isinstance(value, dict):
        raise RQ3GuardRepairEvaluationError(f"{label} is not an object")
    return value


def _check_or_write(path: Path, content: str, *, check: bool) -> None:
    if check:
        if not path.is_file() or path.read_text() != content:
            raise RQ3GuardRepairEvaluationError(f"RQ3 artifact is stale: {path}")
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "mutate three CPython specialization guards, run bounded repair, "
            "and proof-gate the resulting source patches"
        )
    )
    parser.add_argument("--baseline-root", required=True, type=Path)
    parser.add_argument("--project-root", required=True, type=Path)
    parser.add_argument("--source-mutation-report", required=True, type=Path)
    parser.add_argument("--guard-report", required=True, type=Path)
    parser.add_argument("--proof-inventory", required=True, type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    try:
        report, artifacts = build_rq3_guard_repair_evaluation(
            args.baseline_root,
            args.project_root,
            _load_object(
                args.source_mutation_report, label="source mutation report"
            ),
            _load_object(args.guard_report, label="guard report"),
            _load_object(args.proof_inventory, label="proof inventory"),
        )
        for relative, content in artifacts.items():
            _check_or_write(
                args.output_dir / relative, content, check=args.check
            )
        _check_or_write(
            args.output_dir / "rq3-guard-repair-evaluation.json",
            json.dumps(report, indent=2, sort_keys=True) + "\n",
            check=args.check,
        )
    except (
        RQ3GuardRepairEvaluationError,
        OSError,
        UnicodeError,
        ValueError,
        json.JSONDecodeError,
    ) as error:
        parser.error(str(error))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
