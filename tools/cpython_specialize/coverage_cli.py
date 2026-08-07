from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

from .coverage_report import build_coverage_report
from .extractor import ExtractionError


def _render_json(data: object) -> str:
    return json.dumps(data, indent=2, sort_keys=True) + "\n"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Measure extraction and Rocq-backend coverage for CPython specializations."
    )
    parser.add_argument("--cpython-root", required=True, type=Path)
    parser.add_argument("--report-out", required=True, type=Path)
    parser.add_argument(
        "--check",
        action="store_true",
        help="fail if the checked-in coverage report differs",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        report = build_coverage_report(args.cpython_root)
    except (ExtractionError, OSError, subprocess.SubprocessError) as error:
        print(error, file=sys.stderr)
        return 2
    rendered = _render_json(report.to_dict())
    if args.check:
        try:
            existing = args.report_out.read_text()
        except FileNotFoundError:
            print(f"missing coverage report: {args.report_out}", file=sys.stderr)
            return 1
        if existing != rendered:
            print(f"stale coverage report: {args.report_out}", file=sys.stderr)
            return 1
        return 0
    args.report_out.parent.mkdir(parents=True, exist_ok=True)
    args.report_out.write_text(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
