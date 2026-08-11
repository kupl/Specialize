"""CLI for the frozen seven-case RQ3 v2.1 generalization evaluation."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from .rq3_guard_repair_evaluation import RQ3GuardRepairEvaluationError
from .rq3_guard_repair_v2_generalization import (
    RQ3V21GeneralizationError,
    build_rq3_v21_generalization_evaluation,
)


def _load(path: Path, *, label: str) -> dict[str, Any]:
    value = json.loads(path.read_text())
    if not isinstance(value, dict):
        raise RQ3V21GeneralizationError(f"{label} is not an object")
    return value


def _check_or_write(path: Path, content: str, *, check: bool) -> None:
    if check:
        if not path.is_file() or path.read_text() != content:
            raise RQ3V21GeneralizationError(
                f"RQ3 v2.1 artifact is stale: {path}"
            )
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "run the frozen seven-macro RQ3 v2.1 guard/position "
            "generalization evaluation"
        )
    )
    parser.add_argument("--baseline-root", required=True, type=Path)
    parser.add_argument("--project-root", required=True, type=Path)
    parser.add_argument("--source-mutation-report", required=True, type=Path)
    parser.add_argument("--guard-report", required=True, type=Path)
    parser.add_argument("--proof-inventory", required=True, type=Path)
    parser.add_argument("--frozen-v1-report", required=True, type=Path)
    parser.add_argument("--v2-followup-report", required=True, type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    try:
        report, artifacts = build_rq3_v21_generalization_evaluation(
            args.baseline_root,
            args.project_root,
            _load(args.source_mutation_report, label="source mutation report"),
            _load(args.guard_report, label="guard report"),
            _load(args.proof_inventory, label="proof inventory"),
            _load(args.frozen_v1_report, label="frozen v1 report"),
            _load(args.v2_followup_report, label="v2 follow-up report"),
        )
        for relative, content in artifacts.items():
            _check_or_write(
                args.output_dir / relative, content, check=args.check
            )
        _check_or_write(
            args.output_dir / "rq3-v2.1-generalization-evaluation.json",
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
