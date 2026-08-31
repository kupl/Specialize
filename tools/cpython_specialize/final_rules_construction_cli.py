from __future__ import annotations
import argparse, json
from pathlib import Path
from .binary_extend_construction import build_binary_extend_construction_report
from .binary_extend_construction_rocq_codegen import (
    generate_binary_extend_construction_rocq,
)
from .final_rules_construction import build_final_rules_report
from .final_rules_construction_rocq_codegen import generate_call_alloc_init_rocq


def _put(path: Path, data: str, check: bool) -> None:
    if check:
        if not path.is_file() or path.read_text() != data:
            raise SystemExit(f"generated final-rules artifact is stale: {path}")
    else:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(data)


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--cpython-root", required=True, type=Path)
    p.add_argument("--report-out", required=True, type=Path)
    p.add_argument("--binary-rocq-out", required=True, type=Path)
    p.add_argument("--call-rocq-out", required=True, type=Path)
    p.add_argument("--check", action="store_true")
    a = p.parse_args()
    report = build_final_rules_report(a.cpython_root)
    binary_report = build_binary_extend_construction_report(a.cpython_root)
    binary = generate_binary_extend_construction_rocq(binary_report)
    call = generate_call_alloc_init_rocq(report)
    _put(a.report_out, json.dumps(report.to_dict(), indent=2, sort_keys=True) + "\n", a.check)
    _put(a.binary_rocq_out, binary, a.check)
    _put(a.call_rocq_out, call, a.check)


if __name__ == "__main__":
    main()
