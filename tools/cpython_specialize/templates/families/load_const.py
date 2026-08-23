from __future__ import annotations

from ..renderer_terminal_catalog import renderer_terminal_by_id

from ..normalize import NormalizedPart, NormalizedRule, NormalizedSlot
from ..schema import (
    LoadConstVariantSpec,
    TEMPLATE_SCHEMA_VERSION,
    ExtractionAdapterSpec,
)


_OUTPUT = (NormalizedSlot("", False, True),)
_PARTS = (
    NormalizedPart("uop", "action", (), (), _OUTPUT, (), None),
)


IMMORTAL = LoadConstVariantSpec(
    variant_id="immortal-stackref",
    rocq_kind="LoadConstImmortal",
    construction_kind="load-const-installation",
    installation_invariant="same-const-slot+immortality-selected-variant",
    producer_consumer_protocol="generic-load+immortality-branch+opcode-self-rewrite",
    stability_protocol="code-constants-identity+immortality-stable-under-profile",
    execution_protocol="same-const-lookup+immortal-stackref-constructor",
    generic_operation="load-constant",
    action_features=(
        "load-const-frame-lookup",
        "load-const-immortality-assert",
        "load-const-immortal-stackref",
    ),
    part_protocol="single-direct-uop+zero-to-one-stack",
)


MORTAL = LoadConstVariantSpec(
    variant_id="mortal-stackref",
    rocq_kind="LoadConstMortal",
    construction_kind="load-const-installation",
    installation_invariant="same-const-slot+immortality-selected-variant",
    producer_consumer_protocol="generic-load+immortality-branch+opcode-self-rewrite",
    stability_protocol="code-constants-identity+immortality-stable-under-profile",
    execution_protocol="same-const-lookup+mortal-stackref-constructor",
    generic_operation="load-constant",
    action_features=(
        "load-const-frame-lookup",
        "load-const-mortal-stackref",
        "new-stackrefs",
    ),
    part_protocol="single-direct-uop+zero-to-one-stack",
)


LOAD_CONST = renderer_terminal_by_id('load-const.producer-selected-stackref.v1').materialize_renderer_witness()


LOAD_CONST_EXTRACTION_ADAPTERS = (LOAD_CONST,)


def resolve_load_const_variant(
    template: ExtractionAdapterSpec, rule: NormalizedRule
) -> LoadConstVariantSpec | None:
    matches = tuple(
        variant
        for variant in template.load_const_variants
        if variant.variant_id == rule.construction_variant_id
    )
    return matches[0] if len(matches) == 1 else None


def match_load_const(
    template: ExtractionAdapterSpec, rule: NormalizedRule
) -> tuple[bool, str]:
    if rule.family != "LOAD_CONST" or rule.deopt_target != "LOAD_CONST":
        return False, "family/deopt target differs from LOAD_CONST"
    variant = resolve_load_const_variant(template, rule)
    if variant is None:
        return False, "LOAD_CONST producer-side construction variant is missing"
    if (
        rule.construction_kind != "load-const-installation"
        or rule.construction_installation_invariant
        != variant.installation_invariant
        or rule.construction_producer_consumer_protocol
        != variant.producer_consumer_protocol
        or rule.construction_stability_protocol != variant.stability_protocol
        or rule.construction_execution_protocol != variant.execution_protocol
        or rule.generic_operation != variant.generic_operation
    ):
        return False, "LOAD_CONST installation protocol changed"
    if rule.guards:
        return False, "LOAD_CONST acquired an in-opcode runtime guard"
    if rule.exits or rule.runtime_effects:
        return False, "LOAD_CONST direct action acquired an exit/effect"
    if rule.parts != _PARTS:
        return False, "LOAD_CONST stack/cache protocol changed"
    if (
        rule.action.kind != "uop"
        or rule.action.semantic_boundary != "direct-uop"
        or rule.action.semantic_operation is not None
        or rule.action.helper is not None
        or rule.action.input_arity != 0
        or rule.action.output_arity != 1
        or rule.action.semantic_features != variant.action_features
    ):
        return False, "LOAD_CONST action semantics changed"
    return True, "matched"
