from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

from .cache_construction import CacheConstructionError, build_cache_construction_report
from .cache_rocq_codegen import (
    CacheConstructionCodegenError,
    generate_cache_construction_rocq,
)
from .extractor import ExtractionError


def _render_json(data: object) -> str:
    return json.dumps(data, indent=2, sort_keys=True) + "\n"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Extract and join LOAD_ATTR cache construction from specialize.c "
            "with bytecodes.c execution guards."
        )
    )
    parser.add_argument("--cpython-root", required=True, type=Path)
    parser.add_argument("--report-out", required=True, type=Path)
    parser.add_argument(
        "--rocq-out",
        type=Path,
        help="optional Rocq output for the checked cache-construction schema",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="fail if the checked-in construction report differs",
    )
    return parser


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


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        report = build_cache_construction_report(args.cpython_root)
        rocq = (
            generate_cache_construction_rocq(report)
            if args.rocq_out is not None
            else None
        )
    except (
        CacheConstructionError,
        CacheConstructionCodegenError,
        ExtractionError,
        OSError,
        subprocess.SubprocessError,
    ) as error:
        print(error, file=sys.stderr)
        return 2
    rendered = _render_json(report.to_dict())
    outputs_ok = [_check_or_write(args.report_out, rendered, args.check)]
    if args.rocq_out is not None and rocq is not None:
        outputs_ok.append(_check_or_write(args.rocq_out, rocq, args.check))
    return 0 if all(outputs_ok) else 1


if __name__ == "__main__":
    raise SystemExit(main())
