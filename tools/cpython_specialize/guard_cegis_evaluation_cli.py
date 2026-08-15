"""CLI for the quantitative GuardIR/CEGIS evaluation artifact."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .guard_cegis_evaluation import (
    GuardCEGISEvaluationError,
    build_guard_cegis_evaluation,
    validate_guard_cegis_evaluation,
    write_guard_cegis_evaluation,
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="measure and audit one GuardIR/CEGIS analysis report"
    )
    parser.add_argument("--guard-report", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--project-root", type=Path, default=Path("."))
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    try:
        source = json.loads(args.guard_report.read_text())
        if not isinstance(source, dict):
            raise GuardCEGISEvaluationError("guard report is not an object")
        evaluation = build_guard_cegis_evaluation(
            source, project_root=args.project_root
        )
        if args.check:
            stored = json.loads(args.out.read_text())
            if not isinstance(stored, dict):
                raise GuardCEGISEvaluationError("stored evaluation is not an object")
            validate_guard_cegis_evaluation(
                stored, project_root=args.project_root
            )
            if stored != evaluation:
                raise GuardCEGISEvaluationError("GuardIR evaluation drift")
            print(f"GuardIR evaluation preserved: {stored['evaluation_id']}")
        else:
            write_guard_cegis_evaluation(args.out, evaluation)
            print(f"GuardIR evaluation generated: {evaluation['evaluation_id']}")
        return 0
    except (
        GuardCEGISEvaluationError,
        OSError,
        ValueError,
        json.JSONDecodeError,
    ) as error:
        print(f"GuardIR evaluation failed: {error}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
