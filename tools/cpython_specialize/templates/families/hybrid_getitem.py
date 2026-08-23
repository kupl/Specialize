from __future__ import annotations

from ..renderer_terminal_catalog import renderer_terminal_by_id

from ..normalize import NormalizedPart, NormalizedRule, NormalizedSlot
from ..schema import (
    GetitemVariantSpec,
    TEMPLATE_SCHEMA_VERSION,
    ExtractionAdapterSpec,
)


GETITEM_RETAINED_EXIT_VARIANT = GetitemVariantSpec(
    variant_id="python-getitem-frame",
    construction_kind="cache-version-frame-entry",
    installation_invariant="exact-python-function+simple+arity-two",
    cache_protocol="heap-type-getitem-pointer+function-version",
    invalidation_protocol="type-and-function-version-invalidation",
    frame_protocol="python-frame-entry-two-positional",
    guard_predicates=(
        None,
        "PyType_HasFeature",
        None,
        None,
        "_PyThreadState_HasStackSpace",
    ),
    guard_semantic_kinds=(
        "no-pep523-hook",
        "heap-type",
        "cached-getitem-present",
        "function-version-match",
        "stack-space",
    ),
    guard_exit_kinds=("DEOPT_IF", "EXIT_IF", "EXIT_IF", "EXIT_IF", "EXIT_IF"),
    guard_offsets=((), (1,), (1,), (1,), (1,)),
    part_protocol="python-frame-entry",
    action_input_arity=2,
    action_output_arity=0,
    action_features=(
        "getitem-cache-pointer-load",
        "getitem-cache-version-load",
        "getitem-function-assert",
        "getitem-arity-two-assert",
        "python-frame-push-two",
        "frame-arg-container",
        "frame-arg-subscript",
        "frame-return-offset",
        "frame-sync-stack",
        "frame-switch-current",
        "new-stackrefs",
    ),
    exit_protocol=tuple(
        ("guard", kind, "specialization_guard")
        for kind in ("DEOPT_IF", "EXIT_IF", "EXIT_IF", "EXIT_IF", "EXIT_IF")
    ),
)


GETITEM_DEOPT_VARIANT = GetitemVariantSpec(
    variant_id="python-getitem-frame-all-deopt",
    construction_kind="cache-version-frame-entry",
    installation_invariant="exact-python-function+simple+arity-two",
    cache_protocol="heap-type-getitem-pointer+function-version",
    invalidation_protocol="type-and-function-version-invalidation",
    frame_protocol="python-frame-entry-two-positional-all-deopt",
    guard_predicates=(
        None,
        "PyType_HasFeature",
        None,
        None,
        "_PyThreadState_HasStackSpace",
    ),
    guard_semantic_kinds=(
        "no-pep523-hook",
        "heap-type",
        "cached-getitem-present",
        "function-version-match",
        "stack-space",
    ),
    guard_exit_kinds=("DEOPT_IF",) * 5,
    guard_offsets=((), (1,), (1,), (1,), (1,)),
    part_protocol="python-frame-entry-no-record",
    action_input_arity=0,
    action_output_arity=0,
    action_features=GETITEM_RETAINED_EXIT_VARIANT.action_features,
    exit_protocol=(("guard", "DEOPT_IF", "specialization_guard"),) * 5,
)


HYBRID_GETITEM = renderer_terminal_by_id('subscript.python-getitem-frame.v1').materialize_renderer_witness()


HYBRID_GETITEM_EXTRACTION_ADAPTERS = (HYBRID_GETITEM,)


def _slot(*, peek: bool, used: bool) -> NormalizedSlot:
    return NormalizedSlot(size="", peek=peek, used=used)


EXPECTED_PARTS = (
    NormalizedPart(
        "uop",
        "auxiliary",
        ("tier2",),
        (_slot(peek=True, used=True), _slot(peek=True, used=False)),
        (_slot(peek=True, used=True), _slot(peek=True, used=False)),
        (),
        None,
    ),
    NormalizedPart("skip", "inline-cache-skip", (), (), (), (), 5),
    NormalizedPart("uop", "guard:", (), (), (), (), None),
    NormalizedPart(
        "uop",
        "guard:1",
        (),
        (_slot(peek=True, used=True), _slot(peek=True, used=False)),
        (
            _slot(peek=True, used=True),
            _slot(peek=True, used=False),
            _slot(peek=False, used=True),
        ),
        (),
        None,
    ),
    NormalizedPart(
        "uop",
        "auxiliary",
        (),
        (
            _slot(peek=False, used=True),
            _slot(peek=False, used=True),
            _slot(peek=False, used=True),
        ),
        (_slot(peek=False, used=True),),
        (),
        None,
    ),
    NormalizedPart(
        "uop",
        "cleanup-pop",
        (),
        (_slot(peek=False, used=True),),
        (),
        (),
        None,
    ),
)


EXPECTED_PARTS_NO_RECORD = EXPECTED_PARTS[1:]


def _expected_parts(protocol: str) -> tuple[NormalizedPart, ...]:
    if protocol == "python-frame-entry":
        return EXPECTED_PARTS
    if protocol == "python-frame-entry-no-record":
        return EXPECTED_PARTS_NO_RECORD
    raise ValueError(f"unknown getitem part protocol: {protocol}")


def resolve_getitem_variant(
    template: ExtractionAdapterSpec, rule: NormalizedRule
) -> GetitemVariantSpec | None:
    matches = tuple(
        variant
        for variant in template.getitem_variants
        if variant.variant_id == rule.construction_variant_id
    )
    return matches[0] if len(matches) == 1 else None


def match_hybrid_getitem(
    template: ExtractionAdapterSpec, rule: NormalizedRule
) -> tuple[bool, str]:
    if rule.family != "BINARY_OP" or rule.deopt_target != "BINARY_OP":
        return False, "family/deopt target differs from BINARY_OP"
    if rule.generic_operation != "subscript":
        return False, "generic NB_SUBSCR operation evidence is missing or changed"
    variant = resolve_getitem_variant(template, rule)
    if variant is None:
        return False, "getitem construction/invalidation evidence is missing"
    if (
        rule.construction_kind != variant.construction_kind
        or rule.construction_installation_invariant
        != variant.installation_invariant
        or rule.construction_producer_consumer_protocol
        != variant.cache_protocol
        or rule.construction_stability_protocol
        != variant.invalidation_protocol
        or rule.construction_execution_protocol != variant.frame_protocol
    ):
        return False, "getitem construction protocol changed"
    if (
        rule.action.kind != "macro"
        or rule.action.semantic_boundary != "expanded-macro"
        or rule.action.helper is not None
        or rule.action.semantic_operation is not None
        or rule.action.input_arity != variant.action_input_arity
        or rule.action.output_arity != variant.action_output_arity
    ):
        return False, "getitem action is not the expected frame-entry macro"
    if tuple(guard.predicate for guard in rule.guards) != variant.guard_predicates:
        return False, "getitem guard predicates changed"
    if tuple(guard.semantic_kind for guard in rule.guards) != variant.guard_semantic_kinds:
        return False, "getitem guard semantics changed"
    if tuple(guard.exit_kind for guard in rule.guards) != variant.guard_exit_kinds:
        return False, "getitem guard exit kinds changed"
    if tuple(guard.stack_offsets for guard in rule.guards) != variant.guard_offsets:
        return False, "getitem logical stack offsets changed"
    expected_physical = tuple(
        tuple(str(offset) for offset in offsets)
        for offsets in variant.guard_offsets
    )
    if tuple(guard.physical_offsets for guard in rule.guards) != expected_physical:
        return False, "getitem physical stack offsets changed"
    if rule.action.semantic_features != variant.action_features:
        return False, "getitem frame/cache action semantics changed"
    if rule.parts != _expected_parts(variant.part_protocol):
        return False, "getitem stack/cache part protocol changed"
    if len(rule.exits) != 5 or any(
        item.role != "guard" or item.classification != "specialization_guard"
        for item in rule.exits
    ):
        return False, "getitem exit protocol changed"
    if rule.runtime_effects:
        return False, "getitem gained a modeled runtime effect"
    return True, "matched"
