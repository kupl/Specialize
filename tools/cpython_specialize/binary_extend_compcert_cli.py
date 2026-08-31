from __future__ import annotations

"""Build row-local CompCert evidence for CPython ``BINARY_OP_EXTEND``."""

import argparse
import json
from pathlib import Path

from .binary_extend_compcert import (
    build_binary_extend_relational_clight_evidence,
)
from .binary_extend_construction import (
    build_binary_extend_construction_report,
)
from .binary_extend_relational_ir import (
    build_binary_extend_relational_ir,
)
from .compcert_bridge import CompCertToolchain


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Compile guard-selected BINARY_OP_EXTEND row relations to "
            "Clight and kernel-check their Rocq certificates"
        )
    )
    parser.add_argument("--cpython-root", type=Path, required=True)
    parser.add_argument("--project-root", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--compcert-clightgen", type=Path)
    parser.add_argument("--compcert-coqc", type=Path)
    parser.add_argument(
        "--require-complete",
        action="store_true",
        help="fail unless every descriptor row has checked evidence",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    cpython_root = args.cpython_root.resolve()
    project_root = args.project_root.resolve()
    output_dir = args.output_dir.resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    construction = build_binary_extend_construction_report(cpython_root)
    relational_ir = build_binary_extend_relational_ir(
        cpython_root,
        construction_report=construction,
    )
    toolchain = CompCertToolchain.discover(
        clightgen=args.compcert_clightgen,
        coqc=args.compcert_coqc,
    )
    evidence = build_binary_extend_relational_clight_evidence(
        project_root=project_root,
        relational_ir=relational_ir,
        output_dir=output_dir,
        toolchain=toolchain,
    )
    (output_dir / "BinaryExtendRelationalIR.json").write_text(
        json.dumps(relational_ir.to_dict(), indent=2, sort_keys=True) + "\n"
    )
    (output_dir / "BinaryExtendCompCertEvidence.json").write_text(
        json.dumps(evidence.to_dict(), indent=2, sort_keys=True) + "\n"
    )
    print(json.dumps({
        "status": evidence.status,
        "checked_rows": evidence.checked_row_count,
        "unresolved_rows": evidence.unresolved_row_count,
        "contract_derivation_ready": evidence.contract_derivation_ready,
        "evidence_id": evidence.evidence_id,
    }, sort_keys=True))
    return int(args.require_complete and not evidence.contract_derivation_ready)


if __name__ == "__main__":
    raise SystemExit(main())
