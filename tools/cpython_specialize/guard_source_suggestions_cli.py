"""CLI for all proof-bound guard repair and relaxation suggestions."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .guard_ab_evaluation import GuardABEvaluationError
from .guard_repair_materialization import GuardRepairMaterializationError
from .guard_source_suggestions import (
    GuardSourceSuggestionError,
    build_guard_source_suggestions,
)


def _check_or_write(path: Path, content: str, *, check: bool) -> None:
    if check:
        if not path.is_file() or path.read_text() != content:
            raise GuardSourceSuggestionError(f"suggestion artifact is stale: {path}")
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "emit exact C diffs for all proved counterexample repairs and "
            "maximal safe guard relaxations"
        )
    )
    parser.add_argument("--project-root", required=True, type=Path)
    parser.add_argument("--guard-report", required=True, type=Path)
    parser.add_argument("--baseline-root", required=True, type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    try:
        report = json.loads(args.guard_report.read_text())
        if not isinstance(report, dict):
            raise GuardSourceSuggestionError("guard report is not an object")
        index, artifacts = build_guard_source_suggestions(
            report,
            project_root=args.project_root,
            baseline_root=args.baseline_root,
        )
        for relative_path, content in artifacts.items():
            _check_or_write(
                args.output_dir / relative_path, content, check=args.check
            )
        _check_or_write(
            args.output_dir / "index.json",
            json.dumps(index, indent=2, sort_keys=True) + "\n",
            check=args.check,
        )
    except (
        GuardABEvaluationError,
        GuardRepairMaterializationError,
        GuardSourceSuggestionError,
        OSError,
        ValueError,
        json.JSONDecodeError,
    ) as error:
        parser.error(str(error))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
