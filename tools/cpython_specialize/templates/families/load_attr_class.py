from __future__ import annotations

from ..normalize import NormalizedPart, NormalizedRule, NormalizedSlot
from ..schema import (
    LoadAttrClassVariantSpec,
    TEMPLATE_SCHEMA_VERSION,
    TemplateSpec,
)


def _slot(*, peek: bool = False, size: str = "") -> NormalizedSlot:
    return NormalizedSlot(size=size, peek=peek, used=True)


_SKIP_ONE = NormalizedPart("skip", "inline-cache-skip", (), (), (), (), 1)
_SKIP_TWO = NormalizedPart("skip", "inline-cache-skip", (), (), (), (), 2)
_RECORD = NormalizedPart(
    "uop", "auxiliary", ("tier2",),
    (_slot(peek=True),), (_slot(peek=True),), (), None,
)
_VERSION_GUARD = NormalizedPart(
    "uop", "guard:0", (),
    (_slot(peek=True),), (_slot(peek=True),), (2,), None,
)
_CLASS_GUARD = _VERSION_GUARD
_CACHED_ACTION = NormalizedPart(
    "uop", "action", (), (_slot(),), (_slot(),), (4,), None,
)
_CACHED_MACRO_PART = NormalizedPart(
    "uop", "auxiliary", (), (_slot(),), (_slot(),), (4,), None,
)
_PUSH_NULL = NormalizedPart(
    "uop", "auxiliary", (), (), (_slot(size="oparg & 1"),), (), None,
)


EXPECTED_PARTS = {
    "class-check+class-version+cached-descriptor+null-protocol": (
        _SKIP_ONE, _RECORD, _CLASS_GUARD, _SKIP_TWO,
        _CACHED_ACTION, _PUSH_NULL,
    ),
    "metaclass-version+class-check+class-version+cached-descriptor+null-protocol": (
        _SKIP_ONE, _RECORD, _VERSION_GUARD, _CLASS_GUARD,
        _CACHED_MACRO_PART, _PUSH_NULL,
    ),
    "class-check+class-version+cached-descriptor+null-protocol+tier1-no-record": (
        _SKIP_ONE, _CLASS_GUARD, _SKIP_TWO,
        _CACHED_ACTION, _PUSH_NULL,
    ),
    "class-first+metaclass-version+cached-descriptor+null-protocol+tier1-no-record": (
        _SKIP_ONE, _CLASS_GUARD, _VERSION_GUARD,
        _CACHED_MACRO_PART, _PUSH_NULL,
    ),
}


def _variant(
    *,
    variant_id: str,
    rocq_kind: str,
    installation: str,
    execution: str,
    predicates: tuple[str | None, ...],
    semantic_kinds: tuple[str, ...],
    action_kind: str,
    action_boundary: str,
    action_features: tuple[str, ...],
    part_protocol: str,
    cache_protocol: str = (
        "class-or-metaclass-version+class-version+descriptor-pointer"
    ),
) -> LoadAttrClassVariantSpec:
    guards = len(predicates)
    return LoadAttrClassVariantSpec(
        variant_id=variant_id,
        rocq_kind=rocq_kind,
        installation_invariant=installation,
        cache_protocol=cache_protocol,
        stability_protocol=(
            "recursive-class+metaclass-type-version+borrowed-descriptor-lifetime"
        ),
        execution_protocol=execution,
        guard_predicates=predicates,
        guard_semantic_kinds=semantic_kinds,
        guard_exit_kinds=("EXIT_IF",) * guards,
        guard_offsets=((0,),) * guards,
        action_kind=action_kind,
        action_boundary=action_boundary,
        action_features=action_features,
        part_protocol=part_protocol,
        exit_protocol=(
            ("guard", "EXIT_IF", "specialization_guard"),
        ) * guards,
    )


IMMUTABLE_METACLASS = _variant(
    variant_id="immutable-metaclass",
    rocq_kind="ClassImmutableMetaclass",
    installation="immutable-metaclass+class-version+class-descriptor",
    execution="exact-class+class-version+cached-descriptor",
    predicates=("PyType_Check", None),
    semantic_kinds=("compound-expression", "type-version-match"),
    action_kind="uop",
    action_boundary="direct-uop",
    action_features=(
        "new-stackrefs", "decref-inputs", "load-attr-descriptor-present",
        "load-attr-cached-descriptor-result",
    ),
    part_protocol="class-check+class-version+cached-descriptor+null-protocol",
)


VERSIONED_METACLASS = _variant(
    variant_id="versioned-metaclass",
    rocq_kind="ClassWithMetaclassCheck",
    installation="metaclass-version+class-version+class-descriptor",
    execution="metaclass-version+exact-class+class-version+cached-descriptor",
    predicates=(None, "PyType_Check", None),
    semantic_kinds=(
        "type-version-match", "compound-expression", "type-version-match",
    ),
    action_kind="macro",
    action_boundary="expanded-macro",
    action_features=(
        "new-stackrefs", "decref-inputs", "load-attr-owner-borrow",
        "load-attr-descriptor-present", "load-attr-cached-descriptor-result",
    ),
    part_protocol=(
        "metaclass-version+class-check+class-version+cached-descriptor+null-protocol"
    ),
)


IMMUTABLE_METACLASS_TIER1_NO_RECORD = _variant(
    variant_id="immutable-metaclass",
    rocq_kind="ClassImmutableMetaclass",
    installation="immutable-metaclass+class-version+class-descriptor",
    execution="exact-class+class-version+cached-descriptor",
    predicates=("PyType_Check", None),
    semantic_kinds=("compound-expression", "type-version-match"),
    action_kind="uop",
    action_boundary="direct-uop",
    action_features=(
        "new-stackrefs", "decref-inputs", "load-attr-descriptor-present",
        "load-attr-cached-descriptor-result",
    ),
    part_protocol=(
        "class-check+class-version+cached-descriptor+null-protocol+"
        "tier1-no-record"
    ),
)


VERSIONED_METACLASS_CLASS_FIRST_TIER1_NO_RECORD = _variant(
    variant_id="versioned-metaclass-class-first",
    rocq_kind="ClassWithMetaclassCheck",
    installation="class-version+metaclass-version+class-descriptor",
    execution="exact-class+class-version+metaclass-version+cached-descriptor",
    predicates=("PyType_Check", None, None),
    semantic_kinds=(
        "compound-expression", "type-version-match", "type-version-match",
    ),
    action_kind="macro",
    action_boundary="expanded-macro",
    action_features=(
        "new-stackrefs", "decref-inputs", "load-attr-owner-borrow",
        "load-attr-descriptor-present", "load-attr-cached-descriptor-result",
    ),
    part_protocol=(
        "class-first+metaclass-version+cached-descriptor+null-protocol+"
        "tier1-no-record"
    ),
    cache_protocol=(
        "class-version@type-version+metaclass-version@keys-version+"
        "descriptor-pointer"
    ),
)


LOAD_ATTR_CLASS_DESCRIPTOR = TemplateSpec(
    schema_version=TEMPLATE_SCHEMA_VERSION,
    template_id="load-attr.class-descriptor-cache.v1",
    family="LOAD_ATTR",
    value_domain="class-attribute-lookup-with-metaclass-effects",
    semantic_boundary="cache-version-class-descriptor-routing",
    action_kind="hybrid",
    guard_predicate="$load-attr-class-cache",
    operations=("class-attribute-lookup-with-metaclass-effects",),
    helper_by_operation=(),
    required_runtime_effects=(),
    required_action_exit=None,
    proof_backend="load-attr-class-descriptor-cache",
    specificity=195,
    requires_installation_evidence=True,
    load_attr_class_variants=(IMMUTABLE_METACLASS, VERSIONED_METACLASS),
)


LOAD_ATTR_CLASS_DESCRIPTOR_TIER1_NO_RECORD = TemplateSpec(
    schema_version=TEMPLATE_SCHEMA_VERSION,
    template_id="load-attr.class-descriptor-cache-tier1-no-record.v1",
    family="LOAD_ATTR",
    value_domain="class-attribute-lookup-with-metaclass-effects",
    semantic_boundary="cache-version-class-descriptor-routing",
    action_kind="hybrid",
    guard_predicate="$load-attr-class-cache",
    operations=("class-attribute-lookup-with-metaclass-effects",),
    helper_by_operation=(),
    required_runtime_effects=(),
    required_action_exit=None,
    proof_backend="load-attr-class-descriptor-cache",
    specificity=195,
    requires_installation_evidence=True,
    load_attr_class_variants=(IMMUTABLE_METACLASS_TIER1_NO_RECORD,),
)


LOAD_ATTR_CLASS_DESCRIPTOR_TIER1_CLASS_FIRST = TemplateSpec(
    schema_version=TEMPLATE_SCHEMA_VERSION,
    template_id="load-attr.class-descriptor-cache-tier1-class-first.v1",
    family="LOAD_ATTR",
    value_domain="class-attribute-lookup-with-metaclass-effects",
    semantic_boundary="cache-version-class-descriptor-routing",
    action_kind="hybrid",
    guard_predicate="$load-attr-class-cache",
    operations=("class-attribute-lookup-with-metaclass-effects",),
    helper_by_operation=(),
    required_runtime_effects=(),
    required_action_exit=None,
    proof_backend="load-attr-class-descriptor-cache",
    specificity=195,
    requires_installation_evidence=True,
    load_attr_class_variants=(VERSIONED_METACLASS_CLASS_FIRST_TIER1_NO_RECORD,),
)


LOAD_ATTR_CLASS_TEMPLATES = (
    LOAD_ATTR_CLASS_DESCRIPTOR,
    LOAD_ATTR_CLASS_DESCRIPTOR_TIER1_NO_RECORD,
    LOAD_ATTR_CLASS_DESCRIPTOR_TIER1_CLASS_FIRST,
)


def resolve_load_attr_class_variant(
    template: TemplateSpec, rule: NormalizedRule
) -> LoadAttrClassVariantSpec | None:
    matches = tuple(
        variant
        for variant in template.load_attr_class_variants
        if variant.variant_id == rule.construction_variant_id
    )
    return matches[0] if len(matches) == 1 else None


def match_load_attr_class(
    template: TemplateSpec, rule: NormalizedRule
) -> tuple[bool, str]:
    if rule.family != "LOAD_ATTR" or rule.deopt_target != "LOAD_ATTR":
        return False, "family/deopt target differs from LOAD_ATTR"
    if rule.generic_operation != "class-attribute-lookup-with-metaclass-effects":
        return False, "class attribute generic observation evidence is missing"
    variant = resolve_load_attr_class_variant(template, rule)
    if variant is None:
        return False, "class LOAD_ATTR construction variant is missing"
    if (
        rule.construction_kind != "cache-version-class-descriptor-routing"
        or rule.construction_installation_invariant
        != variant.installation_invariant
        or rule.construction_producer_consumer_protocol != variant.cache_protocol
        or rule.construction_stability_protocol != variant.stability_protocol
        or rule.construction_execution_protocol != variant.execution_protocol
    ):
        return False, "class LOAD_ATTR construction protocol changed"
    if (
        rule.action.kind != variant.action_kind
        or rule.action.semantic_boundary != variant.action_boundary
        or rule.action.semantic_operation is not None
        or rule.action.helper is not None
        or rule.action.input_arity != 1
        or rule.action.output_arity != 1
        or rule.action.semantic_features != variant.action_features
    ):
        return False, "class LOAD_ATTR cached descriptor action changed"
    if tuple(guard.predicate for guard in rule.guards) != variant.guard_predicates:
        return False, "class LOAD_ATTR guard predicates changed"
    if tuple(guard.semantic_kind for guard in rule.guards) != variant.guard_semantic_kinds:
        return False, "class LOAD_ATTR guard semantics changed"
    if tuple(guard.exit_kind for guard in rule.guards) != variant.guard_exit_kinds:
        return False, "class LOAD_ATTR guard exits changed"
    if tuple(guard.stack_offsets for guard in rule.guards) != variant.guard_offsets:
        return False, "class LOAD_ATTR logical guard offsets changed"
    if tuple(guard.physical_offsets for guard in rule.guards) != tuple(
        tuple(str(offset) for offset in offsets)
        for offsets in variant.guard_offsets
    ):
        return False, "class LOAD_ATTR physical guard offsets changed"
    if rule.parts != EXPECTED_PARTS[variant.part_protocol]:
        return False, "class LOAD_ATTR stack/cache part protocol changed"
    if tuple(
        (item.role, item.exit_kind, item.classification) for item in rule.exits
    ) != variant.exit_protocol:
        return False, "class LOAD_ATTR exit protocol changed"
    if rule.runtime_effects:
        return False, "class LOAD_ATTR gained an unmodeled runtime effect"
    return True, "matched"
