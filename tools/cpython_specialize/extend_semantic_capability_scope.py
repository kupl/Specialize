"""Extend one reviewed semantic scope and rebind its catalog identities.

This maintenance command is intentionally operation-domain based.  It does
not know opcode, helper, family, or renderer names.  A newly extracted effect
combination can therefore reuse already reviewed atomic meanings without
copying a leaf profile; only the additional semantic atoms are admitted to
the selected typed scope.
"""

from __future__ import annotations

import argparse
from dataclasses import asdict, replace
import json
from pathlib import Path

from .atomic_contract_catalog import (
    ATOMIC_CONTRACT_CATALOG_SCHEMA_VERSION,
    AtomicContractCatalog,
    AtomicContractInstance,
    ParameterizedSemanticSchema,
    SemanticParameterSlot,
    SourcePrimitivePattern,
    materialize_atomic_instances,
)
from .finalize_macro_capabilities import finalize
from .templates.semantic_capability import (
    SemanticCapabilityScope,
    semantic_capability_scope_from_payload,
)


def _schema(value: dict[str, object]) -> ParameterizedSemanticSchema:
    return ParameterizedSemanticSchema(
        schema_version=int(value["schema_version"]),
        schema_id=str(value["schema_id"]),
        semantic_kind=str(value["semantic_kind"]),
        parameter_slots=tuple(
            SemanticParameterSlot(str(item["name"]), str(item["value_kind"]))
            for item in value.get("parameter_slots", ())
        ),
        meaning_mode=str(value["meaning_mode"]),
        semantic_sha256=str(value["semantic_sha256"]),
    )


def _instance(value: dict[str, object]) -> AtomicContractInstance:
    return AtomicContractInstance(
        schema_version=int(value["schema_version"]),
        contract_id=str(value["contract_id"]),
        schema_id=str(value["schema_id"]),
        semantic_id=str(value["semantic_id"]),
        arguments=tuple(str(item) for item in value.get("arguments", ())),
        scopes=tuple(str(item) for item in value.get("scopes", ())),
        source_spellings=tuple(
            str(item) for item in value.get("source_spellings", ())
        ),
        source_bindings=tuple(
            str(item) for item in value.get("source_bindings", ())
        ),
        reviewed_meaning=str(value.get("reviewed_meaning", "")),
        instance_sha256=str(value["instance_sha256"]),
    )


def extend_scope(
    path: Path,
    *,
    operation_domain: tuple[str, ...],
    semantic_domains: tuple[str, ...],
    instance_source_operation_domain: tuple[str, ...] | None = None,
) -> tuple[str, str]:
    data = json.loads(path.read_text())
    scopes = tuple(
        semantic_capability_scope_from_payload(item)
        for item in data["semantic_capability_scopes"]
    )
    matches = tuple(
        scope for scope in scopes
        if scope.operation_domain == operation_domain
    )
    if len(matches) != 1:
        raise ValueError("operation domain does not select one semantic scope")
    old = matches[0]
    expanded = replace(
        old,
        scope_id="",
        semantic_domains=tuple(sorted(set(
            (*old.semantic_domains, *semantic_domains)
        ))),
        semantic_sha256="",
    ).with_identity()
    source_scope_id = None
    if instance_source_operation_domain is not None:
        source_matches = tuple(
            scope for scope in scopes
            if scope.operation_domain == instance_source_operation_domain
        )
        if len(source_matches) != 1:
            raise ValueError(
                "instance source operation domain does not select one scope"
            )
        source_scope_id = source_matches[0].scope_id
    if expanded == old and source_scope_id is None:
        return old.scope_id, old.scope_id

    schemas = tuple(_schema(item) for item in data["semantic_schemas"])
    instances = tuple(_instance(item) for item in data["instances"])
    entries = materialize_atomic_instances(schemas, instances)
    requested = set(semantic_domains)
    available = {
        f"{entry.semantic_kind}:{entry.semantic_id}" for entry in entries
    }
    missing = requested - available
    if missing:
        raise ValueError(
            "semantic domains have no reviewed atomic meaning: "
            + repr(tuple(sorted(missing)))
        )
    rebound_entries = tuple(
        replace(
            entry,
            scopes=tuple(sorted(set((
                *(
                    expanded.scope_id if scope == old.scope_id else scope
                    for scope in entry.scopes
                ),
                *(
                    (expanded.scope_id,)
                    if (
                        f"{entry.semantic_kind}:{entry.semantic_id}"
                        in requested
                        and (
                            source_scope_id is None
                            or source_scope_id in entry.scopes
                        )
                    )
                    else ()
                ),
            )))),
            semantic_sha256="",
        ).with_identity()
        for entry in entries
    )
    patterns = tuple(
        SourcePrimitivePattern(
            match_kind=str(item["match_kind"]),
            pattern=str(item["pattern"]),
            contract_id=str(item["contract_id"]),
        )
        for item in data.get("source_patterns", ())
    )
    catalog = AtomicContractCatalog(
        schema_version=ATOMIC_CONTRACT_CATALOG_SCHEMA_VERSION,
        catalog_id=str(data["catalog_id"]),
        entries=rebound_entries,
        source_patterns=patterns,
    ).with_identity()
    catalog.validate()

    data["semantic_capability_scopes"] = [
        asdict(expanded if scope.scope_id == old.scope_id else scope)
        for scope in scopes
    ]
    for collection in (
        "stateful_renderer_capabilities",
        "direct_renderer_capabilities",
    ):
        for capability in data[collection]:
            if capability["semantic_scope_id"] == old.scope_id:
                capability["semantic_scope_id"] = expanded.scope_id
    data["semantic_schemas"] = [
        asdict(item) for item in catalog.semantic_schemas
    ]
    data["instances"] = [asdict(item) for item in catalog.instances]
    data["semantic_sha256"] = catalog.semantic_sha256
    path.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n")
    finalize(path)
    return old.scope_id, expanded.scope_id


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--catalog",
        type=Path,
        default=Path(__file__).with_name("reviewed_atomic_catalog.json"),
    )
    parser.add_argument("--operation-domain", action="append", required=True)
    parser.add_argument("--semantic-domain", action="append", required=True)
    parser.add_argument(
        "--instance-source-operation-domain",
        action="append",
    )
    args = parser.parse_args()
    old, new = extend_scope(
        args.catalog,
        operation_domain=tuple(args.operation_domain),
        semantic_domains=tuple(args.semantic_domain),
        instance_source_operation_domain=(
            None
            if args.instance_source_operation_domain is None
            else tuple(args.instance_source_operation_domain)
        ),
    )
    print(f"{old} -> {new}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
