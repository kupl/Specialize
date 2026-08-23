from __future__ import annotations

from ..renderer_terminal_catalog import renderer_terminal_by_id

from ..normalize import NormalizedPart, NormalizedRule, NormalizedSlot
from ..schema import (
    LoadAttrCallableVariantSpec,
    TEMPLATE_SCHEMA_VERSION,
    ExtractionAdapterSpec,
)


def _slot(*, peek: bool = False, used: bool = True) -> NormalizedSlot:
    return NormalizedSlot(size="", peek=peek, used=used)


_CURRENT_PARTS = (
    NormalizedPart("skip", "inline-cache-skip", (), (), (), (), 1),
    NormalizedPart(
        "uop", "auxiliary", ("tier2",),
        (_slot(peek=True),), (_slot(peek=True),), (), None,
    ),
    NormalizedPart(
        "uop", "guard:0", (),
        (_slot(peek=True),), (_slot(peek=True),), (2,), None,
    ),
    NormalizedPart("uop", "guard:", (), (), (), (), None),
    NormalizedPart(
        "uop", "guard:0", (),
        (_slot(),), (_slot(),), (2, 4), None,
    ),
    NormalizedPart("uop", "auxiliary", (), (), (), (), None),
    NormalizedPart(
        "uop", "cleanup-pop", (), (_slot(),), (), (), None,
    ),
)


EXPECTED_PARTS = {
    "type+function-version-guarded-property-frame-entry": _CURRENT_PARTS,
    "type+function-version-guarded-getattribute-frame-entry": _CURRENT_PARTS,
    "type+live-code-shape-property-frame-entry+tier1": (
        NormalizedPart("skip", "inline-cache-skip", (), (), (), (), 1),
        NormalizedPart("uop", "guard:", (), (), (), (), None),
        NormalizedPart(
            "uop", "guard:0", (),
            (_slot(peek=True),), (_slot(peek=True),), (2,), None,
        ),
        NormalizedPart("skip", "inline-cache-skip", (), (), (), (), 2),
        NormalizedPart(
            "uop", "guard:0", (), (_slot(),), (_slot(),), (4,), None,
        ),
        NormalizedPart("uop", "auxiliary", (), (), (), (), None),
        NormalizedPart("uop", "cleanup-pop", (), (_slot(),), (), (), None),
    ),
    "monolithic-function-version-getattribute-frame-entry+tier1": (
        NormalizedPart("skip", "inline-cache-skip", (), (), (), (), 1),
        NormalizedPart(
            "uop", "action", (), (_slot(),), (_slot(used=False),),
            (2, 2, 4), None,
        ),
    ),
}


COMMON_FEATURES = (
    "frame-sync-stack",
    "frame-switch-current",
    "new-stackrefs",
    "load-attr-owner-borrow",
    "load-attr-non-method-oparg",
    "load-attr-callable-exact-python-function",
    "load-attr-callable-function-version",
    "load-attr-callable-code",
    "load-attr-callable-frame-push",
)


PROPERTY_FRAME = LoadAttrCallableVariantSpec(
    variant_id="property-frame",
    rocq_kind="KProperty",
    installation_invariant="python-property-fget+arity-one+non-method",
    cache_protocol="type-version+function-version+python-function-pointer",
    stability_protocol="recursive-type-version+function-version-invalidation",
    execution_protocol="python-frame-entry-property-call-one-positional",
    guard_predicates=(None, None, None, "_PyThreadState_HasStackSpace"),
    guard_semantic_kinds=(
        "type-version-match",
        "no-pep523-hook",
        "function-version-match",
        "stack-space",
    ),
    guard_exit_kinds=("EXIT_IF", "DEOPT_IF", "EXIT_IF", "EXIT_IF"),
    guard_offsets=((0,), (), (0,), (0,)),
    action_kind="macro",
    action_boundary="expanded-macro",
    action_input_arity=1,
    action_output_arity=0,
    action_features=(
        *COMMON_FEATURES,
        "load-attr-callable-one-positional",
        "load-attr-callable-owner-argument",
        "load-attr-callable-save-return-offset",
        "load-attr-callable-recursion-accounting",
    ),
    part_protocol="type+function-version-guarded-property-frame-entry",
    exit_protocol=(
        ("guard", "EXIT_IF", "specialization_guard"),
        ("guard", "DEOPT_IF", "specialization_guard"),
        ("guard", "EXIT_IF", "specialization_guard"),
        ("guard", "EXIT_IF", "specialization_guard"),
    ),
)


GETATTRIBUTE_FRAME = LoadAttrCallableVariantSpec(
    variant_id="getattribute-frame",
    rocq_kind="KGetAttribute",
    installation_invariant="python-getattribute+arity-two+non-method",
    cache_protocol="type-version+function-version+python-function-pointer",
    stability_protocol="recursive-type-version+function-version-invalidation",
    execution_protocol="python-frame-entry-getattribute-call-two-positional",
    guard_predicates=(None, None, None, "_PyThreadState_HasStackSpace"),
    guard_semantic_kinds=(
        "type-version-match",
        "no-pep523-hook",
        "function-version-match",
        "stack-space",
    ),
    guard_exit_kinds=("EXIT_IF", "DEOPT_IF", "EXIT_IF", "EXIT_IF"),
    guard_offsets=((0,), (), (0,), (0,)),
    action_kind="macro",
    action_boundary="expanded-macro",
    action_input_arity=1,
    action_output_arity=0,
    action_features=(
        "frame-sync-stack",
        "frame-switch-current",
        "new-stackrefs",
        "load-attr-owner-borrow",
        "load-attr-frame-name",
        *COMMON_FEATURES[4:],
        "load-attr-callable-two-positional",
        "load-attr-callable-owner-argument",
        "load-attr-callable-name-argument",
        "load-attr-callable-save-return-offset",
        "load-attr-callable-recursion-accounting",
    ),
    part_protocol="type+function-version-guarded-getattribute-frame-entry",
    exit_protocol=PROPERTY_FRAME.exit_protocol,
)


PROPERTY_LIVE_CODE_SHAPE_TIER1 = LoadAttrCallableVariantSpec(
    variant_id="property-live-code-shape-tier1",
    rocq_kind="KPropertyCodeShape",
    installation_invariant=(
        "python-property-fget+arity-one+non-method+eval-frame-null"
    ),
    cache_protocol="type-version+python-function-pointer+live-code-shape",
    stability_protocol=(
        "recursive-type-version+live-function-pointer-and-code-shape-checks"
    ),
    execution_protocol="python-frame-entry-property-live-code-shape-tier1",
    guard_predicates=(None, None, None, None, None, "_PyThreadState_HasStackSpace"),
    guard_semantic_kinds=(
        "no-pep523-hook",
        "type-version-match",
        "compound-expression",
        "compound-expression",
        "compound-expression",
        "stack-space",
    ),
    guard_exit_kinds=(
        "DEOPT_IF", "EXIT_IF", "DEOPT_IF", "DEOPT_IF", "DEOPT_IF", "DEOPT_IF",
    ),
    guard_offsets=((), (0,), (0,), (0,), (0,), (0,)),
    action_kind="macro",
    action_boundary="expanded-macro",
    action_input_arity=0,
    action_output_arity=0,
    action_features=(
        "frame-sync-stack",
        "frame-switch-current",
        "new-stackrefs",
        "load-attr-owner-borrow",
        "load-attr-non-method-oparg",
        "load-attr-callable-exact-python-function",
        "load-attr-callable-code",
        "load-attr-callable-frame-push",
        "load-attr-callable-one-positional",
        "load-attr-callable-save-return-offset",
        "load-attr-callable-recursion-accounting",
    ),
    part_protocol="type+live-code-shape-property-frame-entry+tier1",
    exit_protocol=(
        ("guard", "DEOPT_IF", "specialization_guard"),
        ("guard", "EXIT_IF", "specialization_guard"),
        ("guard", "DEOPT_IF", "specialization_guard"),
        ("guard", "DEOPT_IF", "specialization_guard"),
        ("guard", "DEOPT_IF", "specialization_guard"),
        ("guard", "DEOPT_IF", "specialization_guard"),
    ),
)


GETATTRIBUTE_MONOLITHIC_TIER1 = LoadAttrCallableVariantSpec(
    variant_id="getattribute-monolithic-tier1",
    rocq_kind="KGetAttribute",
    installation_invariant=(
        "python-getattribute+arity-two+non-method+eval-frame-null"
    ),
    cache_protocol="type-version+function-version+python-function-pointer",
    stability_protocol="recursive-type-version+function-version-invalidation",
    execution_protocol="python-frame-entry-getattribute-monolithic-tier1",
    guard_predicates=(None, None, None, "_PyThreadState_HasStackSpace"),
    guard_semantic_kinds=(
        "no-pep523-hook", "type-version-match", "function-version-match", "stack-space",
    ),
    guard_exit_kinds=("DEOPT_IF",) * 4,
    guard_offsets=((0,),) * 4,
    action_kind="uop",
    action_boundary="direct-uop",
    action_input_arity=1,
    action_output_arity=1,
    action_features=(
        "frame-return-offset",
        "frame-sync-stack",
        "new-stackrefs",
        "load-attr-owner-borrow",
        "load-attr-frame-name",
        "load-attr-non-method-oparg",
        "load-attr-callable-exact-python-function",
        "load-attr-callable-function-version",
        "load-attr-callable-code",
        "load-attr-callable-frame-push",
        "load-attr-callable-two-positional",
        "load-attr-callable-save-return-offset",
    ),
    part_protocol="monolithic-function-version-getattribute-frame-entry+tier1",
    exit_protocol=(
        ("action", "DEOPT_IF", "specialization_guard"),
        ("action", "DEOPT_IF", "specialization_guard"),
        ("action", "DEOPT_IF", "specialization_guard"),
        ("action", "DEOPT_IF", "specialization_guard"),
    ),
)


LOAD_ATTR_CALLABLE_FRAME = renderer_terminal_by_id('load-attr.callable-frame-entry.v1').materialize_renderer_witness()


LOAD_ATTR_CALLABLE_FRAME_TIER1 = renderer_terminal_by_id('load-attr.callable-frame-entry-tier1.v1').materialize_renderer_witness()


LOAD_ATTR_CALLABLE_EXTRACTION_ADAPTERS = (
    LOAD_ATTR_CALLABLE_FRAME,
    LOAD_ATTR_CALLABLE_FRAME_TIER1,
)


def resolve_load_attr_callable_variant(
    template: ExtractionAdapterSpec, rule: NormalizedRule
) -> LoadAttrCallableVariantSpec | None:
    matches = tuple(
        variant
        for variant in template.load_attr_callable_variants
        if variant.variant_id == rule.construction_variant_id
    )
    return matches[0] if len(matches) == 1 else None


def match_load_attr_callable(
    template: ExtractionAdapterSpec, rule: NormalizedRule
) -> tuple[bool, str]:
    if rule.family != "LOAD_ATTR" or rule.deopt_target != "LOAD_ATTR":
        return False, "family/deopt target differs from LOAD_ATTR"
    if rule.generic_operation != "attribute-lookup-with-observable-python-call":
        return False, "callable generic attribute observation evidence is missing"
    variant = resolve_load_attr_callable_variant(template, rule)
    if variant is None:
        return False, "callable LOAD_ATTR construction variant is missing"
    if (
        rule.construction_kind != "cache-version-callable-attribute-frame"
        or rule.construction_installation_invariant
        != variant.installation_invariant
        or rule.construction_producer_consumer_protocol != variant.cache_protocol
        or rule.construction_stability_protocol != variant.stability_protocol
        or rule.construction_execution_protocol != variant.execution_protocol
    ):
        return False, "callable LOAD_ATTR construction protocol changed"
    if (
        rule.action.kind != variant.action_kind
        or rule.action.semantic_boundary != variant.action_boundary
        or rule.action.semantic_operation is not None
        or rule.action.helper is not None
        or rule.action.input_arity != variant.action_input_arity
        or rule.action.output_arity != variant.action_output_arity
        or rule.action.semantic_features != variant.action_features
    ):
        return False, "callable LOAD_ATTR frame action changed"
    if tuple(guard.predicate for guard in rule.guards) != variant.guard_predicates:
        return False, "callable LOAD_ATTR guard predicates changed"
    if tuple(guard.semantic_kind for guard in rule.guards) != variant.guard_semantic_kinds:
        return False, "callable LOAD_ATTR guard semantics changed"
    if tuple(guard.exit_kind for guard in rule.guards) != variant.guard_exit_kinds:
        return False, "callable LOAD_ATTR guard exits changed"
    if tuple(guard.stack_offsets for guard in rule.guards) != variant.guard_offsets:
        return False, "callable LOAD_ATTR logical guard offsets changed"
    if tuple(guard.physical_offsets for guard in rule.guards) != tuple(
        tuple(str(offset) for offset in offsets)
        for offsets in variant.guard_offsets
    ):
        return False, "callable LOAD_ATTR physical guard offsets changed"
    if rule.parts != EXPECTED_PARTS[variant.part_protocol]:
        return False, "callable LOAD_ATTR stack/cache part protocol changed"
    if tuple(
        (item.role, item.exit_kind, item.classification) for item in rule.exits
    ) != variant.exit_protocol:
        return False, "callable LOAD_ATTR exit protocol changed"
    if rule.runtime_effects:
        return False, "callable LOAD_ATTR gained an unmodeled runtime effect"
    return True, "matched"
