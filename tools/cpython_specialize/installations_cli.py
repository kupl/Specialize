from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

from .cache_construction import CacheConstructionError
from .extractor import ExtractionError
from .installations import build_installation_report


def _render_json(data: object) -> str:
    return json.dumps(data, indent=2, sort_keys=True) + "\n"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Inventory CPython specialize.c installation sites and join "
            "static target names to bytecodes.c specializations."
        )
    )
    parser.add_argument("--cpython-root", required=True, type=Path)
    parser.add_argument("--report-out", required=True, type=Path)
    parser.add_argument(
        "--check",
        action="store_true",
        help="fail if the checked-in installation report differs",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        content = _render_json(build_installation_report(args.cpython_root).to_dict())
    except (
        CacheConstructionError,
        ExtractionError,
        OSError,
        subprocess.SubprocessError,
    ) as error:
        print(error, file=sys.stderr)
        return 2
    if args.check:
        try:
            existing = args.report_out.read_text()
        except FileNotFoundError:
            print(f"missing generated file: {args.report_out}", file=sys.stderr)
            return 1
        if existing != content:
            print(f"stale generated file: {args.report_out}", file=sys.stderr)
            return 1
    else:
        args.report_out.parent.mkdir(parents=True, exist_ok=True)
        args.report_out.write_text(content)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
