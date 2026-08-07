from __future__ import annotations

from ..normalize import NormalizedPart, NormalizedRule, NormalizedSlot
from ..schema import (
    ContainsOpVariantSpec,
    TEMPLATE_SCHEMA_VERSION,
    TemplateSpec,
)


def _slot(*, peek: bool = False) -> NormalizedSlot:
    return NormalizedSlot("", peek, True)


def _uop(
    role: str,
    inputs: tuple[NormalizedSlot, ...] = (),
    outputs: tuple[NormalizedSlot, ...] = (),
) -> NormalizedPart:
    return NormalizedPart("uop", role, (), inputs, outputs, (), None)


_PEEK = (_slot(peek=True),)
_TWO = (_slot(), _slot())
_THREE = (_slot(), _slot(), _slot())
_PARTS = (
    _uop("guard:0", _PEEK, _PEEK),
    NormalizedPart("skip", "inline-cache-skip", (), (), (), (), 1),
    _uop("action", _TWO, _THREE),
    _uop("cleanup-pop", (_slot(),), ()),
    _uop("cleanup-pop", (_slot(),), ()),
)


CONTAINS_DICT = ContainsOpVariantSpec(
    variant_id="exact-dict-family-direct-membership",
    rocq_kind="ContainsDict",
    construction_kind="contains-op-construction",
    installation_invariant="exact-dict-or-frozendict-selector",
    producer_consumer_protocol=(
        "generic-sq-contains+dict-direct-helper-shared-implementation"
    ),
    stability_protocol="runtime-exact-dict-family",
    execution_protocol="boolean-xor-oparg+python-exception+inputs-dead",
    guard_predicates=("PyAnyDict_CheckExact",),
    guard_conditions=(None,),
    guard_semantic_kinds=("exact-dict-family",),
    guard_exit_kinds=("EXIT_IF",),
    guard_offsets=((0,),),
    guard_physical_offsets=(("0",),),
    action_input_arity=2,
    action_output_arity=3,
    action_features=(
        "bool-false-constant",
        "bool-true-constant",
        "contains-result-xor-oparg",
        "contains-inputs-dead",
        "contains-dict-direct-membership",
    ),
    runtime_effects=(("action", "ERROR_NO_POP", "python_exception"),),
    part_protocol="exact-family-guard+cache-skip+membership+two-pop",
    exit_protocol=(("guard", "EXIT_IF", "specialization_guard"),),
)


CONTAINS_SET = ContainsOpVariantSpec(
    variant_id="exact-set-family-direct-membership",
    rocq_kind="ContainsSet",
    construction_kind="contains-op-construction",
    installation_invariant="dict-selector-false+exact-set-or-frozenset-selector",
    producer_consumer_protocol=(
        "generic-sq-contains+set-direct-helper-shared-implementation"
    ),
    stability_protocol="runtime-exact-set-family",
    execution_protocol="boolean-xor-oparg+python-exception+inputs-dead",
    guard_predicates=("PyAnySet_CheckExact",),
    guard_conditions=(None,),
    guard_semantic_kinds=("exact-set-family",),
    guard_exit_kinds=("EXIT_IF",),
    guard_offsets=((0,),),
    guard_physical_offsets=(("0",),),
    action_input_arity=2,
    action_output_arity=3,
    action_features=(
        "bool-false-constant",
        "bool-true-constant",
        "contains-result-xor-oparg",
        "contains-inputs-dead",
        "contains-set-direct-membership",
    ),
    runtime_effects=(("action", "ERROR_NO_POP", "python_exception"),),
    part_protocol="exact-family-guard+cache-skip+membership+two-pop",
    exit_protocol=(("guard", "EXIT_IF", "specialization_guard"),),
)


EXACT_CONTAINER_CONTAINS = TemplateSpec(
    schema_version=TEMPLATE_SCHEMA_VERSION,
    template_id="membership.exact-container-direct.v1",
    family="CONTAINS_OP",
    value_domain="membership-result+python-exception",
    semantic_boundary="direct-uop",
    action_kind="uop",
    guard_predicate="$exact-container-family",
    operations=("membership-with-protocol-effects",),
    helper_by_operation=(),
    required_runtime_effects=(("ERROR_NO_POP", "python_exception"),),
    required_action_exit=None,
    proof_backend="contains-op-exact-container",
    specificity=220,
    requires_installation_evidence=True,
    contains_op_variants=(CONTAINS_DICT, CONTAINS_SET),
)


CONTAINS_OP_TEMPLATES = (EXACT_CONTAINER_CONTAINS,)


def resolve_contains_op_variant(
    template: TemplateSpec, rule: NormalizedRule
) -> ContainsOpVariantSpec | None:
    matches = tuple(
        variant
        for variant in template.contains_op_variants
        if variant.variant_id == rule.construction_variant_id
    )
    return matches[0] if len(matches) == 1 else None


def match_contains_op(
    template: TemplateSpec, rule: NormalizedRule
) -> tuple[bool, str]:
    if rule.family != "CONTAINS_OP" or rule.deopt_target != "CONTAINS_OP":
        return False, "family/deopt target differs from CONTAINS_OP"
    if rule.generic_operation not in template.operations:
        return False, "generic membership evidence is missing"
    variant = resolve_contains_op_variant(template, rule)
    if variant is None:
        return False, "CONTAINS_OP construction variant is missing"
    if (
        rule.construction_kind != variant.construction_kind
        or rule.construction_installation_invariant
        != variant.installation_invariant
        or rule.construction_producer_consumer_protocol
        != variant.producer_consumer_protocol
        or rule.construction_stability_protocol != variant.stability_protocol
        or rule.construction_execution_protocol != variant.execution_protocol
    ):
        return False, "CONTAINS_OP construction protocol changed"
    if (
        rule.action.kind != "uop"
        or rule.action.semantic_boundary != "direct-uop"
        or rule.action.semantic_operation is not None
        or rule.action.helper is not None
        or rule.action.input_arity != variant.action_input_arity
        or rule.action.output_arity != variant.action_output_arity
        or rule.action.semantic_features != variant.action_features
    ):
        return False, "CONTAINS_OP direct membership action changed"
    if tuple(g.predicate for g in rule.guards) != variant.guard_predicates:
        return False, "CONTAINS_OP guard predicate changed"
    if tuple(g.condition for g in rule.guards) != variant.guard_conditions:
        return False, "CONTAINS_OP guard condition changed"
    if tuple(g.semantic_kind for g in rule.guards) != variant.guard_semantic_kinds:
        return False, "CONTAINS_OP guard semantics changed"
    if tuple(g.exit_kind for g in rule.guards) != variant.guard_exit_kinds:
        return False, "CONTAINS_OP guard exit changed"
    if tuple(g.stack_offsets for g in rule.guards) != variant.guard_offsets:
        return False, "CONTAINS_OP logical offset changed"
    if tuple(g.physical_offsets for g in rule.guards) != variant.guard_physical_offsets:
        return False, "CONTAINS_OP physical offset changed"
    if rule.parts != _PARTS:
        return False, "CONTAINS_OP stack/cleanup protocol changed"
    if tuple(
        (effect.role, effect.primitive, effect.classification)
        for effect in rule.runtime_effects
    ) != variant.runtime_effects:
        return False, "CONTAINS_OP exception effect changed"
    if tuple(
        (exit_condition.role, exit_condition.exit_kind, exit_condition.classification)
        for exit_condition in rule.exits
    ) != variant.exit_protocol:
        return False, "CONTAINS_OP exit protocol changed"
    return True, "matched"
