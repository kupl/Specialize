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
    installation_invariant="source-certified-native-dict-selector",
    producer_consumer_protocol=(
        "generic-sq-contains+dict-direct-helper-shared-implementation"
    ),
    stability_protocol="runtime-source-certified-native-dict-selector",
    execution_protocol="boolean-xor-oparg+python-exception+certified-cleanup",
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
    installation_invariant="source-certified-native-set-selector",
    producer_consumer_protocol=(
        "generic-sq-contains+set-direct-helper-shared-implementation"
    ),
    stability_protocol="runtime-source-certified-native-set-selector",
    execution_protocol="boolean-xor-oparg+python-exception+certified-cleanup",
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
    required_action_feature = (
        "contains-dict-direct-membership"
        if variant.rocq_kind == "ContainsDict"
        else "contains-set-direct-membership"
    )
    consuming = rule.action.output_arity == 1
    if (
        rule.action.kind != "uop"
        or rule.action.semantic_boundary != "direct-uop"
        or rule.action.semantic_operation is not None
        or rule.action.helper is not None
        or rule.action.input_arity != variant.action_input_arity
        or rule.action.output_arity not in {1, variant.action_output_arity}
        or required_action_feature not in rule.action.semantic_features
        or "contains-result-xor-oparg" not in rule.action.semantic_features
        or "bool-false-constant" not in rule.action.semantic_features
        or "bool-true-constant" not in rule.action.semantic_features
        or (
            consuming
            and "decref-inputs" not in rule.action.resource_features
        )
    ):
        return False, "CONTAINS_OP direct membership action changed"
    if len(rule.guards) != 1:
        return False, "CONTAINS_OP guard predicate changed"
    allowed_guard_semantics = (
        {"exact-dict", "exact-dict-family"}
        if variant.rocq_kind == "ContainsDict"
        else {"exact-set", "exact-set-family"}
    )
    if rule.guards[0].semantic_kind not in allowed_guard_semantics:
        return False, "CONTAINS_OP guard semantics changed"
    if rule.guards[0].exit_kind not in {"EXIT_IF", "DEOPT_IF"}:
        return False, "CONTAINS_OP guard exit changed"
    if rule.guards[0].stack_offsets != (0,):
        return False, "CONTAINS_OP logical offset changed"
    if rule.guards[0].physical_offsets != ("0",):
        return False, "CONTAINS_OP physical offset changed"
    cleanup_count = sum(part.role == "cleanup-pop" for part in rule.parts)
    if (
        tuple(part.role for part in rule.parts[:3])
        != ("guard:0", "inline-cache-skip", "action")
        or len(rule.parts) != 3 + cleanup_count
        or cleanup_count != (0 if consuming else 2)
    ):
        return False, "CONTAINS_OP stack/cleanup protocol changed"
    if tuple(
        (effect.role, effect.primitive, effect.classification)
        for effect in rule.runtime_effects
    ) not in {
        (("action", "ERROR_IF", "python_exception"),),
        (("action", "ERROR_NO_POP", "python_exception"),),
    }:
        return False, "CONTAINS_OP exception effect changed"
    if tuple(
        (exit_condition.role, exit_condition.exit_kind, exit_condition.classification)
        for exit_condition in rule.exits
    ) not in {
        (("guard", "EXIT_IF", "specialization_guard"),),
        (("guard", "DEOPT_IF", "specialization_guard"),),
    }:
        return False, "CONTAINS_OP exit protocol changed"
    return True, "matched"
