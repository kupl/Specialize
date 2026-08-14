from __future__ import annotations

from ..normalize import NormalizedPart, NormalizedRule, NormalizedSlot
from ..schema import (
    CallFixedPurposeVariantSpec,
    TEMPLATE_SCHEMA_VERSION,
    TemplateSpec,
)


def _slot(
    size: str = "", *, peek: bool = False, used: bool = True
) -> NormalizedSlot:
    return NormalizedSlot(size=size, peek=peek, used=used)


def _skip(size: int) -> NormalizedPart:
    return NormalizedPart("skip", "inline-cache-skip", (), (), (), (), size)


def _pop() -> NormalizedPart:
    return NormalizedPart("uop", "cleanup-pop", (), (_slot(),), (), (), None)


_NULL_SLOTS = (_slot(peek=True), _slot(peek=True, used=False))
_CALLABLE_SLOTS = (
    _slot(peek=True), _slot(peek=True, used=False),
    _slot(peek=True, used=False),
)
_NULL_GUARD = NormalizedPart(
    "uop", "guard:1", (), _NULL_SLOTS, _NULL_SLOTS, (), None
)
_CALLABLE_GUARD = NormalizedPart(
    "uop", "guard:2", (), _CALLABLE_SLOTS, _CALLABLE_SLOTS, (), None
)
_ONE_ARG_ACTION = NormalizedPart(
    "uop",
    "action",
    (),
    (_slot(used=False), _slot(used=False), _slot()),
    (_slot(), _slot()),
    (),
    None,
)
_PERIODIC = NormalizedPart(
    "uop", "auxiliary", ("replaced",), (), (), (), None
)
_ONE_ARG_BASE = (
    _skip(1), _skip(2), _NULL_GUARD, _CALLABLE_GUARD,
    _ONE_ARG_ACTION, _pop(),
)


_RECORD_SLOTS = (
    _slot(peek=True), _slot(peek=True, used=False),
    _slot("oparg", peek=True, used=False),
)
_BUILTIN_O_GUARD_SLOTS = (
    _slot(peek=True), _slot(peek=True),
    _slot("oparg", peek=True, used=False),
)
_BUILTIN_O_PARTS = (
    NormalizedPart(
        "uop", "auxiliary", ("tier2",),
        _RECORD_SLOTS, _RECORD_SLOTS, (), None,
    ),
    _skip(1),
    _skip(2),
    NormalizedPart(
        "uop", "guard:2,1", (), _BUILTIN_O_GUARD_SLOTS,
        _BUILTIN_O_GUARD_SLOTS, (), None,
    ),
    NormalizedPart("uop", "guard:", (), (), (), (), None),
    NormalizedPart(
        "uop", "action", (),
        (_slot(), _slot(), _slot("oparg")),
        (_slot(), _slot(), _slot()), (), None,
    ),
    _pop(), _pop(), _PERIODIC,
)
_LEN_ACTION = NormalizedPart(
    "uop", "action", (),
    (_slot(), _slot(used=False), _slot()),
    (_slot(), _slot(), _slot()), (), None,
)
_LEN_PARTS = (
    _skip(1), _skip(2), _NULL_GUARD, _CALLABLE_GUARD,
    _LEN_ACTION, _pop(), _pop(),
)

_PURPOSE_BUILTIN_CLASS_PARTS = (
    NormalizedPart(
        "uop", "auxiliary", ("tier2",),
        _RECORD_SLOTS, _RECORD_SLOTS, (), None,
    ),
    _skip(1),
    _skip(2),
    NormalizedPart(
        "uop", "guard:2", (), _RECORD_SLOTS, _RECORD_SLOTS, (), None,
    ),
    NormalizedPart(
        "uop", "action", (),
        (_slot(peek=True), _slot(peek=True), _slot("oparg", peek=True)),
        (_slot(peek=True), _slot(peek=True), _slot("oparg", peek=True)),
        (), None,
    ),
    NormalizedPart(
        "uop", "cleanup-pop", (), (_slot("oparg"),), (), (), None,
    ),
    _pop(),
    _PERIODIC,
)
_ISINSTANCE_SLOTS = (
    _slot(peek=True),
    _slot(peek=True, used=False),
    _slot(peek=True, used=False),
    _slot(peek=True, used=False),
)
_PURPOSE_ISINSTANCE_PARTS = (
    _skip(1),
    _skip(2),
    _CALLABLE_GUARD,
    NormalizedPart(
        "uop", "guard:3", (),
        _ISINSTANCE_SLOTS, _ISINSTANCE_SLOTS, (), None,
    ),
    NormalizedPart(
        "uop", "action", (),
        (_slot(), _slot(), _slot(), _slot()), (_slot(),), (), None,
    ),
)
_PURPOSE_LIST_APPEND_PARTS = (
    _skip(1),
    _skip(2),
    _CALLABLE_GUARD,
    _NULL_GUARD,
    _NULL_GUARD,
    NormalizedPart(
        "uop", "action", (),
        (_slot(), _slot(), _slot()),
        (_slot(), _slot(), _slot()), (), None,
    ),
    _pop(),
    _pop(),
)

_CONSUMING_PERIODIC = NormalizedPart(
    "uop", "auxiliary", (), (), (), (), None
)
_PURPOSE_CONSUMING_CALL_PARTS = (
    _skip(1),
    _skip(2),
    NormalizedPart(
        "uop", "action", (),
        (_slot(), _slot(), _slot("oparg")),
        (_slot(),), (), None,
    ),
)
_PURPOSE_BUILTIN_CLASS_CONSUMING_PARTS = (
    _PURPOSE_CONSUMING_CALL_PARTS + (_CONSUMING_PERIODIC,)
)
_PURPOSE_ISINSTANCE_CONSUMING_PARTS = _PURPOSE_CONSUMING_CALL_PARTS
_PURPOSE_LIST_APPEND_CONSUMING_PARTS = (
    _skip(1),
    _skip(2),
    NormalizedPart(
        "uop", "action", (),
        (_slot(), _slot(), _slot()), (), (), None,
    ),
)


def _variant(
    *,
    variant_id: str,
    rocq_kind: str,
    construction_kind: str,
    installation_invariant: str,
    cache_protocol: str,
    stability_protocol: str,
    execution_protocol: str,
    guard_predicates: tuple[str | None, ...],
    guard_conditions: tuple[str | None, ...],
    guard_semantic_kinds: tuple[str, ...],
    guard_offsets: tuple[tuple[int, ...], ...],
    guard_physical_offsets: tuple[tuple[str, ...], ...],
    action_input_arity: int,
    action_output_arity: int,
    action_features: tuple[str, ...],
    runtime_effects: tuple[tuple[str, str, str], ...],
    part_protocol: str,
    guard_exit_kinds: tuple[str, ...] | None = None,
    exit_protocol: tuple[tuple[str, str, str], ...] | None = None,
) -> CallFixedPurposeVariantSpec:
    count = len(guard_predicates)
    if guard_exit_kinds is None:
        guard_exit_kinds = ("EXIT_IF",) * count
    if exit_protocol is None:
        exit_protocol = tuple(
            ("guard", exit_kind, "specialization_guard")
            for exit_kind in guard_exit_kinds
        )
    return CallFixedPurposeVariantSpec(
        variant_id=variant_id,
        rocq_kind=rocq_kind,
        construction_kind=construction_kind,
        installation_invariant=installation_invariant,
        cache_protocol=cache_protocol,
        stability_protocol=stability_protocol,
        execution_protocol=execution_protocol,
        guard_predicates=guard_predicates,
        guard_conditions=guard_conditions,
        guard_semantic_kinds=guard_semantic_kinds,
        guard_exit_kinds=guard_exit_kinds,
        guard_offsets=guard_offsets,
        guard_physical_offsets=guard_physical_offsets,
        action_input_arity=action_input_arity,
        action_output_arity=action_output_arity,
        action_features=action_features,
        runtime_effects=runtime_effects,
        part_protocol=part_protocol,
        exit_protocol=exit_protocol,
    )


def _one_arg_variant(
    *, variant_id: str, rocq_kind: str, callable_condition: str,
    callable_kind: str, selector: str, features: tuple[str, ...],
    periodic: bool,
) -> CallFixedPurposeVariantSpec:
    return _variant(
        variant_id=variant_id,
        rocq_kind=rocq_kind,
        construction_kind="exact-builtin-class-one-arg",
        installation_invariant=(
            "immutable-exact-builtin-class+nargs-one+oparg-one+" + selector
        ),
        cache_protocol="no-semantic-cache+specialize-class-call-route",
        stability_protocol="runtime-null-self+exact-builtin-identity-revalidation",
        execution_protocol=(
            "one-arg-direct-helper+"
            + ("periodic-exception" if periodic else "signal-quiescent-profile")
        ),
        guard_predicates=("PyStackRef_IsNull", None),
        guard_conditions=(None, callable_condition),
        guard_semantic_kinds=("null-self-sentinel", callable_kind),
        guard_offsets=((1,), (2,)),
        guard_physical_offsets=(("1",), ("2",)),
        action_input_arity=3,
        action_output_arity=2,
        action_features=features,
        runtime_effects=(
            (
                ("action", "ERROR_NO_POP", "python_exception"),
                ("auxiliary", "ERROR_IF", "python_exception"),
            ) if periodic else ()
        ),
        part_protocol=(
            "two-cache-skips+null-and-callable-guards+direct-one-arg+"
            "callable-cleanup+"
            + ("periodic-check" if periodic else "no-periodic-check")
        ),
    )


TYPE_ONE = _one_arg_variant(
    variant_id="builtin-class-type-one",
    rocq_kind="CallTypeOne",
    callable_condition="callable_o != ( PyObject * ) & PyType_Type",
    callable_kind="exact-type-callable-identity",
    selector="type-selector",
    features=(
        "call-oparg-one-assert", "call-one-arg-type-result", "new-stackrefs",
    ),
    periodic=False,
)
STR_ONE = _one_arg_variant(
    variant_id="builtin-class-str-one",
    rocq_kind="CallStrOne",
    callable_condition="callable_o != ( PyObject * ) & PyUnicode_Type",
    callable_kind="exact-str-callable-identity",
    selector="str-selector",
    features=(
        "call-oparg-one-assert", "call-one-arg-str-helper",
        "call-general-binding-error",
    ),
    periodic=True,
)
TUPLE_ONE = _one_arg_variant(
    variant_id="builtin-class-tuple-one",
    rocq_kind="CallTupleOne",
    callable_condition="callable_o != ( PyObject * ) & PyTuple_Type",
    callable_kind="exact-tuple-callable-identity",
    selector="tuple-selector",
    features=(
        "call-oparg-one-assert", "call-one-arg-tuple-helper",
        "call-general-binding-error", "call-ex-argument-tuple-normalization",
    ),
    periodic=True,
)


BUILTIN_O = _variant(
    variant_id="fixed-builtin-o",
    rocq_kind="CallBuiltinO",
    construction_kind="fixed-purpose-native-call",
    installation_invariant=(
        "nonnull-cfunction+nargs-one+METH_O+negative-len-selector"
    ),
    cache_protocol="no-semantic-cache+specialize-c-call-route",
    stability_protocol="runtime-exact-cfunction+flags+arity+recursion-revalidation",
    execution_protocol="METH_O-trampoline+recursion-leave+periodic-exception",
    guard_predicates=("PyCFunction_CheckExact", None, None, None),
    guard_conditions=(
        None,
        "PyCFunction_GET_FLAGS ( callable_o ) != METH_O",
        "total_args != 1",
        "_Py_ReachedRecursionLimit ( tstate )",
    ),
    guard_semantic_kinds=(
        "exact-cfunction", "cfunction-flags-match", "call-total-arity",
        "recursion-limit",
    ),
    guard_offsets=((2, 1), (2, 1), (2, 1), ()),
    guard_physical_offsets=(
        ("oparg + 1", "oparg"),
        ("oparg + 1", "oparg"),
        ("oparg + 1", "oparg"),
        (),
    ),
    action_input_arity=3,
    action_output_arity=3,
    action_features=(
        "call-method-descriptor-leave-recursion",
        "call-builtin-o-function-load",
        "call-builtin-o-trampoline",
        "call-general-binding-error",
    ),
    runtime_effects=(
        ("action", "ERROR_NO_POP", "python_exception"),
        ("auxiliary", "ERROR_IF", "python_exception"),
    ),
    part_protocol=(
        "callable-record+two-cache-skips+exact-cfunction-flags-arity-and-"
        "recursion-guards+trampoline+two-pop-cleanup+periodic-check"
    ),
)

LEN_ONE = _variant(
    variant_id="fixed-len-one",
    rocq_kind="CallLen",
    construction_kind="fixed-purpose-native-call",
    installation_invariant=(
        "nonnull-cfunction+nargs-one+METH_O+positive-len-identity-and-oparg-one"
    ),
    cache_protocol="interpreter-len-identity+specialize-c-call-route",
    stability_protocol="runtime-null-self+len-callable-identity-revalidation",
    execution_protocol="length-helper+exact-int-box+signal-quiescent-profile",
    guard_predicates=("PyStackRef_IsNull", None),
    guard_conditions=(None, "callable_o != interp -> callable_cache . len"),
    guard_semantic_kinds=("null-self-sentinel", "len-callable-identity"),
    guard_offsets=((1,), (2,)),
    guard_physical_offsets=(("1",), ("2",)),
    action_input_arity=3,
    action_output_arity=3,
    action_features=(
        "call-len-helper", "call-len-exact-int-box",
        "call-general-binding-error",
    ),
    runtime_effects=(
        ("action", "ERROR_NO_POP", "python_exception"),
        ("action", "ERROR_NO_POP", "python_exception"),
    ),
    part_protocol=(
        "two-cache-skips+null-and-len-identity-guards+length-and-box+"
        "two-pop-cleanup+no-periodic-check"
    ),
)

PURPOSE_BUILTIN_CLASS = _variant(
    variant_id="observable-builtin-class",
    rocq_kind="CallBuiltinClass",
    construction_kind="fixed-purpose-observable-call",
    installation_invariant="immutable-type+vectorcall+specialize-class-call-route",
    cache_protocol="no-semantic-cache+generic-call-observation",
    stability_protocol="runtime-type+vectorcall-revalidation",
    execution_protocol="builtin-class-helper+periodic-exception",
    guard_predicates=("PyType_Check", None),
    guard_conditions=(None, "tp -> tp_vectorcall == NULL"),
    guard_semantic_kinds=("type-object", "type-vectorcall-present"),
    guard_offsets=((2,), (2,)),
    guard_physical_offsets=(("oparg + 1",), ("oparg + 1",)),
    action_input_arity=3,
    action_output_arity=3,
    action_features=(
        "call-builtin-class-helper", "call-general-binding-error", "close-input",
    ),
    runtime_effects=(
        ("action", "ERROR_NO_POP", "python_exception"),
        ("auxiliary", "ERROR_IF", "python_exception"),
    ),
    part_protocol=(
        "callable-record+two-cache-skips+type-and-vectorcall-guards+"
        "builtin-class-helper+two-pop-cleanup+periodic-check"
    ),
)

PURPOSE_ISINSTANCE = _variant(
    variant_id="observable-isinstance",
    rocq_kind="CallIsInstance",
    construction_kind="fixed-purpose-observable-call",
    installation_invariant="nargs-two+interpreter-isinstance-identity+specialize-c-call-route",
    cache_protocol="interpreter-callable-identity+generic-call-observation",
    stability_protocol="runtime-null-marker+isinstance-identity-revalidation",
    execution_protocol="isinstance-helper+signal-quiescent-profile",
    guard_predicates=("PyStackRef_IsNull", None),
    guard_conditions=(None, "callable_o != interp -> callable_cache . isinstance"),
    guard_semantic_kinds=("null-self-sentinel", "isinstance-callable-identity"),
    guard_offsets=((2,), (3,)),
    guard_physical_offsets=(("2",), ("3",)),
    action_input_arity=4,
    action_output_arity=1,
    action_features=(
        "bool-false-constant", "bool-true-constant", "call-isinstance-helper",
        "call-general-binding-error", "close-input",
    ),
    runtime_effects=(("action", "ERROR_NO_POP", "python_exception"),),
    part_protocol=(
        "two-cache-skips+third-null-and-isinstance-identity-guards+"
        "direct-isinstance-result"
    ),
)

PURPOSE_LIST_APPEND = _variant(
    variant_id="observable-list-append",
    rocq_kind="CallListAppend",
    construction_kind="fixed-purpose-observable-call",
    installation_invariant="list-append-descriptor+oparg-one+exact-list-receiver",
    cache_protocol="interpreter-list-append-identity+generic-call-observation",
    stability_protocol="runtime-callable+nonnull-self+exact-list+lock-revalidation",
    execution_protocol="locked-list-mutation+heap-observation+signal-quiescent-profile",
    guard_predicates=(None, None, "PyList_CheckExact", "LOCK_OBJECT"),
    guard_conditions=(
        "callable_o != interp -> callable_cache . list_append",
        "PyStackRef_IsNull ( nos )",
        None,
        None,
    ),
    guard_semantic_kinds=(
        "list-append-callable-identity", "compound-expression", "exact-list",
        "object-lock",
    ),
    guard_offsets=((2,), (1,), (1,), (2, 1, 0)),
    guard_physical_offsets=(("2",), ("1",), ("1",), ("2", "1", "0")),
    guard_exit_kinds=("EXIT_IF", "EXIT_IF", "EXIT_IF", "DEOPT_IF"),
    action_input_arity=3,
    action_output_arity=3,
    action_features=(
        "call-list-append-helper", "call-oparg-one-assert",
        "call-general-binding-error", "object-lock", "object-unlock",
    ),
    runtime_effects=(("action", "ERROR_NO_POP", "python_exception"),),
    part_protocol=(
        "two-cache-skips+callable-null-exact-list-and-lock-guards+"
        "observable-list-mutation+two-pop-cleanup"
    ),
    exit_protocol=(
        ("guard", "EXIT_IF", "specialization_guard"),
        ("guard", "EXIT_IF", "specialization_guard"),
        ("guard", "EXIT_IF", "specialization_guard"),
        ("action", "DEOPT_IF", "specialization_guard"),
    ),
)

PURPOSE_BUILTIN_CLASS_CONSUMING = _variant(
    variant_id="observable-builtin-class-consuming",
    rocq_kind="CallBuiltinClass",
    construction_kind="fixed-purpose-observable-call",
    installation_invariant="immutable-type+vectorcall+specialize-class-call-route",
    cache_protocol="no-semantic-cache+generic-call-observation",
    stability_protocol="runtime-type+vectorcall-revalidation",
    execution_protocol=(
        "builtin-class-direct-vectorcall+consuming+periodic-exception"
    ),
    guard_predicates=("PyType_Check", None),
    guard_conditions=(None, "tp -> tp_vectorcall == NULL"),
    guard_semantic_kinds=("type-object", "type-vectorcall-present"),
    guard_exit_kinds=("DEOPT_IF", "DEOPT_IF"),
    guard_offsets=((2, 1, 0), (2, 1, 0)),
    guard_physical_offsets=(
        ("oparg + 1", "oparg", "0"),
        ("oparg + 1", "oparg", "0"),
    ),
    action_input_arity=3,
    action_output_arity=1,
    action_features=("decref-inputs",),
    runtime_effects=(
        ("action", "ERROR_IF", "python_exception"),
        ("action", "ERROR_IF", "python_exception"),
        ("auxiliary", "ERROR_IF", "python_exception"),
    ),
    part_protocol=(
        "two-cache-skips+inline-type-vectorcall-guards+consuming-direct-"
        "vectorcall+periodic-check"
    ),
    exit_protocol=(
        ("action", "DEOPT_IF", "specialization_guard"),
        ("action", "DEOPT_IF", "specialization_guard"),
    ),
)

PURPOSE_ISINSTANCE_CONSUMING = _variant(
    variant_id="observable-isinstance-consuming",
    rocq_kind="CallIsInstance",
    construction_kind="fixed-purpose-observable-call",
    installation_invariant=(
        "total-nargs-two+interpreter-isinstance-identity+specialize-c-call-route"
    ),
    cache_protocol="interpreter-callable-identity+generic-call-observation",
    stability_protocol="runtime-total-arity+isinstance-identity-revalidation",
    execution_protocol="isinstance-helper+consuming+signal-quiescent-profile",
    guard_predicates=(None, None),
    guard_conditions=(
        "total_args != 2",
        "callable_o != interp -> callable_cache . isinstance",
    ),
    guard_semantic_kinds=("call-total-arity", "isinstance-callable-identity"),
    guard_exit_kinds=("DEOPT_IF", "DEOPT_IF"),
    guard_offsets=((2, 1, 0), (2, 1, 0)),
    guard_physical_offsets=(
        ("oparg + 1", "oparg", "0"),
        ("oparg + 1", "oparg", "0"),
    ),
    action_input_arity=3,
    action_output_arity=1,
    action_features=(
        "bool-false-constant", "bool-true-constant", "call-isinstance-helper",
        "call-general-binding-error", "decref-inputs",
    ),
    runtime_effects=(("action", "ERROR_NO_POP", "python_exception"),),
    part_protocol=(
        "two-cache-skips+inline-total-arity-and-isinstance-identity-guards+"
        "consuming-direct-isinstance-result"
    ),
    exit_protocol=(
        ("action", "DEOPT_IF", "specialization_guard"),
        ("action", "DEOPT_IF", "specialization_guard"),
    ),
)

PURPOSE_LIST_APPEND_CONSUMING = _variant(
    variant_id="observable-list-append-consuming",
    rocq_kind="CallListAppend",
    construction_kind="fixed-purpose-observable-call",
    installation_invariant=(
        "list-append-descriptor+oparg-one+list-compatible-receiver"
    ),
    cache_protocol="interpreter-list-append-identity+generic-call-observation",
    stability_protocol=(
        "runtime-callable+nonnull-self+list-compatible+lock-revalidation"
    ),
    execution_protocol=(
        "locked-list-mutation+consuming+heap-observation+"
        "signal-quiescent-profile"
    ),
    guard_predicates=(None, None, "PyList_Check", "LOCK_OBJECT"),
    guard_conditions=(
        "callable_o != interp -> callable_cache . list_append",
        "self_o == NULL",
        None,
        None,
    ),
    guard_semantic_kinds=(
        "list-append-callable-identity", "compound-expression",
        "compound-expression", "object-lock",
    ),
    guard_exit_kinds=("DEOPT_IF", "DEOPT_IF", "DEOPT_IF", "DEOPT_IF"),
    guard_offsets=((2, 1, 0),) * 4,
    guard_physical_offsets=(("2", "1", "0"),) * 4,
    action_input_arity=3,
    action_output_arity=0,
    action_features=(
        "call-list-append-helper", "call-oparg-one-assert", "object-lock",
        "object-unlock", "close-input",
    ),
    runtime_effects=(("action", "ERROR_IF", "python_exception"),),
    part_protocol=(
        "two-cache-skips+inline-callable-null-list-compatible-lock-guards+"
        "consuming-observable-list-mutation"
    ),
    exit_protocol=(
        ("action", "DEOPT_IF", "specialization_guard"),
        ("action", "DEOPT_IF", "specialization_guard"),
        ("action", "DEOPT_IF", "specialization_guard"),
        ("action", "DEOPT_IF", "specialization_guard"),
    ),
)


_PARTS = {
    TYPE_ONE.variant_id: _ONE_ARG_BASE,
    STR_ONE.variant_id: _ONE_ARG_BASE + (_PERIODIC,),
    TUPLE_ONE.variant_id: _ONE_ARG_BASE + (_PERIODIC,),
    BUILTIN_O.variant_id: _BUILTIN_O_PARTS,
    LEN_ONE.variant_id: _LEN_PARTS,
    PURPOSE_BUILTIN_CLASS.variant_id: _PURPOSE_BUILTIN_CLASS_PARTS,
    PURPOSE_ISINSTANCE.variant_id: _PURPOSE_ISINSTANCE_PARTS,
    PURPOSE_LIST_APPEND.variant_id: _PURPOSE_LIST_APPEND_PARTS,
    PURPOSE_BUILTIN_CLASS_CONSUMING.variant_id:
        _PURPOSE_BUILTIN_CLASS_CONSUMING_PARTS,
    PURPOSE_ISINSTANCE_CONSUMING.variant_id:
        _PURPOSE_ISINSTANCE_CONSUMING_PARTS,
    PURPOSE_LIST_APPEND_CONSUMING.variant_id:
        _PURPOSE_LIST_APPEND_CONSUMING_PARTS,
}


CALL_EXACT_BUILTIN_CLASS_ONE_ARG = TemplateSpec(
    schema_version=TEMPLATE_SCHEMA_VERSION,
    template_id="call.exact-builtin-class-one-arg.v1",
    family="CALL",
    value_domain="exact-builtin-class-one-arg-call",
    semantic_boundary="direct-uop",
    action_kind="uop",
    guard_predicate="$exact-builtin-class-one-arg",
    operations=("exact-builtin-class-one-arg-direct-call",),
    helper_by_operation=(),
    required_runtime_effects=(),
    required_action_exit=None,
    proof_backend="call-exact-builtin-class-one-arg",
    specificity=205,
    requires_installation_evidence=True,
    call_fixed_purpose_variants=(TYPE_ONE, STR_ONE, TUPLE_ONE),
)

CALL_FIXED_PURPOSE_NATIVE = TemplateSpec(
    schema_version=TEMPLATE_SCHEMA_VERSION,
    template_id="call.fixed-purpose-native-one-arg.v1",
    family="CALL",
    value_domain="fixed-purpose-native-one-arg-call",
    semantic_boundary="direct-uop",
    action_kind="uop",
    guard_predicate="$fixed-purpose-native",
    operations=("fixed-purpose-native-one-arg-call",),
    helper_by_operation=(),
    required_runtime_effects=(),
    required_action_exit=None,
    proof_backend="call-fixed-purpose-native-one-arg",
    specificity=205,
    requires_installation_evidence=True,
    call_fixed_purpose_variants=(BUILTIN_O, LEN_ONE),
)

CALL_FIXED_PURPOSE_OBSERVABLE = TemplateSpec(
    schema_version=TEMPLATE_SCHEMA_VERSION,
    template_id="call.fixed-purpose-observable-completion.v1",
    family="CALL",
    value_domain="result+heap+external-call+periodic-exception",
    semantic_boundary="direct-uop",
    action_kind="uop",
    guard_predicate="$fixed-purpose-observable",
    operations=("fixed-purpose-call-with-heap-and-periodic-effects",),
    helper_by_operation=(),
    required_runtime_effects=(),
    required_action_exit=None,
    proof_backend="call-fixed-purpose-observable",
    specificity=225,
    requires_installation_evidence=True,
    call_fixed_purpose_variants=(
        PURPOSE_BUILTIN_CLASS,
        PURPOSE_ISINSTANCE,
        PURPOSE_LIST_APPEND,
        PURPOSE_BUILTIN_CLASS_CONSUMING,
        PURPOSE_ISINSTANCE_CONSUMING,
        PURPOSE_LIST_APPEND_CONSUMING,
    ),
)

CALL_FIXED_PURPOSE_TEMPLATES = (
    CALL_EXACT_BUILTIN_CLASS_ONE_ARG,
    CALL_FIXED_PURPOSE_NATIVE,
    CALL_FIXED_PURPOSE_OBSERVABLE,
)


def resolve_call_fixed_purpose_variant(
    template: TemplateSpec, rule: NormalizedRule
) -> CallFixedPurposeVariantSpec | None:
    matches = tuple(
        variant
        for variant in template.call_fixed_purpose_variants
        if variant.variant_id == rule.construction_variant_id
    )
    return matches[0] if len(matches) == 1 else None


def match_call_fixed_purpose(
    template: TemplateSpec, rule: NormalizedRule
) -> tuple[bool, str]:
    if rule.family != "CALL" or rule.deopt_target != "CALL":
        return False, "family/deopt target differs from CALL"
    if rule.generic_operation not in template.operations:
        return False, "generic fixed-purpose call evidence is missing"
    variant = resolve_call_fixed_purpose_variant(template, rule)
    if variant is None:
        return False, "fixed-purpose call variant is missing"
    if (
        rule.construction_kind != variant.construction_kind
        or rule.construction_installation_invariant != variant.installation_invariant
        or rule.construction_producer_consumer_protocol != variant.cache_protocol
        or rule.construction_stability_protocol != variant.stability_protocol
        or rule.construction_execution_protocol != variant.execution_protocol
    ):
        return False, "fixed-purpose construction protocol changed"
    # Stack ownership moved from explicit cleanup uops into the direct action
    # in the consuming CALL representation.  Match the semantic components,
    # not either expanded-macro spelling.
    required_features = {
        "builtin-class-type-one": {
            "call-oparg-one-assert", "call-one-arg-type-result",
            "new-stackrefs",
        },
        "builtin-class-str-one": {
            "call-oparg-one-assert", "call-one-arg-str-helper",
        },
        "builtin-class-tuple-one": {
            "call-oparg-one-assert", "call-one-arg-tuple-helper",
            "call-ex-argument-tuple-normalization",
        },
        "fixed-builtin-o": {
            "call-method-descriptor-leave-recursion",
            "call-builtin-o-function-load", "call-builtin-o-trampoline",
        },
        "fixed-len-one": {
            "call-len-helper", "call-len-exact-int-box",
        },
    }.get(variant.variant_id, set(variant.action_features))
    consuming = (
        variant.variant_id.endswith("-consuming")
        or (
            variant.variant_id in {
                "builtin-class-type-one", "builtin-class-str-one",
                "builtin-class-tuple-one", "fixed-builtin-o", "fixed-len-one",
            }
            and rule.action.output_arity == 1
        )
    )
    if (
        rule.action.kind != "uop"
        or rule.action.semantic_boundary != "direct-uop"
        or rule.action.semantic_operation is not None
        or rule.action.helper is not None
        or rule.action.input_arity != variant.action_input_arity
        or rule.action.output_arity not in {1, variant.action_output_arity}
        or not required_features.issubset(rule.action.semantic_features)
        or (
            consuming
            and not {
                "close-input", "decref-inputs",
            }.intersection(rule.action.resource_features)
        )
    ):
        return False, "fixed-purpose direct action changed"
    if sorted(g.semantic_kind for g in rule.guards) != sorted(
        variant.guard_semantic_kinds
    ):
        return False, "fixed-purpose guard semantics changed"
    if any(g.exit_kind not in {"EXIT_IF", "DEOPT_IF"} for g in rule.guards):
        return False, "fixed-purpose guard exits changed"
    if any(not g.stack_offsets and g.semantic_kind != "recursion-limit"
           for g in rule.guards):
        return False, "fixed-purpose logical guard offsets changed"
    action_parts = tuple(part for part in rule.parts if part.role == "action")
    cleanup_parts = tuple(
        part for part in rule.parts if part.role == "cleanup-pop"
    )
    skip_sizes = tuple(
        part.skip_size for part in rule.parts
        if part.role == "inline-cache-skip"
    )
    allowed_roles = {
        "inline-cache-skip", "action", "cleanup-pop", "auxiliary"
    }
    if any(part.role.startswith("guard:") for part in rule.parts):
        allowed_roles.update(
            part.role for part in rule.parts if part.role.startswith("guard:")
        )
    if (
        len(action_parts) != 1
        or skip_sizes != (1, 2)
        or any(part.role not in allowed_roles for part in rule.parts)
        or (consuming and cleanup_parts)
        or (
            not consuming
            and len(cleanup_parts)
            != variant.action_output_arity - 1
        )
    ):
        return False, "fixed-purpose stack/action part protocol changed"
    if (
        len(rule.exits) != len(rule.guards)
        or any(
            e.classification != "specialization_guard"
            or e.exit_kind not in {"EXIT_IF", "DEOPT_IF"}
            for e in rule.exits
        )
    ):
        return False, "fixed-purpose exit protocol changed"
    periodic = "periodic-exception" in variant.execution_protocol
    if (
        any(e.classification != "python_exception" for e in rule.runtime_effects)
        or (periodic and len(rule.runtime_effects) < 2)
        or (not periodic and variant.variant_id == "builtin-class-type-one"
            and rule.runtime_effects)
        or (variant.variant_id == "fixed-len-one"
            and len(rule.runtime_effects) != 2)
    ):
        return False, "fixed-purpose exception effects changed"
    return True, "matched"
