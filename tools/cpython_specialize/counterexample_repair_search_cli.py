"""CLI for bounded, proof-gated counterexample repair search."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .counterexample_repair_search import (
    CounterexampleRepairSearchError,
    build_counterexample_repair_search,
)
from .guard_repair_materialization import GuardRepairMaterializationError


def _load_object(path: Path, *, label: str) -> dict[str, object]:
    value = json.loads(path.read_text())
    if not isinstance(value, dict):
        raise CounterexampleRepairSearchError(f"{label} is not an object")
    return value


def _check_or_write(path: Path, content: str, *, check: bool) -> None:
    if check:
        if not path.is_file() or path.read_text() != content:
            raise CounterexampleRepairSearchError(
                f"counterexample repair artifact is stale: {path}"
            )
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "classify specialization counterexamples, enumerate bounded "
            "repairs, and emit only kernel-proved C patches"
        )
    )
    parser.add_argument("--project-root", required=True, type=Path)
    parser.add_argument("--proof-inventory", required=True, type=Path)
    parser.add_argument("--guard-report", required=True, type=Path)
    parser.add_argument("--baseline-root", required=True, type=Path)
    parser.add_argument("--runtime-results", type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    try:
        inventory = _load_object(
            args.proof_inventory, label="proof inventory"
        )
        guard_report = _load_object(
            args.guard_report, label="guard report"
        )
        runtime_results = (
            _load_object(args.runtime_results, label="runtime results")
            if args.runtime_results is not None
            else None
        )
        report, artifacts = build_counterexample_repair_search(
            inventory,
            guard_report,
            project_root=args.project_root,
            baseline_root=args.baseline_root,
            runtime_results=runtime_results,
        )
        report_content = json.dumps(
            report, indent=2, sort_keys=True
        ) + "\n"
        # Complete classification, proof checks, and source preflights before
        # writing any prefix of the result set.
        for relative_path, content in artifacts.items():
            _check_or_write(
                args.output_dir / relative_path,
                content,
                check=args.check,
            )
        _check_or_write(
            args.output_dir / "repair-search.json",
            report_content,
            check=args.check,
        )
    except (
        CounterexampleRepairSearchError,
        GuardRepairMaterializationError,
        OSError,
        ValueError,
        json.JSONDecodeError,
    ) as error:
        parser.error(str(error))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
