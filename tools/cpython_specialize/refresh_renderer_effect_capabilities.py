"""Refresh typed renderer realization constraints from full source evidence."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .finalize_macro_capabilities import finalize
from .migrate_macro_capabilities import _extract_evidence


def refresh(path: Path, evidence_specs: list[tuple[Path, Path]]) -> None:
    data = json.loads(path.read_text())
    evidence = [
        item
        for root, plan in evidence_specs
        for item in _extract_evidence(root, plan)
    ]
    signatures: dict[str, set[tuple[tuple[str, str], ...]]] = {}
    for item in evidence:
        signatures.setdefault(str(item["renderer"]), set()).add(
            tuple(
                (str(exit_kind), str(classification))
                for exit_kind, classification in item["action_exits"]
            )
        )
    for collection in (
        "stateful_renderer_capabilities",
        "direct_renderer_capabilities",
    ):
        for capability in data[collection]:
            renderer = str(capability["renderer_id"])
            values = signatures.get(renderer, {()})
            capability["action_exit_signatures"] = [
                [list(item) for item in signature]
                for signature in sorted(values)
            ]
    path.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n")
    finalize(path)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--catalog",
        type=Path,
        default=Path(__file__).with_name("reviewed_atomic_catalog.json"),
    )
    parser.add_argument(
        "--evidence",
        nargs=2,
        action="append",
        metavar=("CPYTHON_ROOT", "PROOF_PLAN"),
        required=True,
    )
    args = parser.parse_args()
    refresh(
        args.catalog,
        [(Path(root), Path(plan)) for root, plan in args.evidence],
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

