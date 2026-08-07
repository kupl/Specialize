from __future__ import annotations

from ..normalize import NormalizedPart, NormalizedRule, NormalizedSlot
from ..schema import LoadAttrVariantSpec, TEMPLATE_SCHEMA_VERSION, TemplateSpec


def _slot(*, peek: bool = False, size: str = "") -> NormalizedSlot:
    return NormalizedSlot(size=size, peek=peek, used=True)


_SKIP_ONE = NormalizedPart("skip", "inline-cache-skip", (), (), (), (), 1)
_TIER2_RECORD = NormalizedPart(
    "uop", "auxiliary", ("tier2",), (_slot(peek=True),),
    (_slot(peek=True),), (), None
)
_TYPE_GUARD = NormalizedPart(
    "uop", "guard:0", (), (_slot(peek=True),), (_slot(peek=True),),
    (2,), None
)
_VALUE_GUARD = NormalizedPart(
    "uop", "guard:0", (), (_slot(peek=True),), (_slot(peek=True),),
    (), None
)
_ACTION_ONE_CACHE = NormalizedPart(
    "uop", "action", (), (_slot(),), (_slot(), _slot()), (1,), None
)
_ACTION_ONE_CACHE_TIER1 = NormalizedPart(
    "uop", "action", (), (_slot(),), (_slot(),), (1,), None
)
_ACTION_MODULE_CACHE = NormalizedPart(
    "uop", "action", (), (_slot(),), (_slot(), _slot()), (2, 1), None
)
_CLEANUP = NormalizedPart("uop", "cleanup-pop", (), (_slot(),), (), (), None)
_SKIP_FIVE = NormalizedPart("skip", "inline-cache-skip", (), (), (), (), 5)
_PUSH_NULL = NormalizedPart(
    "uop", "auxiliary", (), (), (_slot(size="oparg & 1"),), (), None
)


EXPECTED_PARTS = {
    "type-version+inline-valid+byte-offset-read": (
        _SKIP_ONE,
        _TIER2_RECORD,
        _TYPE_GUARD,
        _VALUE_GUARD,
        _ACTION_ONE_CACHE,
        _CLEANUP,
        _SKIP_FIVE,
        _PUSH_NULL,
    ),
    "type-version+slot-byte-offset-read": (
        _SKIP_ONE,
        _TIER2_RECORD,
        _TYPE_GUARD,
        _ACTION_ONE_CACHE,
        _CLEANUP,
        _SKIP_FIVE,
        _PUSH_NULL,
    ),
    "type-version+materialized-dict-hint-read": (
        _SKIP_ONE,
        _TIER2_RECORD,
        _TYPE_GUARD,
        _ACTION_ONE_CACHE,
        _CLEANUP,
        _SKIP_FIVE,
        _PUSH_NULL,
    ),
    "module-getattro+dict-version+entry-index-read": (
        _SKIP_ONE,
        _ACTION_MODULE_CACHE,
        _CLEANUP,
        _SKIP_FIVE,
        _PUSH_NULL,
    ),
    "type-version+inline-valid+byte-offset-read+tier1-owner-close": (
        _SKIP_ONE,
        _TYPE_GUARD,
        _VALUE_GUARD,
        _ACTION_ONE_CACHE_TIER1,
        _SKIP_FIVE,
        _PUSH_NULL,
    ),
    "type-version+materialized-dict-hint-read+tier1-owner-close": (
        _SKIP_ONE,
        _TYPE_GUARD,
        _ACTION_ONE_CACHE_TIER1,
        _SKIP_FIVE,
        _PUSH_NULL,
    ),
    "type-version+slot-byte-offset-read+tier1-owner-close": (
        _SKIP_ONE,
        _TYPE_GUARD,
        _ACTION_ONE_CACHE_TIER1,
        _SKIP_FIVE,
        _PUSH_NULL,
    ),
    "module-getattro+dict-version+entry-index-read+tier1-owner-close": (
        _SKIP_ONE,
        NormalizedPart(
            "uop", "action", (), (_slot(),), (_slot(),), (2, 1), None
        ),
        _SKIP_FIVE,
        _PUSH_NULL,
    ),
}


INLINE_VALUES = LoadAttrVariantSpec(
    variant_id="inline-values",
    rocq_kind="InlineValues",
    installation_invariant="descriptor-routed-inline-values+exact-name-index",
    cache_protocol="type-version+inline-byte-offset",
    stability_protocol="recursive-type-version-invalidation+shared-keys-contract",
    execution_protocol="attribute-lookup-preserving-descriptor-user-code-effects",
    guard_predicates=(None, "FT_ATOMIC_LOAD_UINT8", None),
    guard_semantic_kinds=(
        "type-version-match",
        "inline-values-valid",
        "cached-attribute-present",
    ),
    guard_exit_kinds=("EXIT_IF", "EXIT_IF", "DEOPT_IF"),
    guard_offsets=((0,), (0,), (0,)),
    action_kind="uop",
    action_boundary="direct-uop",
    action_input_arity=1,
    action_output_arity=2,
    action_features=(
        "new-stackrefs",
        "load-attr-owner-borrow",
        "load-attr-inline-byte-offset",
        "load-attr-return-owner",
    ),
    part_protocol="type-version+inline-valid+byte-offset-read",
    exit_protocol=(
        ("guard", "EXIT_IF", "specialization_guard"),
        ("guard", "EXIT_IF", "specialization_guard"),
        ("action", "DEOPT_IF", "specialization_guard"),
        ("action", "DEOPT_IF", "free_threaded_retry"),
    ),
)


OBJECT_SLOT = LoadAttrVariantSpec(
    variant_id="object-slot",
    rocq_kind="ObjectSlot",
    installation_invariant="descriptor-routed-object-slot",
    cache_protocol="type-version+object-byte-offset",
    stability_protocol="recursive-type-version-invalidation+slot-layout-contract",
    execution_protocol="attribute-lookup-preserving-descriptor-user-code-effects",
    guard_predicates=(None, None),
    guard_semantic_kinds=("type-version-match", "cached-attribute-present"),
    guard_exit_kinds=("EXIT_IF", "EXIT_IF"),
    guard_offsets=((0,), (0,)),
    action_kind="uop",
    action_boundary="direct-uop",
    action_input_arity=1,
    action_output_arity=2,
    action_features=(
        "new-stackrefs",
        "load-attr-owner-borrow",
        "load-attr-slot-byte-offset",
        "load-attr-return-owner",
    ),
    part_protocol="type-version+slot-byte-offset-read",
    exit_protocol=(
        ("guard", "EXIT_IF", "specialization_guard"),
        ("action", "EXIT_IF", "specialization_guard"),
        ("action", "EXIT_IF", "free_threaded_retry"),
    ),
)


MATERIALIZED_DICT_HINT = LoadAttrVariantSpec(
    variant_id="materialized-dict-hint",
    rocq_kind="MaterializedDictHint",
    installation_invariant="descriptor-routed-materialized-dict",
    cache_protocol="type-version+dict-entry-hint",
    stability_protocol="recursive-type-version-invalidation+dict-hint-revalidation",
    execution_protocol="attribute-lookup-preserving-descriptor-user-code-effects",
    guard_predicates=(None,) * 6,
    guard_semantic_kinds=(
        "type-version-match",
        "managed-dict-present",
        "dict-hint-in-bounds",
        "unicode-dict-keys",
        "dict-hint-name-match",
        "cached-attribute-present",
    ),
    guard_exit_kinds=("EXIT_IF",) * 6,
    guard_offsets=((0,),) * 6,
    action_kind="uop",
    action_boundary="direct-uop",
    action_input_arity=1,
    action_output_arity=2,
    action_features=(
        "new-stackrefs",
        "load-attr-owner-borrow",
        "load-attr-managed-dict",
        "load-attr-dict-keys",
        "load-attr-frame-name",
        "load-attr-unicode-entry",
        "load-attr-return-owner",
    ),
    part_protocol="type-version+materialized-dict-hint-read",
    exit_protocol=(
        ("guard", "EXIT_IF", "specialization_guard"),
        ("action", "EXIT_IF", "specialization_guard"),
        ("action", "EXIT_IF", "free_threaded_retry"),
        ("action", "EXIT_IF", "specialization_guard"),
        ("action", "EXIT_IF", "specialization_guard"),
        ("action", "EXIT_IF", "specialization_guard"),
        ("action", "EXIT_IF", "specialization_guard"),
        ("action", "EXIT_IF", "free_threaded_retry"),
    ),
)


MODULE_DICT = LoadAttrVariantSpec(
    variant_id="module-dict",
    rocq_kind="ModuleDict",
    installation_invariant="default-module-getattro+unicode-dict-entry",
    cache_protocol="dict-keys-version+entry-index",
    stability_protocol="dict-keys-version-index-contract",
    execution_protocol="attribute-lookup-preserving-descriptor-user-code-effects",
    guard_predicates=(None,) * 3,
    guard_semantic_kinds=(
        "default-module-getattro",
        "dict-keys-version-match",
        "cached-attribute-present",
    ),
    guard_exit_kinds=("EXIT_IF",) * 3,
    guard_offsets=((0,),) * 3,
    action_kind="uop",
    action_boundary="direct-uop",
    action_input_arity=1,
    action_output_arity=2,
    action_features=(
        "new-stackrefs",
        "load-attr-owner-borrow",
        "load-attr-dict-keys",
        "load-attr-unicode-entry",
        "load-attr-module-default-getattro",
        "load-attr-module-dict",
        "load-attr-keys-version",
        "load-attr-return-owner",
    ),
    part_protocol="module-getattro+dict-version+entry-index-read",
    exit_protocol=(
        ("action", "EXIT_IF", "specialization_guard"),
        ("action", "EXIT_IF", "specialization_guard"),
        ("action", "EXIT_IF", "specialization_guard"),
        ("action", "EXIT_IF", "free_threaded_retry"),
    ),
)


# CPython 3.14 closes the owner inside the direct fast uop and uses DEOPT_IF
# for secondary guards.  CPython 3.15 instead returns the owner to an explicit
# POP_TOP and records the TOS for tier 2.  The complete opcode has the same
# observation, but these are deliberately separate exact source protocols.
INLINE_VALUES_TIER1_OWNER_CLOSE = LoadAttrVariantSpec(
    variant_id="inline-values",
    rocq_kind="InlineValues",
    installation_invariant="descriptor-routed-inline-values+exact-name-index",
    cache_protocol="type-version+inline-byte-offset",
    stability_protocol="recursive-type-version-invalidation+shared-keys-contract",
    execution_protocol="attribute-lookup-preserving-descriptor-user-code-effects",
    guard_predicates=(None, "FT_ATOMIC_LOAD_UINT8", None),
    guard_semantic_kinds=(
        "type-version-match",
        "inline-values-valid",
        "cached-attribute-present",
    ),
    guard_exit_kinds=("EXIT_IF", "DEOPT_IF", "DEOPT_IF"),
    guard_offsets=((0,), (0,), (0,)),
    action_kind="uop",
    action_boundary="direct-uop",
    action_input_arity=1,
    action_output_arity=1,
    action_features=(
        "new-stackrefs",
        "close-input",
        "load-attr-owner-borrow",
        "load-attr-inline-byte-offset",
    ),
    part_protocol=(
        "type-version+inline-valid+byte-offset-read+tier1-owner-close"
    ),
    exit_protocol=(
        ("guard", "EXIT_IF", "specialization_guard"),
        ("guard", "DEOPT_IF", "specialization_guard"),
        ("action", "DEOPT_IF", "specialization_guard"),
        ("action", "DEOPT_IF", "free_threaded_retry"),
    ),
)


MATERIALIZED_DICT_HINT_TIER1_OWNER_CLOSE = LoadAttrVariantSpec(
    variant_id="materialized-dict-hint",
    rocq_kind="MaterializedDictHint",
    installation_invariant="descriptor-routed-materialized-dict",
    cache_protocol="type-version+dict-entry-hint",
    stability_protocol="recursive-type-version-invalidation+dict-hint-revalidation",
    execution_protocol="attribute-lookup-preserving-descriptor-user-code-effects",
    guard_predicates=(None,) * 6,
    guard_semantic_kinds=(
        "type-version-match",
        "managed-dict-present",
        "dict-hint-in-bounds",
        "unicode-dict-keys",
        "dict-hint-name-match",
        "cached-attribute-present",
    ),
    guard_exit_kinds=("EXIT_IF",) + ("DEOPT_IF",) * 5,
    guard_offsets=((0,),) * 6,
    action_kind="uop",
    action_boundary="direct-uop",
    action_input_arity=1,
    action_output_arity=1,
    action_features=(
        "new-stackrefs",
        "close-input",
        "load-attr-owner-borrow",
        "load-attr-managed-dict",
        "load-attr-dict-keys",
        "load-attr-frame-name",
        "load-attr-unicode-entry",
    ),
    part_protocol=(
        "type-version+materialized-dict-hint-read+tier1-owner-close"
    ),
    exit_protocol=(
        ("guard", "EXIT_IF", "specialization_guard"),
        ("action", "DEOPT_IF", "specialization_guard"),
        ("action", "DEOPT_IF", "free_threaded_retry"),
        ("action", "DEOPT_IF", "specialization_guard"),
        ("action", "DEOPT_IF", "specialization_guard"),
        ("action", "DEOPT_IF", "specialization_guard"),
        ("action", "DEOPT_IF", "specialization_guard"),
        ("action", "DEOPT_IF", "free_threaded_retry"),
    ),
)


OBJECT_SLOT_TIER1_OWNER_CLOSE = LoadAttrVariantSpec(
    variant_id="object-slot-audit-only",
    rocq_kind="ObjectSlot",
    installation_invariant="descriptor-routed-object-slot+audit-only-layout",
    cache_protocol="type-version+object-byte-offset",
    stability_protocol="recursive-type-version-invalidation+slot-layout-contract",
    execution_protocol="attribute-lookup-preserving-descriptor-user-code-effects",
    guard_predicates=(None, None),
    guard_semantic_kinds=("type-version-match", "cached-attribute-present"),
    guard_exit_kinds=("EXIT_IF", "DEOPT_IF"),
    guard_offsets=((0,), (0,)),
    action_kind="uop",
    action_boundary="direct-uop",
    action_input_arity=1,
    action_output_arity=1,
    action_features=(
        "new-stackrefs",
        "decref-inputs",
        "load-attr-owner-borrow",
        "load-attr-slot-byte-offset",
    ),
    part_protocol="type-version+slot-byte-offset-read+tier1-owner-close",
    exit_protocol=(
        ("guard", "EXIT_IF", "specialization_guard"),
        ("action", "DEOPT_IF", "specialization_guard"),
        ("action", "DEOPT_IF", "free_threaded_retry"),
    ),
)


MODULE_DICT_TIER1_OWNER_CLOSE = LoadAttrVariantSpec(
    variant_id="module-dict-getattr-absence",
    rocq_kind="ModuleDict",
    installation_invariant=(
        "default-module-getattro+module-getattr-absence+unicode-dict-entry"
    ),
    cache_protocol="dict-keys-version+entry-index",
    stability_protocol="dict-keys-version-index-contract",
    execution_protocol="attribute-lookup-preserving-descriptor-user-code-effects",
    guard_predicates=(None,) * 3,
    guard_semantic_kinds=(
        "default-module-getattro",
        "dict-keys-version-match",
        "cached-attribute-present",
    ),
    guard_exit_kinds=("DEOPT_IF",) * 3,
    guard_offsets=((0,),) * 3,
    action_kind="uop",
    action_boundary="direct-uop",
    action_input_arity=1,
    action_output_arity=1,
    action_features=(
        "new-stackrefs",
        "close-input",
        "load-attr-owner-borrow",
        "load-attr-dict-keys",
        "load-attr-unicode-entry",
        "load-attr-module-default-getattro",
        "load-attr-module-dict",
        "load-attr-keys-version",
    ),
    part_protocol=(
        "module-getattro+dict-version+entry-index-read+tier1-owner-close"
    ),
    exit_protocol=(
        ("action", "DEOPT_IF", "specialization_guard"),
        ("action", "DEOPT_IF", "specialization_guard"),
        ("action", "DEOPT_IF", "specialization_guard"),
        ("action", "DEOPT_IF", "free_threaded_retry"),
    ),
)


LOAD_ATTR_VERSIONED_CACHE = TemplateSpec(
    schema_version=TEMPLATE_SCHEMA_VERSION,
    template_id="load-attr.versioned-direct-cache.v1",
    family="LOAD_ATTR",
    value_domain="attribute-lookup-with-user-code-fallback",
    semantic_boundary="cache-version-attribute-lookup",
    action_kind="uop",
    guard_predicate="$load-attr-cache",
    operations=("attribute-lookup-with-descriptor-user-code",),
    helper_by_operation=(),
    required_runtime_effects=(),
    required_action_exit=None,
    proof_backend="load-attr-versioned-cache",
    specificity=180,
    requires_installation_evidence=True,
    load_attr_variants=(
        INLINE_VALUES,
        OBJECT_SLOT,
        MATERIALIZED_DICT_HINT,
        MODULE_DICT,
    ),
)


LOAD_ATTR_VERSIONED_CACHE_TIER1_OWNER_CLOSE = TemplateSpec(
    schema_version=TEMPLATE_SCHEMA_VERSION,
    template_id="load-attr.versioned-direct-cache-tier1-owner-close.v1",
    family="LOAD_ATTR",
    value_domain="attribute-lookup-with-user-code-fallback",
    semantic_boundary="cache-version-attribute-lookup",
    action_kind="uop",
    guard_predicate="$load-attr-cache",
    operations=("attribute-lookup-with-descriptor-user-code",),
    helper_by_operation=(),
    required_runtime_effects=(),
    required_action_exit=None,
    proof_backend="load-attr-versioned-cache",
    specificity=180,
    requires_installation_evidence=True,
    load_attr_variants=(
        INLINE_VALUES_TIER1_OWNER_CLOSE,
        MATERIALIZED_DICT_HINT_TIER1_OWNER_CLOSE,
        OBJECT_SLOT_TIER1_OWNER_CLOSE,
        MODULE_DICT_TIER1_OWNER_CLOSE,
    ),
)


LOAD_ATTR_TEMPLATES = (
    LOAD_ATTR_VERSIONED_CACHE,
    LOAD_ATTR_VERSIONED_CACHE_TIER1_OWNER_CLOSE,
)


def resolve_load_attr_variant(
    template: TemplateSpec, rule: NormalizedRule
) -> LoadAttrVariantSpec | None:
    matches = tuple(
        variant
        for variant in template.load_attr_variants
        if variant.variant_id == rule.construction_variant_id
    )
    return matches[0] if len(matches) == 1 else None


def match_load_attr(
    template: TemplateSpec, rule: NormalizedRule
) -> tuple[bool, str]:
    if rule.family != "LOAD_ATTR" or rule.deopt_target != "LOAD_ATTR":
        return False, "family/deopt target differs from LOAD_ATTR"
    if rule.generic_operation != "attribute-lookup-with-descriptor-user-code":
        return False, "generic attribute lookup evidence is missing"
    variant = resolve_load_attr_variant(template, rule)
    if variant is None:
        return False, "LOAD_ATTR construction variant is missing"
    if (
        rule.construction_kind != "cache-version-attribute-lookup"
        or rule.construction_installation_invariant != variant.installation_invariant
        or rule.construction_producer_consumer_protocol != variant.cache_protocol
        or rule.construction_stability_protocol != variant.stability_protocol
        or rule.construction_execution_protocol != variant.execution_protocol
    ):
        return False, "LOAD_ATTR construction/cache/invalidation protocol changed"
    if (
        rule.action.kind != variant.action_kind
        or rule.action.semantic_boundary != variant.action_boundary
        or rule.action.semantic_operation is not None
        or rule.action.helper is not None
        or rule.action.input_arity != variant.action_input_arity
        or rule.action.output_arity != variant.action_output_arity
        or rule.action.semantic_features != variant.action_features
    ):
        return False, "LOAD_ATTR fast action semantics changed"
    if tuple(guard.predicate for guard in rule.guards) != variant.guard_predicates:
        return False, "LOAD_ATTR guard predicates changed"
    if tuple(guard.semantic_kind for guard in rule.guards) != variant.guard_semantic_kinds:
        return False, "LOAD_ATTR guard semantics changed"
    if tuple(guard.exit_kind for guard in rule.guards) != variant.guard_exit_kinds:
        return False, "LOAD_ATTR guard exit kinds changed"
    if tuple(guard.stack_offsets for guard in rule.guards) != variant.guard_offsets:
        return False, "LOAD_ATTR logical guard stack offsets changed"
    if tuple(guard.physical_offsets for guard in rule.guards) != tuple(
        tuple(str(offset) for offset in offsets) for offsets in variant.guard_offsets
    ):
        return False, "LOAD_ATTR physical guard stack offsets changed"
    if rule.parts != EXPECTED_PARTS[variant.part_protocol]:
        return False, "LOAD_ATTR stack/cache part protocol changed"
    if tuple(
        (item.role, item.exit_kind, item.classification) for item in rule.exits
    ) != variant.exit_protocol:
        return False, "LOAD_ATTR exit protocol changed"
    if rule.runtime_effects:
        return False, "LOAD_ATTR gained a modeled runtime effect"
    return True, "matched"
