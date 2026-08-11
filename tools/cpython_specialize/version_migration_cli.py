"""CLI for comparing proof coverage across CPython versions."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .version_migration import (
    VersionMigrationError,
    build_version_migration_report,
    validate_version_migration_report,
)


def _load(path: Path) -> dict[str, object]:
    value = json.loads(path.read_text())
    if not isinstance(value, dict):
        raise VersionMigrationError(f"report is not an object: {path}")
    return value


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="measure automatic specialization-proof reuse on a new CPython source"
    )
    parser.add_argument("--baseline-report", required=True, type=Path)
    parser.add_argument("--candidate-report", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    try:
        report = build_version_migration_report(
            _load(args.baseline_report), _load(args.candidate_report)
        )
        validate_version_migration_report(report)
        rendered = json.dumps(report, indent=2, sort_keys=True) + "\n"
        if args.check:
            if not args.output.is_file() or args.output.read_text() != rendered:
                raise VersionMigrationError(f"migration report is stale: {args.output}")
        else:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(rendered)
    except (OSError, ValueError, json.JSONDecodeError) as error:
        parser.error(str(error))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
