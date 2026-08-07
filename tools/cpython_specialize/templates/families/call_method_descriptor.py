from __future__ import annotations

from ..normalize import NormalizedPart, NormalizedRule, NormalizedSlot
from ..schema import (
    CallMethodDescriptorVariantSpec,
    TEMPLATE_SCHEMA_VERSION,
    TemplateSpec,
)


def _slot(
    size: str = "", *, peek: bool = False, used: bool = True
) -> NormalizedSlot:
    return NormalizedSlot(size=size, peek=peek, used=used)


_PEEK_RECORD = (
    _slot(peek=True),
    _slot(peek=True, used=False),
    _slot("oparg", peek=True, used=False),
)
_PEEK_CALL = (
    _slot(peek=True),
    _slot(peek=True),
    _slot("oparg", peek=True),
)
_CONSUME_CALL = (_slot(), _slot(), _slot("oparg"))


def _record() -> NormalizedPart:
    return NormalizedPart(
        "uop", "auxiliary", ("tier2",), _PEEK_RECORD, _PEEK_RECORD, (), None
    )


def _skip(size: int) -> NormalizedPart:
    return NormalizedPart("skip", "inline-cache-skip", (), (), (), (), size)


def _descriptor_guard() -> NormalizedPart:
    return NormalizedPart(
        "uop", "guard:2,1,0", (), _PEEK_CALL, _PEEK_CALL, (), None
    )


def _recursion_guard() -> NormalizedPart:
    return NormalizedPart("uop", "guard:", (), (), (), (), None)


def _action(outputs: int, *, peek: bool) -> NormalizedPart:
    inputs = _PEEK_CALL if peek else _CONSUME_CALL
    result_slots = _PEEK_CALL if peek else tuple(_slot() for _ in range(outputs))
    return NormalizedPart("uop", "action", (), inputs, result_slots, (), None)


def _pop(size: str = "") -> NormalizedPart:
    return NormalizedPart(
        "uop", "cleanup-pop", (), (_slot(size),), (), (), None
    )


_PERIODIC = NormalizedPart(
    "uop", "auxiliary", ("replaced",), (), (), (), None
)
_CONSUMING_PERIODIC = NormalizedPart(
    "uop", "auxiliary", (), (), (), (), None
)


FAST_PARTS = (
    _skip(1), _skip(2), _descriptor_guard(), _action(3, peek=True),
    _pop("oparg"), _pop(), _PERIODIC,
)
FAST_KEYWORDS_PARTS = (_record(),) + FAST_PARTS
NOARGS_PARTS = (
    _record(), _skip(1), _skip(2), _descriptor_guard(), _recursion_guard(),
    _action(3, peek=False), _pop(), _pop(), _PERIODIC,
)
ONE_ARG_PARTS = (
    _record(), _skip(1), _skip(2), _descriptor_guard(), _recursion_guard(),
    _action(4, peek=False), _pop(), _pop(), _pop(), _PERIODIC,
)
CONSUMING_PARTS = (
    _skip(1), _skip(2), _action(1, peek=False), _CONSUMING_PERIODIC,
)


def _variant(
    *,
    variant_id: str,
    rocq_kind: str,
    flags: str,
    arity: str,
    output_arity: int,
    helper_feature: str,
    recursion: bool,
    installation_invariant: str,
    execution_protocol: str,
    part_protocol: str,
) -> CallMethodDescriptorVariantSpec:
    descriptor_offsets = ((2, 1, 0),) * 4
    physical_offsets = (("oparg + 1", "oparg", "0"),) * 4
    predicates: tuple[str | None, ...] = ("Py_IS_TYPE", None, None, "Py_IS_TYPE")
    conditions: tuple[str | None, ...] = (
        None,
        f"method -> d_method -> ml_flags != {flags}",
        arity,
        None,
    )
    semantic_kinds = (
        "exact-method-descriptor",
        "method-descriptor-flags-match",
        "call-total-arity",
        "exact-method-descriptor-receiver",
    )
    features = (helper_feature,)
    if recursion:
        predicates += (None,)
        conditions += ("_Py_ReachedRecursionLimit ( tstate )",)
        semantic_kinds += ("recursion-limit",)
        descriptor_offsets += ((),)
        physical_offsets += ((),)
        features += ("call-method-descriptor-leave-recursion",)
    features += ("call-general-binding-error",)
    if not recursion:
        features += ("close-input",)
    guard_count = len(predicates)
    return CallMethodDescriptorVariantSpec(
        variant_id=variant_id,
        rocq_kind=rocq_kind,
        construction_kind="exact-method-descriptor-direct-call",
        installation_invariant=installation_invariant,
        cache_protocol="no-semantic-cache+specialize-method-descriptor-route",
        stability_protocol=(
            "runtime-exact-descriptor+flags+receiver-revalidation"
        ),
        execution_protocol=execution_protocol,
        guard_predicates=predicates,
        guard_conditions=conditions,
        guard_semantic_kinds=semantic_kinds,
        guard_exit_kinds=("EXIT_IF",) * guard_count,
        guard_offsets=descriptor_offsets,
        guard_physical_offsets=physical_offsets,
        action_input_arity=3,
        action_output_arity=output_arity,
        action_features=features,
        runtime_effects=(
            ("ERROR_NO_POP", "python_exception"),
            ("ERROR_IF", "python_exception"),
        ),
        part_protocol=part_protocol,
        exit_protocol=(
            ("guard", "EXIT_IF", "specialization_guard"),
        ) * guard_count,
    )


def _consuming_variant(
    *,
    variant_id: str,
    rocq_kind: str,
    installation_invariant: str,
    execution_protocol: str,
    guard_predicates: tuple[str | None, ...],
    guard_conditions: tuple[str | None, ...],
    guard_semantic_kinds: tuple[str, ...],
    action_features: tuple[str, ...],
    runtime_effect_count: int,
) -> CallMethodDescriptorVariantSpec:
    guard_count = len(guard_predicates)
    if not (
        len(guard_conditions)
        == len(guard_semantic_kinds)
        == guard_count
    ):
        raise ValueError("consuming method-descriptor guard schema mismatch")
    return CallMethodDescriptorVariantSpec(
        variant_id=variant_id,
        rocq_kind=rocq_kind,
        construction_kind="exact-method-descriptor-direct-call",
        installation_invariant=installation_invariant,
        cache_protocol="no-semantic-cache+specialize-method-descriptor-route",
        stability_protocol=(
            "runtime-exact-descriptor+flags+receiver-revalidation"
        ),
        execution_protocol=execution_protocol,
        guard_predicates=guard_predicates,
        guard_conditions=guard_conditions,
        guard_semantic_kinds=guard_semantic_kinds,
        guard_exit_kinds=("EXIT_IF",) * guard_count,
        guard_offsets=((2, 1, 0),) * guard_count,
        guard_physical_offsets=(
            ("oparg + 1", "oparg", "0"),
        ) * guard_count,
        action_input_arity=3,
        action_output_arity=1,
        action_features=action_features,
        runtime_effects=(
            ("ERROR_IF", "python_exception"),
        ) * runtime_effect_count,
        part_protocol=(
            "two-cache-skips+inline-guards+consuming-direct-call+"
            "periodic-check"
        ),
        exit_protocol=(
            ("action", "EXIT_IF", "specialization_guard"),
        ) * guard_count,
    )


FAST = _variant(
    variant_id="descriptor-fastcall",
    rocq_kind="MethodDescriptorFast",
    flags="METH_FASTCALL",
    arity="total_args == 0",
    output_arity=3,
    helper_feature="call-method-descriptor-fast-helper",
    recursion=False,
    installation_invariant="exact-method-descriptor+METH_FASTCALL-selector",
    execution_protocol="fastcall-helper+receiver-shift+cleanup+periodic-exception",
    part_protocol="two-cache-skips+guard+direct-call+argument-cleanup+periodic-check",
)
FAST_WITH_KEYWORDS = _variant(
    variant_id="descriptor-fastcall-keywords",
    rocq_kind="MethodDescriptorFastWithKeywords",
    flags="( METH_FASTCALL | METH_KEYWORDS )",
    arity="total_args == 0",
    output_arity=3,
    helper_feature="call-method-descriptor-fast-keywords-helper",
    recursion=False,
    installation_invariant=(
        "exact-method-descriptor+METH_FASTCALL-or-METH_KEYWORDS-selector"
    ),
    execution_protocol=(
        "fastcall-keywords-helper+receiver-shift+cleanup+periodic-exception"
    ),
    part_protocol=(
        "callable-record+two-cache-skips+guard+direct-call+argument-cleanup+"
        "periodic-check"
    ),
)
NOARGS = _variant(
    variant_id="descriptor-noargs",
    rocq_kind="MethodDescriptorNoArgs",
    flags="METH_NOARGS",
    arity="total_args != 1",
    output_arity=3,
    helper_feature="call-method-descriptor-noargs-trampoline",
    recursion=True,
    installation_invariant="exact-method-descriptor+METH_NOARGS-selector",
    execution_protocol="recursion-guard+noargs-trampoline+cleanup+periodic-exception",
    part_protocol=(
        "callable-record+two-cache-skips+descriptor-and-recursion-guards+"
        "direct-call+two-pop-cleanup+periodic-check"
    ),
)
ONE_ARG = _variant(
    variant_id="descriptor-one-arg",
    rocq_kind="MethodDescriptorO",
    flags="METH_O",
    arity="total_args != 2",
    output_arity=4,
    helper_feature="call-method-descriptor-one-arg-trampoline",
    recursion=True,
    installation_invariant="exact-method-descriptor+METH_O-selector",
    execution_protocol="recursion-guard+one-arg-trampoline+cleanup+periodic-exception",
    part_protocol=(
        "callable-record+two-cache-skips+descriptor-and-recursion-guards+"
        "direct-call+three-pop-cleanup+periodic-check"
    ),
)

FAST_CONSUMING = _consuming_variant(
    variant_id="descriptor-fastcall-consuming",
    rocq_kind="MethodDescriptorFast",
    installation_invariant="exact-method-descriptor+METH_FASTCALL-selector",
    execution_protocol=(
        "pyobject-array+direct-fastcall+consuming-cleanup+periodic-exception"
    ),
    guard_predicates=(None, "Py_IS_TYPE", None, "Py_IS_TYPE"),
    guard_conditions=(
        "total_args == 0",
        None,
        "meth -> ml_flags != METH_FASTCALL",
        None,
    ),
    guard_semantic_kinds=(
        "call-total-arity",
        "exact-method-descriptor",
        "method-descriptor-flags-match",
        "exact-method-descriptor-receiver",
    ),
    action_features=(
        "call-stackrefs-to-pyobjects",
        "call-stackrefs-to-pyobjects-cleanup",
        "call-method-descriptor-fast-direct-cast",
        "decref-inputs",
    ),
    runtime_effect_count=3,
)

FAST_WITH_KEYWORDS_CONSUMING = _consuming_variant(
    variant_id="descriptor-fastcall-keywords-consuming",
    rocq_kind="MethodDescriptorFastWithKeywords",
    installation_invariant=(
        "exact-method-descriptor+METH_FASTCALL-or-METH_KEYWORDS-selector"
    ),
    execution_protocol=(
        "pyobject-array+direct-fastcall-keywords+consuming-cleanup+"
        "periodic-exception"
    ),
    guard_predicates=(None, "Py_IS_TYPE", None, "Py_IS_TYPE"),
    guard_conditions=(
        "total_args == 0",
        None,
        "meth -> ml_flags != ( METH_FASTCALL | METH_KEYWORDS )",
        None,
    ),
    guard_semantic_kinds=(
        "call-total-arity",
        "exact-method-descriptor",
        "method-descriptor-flags-match",
        "exact-method-descriptor-receiver",
    ),
    action_features=(
        "call-stackrefs-to-pyobjects",
        "call-stackrefs-to-pyobjects-cleanup",
        "call-method-descriptor-fast-keywords-direct-cast",
        "decref-inputs",
    ),
    runtime_effect_count=3,
)

NOARGS_CONSUMING = _consuming_variant(
    variant_id="descriptor-noargs-consuming",
    rocq_kind="MethodDescriptorNoArgs",
    installation_invariant="exact-method-descriptor+METH_NOARGS-selector",
    execution_protocol=(
        "inline-recursion-guard+noargs-trampoline+consuming-cleanup+"
        "periodic-exception"
    ),
    guard_predicates=(None, "Py_IS_TYPE", "Py_IS_TYPE", None, None),
    guard_conditions=(
        "total_args != 1",
        None,
        None,
        "meth -> ml_flags != METH_NOARGS",
        "_Py_ReachedRecursionLimit ( tstate )",
    ),
    guard_semantic_kinds=(
        "call-total-arity",
        "exact-method-descriptor",
        "exact-method-descriptor-receiver",
        "method-descriptor-flags-match",
        "recursion-limit",
    ),
    action_features=(
        "call-method-descriptor-noargs-trampoline",
        "call-method-descriptor-leave-recursion",
        "close-input",
    ),
    runtime_effect_count=2,
)

ONE_ARG_CONSUMING = _consuming_variant(
    variant_id="descriptor-one-arg-consuming",
    rocq_kind="MethodDescriptorO",
    installation_invariant="exact-method-descriptor+METH_O-selector",
    execution_protocol=(
        "inline-recursion-guard+stackref-one-arg-trampoline+"
        "consuming-cleanup+periodic-exception"
    ),
    guard_predicates=(None, "Py_IS_TYPE", None, None, "Py_IS_TYPE"),
    guard_conditions=(
        "total_args != 2",
        None,
        "meth -> ml_flags != METH_O",
        "_Py_ReachedRecursionLimit ( tstate )",
        None,
    ),
    guard_semantic_kinds=(
        "call-total-arity",
        "exact-method-descriptor",
        "method-descriptor-flags-match",
        "recursion-limit",
        "exact-method-descriptor-receiver",
    ),
    action_features=(
        "call-method-descriptor-one-arg-stackref-trampoline",
        "call-method-descriptor-leave-recursion",
        "decref-inputs",
    ),
    runtime_effect_count=2,
)


_PARTS = {
    FAST.variant_id: FAST_PARTS,
    FAST_WITH_KEYWORDS.variant_id: FAST_KEYWORDS_PARTS,
    NOARGS.variant_id: NOARGS_PARTS,
    ONE_ARG.variant_id: ONE_ARG_PARTS,
    FAST_CONSUMING.variant_id: CONSUMING_PARTS,
    FAST_WITH_KEYWORDS_CONSUMING.variant_id: CONSUMING_PARTS,
    NOARGS_CONSUMING.variant_id: CONSUMING_PARTS,
    ONE_ARG_CONSUMING.variant_id: CONSUMING_PARTS,
}


CALL_METHOD_DESCRIPTOR = TemplateSpec(
    schema_version=TEMPLATE_SCHEMA_VERSION,
    template_id="call.exact-method-descriptor.v1",
    family="CALL",
    value_domain="exact-method-descriptor-with-periodic-effects",
    semantic_boundary="direct-uop",
    action_kind="uop",
    guard_predicate="$exact-method-descriptor",
    operations=("exact-method-descriptor-direct-call-with-periodic-effects",),
    helper_by_operation=(),
    required_runtime_effects=(),
    required_action_exit=None,
    proof_backend="call-exact-method-descriptor",
    specificity=200,
    requires_installation_evidence=True,
    call_method_descriptor_variants=(
        FAST,
        FAST_WITH_KEYWORDS,
        NOARGS,
        ONE_ARG,
        FAST_CONSUMING,
        FAST_WITH_KEYWORDS_CONSUMING,
        NOARGS_CONSUMING,
        ONE_ARG_CONSUMING,
    ),
)


CALL_METHOD_DESCRIPTOR_TEMPLATES = (CALL_METHOD_DESCRIPTOR,)


def resolve_call_method_descriptor_variant(
    template: TemplateSpec, rule: NormalizedRule
) -> CallMethodDescriptorVariantSpec | None:
    matches = tuple(
        variant
        for variant in template.call_method_descriptor_variants
        if variant.variant_id == rule.construction_variant_id
    )
    return matches[0] if len(matches) == 1 else None


def match_call_method_descriptor(
    template: TemplateSpec, rule: NormalizedRule
) -> tuple[bool, str]:
    if rule.family != "CALL" or rule.deopt_target != "CALL":
        return False, "family/deopt target differs from CALL"
    if rule.generic_operation not in template.operations:
        return False, "generic method-descriptor call evidence is missing"
    variant = resolve_call_method_descriptor_variant(template, rule)
    if variant is None:
        return False, "method-descriptor calling-convention variant is missing"
    if (
        rule.construction_kind != variant.construction_kind
        or rule.construction_installation_invariant != variant.installation_invariant
        or rule.construction_producer_consumer_protocol != variant.cache_protocol
        or rule.construction_stability_protocol != variant.stability_protocol
        or rule.construction_execution_protocol != variant.execution_protocol
    ):
        return False, "method-descriptor construction protocol changed"
    if (
        rule.action.kind != "uop"
        or rule.action.semantic_boundary != "direct-uop"
        or rule.action.semantic_operation is not None
        or rule.action.helper is not None
        or rule.action.input_arity != variant.action_input_arity
        or rule.action.output_arity != variant.action_output_arity
        or rule.action.semantic_features != variant.action_features
    ):
        return False, "method-descriptor direct-call action changed"
    if tuple(g.predicate for g in rule.guards) != variant.guard_predicates:
        return False, "method-descriptor guard predicates changed"
    if tuple(g.condition for g in rule.guards) != variant.guard_conditions:
        return False, "method-descriptor guard conditions changed"
    if tuple(g.semantic_kind for g in rule.guards) != variant.guard_semantic_kinds:
        return False, "method-descriptor guard semantics changed"
    if tuple(g.exit_kind for g in rule.guards) != variant.guard_exit_kinds:
        return False, "method-descriptor guard exits changed"
    if tuple(g.stack_offsets for g in rule.guards) != variant.guard_offsets:
        return False, "method-descriptor logical guard offsets changed"
    if tuple(g.physical_offsets for g in rule.guards) != variant.guard_physical_offsets:
        return False, "method-descriptor physical guard offsets changed"
    if rule.parts != _PARTS[variant.variant_id]:
        return False, "method-descriptor stack/action part protocol changed"
    if tuple((e.role, e.exit_kind, e.classification) for e in rule.exits) != variant.exit_protocol:
        return False, "method-descriptor exit protocol changed"
    if tuple((e.primitive, e.classification) for e in rule.runtime_effects) != variant.runtime_effects:
        return False, "method-descriptor exception effects changed"
    return True, "matched"
