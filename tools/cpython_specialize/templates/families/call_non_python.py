from __future__ import annotations

from ..normalize import NormalizedPart, NormalizedRule, NormalizedSlot
from ..schema import (
    CallNonPythonVariantSpec,
    TEMPLATE_SCHEMA_VERSION,
    TemplateSpec,
)


def _slot(
    size: str = "", *, peek: bool = False, used: bool = True
) -> NormalizedSlot:
    return NormalizedSlot(size=size, peek=peek, used=used)


_PEEK_CALL = (
    _slot(peek=True),
    _slot(peek=True, used=False),
    _slot("oparg", peek=True, used=False),
)
_CONSUME_CALL = (_slot(), _slot(), _slot("oparg"))


EXPECTED_PARTS = (
    NormalizedPart(
        "uop", "auxiliary", ("tier2",), _PEEK_CALL, _PEEK_CALL, (), None
    ),
    NormalizedPart(
        "skip", "inline-cache-skip", (), (), (), (), 1
    ),
    NormalizedPart(
        "skip", "inline-cache-skip", (), (), (), (), 2
    ),
    NormalizedPart(
        "uop", "guard:2", (), _PEEK_CALL, _PEEK_CALL, (), None
    ),
    NormalizedPart(
        "uop", "action", (), _CONSUME_CALL, (_slot(),), (), None
    ),
    NormalizedPart(
        "uop", "auxiliary", ("replaced",), (), (), (), None
    ),
)

CONSUMING_EXPECTED_PARTS = (
    NormalizedPart(
        "skip", "inline-cache-skip", (), (), (), (), 1
    ),
    NormalizedPart(
        "skip", "inline-cache-skip", (), (), (), (), 2
    ),
    NormalizedPart(
        "uop", "guard:2", (), _PEEK_CALL, _PEEK_CALL, (), None
    ),
    NormalizedPart(
        "uop", "action", (), _CONSUME_CALL, (_slot(),), (), None
    ),
    NormalizedPart(
        "uop", "auxiliary", (), (), (), (), None
    ),
)


NON_PY_GENERAL = CallNonPythonVariantSpec(
    variant_id="general-vectorcall",
    rocq_kind="GeneralVectorcall",
    construction_kind="non-python-general-vectorcall",
    installation_invariant=(
        "non-python-callable-fallback-after-specialized-selector-exclusions"
    ),
    cache_protocol="no-semantic-cache+direct-installation-route",
    stability_protocol="python-function+bound-method-exclusion-guards",
    execution_protocol="raw-vectorcall-steal+argument-shift+periodic-exception",
    guard_predicates=(None, None),
    guard_semantic_kinds=(
        "python-function-exclusion",
        "bound-method-exclusion",
    ),
    guard_exit_kinds=("EXIT_IF", "EXIT_IF"),
    guard_offsets=((2,), (2,)),
    guard_physical_offsets=(("oparg + 1",), ("oparg + 1",)),
    action_input_arity=3,
    action_output_arity=1,
    action_features=("call-raw-keyword-vectorcall",),
    runtime_effects=(
        ("ERROR_IF", "python_exception"),
        ("ERROR_IF", "python_exception"),
    ),
    part_protocol="callable-record+two-cache-skips+vectorcall+periodic-check",
    exit_protocol=(
        ("guard", "EXIT_IF", "specialization_guard"),
        ("guard", "EXIT_IF", "specialization_guard"),
    ),
    guard_conditions=(
        "PyFunction_Check ( callable_o )",
        "Py_TYPE ( callable_o ) == & PyMethod_Type",
    ),
)

NON_PY_GENERAL_CONSUMING = CallNonPythonVariantSpec(
    variant_id="general-vectorcall-consuming",
    rocq_kind="GeneralVectorcall",
    construction_kind="non-python-general-vectorcall",
    installation_invariant=(
        "non-python-callable-fallback-after-specialized-selector-exclusions"
    ),
    cache_protocol="no-semantic-cache+direct-installation-route",
    stability_protocol="python-function+bound-method-exclusion-guards",
    execution_protocol=(
        "pyobject-vectorcall+stackref-conversion+consuming-cleanup+"
        "periodic-exception"
    ),
    guard_predicates=(None, None),
    guard_semantic_kinds=(
        "python-function-exclusion",
        "bound-method-exclusion",
    ),
    guard_exit_kinds=("EXIT_IF", "EXIT_IF"),
    guard_offsets=((2,), (2,)),
    guard_physical_offsets=(("oparg + 1",), ("oparg + 1",)),
    action_input_arity=3,
    action_output_arity=1,
    action_features=(
        "call-stackrefs-to-pyobjects",
        "call-stackrefs-to-pyobjects-cleanup",
        "call-consuming-pyobject-vectorcall",
        "decref-inputs",
    ),
    runtime_effects=(
        ("ERROR_IF", "python_exception"),
        ("ERROR_IF", "python_exception"),
        ("ERROR_IF", "python_exception"),
    ),
    part_protocol=(
        "two-cache-skips+consuming-pyobject-vectorcall+periodic-check"
    ),
    exit_protocol=(
        ("guard", "EXIT_IF", "specialization_guard"),
        ("guard", "EXIT_IF", "specialization_guard"),
    ),
    guard_conditions=(
        "PyFunction_Check ( callable_o )",
        "Py_TYPE ( callable_o ) == & PyMethod_Type",
    ),
)


CALL_NON_PYTHON_GENERAL = TemplateSpec(
    schema_version=TEMPLATE_SCHEMA_VERSION,
    template_id="call.non-python-general-vectorcall.v1",
    family="CALL",
    value_domain="non-python-call-with-vectorcall-and-periodic-effects",
    semantic_boundary="direct-uop",
    action_kind="uop",
    guard_predicate="$non-python-general-vectorcall",
    operations=("non-python-call-with-vectorcall-and-periodic-effects",),
    helper_by_operation=(),
    required_runtime_effects=(),
    required_action_exit=None,
    proof_backend="call-non-python-general-vectorcall",
    specificity=190,
    requires_installation_evidence=True,
    call_non_python_variants=(NON_PY_GENERAL, NON_PY_GENERAL_CONSUMING),
)


CALL_NON_PYTHON_TEMPLATES = (CALL_NON_PYTHON_GENERAL,)


def resolve_call_non_python_variant(
    template: TemplateSpec, rule: NormalizedRule
) -> CallNonPythonVariantSpec | None:
    matches = tuple(
        variant
        for variant in template.call_non_python_variants
        if variant.variant_id == rule.construction_variant_id
    )
    return matches[0] if len(matches) == 1 else None


def match_call_non_python(
    template: TemplateSpec, rule: NormalizedRule
) -> tuple[bool, str]:
    if rule.family != "CALL" or rule.deopt_target != "CALL":
        return False, "family/deopt target differs from CALL"
    if rule.generic_operation not in template.operations:
        return False, "generic non-Python call observation evidence is missing"
    variant = resolve_call_non_python_variant(template, rule)
    if variant is None:
        return False, "non-Python call construction variant is missing"
    if (
        rule.construction_kind != variant.construction_kind
        or rule.construction_installation_invariant
        != variant.installation_invariant
        or rule.construction_producer_consumer_protocol != variant.cache_protocol
        or rule.construction_stability_protocol != variant.stability_protocol
        or rule.construction_execution_protocol != variant.execution_protocol
    ):
        return False, "non-Python call construction protocol changed"
    if (
        rule.action.kind != "uop"
        or rule.action.semantic_boundary != "direct-uop"
        or rule.action.semantic_operation is not None
        or rule.action.helper is not None
        or rule.action.input_arity != variant.action_input_arity
        or rule.action.output_arity != variant.action_output_arity
        or rule.action.semantic_features != variant.action_features
    ):
        return False, "non-Python vectorcall action changed"
    if tuple(guard.predicate for guard in rule.guards) != variant.guard_predicates:
        return False, "non-Python call guard predicates changed"
    if tuple(guard.condition for guard in rule.guards) != variant.guard_conditions:
        return False, "non-Python call guard conditions changed"
    if tuple(guard.semantic_kind for guard in rule.guards) != variant.guard_semantic_kinds:
        return False, "non-Python call guard semantics changed"
    if tuple(guard.exit_kind for guard in rule.guards) != variant.guard_exit_kinds:
        return False, "non-Python call guard exits changed"
    if tuple(guard.stack_offsets for guard in rule.guards) != variant.guard_offsets:
        return False, "non-Python call logical guard offsets changed"
    if tuple(guard.physical_offsets for guard in rule.guards) != variant.guard_physical_offsets:
        return False, "non-Python call physical guard offsets changed"
    expected_parts = (
        CONSUMING_EXPECTED_PARTS
        if variant.variant_id == NON_PY_GENERAL_CONSUMING.variant_id
        else EXPECTED_PARTS
    )
    if rule.parts != expected_parts:
        return False, "non-Python call stack/action part protocol changed"
    if tuple(
        (item.role, item.exit_kind, item.classification) for item in rule.exits
    ) != variant.exit_protocol:
        return False, "non-Python call exit protocol changed"
    if tuple(
        (effect.primitive, effect.classification)
        for effect in rule.runtime_effects
    ) != variant.runtime_effects:
        return False, "non-Python call exception effects changed"
    return True, "matched"
