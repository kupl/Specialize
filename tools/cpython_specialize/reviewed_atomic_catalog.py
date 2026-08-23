"""Runtime access to the independent reviewed atomic-contract catalog."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .atomic_contract_catalog import (
    ATOMIC_CONTRACT_CATALOG_SCHEMA_VERSION,
    AtomicContractInstance,
    AtomicContractCatalog,
    ParameterizedSemanticSchema,
    SemanticParameterSlot,
    SourcePrimitivePattern,
    materialize_atomic_instances,
)


_CATALOG_PATH = Path(__file__).with_name("reviewed_atomic_catalog.json")


def _payload() -> dict[str, Any]:
    value = json.loads(_CATALOG_PATH.read_text())
    if value.get("schema_version") != ATOMIC_CONTRACT_CATALOG_SCHEMA_VERSION:
        raise ValueError("unsupported reviewed atomic catalog data schema")
    return value


def _schema(value: dict[str, Any]) -> ParameterizedSemanticSchema:
    return ParameterizedSemanticSchema(
        schema_version=int(value["schema_version"]),
        schema_id=str(value["schema_id"]),
        semantic_kind=str(value["semantic_kind"]),
        parameter_slots=tuple(
            SemanticParameterSlot(
                name=str(item["name"]),
                value_kind=str(item["value_kind"]),
            )
            for item in value.get("parameter_slots", ())
        ),
        meaning_mode=str(value["meaning_mode"]),
        semantic_sha256=str(value["semantic_sha256"]),
    )


def _instance(value: dict[str, Any]) -> AtomicContractInstance:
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


_DATA = _payload()
_SCHEMAS = tuple(_schema(item) for item in _DATA["semantic_schemas"])
_INSTANCES = tuple(_instance(item) for item in _DATA["instances"])


def _pattern(value: dict[str, Any]) -> SourcePrimitivePattern:
    return SourcePrimitivePattern(
        match_kind=str(value["match_kind"]),
        pattern=str(value["pattern"]),
        contract_id=str(value["contract_id"]),
    )


_RAW_ATOMIC_CONTRACT_CATALOG = AtomicContractCatalog(
    schema_version=ATOMIC_CONTRACT_CATALOG_SCHEMA_VERSION,
    catalog_id=str(_DATA["catalog_id"]),
    entries=materialize_atomic_instances(_SCHEMAS, _INSTANCES),
    source_patterns=tuple(
        _pattern(item) for item in _DATA.get("source_patterns", ())
    ),
    semantic_schemas=_SCHEMAS,
    instances=_INSTANCES,
    semantic_sha256=str(_DATA["semantic_sha256"]),
)
_RAW_ATOMIC_CONTRACT_CATALOG.validate()
DEFAULT_ATOMIC_CONTRACT_CATALOG = _RAW_ATOMIC_CONTRACT_CATALOG.with_identity()


def stateful_renderer_capability_payloads() -> tuple[dict[str, Any], ...]:
    """Return independent renderer data without importing family profiles."""

    return tuple(dict(item) for item in _DATA["stateful_renderer_capabilities"])


def direct_renderer_capability_payloads() -> tuple[dict[str, Any], ...]:
    """Return direct renderer data independent of leaf contract bundles."""

    return tuple(dict(item) for item in _DATA["direct_renderer_capabilities"])


def semantic_capability_scope_payloads() -> tuple[dict[str, Any], ...]:
    """Return renderer-independent typed semantic capability scopes."""

    return tuple(dict(item) for item in _DATA["semantic_capability_scopes"])
