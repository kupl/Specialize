from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

from .cache_construction import CacheConstructionError
from .extractor import ExtractionError
from .installation_certificate_rocq_codegen import (
    generate_installation_certificate_rocq,
)
from .installation_certificates import build_installation_certificate_report


def _render_json(data: object) -> str:
    return json.dumps(data, indent=2, sort_keys=True) + "\n"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Generate typed Rocq certificates from specialization installation paths."
    )
    parser.add_argument("--cpython-root", required=True, type=Path)
    parser.add_argument("--report-out", required=True, type=Path)
    parser.add_argument("--rocq-out", required=True, type=Path)
    parser.add_argument("--check", action="store_true")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        report = build_installation_certificate_report(args.cpython_root)
        report_content = _render_json(report.to_dict())
        rocq_content = generate_installation_certificate_rocq(report)
    except (
        CacheConstructionError,
        ExtractionError,
        OSError,
        subprocess.SubprocessError,
    ) as error:
        print(error, file=sys.stderr)
        return 2
    outputs = (
        (args.report_out, report_content),
        (args.rocq_out, rocq_content),
    )
    if args.check:
        for path, content in outputs:
            try:
                existing = path.read_text()
            except FileNotFoundError:
                print(f"missing generated file: {path}", file=sys.stderr)
                return 1
            if existing != content:
                print(f"stale generated file: {path}", file=sys.stderr)
                return 1
    else:
        for path, content in outputs:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
