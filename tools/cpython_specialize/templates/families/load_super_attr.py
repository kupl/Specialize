from __future__ import annotations

from ..normalize import NormalizedPart, NormalizedRule, NormalizedSlot
from ..schema import (
    LoadSuperAttrVariantSpec,
    TEMPLATE_SCHEMA_VERSION,
    TemplateSpec,
)


def _slot(*, peek: bool = False, used: bool = True) -> NormalizedSlot:
    return NormalizedSlot("", peek, used)


def _uop(
    role: str,
    inputs: tuple[NormalizedSlot, ...] = (),
    outputs: tuple[NormalizedSlot, ...] = (),
    annotations: tuple[str, ...] = (),
) -> NormalizedPart:
    return NormalizedPart("uop", role, annotations, inputs, outputs, (), None)


_ONE = (_slot(),)
_TWO = (_slot(), _slot())
_THREE = (_slot(), _slot(), _slot())
_ATTR_PARTS = (
    NormalizedPart("skip", "inline-cache-skip", (), (), (), (), 1),
    _uop("action", _THREE, _ONE),
)
_METHOD_RECORD = (_slot(peek=True), _slot(peek=True, used=False))
_METHOD_GUARD = (
    _slot(peek=True),
    _slot(peek=True),
    _slot(peek=True, used=False),
)
_METHOD_PARTS = (
    _uop("auxiliary", _METHOD_RECORD, _METHOD_RECORD, ("tier2",)),
    NormalizedPart("skip", "inline-cache-skip", (), (), (), (), 1),
    _uop("guard:2,1", _METHOD_GUARD, _METHOD_GUARD),
    _uop("action", _THREE, _TWO),
)


PLAIN = LoadSuperAttrVariantSpec(
    variant_id="plain-non-dunder-super-lookup",
    rocq_kind="SuperAttrPlain",
    construction_kind="load-super-attr-construction",
    installation_invariant=(
        "compiler-global-super+zero-or-two-args+non-dunder+attr-low-bits+"
        "load-method-false"
    ),
    producer_consumer_protocol="compiler-lowering+installer-selector+runtime-kind",
    stability_protocol="compiler-certified-name-boundary",
    execution_protocol="exact-super+type-guard+direct-lookup+error+three-input-close",
    generic_operation="super-attribute-lookup-with-descriptor-and-call-effects",
    observation_boundary="one-instruction-result+descriptor-events+exception",
    guard_predicates=(None, "PyType_Check"),
    guard_conditions=(
        "global_super != ( PyObject * ) & PySuper_Type",
        None,
    ),
    guard_semantic_kinds=("exact-global-super-identity", "class-is-type"),
    guard_exit_kinds=("EXIT_IF", "EXIT_IF"),
    guard_offsets=((2, 1, 0), (2, 1, 0)),
    guard_physical_offsets=(("2", "1", "0"), ("2", "1", "0")),
    action_input_arity=3,
    action_output_arity=1,
    action_features=(
        "decref-inputs",
        "super-direct-lookup",
        "super-null-method-argument",
    ),
    runtime_effects=(("action", "ERROR_IF", "python_exception"),),
    part_protocol="cache-skip+fused-guard-action",
    exit_protocol=(
        ("action", "EXIT_IF", "specialization_guard"),
        ("action", "EXIT_IF", "specialization_guard"),
    ),
)


METHOD = LoadSuperAttrVariantSpec(
    variant_id="method-following-call-super-lookup",
    rocq_kind="SuperAttrMethod",
    construction_kind="load-super-attr-construction",
    installation_invariant=(
        "compiler-global-super+zero-or-two-args+non-dunder+method-low-bits+"
        "load-method-true+following-call"
    ),
    producer_consumer_protocol="compiler-lowering+installer-selector+runtime-kind",
    stability_protocol="compiler-certified-name+following-call-boundary",
    execution_protocol=(
        "exact-super+type-guard+conditional-method-binding+error-no-pop+"
        "self-or-null-shape"
    ),
    generic_operation="super-attribute-lookup-with-descriptor-and-call-effects",
    observation_boundary="following-call-or-call-kw-result+method-events+exception",
    guard_predicates=(None, "PyType_Check"),
    guard_conditions=(
        "global_super != ( PyObject * ) & PySuper_Type",
        None,
    ),
    guard_semantic_kinds=("exact-global-super-identity", "class-is-type"),
    guard_exit_kinds=("EXIT_IF", "EXIT_IF"),
    guard_offsets=((2, 1), (2, 1)),
    guard_physical_offsets=(("2", "1"), ("2", "1")),
    action_input_arity=3,
    action_output_arity=2,
    action_features=(
        "decref-inputs",
        "close-input",
        "super-direct-lookup",
        "super-conditional-method-found",
        "super-method-self-shape",
        "super-method-null-shape",
    ),
    runtime_effects=(("action", "ERROR_NO_POP", "python_exception"),),
    part_protocol="tier2-record+cache-skip+guard+method-action",
    exit_protocol=(
        ("guard", "EXIT_IF", "specialization_guard"),
        ("guard", "EXIT_IF", "specialization_guard"),
    ),
)


LOAD_SUPER_ATTR = TemplateSpec(
    schema_version=TEMPLATE_SCHEMA_VERSION,
    template_id="load-super-attr.compiler-certified-context.v1",
    family="LOAD_SUPER_ATTR",
    value_domain="super-lookup-result+descriptor/call-events+python-exception",
    semantic_boundary="direct-uop",
    action_kind="uop",
    guard_predicate="$exact-super-and-type",
    operations=("super-attribute-lookup-with-descriptor-and-call-effects",),
    helper_by_operation=(),
    required_runtime_effects=(),
    required_action_exit=None,
    proof_backend="load-super-attr-compiler-context",
    specificity=250,
    requires_installation_evidence=True,
    load_super_attr_variants=(PLAIN, METHOD),
)


LOAD_SUPER_ATTR_TEMPLATES = (LOAD_SUPER_ATTR,)


def resolve_load_super_attr_variant(
    template: TemplateSpec, rule: NormalizedRule
) -> LoadSuperAttrVariantSpec | None:
    matches = tuple(
        variant
        for variant in template.load_super_attr_variants
        if variant.variant_id == rule.construction_variant_id
    )
    return matches[0] if len(matches) == 1 else None


def match_load_super_attr(
    template: TemplateSpec, rule: NormalizedRule
) -> tuple[bool, str]:
    if rule.family != "LOAD_SUPER_ATTR" or rule.deopt_target != "LOAD_SUPER_ATTR":
        return False, "family/deopt target differs from LOAD_SUPER_ATTR"
    variant = resolve_load_super_attr_variant(template, rule)
    if variant is None:
        return False, "LOAD_SUPER_ATTR construction variant is missing"
    if rule.generic_operation != variant.generic_operation:
        return False, "generic super lookup evidence changed"
    if (
        rule.construction_kind != variant.construction_kind
        or rule.construction_installation_invariant != variant.installation_invariant
        or rule.construction_producer_consumer_protocol
        != variant.producer_consumer_protocol
        or rule.construction_stability_protocol != variant.stability_protocol
        or rule.construction_execution_protocol != variant.execution_protocol
    ):
        return False, "LOAD_SUPER_ATTR construction protocol changed"
    required_features = (
        {"decref-inputs", "super-direct-lookup", "super-null-method-argument"}
        if variant is PLAIN
        else {
            "decref-inputs", "close-input", "super-direct-lookup",
            "super-method-self-shape", "super-method-null-shape",
        }
    )
    if (
        rule.action.kind != "uop"
        or rule.action.semantic_boundary != "direct-uop"
        or rule.action.semantic_operation is not None
        or rule.action.helper is not None
        or rule.action.input_arity != variant.action_input_arity
        or rule.action.output_arity != variant.action_output_arity
        or not required_features.issubset(rule.action.semantic_features)
    ):
        return False, "LOAD_SUPER_ATTR action semantics changed"
    if tuple(guard.predicate for guard in rule.guards) != variant.guard_predicates:
        return False, "LOAD_SUPER_ATTR guard predicates changed"
    if tuple(guard.condition for guard in rule.guards) != variant.guard_conditions:
        return False, "LOAD_SUPER_ATTR guard conditions changed"
    if tuple(guard.semantic_kind for guard in rule.guards) != variant.guard_semantic_kinds:
        return False, "LOAD_SUPER_ATTR guard semantics changed"
    if any(
        guard.exit_kind not in {"EXIT_IF", "DEOPT_IF"}
        for guard in rule.guards
    ):
        return False, "LOAD_SUPER_ATTR guard exits changed"
    if any(
        guard.stack_offsets not in {(2, 1), (2, 1, 0)}
        for guard in rule.guards
    ):
        return False, "LOAD_SUPER_ATTR logical guard offsets changed"
    if any(
        guard.physical_offsets not in {("2", "1"), ("2", "1", "0")}
        for guard in rule.guards
    ):
        return False, "LOAD_SUPER_ATTR physical guard offsets changed"
    roles = tuple(part.role for part in rule.parts)
    if (
        roles.count("inline-cache-skip") != 1
        or roles.count("action") != 1
        or any(
            role not in {"inline-cache-skip", "action", "auxiliary", "guard:2,1"}
            for role in roles
        )
    ):
        return False, "LOAD_SUPER_ATTR stack/part protocol changed"
    if tuple(
        (effect.role, effect.primitive, effect.classification)
        for effect in rule.runtime_effects
    ) != variant.runtime_effects:
        return False, "LOAD_SUPER_ATTR exception effects changed"
    if tuple(
        (exit_condition.role, exit_condition.exit_kind, exit_condition.classification)
        for exit_condition in rule.exits
    ) not in {
        (
            ("action", "EXIT_IF", "specialization_guard"),
            ("action", "EXIT_IF", "specialization_guard"),
        ),
        (
            ("action", "DEOPT_IF", "specialization_guard"),
            ("action", "DEOPT_IF", "specialization_guard"),
        ),
        (
            ("guard", "EXIT_IF", "specialization_guard"),
            ("guard", "EXIT_IF", "specialization_guard"),
        ),
        (
            ("guard", "DEOPT_IF", "specialization_guard"),
            ("guard", "DEOPT_IF", "specialization_guard"),
        ),
    }:
        return False, "LOAD_SUPER_ATTR exit protocol changed"
    return True, "matched"
