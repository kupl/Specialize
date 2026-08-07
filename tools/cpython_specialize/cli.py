from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

from .extractor import ExtractionError, extract_specialization
from .installations import build_installation_report
from .legacy_rocq_codegen import CodegenError, generate_legacy_rocq


def _render_json(data: object) -> str:
    return json.dumps(data, indent=2, sort_keys=True) + "\n"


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
            "Legacy migration oracle: extract one CPython specialization "
            "and generate its opcode-name-dispatched Rocq artifact."
        )
    )
    parser.add_argument("--cpython-root", required=True, type=Path)
    parser.add_argument("--opcode", required=True)
    parser.add_argument("--json-out", required=True, type=Path)
    parser.add_argument(
        "--rocq-out",
        type=Path,
        help="optional Rocq output; omit for extraction-only mode",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="fail if checked-in generated artifacts differ",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        rule = extract_specialization(args.cpython_root, args.opcode)
        rocq = (
            generate_legacy_rocq(
                rule, build_installation_report(args.cpython_root)
            )
            if args.rocq_out is not None
            else None
        )
    except (ExtractionError, CodegenError, OSError, subprocess.SubprocessError) as error:
        print(error, file=sys.stderr)
        return 2
    outputs_ok = [
        _check_or_write(args.json_out, _render_json(rule.to_dict()), args.check)
    ]
    if args.rocq_out is not None and rocq is not None:
        outputs_ok.append(_check_or_write(args.rocq_out, rocq, args.check))
    return 0 if all(outputs_ok) else 1


if __name__ == "__main__":
    raise SystemExit(main())
