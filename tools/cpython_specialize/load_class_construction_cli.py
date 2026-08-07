from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

from .cache_construction import CacheConstructionError
from .extractor import ExtractionError
from .load_class_construction import build_load_class_construction_report
from .load_class_construction_rocq_codegen import (
    LoadClassConstructionCodegenError,
    generate_load_class_construction_rocq,
)


def _check_or_write(path: Path, content: str, check: bool) -> bool:
    if check:
        try:
            existing = path.read_text()
        except FileNotFoundError:
            print(f"missing generated file: {path}", file=sys.stderr)
            return False
        if existing != content:
            print(f"stale generated file: {path}", file=sys.stderr)
            return False
        return True
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content)
    return True


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Join specialize_class_load_attr writes, _PyLoadMethodCache layout, "
            "and LOAD_ATTR_CLASS execution reads."
        )
    )
    parser.add_argument("--cpython-root", required=True, type=Path)
    parser.add_argument("--report-out", required=True, type=Path)
    parser.add_argument("--rocq-out", required=True, type=Path)
    parser.add_argument("--check", action="store_true")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        report = build_load_class_construction_report(args.cpython_root)
        report_text = json.dumps(report.to_dict(), indent=2, sort_keys=True) + "\n"
        rocq_text = generate_load_class_construction_rocq(report)
    except (
        CacheConstructionError,
        LoadClassConstructionCodegenError,
        ExtractionError,
        OSError,
        subprocess.SubprocessError,
    ) as error:
        print(error, file=sys.stderr)
        return 2
    okay = _check_or_write(args.report_out, report_text, args.check)
    okay = _check_or_write(args.rocq_out, rocq_text, args.check) and okay
    return 0 if okay else 1


if __name__ == "__main__":
    raise SystemExit(main())
