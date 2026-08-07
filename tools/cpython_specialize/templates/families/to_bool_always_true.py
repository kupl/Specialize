from __future__ import annotations

from ..normalize import NormalizedPart, NormalizedRule, NormalizedSlot
from ..schema import AlwaysTrueVariantSpec, TEMPLATE_SCHEMA_VERSION, TemplateSpec


def _slot(*, peek: bool = False) -> NormalizedSlot:
    return NormalizedSlot("", peek, True)


def _uop(
    role: str,
    inputs: tuple[NormalizedSlot, ...] = (),
    outputs: tuple[NormalizedSlot, ...] = (),
    caches: tuple[int, ...] = (),
    annotations: tuple[str, ...] = (),
) -> NormalizedPart:
    return NormalizedPart("uop", role, annotations, inputs, outputs, caches, None)


_PEEK_ONE = (_slot(peek=True),)
_ONE = (_slot(),)
_TWO = (_slot(), _slot())
_EXPANDED_PARTS = (
    NormalizedPart("skip", "inline-cache-skip", (), (), (), (), 1),
    _uop("auxiliary", _PEEK_ONE, _PEEK_ONE, annotations=("tier2",)),
    _uop("guard:0", _PEEK_ONE, _PEEK_ONE, (2,)),
    _uop("auxiliary", _ONE, _TWO),
    _uop("cleanup-pop", _ONE),
)

_COMPACT_CONSUMING_PARTS = (
    NormalizedPart("skip", "inline-cache-skip", (), (), (), (), 1),
    _uop("guard:0", _PEEK_ONE, _PEEK_ONE, (2,)),
    _uop("auxiliary", _ONE, _ONE),
)


ALWAYS_TRUE = AlwaysTrueVariantSpec(
    variant_id="validated-heap-type-always-true",
    rocq_kind="AlwaysTrueTypeVersion",
    construction_kind="to-bool-always-true-construction",
    installation_invariant="heap-type+truth-slots-absent+validated-nonzero-version",
    producer_consumer_protocol="type-version-write+cache-version/2-read",
    stability_protocol="recursive-type-version-invalidation",
    execution_protocol="version-guard+true-replacement+input-close",
    generic_operation="truthiness-with-user-code-effects",
    guard_conditions=(
        "FT_ATOMIC_LOAD_UINT_RELAXED ( tp -> tp_version_tag ) != type_version",
    ),
    guard_semantic_kinds=("type-version-match",),
    guard_exit_kinds=("EXIT_IF",),
    guard_offsets=((0,),),
    guard_physical_offsets=(("0",),),
    action_input_arity=1,
    action_output_arity=0,
    action_features=("bool-true-constant",),
    runtime_effects=(),
    part_protocol="cache-skip+type-record+version-guard+true-replace+input-pop",
    exit_protocol=(("guard", "EXIT_IF", "specialization_guard"),),
)


ALWAYS_TRUE_COMPACT_CONSUMING = AlwaysTrueVariantSpec(
    variant_id="validated-heap-type-always-true-compact-consuming",
    rocq_kind="AlwaysTrueTypeVersion",
    construction_kind="to-bool-always-true-construction",
    installation_invariant="heap-type+truth-slots-absent+validated-nonzero-version",
    producer_consumer_protocol="type-version-write+cache-version/2-read",
    stability_protocol="recursive-type-version-invalidation",
    execution_protocol="version-guard+consuming-true-replacement",
    generic_operation="truthiness-with-user-code-effects",
    guard_conditions=(
        "FT_ATOMIC_LOAD_UINT_RELAXED ( tp -> tp_version_tag ) != type_version",
    ),
    guard_semantic_kinds=("type-version-match",),
    guard_exit_kinds=("EXIT_IF",),
    guard_offsets=((0,),),
    guard_physical_offsets=(("0",),),
    action_input_arity=1,
    action_output_arity=1,
    action_features=("bool-true-constant", "close-input"),
    runtime_effects=(),
    part_protocol="cache-skip+version-guard+consuming-true-replace",
    exit_protocol=(("guard", "EXIT_IF", "specialization_guard"),),
)


TO_BOOL_ALWAYS_TRUE = TemplateSpec(
    schema_version=TEMPLATE_SCHEMA_VERSION,
    template_id="truthiness.type-version-always-true.v1",
    family="TO_BOOL",
    value_domain="validated-heap-type",
    semantic_boundary="expanded-macro",
    action_kind="macro",
    guard_predicate="$type-version-match",
    operations=("truthiness-with-user-code-effects",),
    helper_by_operation=(),
    required_runtime_effects=(),
    required_action_exit=None,
    proof_backend="truthiness-type-version-always-true",
    specificity=240,
    required_action_features=("bool-true-constant",),
    requires_installation_evidence=True,
    always_true_variants=(ALWAYS_TRUE, ALWAYS_TRUE_COMPACT_CONSUMING),
)


TO_BOOL_ALWAYS_TRUE_TEMPLATES = (TO_BOOL_ALWAYS_TRUE,)


def resolve_always_true_variant(
    template: TemplateSpec, rule: NormalizedRule
) -> AlwaysTrueVariantSpec | None:
    matches = tuple(
        variant
        for variant in template.always_true_variants
        if variant.variant_id == rule.construction_variant_id
    )
    return matches[0] if len(matches) == 1 else None


def match_always_true(
    template: TemplateSpec, rule: NormalizedRule
) -> tuple[bool, str]:
    if rule.family != "TO_BOOL" or rule.deopt_target != "TO_BOOL":
        return False, "family/deopt target differs from TO_BOOL"
    variant = resolve_always_true_variant(template, rule)
    if variant is None:
        return False, "always-true construction variant is missing"
    if rule.generic_operation != variant.generic_operation:
        return False, "generic truthiness evidence changed"
    if (
        rule.construction_kind != variant.construction_kind
        or rule.construction_installation_invariant != variant.installation_invariant
        or rule.construction_producer_consumer_protocol
        != variant.producer_consumer_protocol
        or rule.construction_stability_protocol != variant.stability_protocol
        or rule.construction_execution_protocol != variant.execution_protocol
    ):
        return False, "always-true construction protocol changed"
    if (
        rule.action.kind != "macro"
        or rule.action.semantic_boundary != "expanded-macro"
        or rule.action.semantic_operation is not None
        or rule.action.helper is not None
        or rule.action.input_arity != variant.action_input_arity
        or rule.action.output_arity != variant.action_output_arity
        or rule.action.semantic_features != variant.action_features
    ):
        return False, "always-true action semantics changed"
    if tuple(guard.condition for guard in rule.guards) != variant.guard_conditions:
        return False, "always-true version guard condition changed"
    if tuple(guard.semantic_kind for guard in rule.guards) != variant.guard_semantic_kinds:
        return False, "always-true guard semantics changed"
    if tuple(guard.exit_kind for guard in rule.guards) != variant.guard_exit_kinds:
        return False, "always-true guard exit changed"
    if tuple(guard.stack_offsets for guard in rule.guards) != variant.guard_offsets:
        return False, "always-true logical guard offset changed"
    if tuple(guard.physical_offsets for guard in rule.guards) != variant.guard_physical_offsets:
        return False, "always-true physical guard offset changed"
    expected_parts = {
        ALWAYS_TRUE.variant_id: _EXPANDED_PARTS,
        ALWAYS_TRUE_COMPACT_CONSUMING.variant_id: _COMPACT_CONSUMING_PARTS,
    }[variant.variant_id]
    if rule.parts != expected_parts:
        return False, "always-true cache/stack protocol changed"
    if tuple(
        (effect.role, effect.primitive, effect.classification)
        for effect in rule.runtime_effects
    ) != variant.runtime_effects:
        return False, "always-true runtime effects changed"
    if tuple(
        (exit_condition.role, exit_condition.exit_kind, exit_condition.classification)
        for exit_condition in rule.exits
    ) != variant.exit_protocol:
        return False, "always-true exit protocol changed"
    return True, "matched"
