"""Stable semantic and provenance identities for selected contracts.

Contract IDs in the current registry deliberately contain variant and source
details.  They are useful evidence identifiers, but they are not a sound unit
for measuring proof-schema reuse.  This module keeps that exact identity and a
separate, provenance-free semantic schema identity.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import asdict, is_dataclass
from typing import Any

from .manifest import canonical_json, sha256_text


CONTRACT_IDENTITY_SCHEMA_VERSION = 1


def _mapping(contract: object) -> Mapping[str, object]:
    if is_dataclass(contract):
        value = asdict(contract)
    elif isinstance(contract, Mapping):
        value = contract
    else:
        raise TypeError("contract must be a dataclass or mapping")
    return value


def _predicate_slots(value: object) -> list[dict[str, str]]:
    if not isinstance(value, Sequence) or isinstance(value, (str, bytes)):
        raise ValueError("contract predicates must be a sequence")
    slots: list[dict[str, str]] = []
    for predicate in value:
        if not isinstance(predicate, Mapping):
            raise ValueError("contract predicate must be a mapping")
        subject = predicate.get("subject")
        relation = predicate.get("relation")
        if not isinstance(subject, str) or not isinstance(relation, str):
            raise ValueError("contract predicate lacks subject/relation")
        # The value is a semantic parameter supplied by a concrete rule.  Its
        # position is retained, but its spelling (for example add/subtract or
        # a source-specific helper) is not part of the reusable schema.
        slots.append({"subject": subject, "relation": relation})
    return slots


def semantic_contract_schema(contract: object) -> dict[str, object]:
    """Return the reusable contract shape, excluding provenance and values.

    Ordering is retained because predicate order is part of generated theorem
    parameterization.  ``contract_id``, ``source_contract`` and ``provenance``
    are intentionally absent.  Predicate values become parameter slots.
    """

    value = _mapping(contract)
    boundary = value.get("semantic_boundary")
    exclusions = value.get("exclusions")
    if not isinstance(boundary, str):
        raise ValueError("contract lacks semantic_boundary")
    if not isinstance(exclusions, Sequence) or isinstance(exclusions, (str, bytes)):
        raise ValueError("contract exclusions must be a sequence")
    return {
        "schema_version": CONTRACT_IDENTITY_SCHEMA_VERSION,
        "semantic_boundary": boundary,
        "precondition_slots": _predicate_slots(value.get("preconditions", ())),
        "postcondition_slots": _predicate_slots(value.get("postconditions", ())),
        "exclusions": [str(item) for item in exclusions],
    }


def semantic_contract_schema_id(contract: object) -> str:
    return "contract-schema:" + sha256_text(
        canonical_json(semantic_contract_schema(contract))
    )


def contract_provenance_identity(contract: object) -> str:
    """Hash the exact selected contract, including source provenance."""

    return "contract-provenance:" + sha256_text(canonical_json(_mapping(contract)))


def normalized_contract_bundle(
    template_id: str, contracts: Sequence[object]
) -> tuple[str, tuple[str, ...]]:
    return (
        template_id,
        tuple(semantic_contract_schema_id(contract) for contract in contracts),
    )


def exact_contract_bundle(
    template_id: str, contracts: Sequence[object]
) -> tuple[str, tuple[str, ...]]:
    identifiers: list[str] = []
    for contract in contracts:
        contract_id = _mapping(contract).get("contract_id")
        if not isinstance(contract_id, str):
            raise ValueError("contract lacks contract_id")
        identifiers.append(contract_id)
    return template_id, tuple(identifiers)

