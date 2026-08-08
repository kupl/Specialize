from __future__ import annotations

from dataclasses import replace

from ..normalize import NormalizedPart, NormalizedRule, NormalizedSlot
from ..schema import (
    LoadAttrMethodVariantSpec,
    TEMPLATE_SCHEMA_VERSION,
    TemplateSpec,
)


def _slot(*, peek: bool = False) -> NormalizedSlot:
    return NormalizedSlot(size="", peek=peek, used=True)


_SKIP_ONE = NormalizedPart("skip", "inline-cache-skip", (), (), (), (), 1)
_SKIP_TWO = NormalizedPart("skip", "inline-cache-skip", (), (), (), (), 2)
_RECORD = NormalizedPart(
    "uop", "auxiliary", ("tier2",),
    (_slot(peek=True),), (_slot(peek=True),), (), None,
)
_TYPE_GUARD = NormalizedPart(
    "uop", "guard:0", (),
    (_slot(peek=True),), (_slot(peek=True),), (2,), None,
)
_INLINE_GUARD = NormalizedPart(
    "uop", "guard:0", (),
    (_slot(peek=True),), (_slot(peek=True),), (), None,
)
_KEYS_GUARD = NormalizedPart(
    "uop", "guard:0", (),
    (_slot(peek=True),), (_slot(peek=True),), (2,), None,
)
_DICT_GUARD = NormalizedPart(
    "uop", "guard:0", (),
    (_slot(peek=True),), (_slot(peek=True),), (1,), None,
)


def _action(outputs: int) -> NormalizedPart:
    return NormalizedPart(
        "uop", "action", (), (_slot(),),
        tuple(_slot() for _ in range(outputs)), (4,), None,
    )


EXPECTED_PARTS = {
    "method-with-values": (
        _SKIP_ONE, _RECORD, _TYPE_GUARD, _INLINE_GUARD, _KEYS_GUARD,
        _action(2),
    ),
    "nondescriptor-with-values": (
        _SKIP_ONE, _RECORD, _TYPE_GUARD, _INLINE_GUARD, _KEYS_GUARD,
        _action(1),
    ),
    "method-with-values-type-version-only": (
        _SKIP_ONE, _RECORD, _TYPE_GUARD, _INLINE_GUARD, _SKIP_TWO,
        _action(2),
    ),
    "nondescriptor-with-values-type-version-only": (
        _SKIP_ONE, _RECORD, _TYPE_GUARD, _INLINE_GUARD, _SKIP_TWO,
        _action(1),
    ),
    "method-no-dict": (
        _SKIP_ONE, _RECORD, _TYPE_GUARD, _SKIP_TWO, _action(2),
    ),
    "nondescriptor-no-dict": (
        _SKIP_ONE, _RECORD, _TYPE_GUARD, _SKIP_TWO, _action(1),
    ),
    "method-lazy-dict": (
        _SKIP_ONE, _RECORD, _TYPE_GUARD, _DICT_GUARD, _SKIP_ONE,
        _action(2),
    ),
}


def _without_tier2_record(
    parts: tuple[NormalizedPart, ...],
) -> tuple[NormalizedPart, ...]:
    return tuple(part for part in parts if part != _RECORD)


def _variant(
    *,
    variant_id: str,
    rocq_kind: str,
    installation: str,
    execution: str,
    predicates: tuple[str | None, ...],
    semantic_kinds: tuple[str, ...],
    outputs: int,
    features: tuple[str, ...],
    part_protocol: str,
    stability: str = (
        "recursive-type-version+borrowed-descriptor-lifetime+profile-layout"
    ),
) -> LoadAttrMethodVariantSpec:
    guards = len(predicates)
    return LoadAttrMethodVariantSpec(
        variant_id=variant_id,
        rocq_kind=rocq_kind,
        installation_invariant=installation,
        cache_protocol="load-method-union-cache+descriptor-pointer",
        stability_protocol=stability,
        execution_protocol=execution,
        guard_predicates=predicates,
        guard_semantic_kinds=semantic_kinds,
        guard_exit_kinds=("EXIT_IF",) * guards,
        guard_offsets=((0,),) * guards,
        action_output_arity=outputs,
        action_features=features,
        part_protocol=part_protocol,
        exit_protocol=(
            ("guard", "EXIT_IF", "specialization_guard"),
        ) * guards,
    )


METHOD_WITH_VALUES = _variant(
    variant_id="method-with-values",
    rocq_kind="MethodWithValues",
    installation="inline-values+shared-keys-version+method-descriptor",
    execution="cached-method-self+descriptor-with-inline-values",
    predicates=(None, "FT_ATOMIC_LOAD_UINT8", None),
    semantic_kinds=(
        "type-version-match", "inline-values-valid", "dict-keys-version-match",
    ),
    outputs=2,
    features=(
        "new-stackrefs", "load-attr-descriptor-present",
        "load-attr-method-descriptor", "load-attr-method-oparg",
        "load-attr-cached-descriptor-result", "load-attr-return-self",
    ),
    part_protocol="inline-values+keys-version+method-self-result",
)

NONDESCRIPTOR_WITH_VALUES = _variant(
    variant_id="nondescriptor-with-values",
    rocq_kind="NondescriptorWithValues",
    installation="inline-values+shared-keys-version+nondescriptor",
    execution="cached-nondescriptor-with-inline-values",
    predicates=(None, "FT_ATOMIC_LOAD_UINT8", None),
    semantic_kinds=(
        "type-version-match", "inline-values-valid", "dict-keys-version-match",
    ),
    outputs=1,
    features=(
        "new-stackrefs", "close-input", "load-attr-non-method-oparg",
        "load-attr-descriptor-present", "load-attr-cached-descriptor-result",
    ),
    part_protocol="inline-values+keys-version+nondescriptor-result",
)

METHOD_WITH_VALUES_TYPE_VERSION_ONLY = _variant(
    variant_id="method-with-values-type-version-only",
    rocq_kind="MethodWithValuesTypeVersionOnly",
    installation=(
        "inline-values+shared-keys-owner-type-version+method-descriptor"
    ),
    execution=(
        "cached-method-self+descriptor-with-inline-values-type-version-only"
    ),
    predicates=(None, "FT_ATOMIC_LOAD_UINT8"),
    semantic_kinds=("type-version-match", "inline-values-valid"),
    outputs=2,
    features=METHOD_WITH_VALUES.action_features,
    part_protocol="type-version+inline-values+skipped-union+method-self-result",
    stability=(
        "recursive-type-version+shared-keys-owner-invalidation+"
        "borrowed-descriptor-lifetime+profile-layout"
    ),
)

NONDESCRIPTOR_WITH_VALUES_TYPE_VERSION_ONLY = _variant(
    variant_id="nondescriptor-with-values-type-version-only",
    rocq_kind="NondescriptorWithValuesTypeVersionOnly",
    installation=(
        "inline-values+shared-keys-owner-type-version+nondescriptor"
    ),
    execution=(
        "cached-nondescriptor-with-inline-values-type-version-only"
    ),
    predicates=(None, "FT_ATOMIC_LOAD_UINT8"),
    semantic_kinds=("type-version-match", "inline-values-valid"),
    outputs=1,
    features=NONDESCRIPTOR_WITH_VALUES.action_features,
    part_protocol=(
        "type-version+inline-values+skipped-union+nondescriptor-result"
    ),
    stability=(
        "recursive-type-version+shared-keys-owner-invalidation+"
        "borrowed-descriptor-lifetime+profile-layout"
    ),
)

METHOD_NO_DICT = _variant(
    variant_id="method-no-dict",
    rocq_kind="MethodNoDict",
    installation="zero-dict-offset+method-descriptor",
    execution="cached-method-self+descriptor-without-instance-dict",
    predicates=(None,),
    semantic_kinds=("type-version-match",),
    outputs=2,
    features=(
        "new-stackrefs", "load-attr-owner-borrow",
        "load-attr-descriptor-present", "load-attr-method-descriptor",
        "load-attr-method-oparg", "load-attr-zero-dict-offset",
        "load-attr-cached-descriptor-result", "load-attr-return-self",
    ),
    part_protocol="type-version+skipped-union+method-self-result",
)

NONDESCRIPTOR_NO_DICT = _variant(
    variant_id="nondescriptor-no-dict",
    rocq_kind="NondescriptorNoDict",
    installation="zero-dict-offset+nondescriptor",
    execution="cached-nondescriptor-without-instance-dict",
    predicates=(None,),
    semantic_kinds=("type-version-match",),
    outputs=1,
    features=(
        "new-stackrefs", "close-input", "load-attr-owner-borrow",
        "load-attr-non-method-oparg", "load-attr-descriptor-present",
        "load-attr-zero-dict-offset", "load-attr-cached-descriptor-result",
    ),
    part_protocol="type-version+skipped-union+nondescriptor-result",
)

METHOD_LAZY_DICT = _variant(
    variant_id="method-lazy-dict",
    rocq_kind="MethodLazyDict",
    installation="positive-dict-offset+absent-dict+method-descriptor",
    execution="cached-method-self+descriptor-with-lazy-dict-absence",
    predicates=(None, None),
    semantic_kinds=("type-version-match", "lazy-dict-absent"),
    outputs=2,
    features=METHOD_WITH_VALUES.action_features,
    part_protocol="type-version+dict-offset-absence+method-self-result",
)


def _tier1_deopt_variant(
    variant: LoadAttrMethodVariantSpec,
) -> LoadAttrMethodVariantSpec:
    guard_count = len(variant.guard_exit_kinds)
    exits = ("EXIT_IF",) + ("DEOPT_IF",) * (guard_count - 1)
    return replace(
        variant,
        variant_id=f"{variant.variant_id}-tier1-deopt",
        execution_protocol=(
            f"{variant.execution_protocol}+tier1-no-record-secondary-deopt"
        ),
        guard_exit_kinds=exits,
        part_protocol=f"{variant.part_protocol}+tier1-no-record",
        exit_protocol=tuple(
            ("guard", exit_kind, "specialization_guard")
            for exit_kind in exits
        ),
    )


TIER1_DEOPT_VARIANTS = tuple(
    _tier1_deopt_variant(variant)
    for variant in (
        METHOD_WITH_VALUES,
        NONDESCRIPTOR_WITH_VALUES,
        METHOD_WITH_VALUES_TYPE_VERSION_ONLY,
        NONDESCRIPTOR_WITH_VALUES_TYPE_VERSION_ONLY,
        METHOD_NO_DICT,
        NONDESCRIPTOR_NO_DICT,
        METHOD_LAZY_DICT,
    )
)

EXPECTED_PARTS.update(
    {
        f"{variant_id}-tier1-deopt": _without_tier2_record(parts)
        for variant_id, parts in tuple(EXPECTED_PARTS.items())
    }
)


LOAD_ATTR_METHOD_DESCRIPTOR = TemplateSpec(
    schema_version=TEMPLATE_SCHEMA_VERSION,
    template_id="load-attr.method-descriptor-cache.v1",
    family="LOAD_ATTR",
    value_domain="attribute-lookup-with-descriptor-routing-effects",
    semantic_boundary="cache-version-method-descriptor-routing",
    action_kind="uop",
    guard_predicate="$load-attr-method-cache",
    operations=("attribute-lookup-with-descriptor-routing-effects",),
    helper_by_operation=(),
    required_runtime_effects=(),
    required_action_exit=None,
    proof_backend="load-attr-method-descriptor-cache",
    specificity=190,
    requires_installation_evidence=True,
    load_attr_method_variants=(
        METHOD_WITH_VALUES,
        NONDESCRIPTOR_WITH_VALUES,
        METHOD_WITH_VALUES_TYPE_VERSION_ONLY,
        NONDESCRIPTOR_WITH_VALUES_TYPE_VERSION_ONLY,
        METHOD_NO_DICT,
        NONDESCRIPTOR_NO_DICT,
        METHOD_LAZY_DICT,
        *TIER1_DEOPT_VARIANTS,
    ),
)


LOAD_ATTR_METHOD_TEMPLATES = (LOAD_ATTR_METHOD_DESCRIPTOR,)


def resolve_load_attr_method_variant(
    template: TemplateSpec, rule: NormalizedRule
) -> LoadAttrMethodVariantSpec | None:
    matches = tuple(
        variant
        for variant in template.load_attr_method_variants
        if variant.variant_id == rule.construction_variant_id
    )
    return matches[0] if len(matches) == 1 else None


def match_load_attr_method(
    template: TemplateSpec, rule: NormalizedRule
) -> tuple[bool, str]:
    if rule.family != "LOAD_ATTR" or rule.deopt_target != "LOAD_ATTR":
        return False, "family/deopt target differs from LOAD_ATTR"
    if rule.generic_operation != "attribute-lookup-with-descriptor-routing-effects":
        return False, "descriptor-routing generic observation evidence is missing"
    variant = resolve_load_attr_method_variant(template, rule)
    if variant is None:
        return False, "method LOAD_ATTR construction variant is missing"
    if (
        rule.construction_kind != "cache-version-method-descriptor-routing"
        or rule.construction_installation_invariant
        != variant.installation_invariant
        or rule.construction_producer_consumer_protocol != variant.cache_protocol
        or rule.construction_stability_protocol != variant.stability_protocol
        or rule.construction_execution_protocol != variant.execution_protocol
    ):
        return False, "method LOAD_ATTR construction protocol changed"
    if (
        rule.action.kind != "uop"
        or rule.action.semantic_boundary != "direct-uop"
        or rule.action.semantic_operation is not None
        or rule.action.helper is not None
        or rule.action.input_arity != 1
        or rule.action.output_arity != variant.action_output_arity
        or rule.action.semantic_features != variant.action_features
    ):
        return False, "method LOAD_ATTR cached descriptor action changed"
    if tuple(guard.predicate for guard in rule.guards) != variant.guard_predicates:
        return False, "method LOAD_ATTR guard predicates changed"
    if tuple(guard.semantic_kind for guard in rule.guards) != variant.guard_semantic_kinds:
        return False, "method LOAD_ATTR guard semantics changed"
    if tuple(guard.exit_kind for guard in rule.guards) != variant.guard_exit_kinds:
        return False, "method LOAD_ATTR guard exits changed"
    if tuple(guard.stack_offsets for guard in rule.guards) != variant.guard_offsets:
        return False, "method LOAD_ATTR logical guard offsets changed"
    if tuple(guard.physical_offsets for guard in rule.guards) != tuple(
        tuple(str(offset) for offset in offsets)
        for offsets in variant.guard_offsets
    ):
        return False, "method LOAD_ATTR physical guard offsets changed"
    if rule.parts != EXPECTED_PARTS[variant.variant_id]:
        return False, "method LOAD_ATTR stack/cache part protocol changed"
    if tuple(
        (item.role, item.exit_kind, item.classification) for item in rule.exits
    ) != variant.exit_protocol:
        return False, "method LOAD_ATTR exit protocol changed"
    if rule.runtime_effects:
        return False, "method LOAD_ATTR gained an unmodeled runtime effect"
    return True, "matched"
