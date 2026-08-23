"""Recompute reviewed renderer-capability identities after catalog migration."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path


def _digest(value: object) -> str:
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def _macro_effects(capability: dict[str, object]) -> tuple[dict[str, object], ...]:
    values = {
        (
            tuple(int(value) for value in item["input_extent"]),
            tuple(int(value) for value in item["output_extent"]),
            tuple(sorted(set(str(value) for value in item["realization_kinds"]))),
        )
        for item in capability["macro_effects"]  # type: ignore[union-attr]
    }
    return tuple(
        {
            "input_extent": input_extent,
            "output_extent": output_extent,
            "realization_kinds": realization_kinds,
        }
        for input_extent, output_extent, realization_kinds in sorted(values)
    )


def finalize(path: Path) -> None:
    data = json.loads(path.read_text())
    for capability in data["stateful_renderer_capabilities"]:
        construction = tuple(
            sorted(set(tuple(item) for item in capability["construction_operations"]))
        )
        selectors = tuple(sorted(set(capability["selector_operations"])))
        macros = _macro_effects(capability)
        action_exits = tuple(
            sorted(
                {
                    tuple((str(item[0]), str(item[1])) for item in signature)
                    for signature in capability.get(
                        "action_exit_signatures", ((),)
                    )
                }
            )
        )
        payload = {
            "schema_version": 2,
            "profile_kind": capability["profile_kind"],
            "construction_operations": construction,
            "selector_operations": selectors,
            "semantic_scope_id": capability["semantic_scope_id"],
            "macro_effects": macros,
            "action_exit_signatures": action_exits,
            "layout_constraints": tuple(
                tuple(item) for item in capability["layout_constraints"]
            ),
            "claim_kind": capability["claim_kind"],
            "value_domain": capability["value_domain"],
            "renderer_id": capability["renderer_id"],
            "rocq_backend": capability["rocq_backend"],
        }
        identity = _digest(payload)
        capability.update(
            schema_version=2,
            capability_id=(
                f"structural-renderer-capability.{identity[:20]}.v1"
            ),
            semantic_sha256=identity,
            construction_operations=[list(item) for item in construction],
            selector_operations=list(selectors),
            macro_effects=[
                {
                    "input_extent": list(item["input_extent"]),
                    "output_extent": list(item["output_extent"]),
                    "realization_kinds": list(item["realization_kinds"]),
                }
                for item in macros
            ],
            action_exit_signatures=[
                [list(item) for item in signature]
                for signature in action_exits
            ],
        )
    for capability in data["direct_renderer_capabilities"]:
        operations = tuple(
            sorted(set(tuple(item) for item in capability["operation_bindings"]))
        )
        models = tuple(sorted(set(capability["model_kinds"])))
        macros = _macro_effects(capability)
        action_exits = tuple(
            sorted(
                {
                    tuple((str(item[0]), str(item[1])) for item in signature)
                    for signature in capability.get(
                        "action_exit_signatures", ((),)
                    )
                }
            )
        )
        payload = {
            "schema_version": 2,
            "profile_kind": capability["profile_kind"],
            "operation_bindings": operations,
            "semantic_scope_id": capability["semantic_scope_id"],
            "macro_effects": macros,
            "action_exit_signatures": action_exits,
            "claim_kind": capability["claim_kind"],
            "renderer_id": capability["renderer_id"],
            "rocq_backend": capability["rocq_backend"],
            "model_kinds": models,
        }
        identity = _digest(payload)
        capability.update(
            schema_version=2,
            capability_id=f"direct-renderer-capability.{identity[:20]}.v1",
            semantic_sha256=identity,
            operation_bindings=[list(item) for item in operations],
            model_kinds=list(models),
            macro_effects=[
                {
                    "input_extent": list(item["input_extent"]),
                    "output_extent": list(item["output_extent"]),
                    "realization_kinds": list(item["realization_kinds"]),
                }
                for item in macros
            ],
            action_exit_signatures=[
                [list(item) for item in signature]
                for signature in action_exits
            ],
        )
    path.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "catalog",
        nargs="?",
        type=Path,
        default=Path(__file__).with_name("reviewed_atomic_catalog.json"),
    )
    args = parser.parse_args()
    finalize(args.catalog)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
