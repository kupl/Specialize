"""Synthesize and kernel-check a source-derived frame-transfer guard repair."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .compcert_bridge import CompCertToolchain
from .guard_repair_materialization import (
    prove_frame_transfer_recursion_guard_repair,
)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cpython-root", type=Path, required=True)
    parser.add_argument("--opcode", required=True)
    parser.add_argument("--project-root", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--clightgen", type=Path, required=True)
    parser.add_argument("--coqc", type=Path, required=True)
    parser.add_argument(
        "--allow-dirty-source",
        action="store_true",
        help=(
            "allow unrelated edits in the addressed bytecodes.c; the exact "
            "before/after contents remain hashed"
        ),
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    toolchain = CompCertToolchain.discover(
        clightgen=args.clightgen,
        coqc=args.coqc,
    )
    result = prove_frame_transfer_recursion_guard_repair(
        args.cpython_root,
        opcode=args.opcode,
        project_root=args.project_root,
        output_dir=args.output_dir,
        toolchain=toolchain,
        require_clean_source=not args.allow_dirty_source,
    )
    output = args.output_dir.resolve()
    output.mkdir(parents=True, exist_ok=True)
    receipt_path = output / f"{args.opcode}-repair-receipt.json"
    patch_path = output / f"{args.opcode}-repair.patch"
    receipt_path.write_text(
        json.dumps(result.receipt, indent=2, sort_keys=True) + "\n"
    )
    patch_path.write_text(result.preflight.patch)
    print(json.dumps({
        "status": result.receipt["status"],
        "opcode": result.receipt["opcode"],
        "source_after": str(result.source_after_path),
        "source_after_sha256": result.receipt["source"]["after_sha256"],
        "compcert_evidence_id": result.receipt["compcert"]["evidence_id"],
        "final_rocq_theorem": result.receipt["final_rocq"]["theorem"],
        "helper_semantic_contracts": result.receipt[
            "helper_semantic_contracts"
        ],
        "remaining_state_invariants": result.receipt[
            "remaining_state_invariants"
        ],
        "receipt": str(receipt_path),
        "patch": str(patch_path),
    }, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
