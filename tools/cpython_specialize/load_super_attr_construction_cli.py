from __future__ import annotations

import argparse
import json
from pathlib import Path

from .load_super_attr_construction import (
    build_load_super_attr_construction_report,
)
from .load_super_attr_construction_rocq_codegen import (
    generate_load_super_attr_construction_rocq,
)


def _check_or_write(path: Path, contents: str, check: bool) -> None:
    if check:
        if not path.is_file() or path.read_text() != contents:
            raise SystemExit(f"generated LOAD_SUPER_ATTR artifact is stale: {path}")
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(contents)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--cpython-root", type=Path, required=True)
    parser.add_argument("--report-out", type=Path, required=True)
    parser.add_argument("--rocq-out", type=Path, required=True)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()

    report = build_load_super_attr_construction_report(args.cpython_root)
    json_text = json.dumps(report.to_dict(), indent=2, sort_keys=True) + "\n"
    rocq_text = generate_load_super_attr_construction_rocq(report)
    _check_or_write(args.report_out, json_text, args.check)
    _check_or_write(args.rocq_out, rocq_text, args.check)


if __name__ == "__main__":
    main()
