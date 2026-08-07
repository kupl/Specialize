from __future__ import annotations

import argparse
import json
from pathlib import Path

from .call_kw_capability_construction import (
    build_bound_method_call_kw_construction_report,
    build_non_python_call_kw_construction_report,
    build_python_frame_call_kw_construction_report,
    combine_call_kw_capability_reports,
)
from .call_kw_capability_construction_rocq_codegen import (
    generate_bound_method_call_kw_construction_rocq,
    generate_call_kw_capability_compatibility_rocq,
    generate_non_python_call_kw_construction_rocq,
    generate_python_frame_call_kw_construction_rocq,
)


def _check_or_write(path: Path, contents: str, check: bool) -> None:
    if check:
        if not path.is_file() or path.read_text() != contents:
            raise SystemExit(f"generated CALL_KW artifact is stale: {path}")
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

    python_report = build_python_frame_call_kw_construction_report(
        args.cpython_root
    )
    bound_report = build_bound_method_call_kw_construction_report(
        args.cpython_root
    )
    non_python_report = build_non_python_call_kw_construction_report(
        args.cpython_root
    )
    report = combine_call_kw_capability_reports(
        python_report, bound_report, non_python_report
    )
    json_text = json.dumps(report.to_dict(), indent=2, sort_keys=True) + "\n"
    rocq_text = generate_call_kw_capability_compatibility_rocq()
    _check_or_write(args.report_out, json_text, args.check)
    _check_or_write(args.rocq_out, rocq_text, args.check)
    capability_outputs = (
        (
            args.report_out.with_name(
                "CPython315CallKwPythonFrameConstruction.json"
            ),
            json.dumps(
                python_report.to_dict(), indent=2, sort_keys=True
            )
            + "\n",
        ),
        (
            args.report_out.with_name(
                "CPython315CallKwBoundMethodConstruction.json"
            ),
            json.dumps(bound_report.to_dict(), indent=2, sort_keys=True)
            + "\n",
        ),
        (
            args.report_out.with_name(
                "CPython315CallKwNonPythonConstruction.json"
            ),
            json.dumps(
                non_python_report.to_dict(), indent=2, sort_keys=True
            )
            + "\n",
        ),
        (
            args.rocq_out.with_name(
                "CallKwPythonFrameConstructionExtracted.v"
            ),
            generate_python_frame_call_kw_construction_rocq(python_report),
        ),
        (
            args.rocq_out.with_name(
                "CallKwBoundMethodConstructionExtracted.v"
            ),
            generate_bound_method_call_kw_construction_rocq(bound_report),
        ),
        (
            args.rocq_out.with_name(
                "CallKwNonPythonConstructionExtracted.v"
            ),
            generate_non_python_call_kw_construction_rocq(non_python_report),
        ),
    )
    for path, contents in capability_outputs:
        _check_or_write(path, contents, args.check)


if __name__ == "__main__":
    main()
