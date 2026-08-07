from __future__ import annotations

from ..normalize import NormalizedPart, NormalizedRule, NormalizedSlot
from ..schema import StoreAttrVariantSpec, TEMPLATE_SCHEMA_VERSION, TemplateSpec


def _slot(*, peek: bool = False) -> NormalizedSlot:
    return NormalizedSlot(size="", peek=peek, used=True)


_SKIP_ONE = NormalizedPart("skip", "inline-cache-skip", (), (), (), (), 1)
_RECORD = NormalizedPart(
    "uop", "auxiliary", ("tier2",),
    (_slot(peek=True),), (_slot(peek=True),), (), None,
)
_GUARD_NO_CACHE = NormalizedPart(
    "uop", "guard:0", (),
    (_slot(peek=True),), (_slot(peek=True),), (), None,
)
_GUARD_VERSION = NormalizedPart(
    "uop", "guard:0", (),
    (_slot(peek=True),), (_slot(peek=True),), (2,), None,
)
_ACTION = NormalizedPart(
    "uop", "action", (),
    (_slot(), _slot()), (_slot(),), (1,), None,
)
_POP = NormalizedPart(
    "uop", "cleanup-pop", (), (_slot(),), (), (), None,
)


EXPECTED_PARTS = {
    "object-slot": (_SKIP_ONE, _RECORD, _GUARD_VERSION, _ACTION, _POP),
    "managed-inline": (
        _SKIP_ONE, _RECORD, _GUARD_NO_CACHE, _GUARD_VERSION,
        _GUARD_NO_CACHE, _ACTION, _POP,
    ),
    "materialized-dict-hint": (
        _SKIP_ONE, _RECORD, _GUARD_VERSION, _ACTION, _POP,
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
    exits: tuple[str, ...],
    offsets: tuple[tuple[int, ...], ...],
    features: tuple[str, ...],
    part_protocol: str,
    exit_protocol: tuple[tuple[str, str, str], ...] | None = None,
) -> StoreAttrVariantSpec:
    return StoreAttrVariantSpec(
        variant_id=variant_id,
        rocq_kind=rocq_kind,
        installation_invariant=installation,
        cache_protocol="attr-version+index-writer-reader-join",
        stability_protocol=(
            "recursive-type-version+descriptor-routing+mutation-layout"
        ),
        execution_protocol=execution,
        guard_predicates=predicates,
        guard_semantic_kinds=semantic_kinds,
        guard_exit_kinds=exits,
        guard_offsets=offsets,
        action_features=features,
        part_protocol=part_protocol,
        exit_protocol=(
            tuple(
                ("guard", exit_kind, "specialization_guard")
                for exit_kind in exits
            )
            if exit_protocol is None
            else exit_protocol
        ),
    )


OBJECT_SLOT = _variant(
    variant_id="object-slot",
    rocq_kind="ObjectSlot",
    installation="object-slot-descriptor+type-version+byte-offset",
    execution="locked-raw-slot-pointer-write",
    predicates=(None, "LOCK_OBJECT"),
    semantic_kinds=("type-version-match", "object-lock"),
    exits=("EXIT_IF", "DEOPT_IF"),
    offsets=((0,), (1, 0)),
    features=(
        "object-lock", "object-unlock", "store-attr-owner-result",
        "store-attr-atomic-pointer-write", "store-attr-slot-address",
    ),
    part_protocol="type-version+locked-slot-write+pop",
    exit_protocol=(
        ("guard", "EXIT_IF", "specialization_guard"),
        ("action", "DEOPT_IF", "specialization_guard"),
    ),
)


MANAGED_INLINE = _variant(
    variant_id="managed-inline",
    rocq_kind="ManagedInline",
    installation="absent-descriptor+managed-inline+unmaterialized-dict+offset",
    execution="locked-inline-value-write+insertion-order",
    predicates=("LOCK_OBJECT", None, None),
    semantic_kinds=("object-lock", "type-version-match", "inline-values-valid"),
    exits=("DEOPT_IF", "EXIT_IF", "EXIT_IF"),
    offsets=((0,), (0,), (0,)),
    features=(
        "object-lock", "object-unlock", "store-attr-owner-result",
        "store-attr-atomic-pointer-write", "store-attr-managed-dict-absent",
        "store-attr-inline-insertion-order",
    ),
    part_protocol="owner-lock+type-version+inline-valid+write+pop",
)


MATERIALIZED_DICT_HINT = _variant(
    variant_id="materialized-dict-hint",
    rocq_kind="MaterializedDictHint",
    installation="absent-descriptor+materialized-exact-dict+name-index-hint",
    execution="locked-existing-dict-value-write+modified-notification",
    predicates=(None, None, "LOCK_OBJECT", None, None, None),
    semantic_kinds=(
        "type-version-match", "managed-dict-present", "object-lock",
        "dict-hint-in-bounds", "compound-expression", "compound-expression",
    ),
    exits=("EXIT_IF", "DEOPT_IF", "DEOPT_IF", "DEOPT_IF", "DEOPT_IF", "DEOPT_IF"),
    offsets=((0,), (1, 0), (1, 0), (1, 0), (1, 0), (1, 0)),
    features=(
        "object-lock", "object-unlock", "store-attr-owner-result",
        "store-attr-atomic-pointer-write", "store-attr-dict-notification",
        "store-attr-exact-dict", "store-attr-frame-name",
    ),
    part_protocol="type-version+dict-hint-guards+notification-write+pop",
    exit_protocol=(
        ("guard", "EXIT_IF", "specialization_guard"),
        *(("action", "DEOPT_IF", "specialization_guard"),) * 5,
    ),
)


STORE_ATTR_MUTATION = TemplateSpec(
    schema_version=TEMPLATE_SCHEMA_VERSION,
    template_id="store-attr.versioned-mutation.v1",
    family="STORE_ATTR",
    value_domain="attribute-store-with-descriptor-and-mutation-effects",
    semantic_boundary="cache-version-store-mutation-routing",
    action_kind="uop",
    guard_predicate="$store-attr-versioned-mutation",
    operations=("attribute-store-with-descriptor-and-mutation-effects",),
    helper_by_operation=(),
    required_runtime_effects=(),
    required_action_exit=None,
    proof_backend="store-attr-versioned-mutation",
    specificity=185,
    requires_installation_evidence=True,
    store_attr_variants=(OBJECT_SLOT, MANAGED_INLINE, MATERIALIZED_DICT_HINT),
)


STORE_ATTR_TEMPLATES = (STORE_ATTR_MUTATION,)


def resolve_store_attr_variant(
    template: TemplateSpec, rule: NormalizedRule
) -> StoreAttrVariantSpec | None:
    matches = tuple(
        variant
        for variant in template.store_attr_variants
        if variant.variant_id == rule.construction_variant_id
    )
    return matches[0] if len(matches) == 1 else None


def match_store_attr(
    template: TemplateSpec, rule: NormalizedRule
) -> tuple[bool, str]:
    if rule.family != "STORE_ATTR" or rule.deopt_target != "STORE_ATTR":
        return False, "family/deopt target differs from STORE_ATTR"
    if rule.generic_operation != "attribute-store-with-descriptor-and-mutation-effects":
        return False, "STORE_ATTR generic mutation observation evidence is missing"
    variant = resolve_store_attr_variant(template, rule)
    if variant is None:
        return False, "STORE_ATTR construction variant is missing"
    if (
        rule.construction_kind != "cache-version-store-mutation-routing"
        or rule.construction_installation_invariant
        != variant.installation_invariant
        or rule.construction_producer_consumer_protocol != variant.cache_protocol
        or rule.construction_stability_protocol != variant.stability_protocol
        or rule.construction_execution_protocol != variant.execution_protocol
    ):
        return False, "STORE_ATTR construction/mutation protocol changed"
    if (
        rule.action.kind != "uop"
        or rule.action.semantic_boundary != "direct-uop"
        or rule.action.semantic_operation is not None
        or rule.action.helper is not None
        or rule.action.input_arity != 2
        or rule.action.output_arity != 1
        or rule.action.semantic_features != variant.action_features
    ):
        return False, "STORE_ATTR mutation action changed"
    if tuple(guard.predicate for guard in rule.guards) != variant.guard_predicates:
        return False, "STORE_ATTR guard predicates changed"
    if tuple(guard.semantic_kind for guard in rule.guards) != variant.guard_semantic_kinds:
        return False, "STORE_ATTR guard semantics changed"
    if tuple(guard.exit_kind for guard in rule.guards) != variant.guard_exit_kinds:
        return False, "STORE_ATTR guard exits changed"
    if tuple(guard.stack_offsets for guard in rule.guards) != variant.guard_offsets:
        return False, "STORE_ATTR logical guard offsets changed"
    if tuple(guard.physical_offsets for guard in rule.guards) != tuple(
        tuple(str(offset) for offset in offsets) for offsets in variant.guard_offsets
    ):
        return False, "STORE_ATTR physical guard offsets changed"
    if rule.parts != EXPECTED_PARTS[variant.variant_id]:
        return False, "STORE_ATTR stack/cache part protocol changed"
    if tuple(
        (item.role, item.exit_kind, item.classification) for item in rule.exits
    ) != variant.exit_protocol:
        return False, "STORE_ATTR exit/mutation protocol changed"
    if rule.runtime_effects:
        return False, "STORE_ATTR gained an unmodeled runtime effect"
    return True, "matched"
