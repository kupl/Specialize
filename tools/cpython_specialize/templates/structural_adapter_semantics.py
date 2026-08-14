"""Reviewed semantic profiles used to synthesize CALL/cache adapters.

The existing family records remain the human-owned semantic boundary: they
state the installer invariant, producer/consumer join, stability argument,
execution observation, guards, action shape, and Rocq soundness witness.  This
module turns those records into a uniform, content-addressed contract catalog.
Adapter synthesis matches the semantic protocol fields, never opcode/family/
uop spellings or registry order.
"""

from __future__ import annotations

from dataclasses import dataclass, fields, replace
import hashlib
import json
from typing import Iterable

from .registry import registered_templates
from .schema import (
    AlwaysTrueVariantSpec,
    BinaryExtendVariantSpec,
    CallAllocInitVariantSpec,
    CallBuiltinVariantSpec,
    CallExtendedVariantSpec,
    CallFixedPurposeVariantSpec,
    CallFrameVariantSpec,
    CallMethodDescriptorVariantSpec,
    CallNonPythonVariantSpec,
    GetitemVariantSpec,
    LoadAttrCallableVariantSpec,
    LoadAttrClassVariantSpec,
    LoadAttrMethodVariantSpec,
    LoadAttrVariantSpec,
    LoadGlobalVariantSpec,
    StoreAttrVariantSpec,
    TemplateSpec,
)


STRUCTURAL_ADAPTER_CONTRACT_SCHEMA_VERSION = 1


class StructuralAdapterContractError(ValueError):
    pass


CALL_VARIANT_TYPES = (
    CallAllocInitVariantSpec,
    CallBuiltinVariantSpec,
    CallExtendedVariantSpec,
    CallFixedPurposeVariantSpec,
    CallFrameVariantSpec,
    CallMethodDescriptorVariantSpec,
    CallNonPythonVariantSpec,
)

CACHE_VARIANT_TYPES = (
    AlwaysTrueVariantSpec,
    BinaryExtendVariantSpec,
    GetitemVariantSpec,
    LoadAttrCallableVariantSpec,
    LoadAttrClassVariantSpec,
    LoadAttrMethodVariantSpec,
    LoadAttrVariantSpec,
    LoadGlobalVariantSpec,
    StoreAttrVariantSpec,
)


def _digest(value: object) -> str:
    return hashlib.sha256(
        json.dumps(
            value,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=True,
        ).encode()
    ).hexdigest()


def _tuples(value: object) -> tuple[tuple[str, ...], ...]:
    if not isinstance(value, tuple):
        return ()
    return tuple(tuple(str(item) for item in entry) for entry in value)


@dataclass(frozen=True)
class StructuralAdapterContract:
    """One human-reviewed CALL/cache semantic profile and Rocq binding."""

    schema_version: int
    profile_kind: str
    semantic_id: str
    construction_kind: str
    generic_operation: str
    installation_invariant: str
    producer_consumer_protocol: str
    stability_protocol: str
    execution_protocol: str
    guard_semantic_kinds: tuple[str, ...]
    guard_exit_kinds: tuple[str, ...]
    guard_offsets: tuple[tuple[int, ...], ...]
    action_kind: str
    action_boundary: str
    action_input_arity: int
    action_output_arity: int
    action_features: tuple[str, ...]
    runtime_effects: tuple[tuple[str, ...], ...]
    part_protocol: str
    exit_protocol: tuple[tuple[str, ...], ...]
    claim_kind: str
    value_domain: str
    soundness_template_id: str
    rocq_backend: str
    source_variant_id: str
    rocq_kind: str
    semantic_sha256: str = ""
    binding_sha256: str = ""

    def semantic_payload(self) -> dict[str, object]:
        return {
            "schema_version": self.schema_version,
            "profile_kind": self.profile_kind,
            "construction_kind": self.construction_kind,
            "generic_operation": self.generic_operation,
            "installation_invariant": self.installation_invariant,
            "producer_consumer_protocol": self.producer_consumer_protocol,
            "stability_protocol": self.stability_protocol,
            "execution_protocol": self.execution_protocol,
            "guard_semantic_kinds": self.guard_semantic_kinds,
            "guard_exit_kinds": self.guard_exit_kinds,
            "guard_offsets": self.guard_offsets,
            "action_kind": self.action_kind,
            "action_boundary": self.action_boundary,
            "action_input_arity": self.action_input_arity,
            "action_output_arity": self.action_output_arity,
            "action_features": self.action_features,
            "runtime_effects": self.runtime_effects,
            "part_protocol": self.part_protocol,
            "exit_protocol": self.exit_protocol,
            "claim_kind": self.claim_kind,
            "value_domain": self.value_domain,
        }

    def with_identity(self) -> "StructuralAdapterContract":
        semantic_sha256 = _digest(self.semantic_payload())
        semantic_id = (
            f"structural.{self.profile_kind}."
            f"{semantic_sha256[:20]}.v1"
        )
        binding_sha256 = _digest(
            {
                "semantic_id": semantic_id,
                "semantic_sha256": semantic_sha256,
                "soundness_template_id": self.soundness_template_id,
                "rocq_backend": self.rocq_backend,
                "source_variant_id": self.source_variant_id,
                "rocq_kind": self.rocq_kind,
            }
        )
        return replace(
            self,
            semantic_id=semantic_id,
            semantic_sha256=semantic_sha256,
            binding_sha256=binding_sha256,
        )

    def construction_key(self) -> tuple[str, ...]:
        return (
            self.construction_kind,
            self.generic_operation,
            self.installation_invariant,
            self.producer_consumer_protocol,
            self.stability_protocol,
            self.execution_protocol,
        )


def validate_structural_adapter_contract(
    contract: StructuralAdapterContract,
) -> None:
    if contract.schema_version != STRUCTURAL_ADAPTER_CONTRACT_SCHEMA_VERSION:
        raise StructuralAdapterContractError(
            "unsupported structural adapter contract schema"
        )
    if contract.profile_kind not in {"call", "cache"}:
        raise StructuralAdapterContractError("unknown structural profile kind")
    if not all(contract.construction_key()):
        raise StructuralAdapterContractError(
            "structural adapter contract lacks semantic protocol fields"
        )
    if not contract.soundness_template_id or not contract.rocq_backend:
        raise StructuralAdapterContractError(
            "structural adapter contract lacks a Rocq binding"
        )
    identified = contract.with_identity()
    if (
        contract.semantic_id != identified.semantic_id
        or contract.semantic_sha256 != identified.semantic_sha256
        or contract.binding_sha256 != identified.binding_sha256
    ):
        raise StructuralAdapterContractError(
            "structural adapter contract identity drift"
        )


def _profile_kind(variant: object) -> str | None:
    if isinstance(variant, CALL_VARIANT_TYPES):
        return "call"
    if isinstance(variant, CACHE_VARIANT_TYPES):
        return "cache"
    return None


def _action_kind(template: TemplateSpec, variant: object) -> str:
    value = getattr(variant, "action_kind", None)
    if value is not None:
        return str(value)
    if template.action_kind != "$variant":
        return template.action_kind
    return "profile-defined"


def _action_boundary(template: TemplateSpec, variant: object) -> str:
    value = getattr(variant, "action_boundary", None)
    if value is not None:
        return str(value)
    kind = _action_kind(template, variant)
    if kind == "uop":
        return "direct-uop"
    if kind == "macro":
        return "expanded-macro"
    return "profile-defined"


def _single_operation(template: TemplateSpec, variant: object) -> str:
    value = getattr(variant, "generic_operation", None)
    if value is not None:
        return str(value)
    if len(template.operations) != 1:
        raise StructuralAdapterContractError(
            f"profile {template.template_id} has no unique generic operation"
        )
    return template.operations[0]


def contract_from_variant(
    template: TemplateSpec,
    variant: object,
) -> StructuralAdapterContract:
    profile_kind = _profile_kind(variant)
    if profile_kind is None:
        raise StructuralAdapterContractError("variant is not CALL/cache")
    producer = getattr(
        variant,
        "producer_consumer_protocol",
        getattr(variant, "cache_protocol", None),
    )
    if producer is None:
        raise StructuralAdapterContractError(
            "variant lacks producer/consumer protocol"
        )
    construction_kind = getattr(
        variant, "construction_kind", template.semantic_boundary
    )
    contract = StructuralAdapterContract(
        schema_version=STRUCTURAL_ADAPTER_CONTRACT_SCHEMA_VERSION,
        profile_kind=profile_kind,
        semantic_id="",
        construction_kind=str(construction_kind),
        generic_operation=_single_operation(template, variant),
        installation_invariant=str(variant.installation_invariant),
        producer_consumer_protocol=str(producer),
        stability_protocol=str(
            getattr(
                variant,
                "stability_protocol",
                getattr(variant, "invalidation_protocol", ""),
            )
        ),
        execution_protocol=str(
            getattr(
                variant,
                "execution_protocol",
                getattr(variant, "frame_protocol", ""),
            )
        ),
        guard_semantic_kinds=tuple(
            str(item)
            for item in getattr(variant, "guard_semantic_kinds", ())
        ),
        guard_exit_kinds=tuple(
            str(item)
            for item in getattr(variant, "guard_exit_kinds", ())
        ),
        guard_offsets=tuple(
            tuple(int(offset) for offset in offsets)
            for offsets in getattr(variant, "guard_offsets", ())
        ),
        action_kind=_action_kind(template, variant),
        action_boundary=_action_boundary(template, variant),
        action_input_arity=int(
            getattr(variant, "action_input_arity", -1)
        ),
        action_output_arity=int(
            getattr(variant, "action_output_arity", -1)
        ),
        action_features=tuple(
            str(item) for item in getattr(variant, "action_features", ())
        ),
        runtime_effects=_tuples(getattr(variant, "runtime_effects", ())),
        part_protocol=str(getattr(variant, "part_protocol", "")),
        exit_protocol=_tuples(getattr(variant, "exit_protocol", ())),
        claim_kind=template.claim_kind.value,
        value_domain=template.value_domain,
        soundness_template_id=template.template_id,
        rocq_backend=template.proof_backend,
        source_variant_id=str(getattr(variant, "variant_id")),
        rocq_kind=str(
            getattr(variant, "rocq_kind", getattr(variant, "variant_id"))
        ),
    )
    return contract.with_identity()


def structural_adapter_contracts(
    templates: Iterable[TemplateSpec] | None = None,
) -> tuple[StructuralAdapterContract, ...]:
    templates = registered_templates() if templates is None else tuple(templates)
    contracts: list[StructuralAdapterContract] = []
    for template in templates:
        for field in fields(template):
            if not field.name.endswith("_variants"):
                continue
            for variant in getattr(template, field.name):
                if _profile_kind(variant) is not None:
                    contract = contract_from_variant(template, variant)
                    validate_structural_adapter_contract(contract)
                    contracts.append(contract)
    bindings = {
        (
            item.soundness_template_id,
            item.source_variant_id,
            item.binding_sha256,
        )
        for item in contracts
    }
    if len(bindings) != len(contracts):
        raise StructuralAdapterContractError(
            "duplicate structural adapter contract binding"
        )
    return tuple(contracts)


DEFAULT_STRUCTURAL_ADAPTER_CONTRACTS = structural_adapter_contracts()
