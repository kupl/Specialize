from __future__ import annotations

from dataclasses import replace

from ..normalize import NormalizedPart, NormalizedRule, NormalizedSlot
from ..schema import (
    CallExtendedVariantSpec,
    ProofClaimKind,
    TEMPLATE_SCHEMA_VERSION,
    TemplateSpec,
)


def _slot(
    size: str = "", *, peek: bool = False, used: bool = True
) -> NormalizedSlot:
    return NormalizedSlot(size=size, peek=peek, used=used)


_KW_PEEK = (
    _slot(peek=True),
    _slot(peek=True, used=False),
    _slot("oparg", peek=True, used=False),
    _slot(peek=True, used=False),
)
_KW_BOUND_PEEK = (
    _slot(peek=True),
    _slot(peek=True),
    _slot("oparg", peek=True, used=False),
    _slot(peek=True, used=False),
)
_KW_CONSUME = (_slot(), _slot(), _slot("oparg"), _slot())
_EX_PEEK = (
    _slot(peek=True),
    _slot(peek=True, used=False),
    _slot(peek=True, used=False),
    _slot(peek=True, used=False),
)
_EX_TUPLE = (
    _slot(peek=True),
    _slot(peek=True, used=False),
    _slot(peek=True),
    _slot(peek=True, used=False),
)
_EX_CONSUME = (_slot(), _slot(used=False), _slot(), _slot())


def _uop(
    role: str,
    inputs: tuple[NormalizedSlot, ...] = (),
    outputs: tuple[NormalizedSlot, ...] = (),
    *,
    annotations: tuple[str, ...] = (),
    caches: tuple[int, ...] = (),
) -> NormalizedPart:
    return NormalizedPart(
        "uop", role, annotations, inputs, outputs, caches, None
    )


_SKIP = NormalizedPart("skip", "inline-cache-skip", (), (), (), (), 1)
_SKIP_TWO = NormalizedPart("skip", "inline-cache-skip", (), (), (), (), 2)
_FLUSH = NormalizedPart("flush", "stack-materialization", (), (), (), (), None)
_EMPTY_GUARD = _uop("guard:")
_SAVE_RETURN = _uop("auxiliary")
_PUSH_FRAME = _uop("cleanup-pop", (_slot(),))
_PERIODIC = _uop("auxiliary", annotations=("replaced",))
_PERIODIC_CONSUMING = _uop("auxiliary")
_EX_DIRECT_CONSUME = (_slot(), _slot(), _slot(), _slot())


EXPECTED_PARTS = {
    "keyword-direct-python": (
        _uop("auxiliary", _KW_PEEK, _KW_PEEK, annotations=("tier2",)),
        _SKIP,
        _EMPTY_GUARD,
        _uop("guard:3", _KW_PEEK, _KW_PEEK, caches=(2,)),
        _EMPTY_GUARD,
        _uop("auxiliary", _KW_CONSUME, (_slot(),)),
        _SAVE_RETURN,
        _PUSH_FRAME,
    ),
    "keyword-bound-missing-recursion": (
        _uop("auxiliary", _KW_PEEK, _KW_PEEK, annotations=("tier2",)),
        _SKIP,
        _EMPTY_GUARD,
        _uop("guard:3,2", _KW_BOUND_PEEK, _KW_BOUND_PEEK, caches=(2,)),
        _uop("auxiliary", _KW_BOUND_PEEK, _KW_BOUND_PEEK),
        _FLUSH,
        _uop("auxiliary", _KW_CONSUME, (_slot(),)),
        _SAVE_RETURN,
        _PUSH_FRAME,
    ),
    "keyword-bound-python": (
        _uop("auxiliary", _KW_PEEK, _KW_PEEK, annotations=("tier2",)),
        _SKIP,
        _EMPTY_GUARD,
        _uop("guard:3,2", _KW_BOUND_PEEK, _KW_BOUND_PEEK, caches=(2,)),
        _uop("auxiliary", _KW_BOUND_PEEK, _KW_BOUND_PEEK),
        _FLUSH,
        _EMPTY_GUARD,
        _uop("auxiliary", _KW_CONSUME, (_slot(),)),
        _SAVE_RETURN,
        _PUSH_FRAME,
    ),
    "keyword-direct-python-implicit-stack": (
        _SKIP,
        _EMPTY_GUARD,
        _uop("guard:3", _KW_PEEK, _KW_PEEK, caches=(2,)),
        _EMPTY_GUARD,
        _uop("auxiliary", _KW_CONSUME, (_slot(),)),
        _SAVE_RETURN,
        _PUSH_FRAME,
    ),
    "keyword-bound-missing-recursion-implicit-stack": (
        _SKIP,
        _EMPTY_GUARD,
        _uop("guard:3,2", _KW_BOUND_PEEK, _KW_BOUND_PEEK, caches=(2,)),
        _uop("auxiliary", _KW_BOUND_PEEK, _KW_BOUND_PEEK),
        _FLUSH,
        _uop("auxiliary", _KW_CONSUME, (_slot(),)),
        _SAVE_RETURN,
        _PUSH_FRAME,
    ),
    "keyword-bound-python-implicit-stack": (
        _SKIP,
        _EMPTY_GUARD,
        _uop("guard:3,2", _KW_BOUND_PEEK, _KW_BOUND_PEEK, caches=(2,)),
        _uop("auxiliary", _KW_BOUND_PEEK, _KW_BOUND_PEEK),
        _FLUSH,
        _EMPTY_GUARD,
        _uop("auxiliary", _KW_CONSUME, (_slot(),)),
        _SAVE_RETURN,
        _PUSH_FRAME,
    ),
    "extended-python-missing-recursion": (
        _uop("auxiliary", _EX_PEEK, _EX_PEEK, annotations=("tier2",)),
        _SKIP,
        _EMPTY_GUARD,
        _uop("auxiliary", _EX_TUPLE, _EX_TUPLE),
        _uop("guard:3", _EX_PEEK, _EX_PEEK),
        _uop("auxiliary", _EX_CONSUME, (_slot(),)),
        _SAVE_RETURN,
        _PUSH_FRAME,
    ),
    "extended-python-guarded": (
        _uop("auxiliary", _EX_PEEK, _EX_PEEK, annotations=("tier2",)),
        _SKIP,
        _EMPTY_GUARD,
        _uop("auxiliary", _EX_TUPLE, _EX_TUPLE),
        _uop("guard:3", _EX_PEEK, _EX_PEEK),
        _EMPTY_GUARD,
        _uop("auxiliary", _EX_CONSUME, (_slot(),)),
        _SAVE_RETURN,
        _PUSH_FRAME,
    ),
    "keyword-non-python-vectorcall": (
        _SKIP,
        _SKIP_TWO,
        _uop("guard:3", _KW_PEEK, _KW_PEEK),
        _uop("action", _KW_CONSUME, (_slot(),)),
        _PERIODIC,
    ),
    "keyword-non-python-vectorcall-consuming": (
        _SKIP,
        _SKIP_TWO,
        _uop("guard:3", _KW_PEEK, _KW_PEEK),
        _uop("action", _KW_CONSUME, (_slot(),)),
        _PERIODIC_CONSUMING,
    ),
    "extended-non-python-direct": (
        _SKIP,
        _uop("guard:3", _EX_PEEK, _EX_PEEK),
        _uop("auxiliary", _EX_TUPLE, _EX_TUPLE),
        _uop("auxiliary", _EX_DIRECT_CONSUME, (_slot(),)),
        _PERIODIC,
    ),
}


_KW_DIRECT_FEATURES = (
    "tuple-size",
    "frame-sync-stack",
    "frame-switch-current",
    "call-frame-return-offset",
    "call-recursion-decrement",
    "call-load-ip-zero",
    "call-general-frame-init",
    "call-keyword-count",
    "call-keyword-close-names",
    "close-input",
)
_KW_BOUND_FEATURES = (
    "tuple-size",
    "frame-sync-stack",
    "frame-switch-current",
    "call-frame-return-offset",
    "call-recursion-decrement",
    "call-load-ip-zero",
    "call-general-frame-init",
    "call-bound-method-self",
    "call-bound-method-function",
    "call-keyword-count",
    "call-keyword-close-names",
    "new-stackrefs",
    "close-input",
)
_EX_FEATURES = (
    "tuple-size",
    "frame-sync-stack",
    "frame-switch-current",
    "call-frame-return-offset",
    "call-recursion-decrement",
    "call-load-ip-zero",
    "call-general-frame-init",
    "call-general-binding-error",
    "call-ex-argument-tuple-normalization",
    "call-ex-frame-init",
    "call-ex-exact-tuple",
    "call-ex-default-vectorcall",
    "call-exact-dict-kwargs",
    "close-input",
)
_KW_NON_PY_FEATURES = (
    "call-raw-keyword-vectorcall",
)
_KW_NON_PY_CONSUMING_FEATURES = (
    "tuple-size",
    "call-stackrefs-to-pyobjects",
    "call-stackrefs-to-pyobjects-cleanup",
    "call-keyword-count",
    "call-keyword-close-names",
    "call-consuming-pyobject-vectorcall",
    "decref-inputs",
    "close-input",
)
_EX_NON_PY_FEATURES = (
    "call-general-binding-error",
    "call-ex-argument-tuple-normalization",
    "call-ex-exact-tuple",
    "call-ex-default-vectorcall",
    "call-direct-pyobject-call",
    "call-periodic-check",
    "call-exact-dict-kwargs",
    "close-input",
)


def _variant(
    *,
    variant_id: str,
    rocq_kind: str,
    family: str,
    construction_kind: str = "python-keyword-frame-entry",
    installation: str,
    cache: str,
    stability: str,
    execution: str,
    predicates: tuple[str | None, ...],
    semantic_kinds: tuple[str, ...],
    exits: tuple[str, ...],
    offsets: tuple[tuple[int, ...], ...],
    physical_offsets: tuple[tuple[str, ...], ...],
    features: tuple[str, ...],
    runtime_effects: tuple[tuple[str, str], ...],
    part_protocol: str,
    action_input_arity: int = 4,
    action_output_arity: int = 0,
    action_kind: str = "macro",
    action_boundary: str = "expanded-macro",
    witness_theorem: str | None = None,
    witness_state_predicate: str | None = None,
    generic_observation: str | None = None,
    specialized_observation: str | None = None,
    conditions: tuple[str | None, ...] = (),
) -> CallExtendedVariantSpec:
    return CallExtendedVariantSpec(
        variant_id=variant_id,
        rocq_kind=rocq_kind,
        family=family,
        deopt_target=family,
        construction_kind=construction_kind,
        installation_invariant=installation,
        cache_protocol=cache,
        stability_protocol=stability,
        execution_protocol=execution,
        guard_predicates=predicates,
        guard_semantic_kinds=semantic_kinds,
        guard_exit_kinds=exits,
        guard_offsets=offsets,
        guard_physical_offsets=physical_offsets,
        action_input_arity=action_input_arity,
        action_output_arity=action_output_arity,
        action_kind=action_kind,
        action_boundary=action_boundary,
        action_features=features,
        runtime_effects=runtime_effects,
        part_protocol=part_protocol,
        exit_protocol=tuple(
            ("guard", exit_kind, "specialization_guard")
            for exit_kind in exits
        ),
        witness_theorem=witness_theorem,
        witness_state_predicate=witness_state_predicate,
        generic_observation=generic_observation,
        specialized_observation=specialized_observation,
        guard_conditions=conditions,
    )


KW_DIRECT = _variant(
    variant_id="keyword-direct-python",
    rocq_kind="KeywordDirectPython",
    family="CALL_KW",
    installation="exact-python-function+keyword-frame-selector",
    cache="function-version-cache-writer-reader-join",
    stability="function-version-invalidation+default-vectorcall",
    execution="keyword-argument-binding+recursion-guard+frame-transfer",
    predicates=(None, "PyFunction_Check", None, None),
    conditions=(
        "IS_PEP523_HOOKED ( tstate )",
        None,
        "func -> func_version != func_version",
        "tstate -> py_recursion_remaining <= 1",
    ),
    semantic_kinds=(
        "no-pep523-hook",
        "exact-python-function",
        "function-version-match",
        "recursion-budget",
    ),
    exits=("DEOPT_IF", "EXIT_IF", "EXIT_IF", "DEOPT_IF"),
    offsets=((), (3,), (3,), ()),
    physical_offsets=((), ("oparg + 2",), ("oparg + 2",), ()),
    features=_KW_DIRECT_FEATURES,
    runtime_effects=(("ERROR_IF", "python_exception"),),
    part_protocol="keyword-direct+recursion-guard+frame-transfer",
)


KW_BOUND_MISSING_RECURSION = _variant(
    variant_id="keyword-bound-missing-recursion",
    rocq_kind="KeywordBoundMissingRecursion",
    family="CALL_KW",
    construction_kind="python-frame-entry-missing-recursion-guard",
    installation="exact-bound-method+python-function+keyword-frame-selector",
    cache="function-version-cache-writer-reader-join",
    stability="function-version-invalidation+default-vectorcall",
    execution="bound-method-keyword-binding+unchecked-recursion-frame-transfer",
    predicates=(None, None, "PyFunction_Check", None, "PyStackRef_IsNull"),
    conditions=(
        "IS_PEP523_HOOKED ( tstate )",
        "Py_TYPE ( callable_o ) != & PyMethod_Type",
        None,
        "( ( PyFunctionObject * ) func ) -> func_version != func_version",
        None,
    ),
    semantic_kinds=(
        "no-pep523-hook",
        "exact-bound-method",
        "exact-python-function",
        "function-version-match",
        "null-self-sentinel",
    ),
    exits=("DEOPT_IF", "EXIT_IF", "EXIT_IF", "EXIT_IF", "EXIT_IF"),
    offsets=((), (3, 2), (3, 2), (3, 2), (3, 2)),
    physical_offsets=(
        (),
        ("oparg + 2", "oparg + 1"),
        ("oparg + 2", "oparg + 1"),
        ("oparg + 2", "oparg + 1"),
        ("oparg + 2", "oparg + 1"),
    ),
    features=_KW_BOUND_FEATURES,
    runtime_effects=(("ERROR_IF", "python_exception"),),
    part_protocol="keyword-bound+missing-recursion-guard+unchecked-frame",
    witness_theorem=(
        "CallKwBoundMethodConstructionExtracted."
        "source_call_kw_bound_method_refinement_refuted"
    ),
    witness_state_predicate=(
        "exact bound method with a Python function, PEP 523 disabled, "
        "well-formed keyword-call stack, and py_recursion_remaining = 0"
    ),
    generic_observation="RecursionError at generic inline-frame entry",
    specialized_observation="frame entry through unchecked _PUSH_FRAME",
)


KW_BOUND = _variant(
    variant_id="keyword-bound-python",
    rocq_kind="KeywordBoundPython",
    family="CALL_KW",
    installation="exact-bound-method+python-function+keyword-frame-selector",
    cache="function-version-cache-writer-reader-join",
    stability="function-version-invalidation+default-vectorcall",
    execution="bound-method-keyword-binding+recursion-guard+frame-transfer",
    predicates=(None, None, "PyFunction_Check", None, "PyStackRef_IsNull", None),
    conditions=(
        "IS_PEP523_HOOKED ( tstate )",
        "Py_TYPE ( callable_o ) != & PyMethod_Type",
        None,
        "( ( PyFunctionObject * ) func ) -> func_version != func_version",
        None,
        "tstate -> py_recursion_remaining <= 1",
    ),
    semantic_kinds=(
        "no-pep523-hook",
        "exact-bound-method",
        "exact-python-function",
        "function-version-match",
        "null-self-sentinel",
        "recursion-budget",
    ),
    exits=("DEOPT_IF", "EXIT_IF", "EXIT_IF", "EXIT_IF", "EXIT_IF", "DEOPT_IF"),
    offsets=((), (3, 2), (3, 2), (3, 2), (3, 2), ()),
    physical_offsets=(
        (),
        ("oparg + 2", "oparg + 1"),
        ("oparg + 2", "oparg + 1"),
        ("oparg + 2", "oparg + 1"),
        ("oparg + 2", "oparg + 1"),
        (),
    ),
    features=_KW_BOUND_FEATURES,
    runtime_effects=(("ERROR_IF", "python_exception"),),
    part_protocol="keyword-bound+recursion-guard+frame-transfer",
)


def _implicit_keyword_stack_variant(
    base: CallExtendedVariantSpec,
) -> CallExtendedVariantSpec:
    return replace(
        base,
        variant_id=f"{base.variant_id}-implicit-stack",
        execution_protocol=(
            f"{base.execution_protocol}+implicit-macro-stack-boundary"
        ),
        guard_conditions=(
            "tstate -> interp -> eval_frame",
            *base.guard_conditions[1:],
        ),
        action_input_arity=0,
        part_protocol=f"{base.part_protocol}+implicit-macro-stack-boundary",
    )


KW_DIRECT_IMPLICIT = _implicit_keyword_stack_variant(KW_DIRECT)
KW_BOUND_MISSING_RECURSION_IMPLICIT = _implicit_keyword_stack_variant(
    KW_BOUND_MISSING_RECURSION
)
KW_BOUND_IMPLICIT = _implicit_keyword_stack_variant(KW_BOUND)


EX_PY_MISSING_RECURSION = _variant(
    variant_id="extended-python-missing-recursion",
    rocq_kind="ExtendedPythonMissingRecursion",
    family="CALL_FUNCTION_EX",
    construction_kind="python-frame-entry-missing-recursion-guard",
    installation="exact-python-function+default-vectorcall+extended-call-selector",
    cache="exact-python-selector-no-cache",
    stability="default-vectorcall-selector+source-stack-precondition",
    execution="tuple-normalization+extended-binding+unchecked-recursion-frame-transfer",
    predicates=(None, None, None),
    semantic_kinds=(
        "no-pep523-hook",
        "exact-python-function",
        "default-python-vectorcall",
    ),
    exits=("DEOPT_IF", "EXIT_IF", "EXIT_IF"),
    offsets=((), (3,), (3,)),
    physical_offsets=((), ("3",), ("3",)),
    features=_EX_FEATURES,
    runtime_effects=(
        ("ERROR_NO_POP", "python_exception"),
        ("ERROR_NO_POP", "python_exception"),
        ("ERROR_NO_POP", "python_exception"),
    ),
    part_protocol="extended-tuple+missing-recursion-guard+unchecked-frame",
    witness_theorem=(
        "CallExConstructionExtracted."
        "source_call_ex_py_refinement_failure_region"
    ),
    witness_state_predicate=(
        "exact built-in Python function with default vectorcall, PEP 523 "
        "disabled, well-formed CALL_FUNCTION_EX stack, and "
        "py_recursion_remaining = 0"
    ),
    generic_observation="RecursionError at start_frame",
    specialized_observation="frame result through unchecked _PUSH_FRAME",
)


EX_PY_GUARDED = _variant(
    variant_id="extended-python-guarded",
    rocq_kind="ExtendedPythonGuarded",
    family="CALL_FUNCTION_EX",
    construction_kind="python-extended-frame-entry",
    installation="exact-python-function+default-vectorcall+extended-call-selector",
    cache="exact-python-selector-no-cache",
    stability="default-vectorcall-selector+source-stack-precondition",
    execution="tuple-normalization+extended-binding+recursion-guard+frame-transfer",
    predicates=(None, None, None, None),
    conditions=(
        "IS_PEP523_HOOKED ( tstate )",
        "Py_TYPE ( func ) != & PyFunction_Type",
        "( ( PyFunctionObject * ) func ) -> vectorcall != _PyFunction_Vectorcall",
        "tstate -> py_recursion_remaining <= 1",
    ),
    semantic_kinds=(
        "no-pep523-hook",
        "exact-python-function",
        "default-python-vectorcall",
        "recursion-budget",
    ),
    exits=("DEOPT_IF", "EXIT_IF", "EXIT_IF", "DEOPT_IF"),
    offsets=((), (3,), (3,), ()),
    physical_offsets=((), ("3",), ("3",), ()),
    features=_EX_FEATURES,
    runtime_effects=(
        ("ERROR_NO_POP", "python_exception"),
        ("ERROR_NO_POP", "python_exception"),
        ("ERROR_NO_POP", "python_exception"),
    ),
    part_protocol="extended-tuple+recursion-guard+frame-transfer",
)


KW_NON_PY = _variant(
    variant_id="keyword-non-python-vectorcall",
    rocq_kind="KeywordNonPython",
    family="CALL_KW",
    construction_kind="non-python-keyword-vectorcall",
    installation="non-python-callable+keyword-vectorcall-selector",
    cache="no-semantic-cache+source-branch-selector",
    stability="python-function+bound-method-exclusion-guards",
    execution="raw-keyword-vectorcall+periodic-exception",
    predicates=(None, None),
    semantic_kinds=(
        "python-function-exclusion",
        "bound-method-exclusion",
    ),
    exits=("EXIT_IF", "EXIT_IF"),
    offsets=((3,), (3,)),
    physical_offsets=(("oparg + 2",), ("oparg + 2",)),
    features=_KW_NON_PY_FEATURES,
    runtime_effects=(
        ("ERROR_IF", "python_exception"),
        ("ERROR_IF", "python_exception"),
    ),
    part_protocol="keyword-non-python-vectorcall+periodic-check",
    action_output_arity=1,
    action_kind="uop",
    action_boundary="direct-uop",
    conditions=(
        "PyFunction_Check ( callable_o )",
        "Py_TYPE ( callable_o ) == & PyMethod_Type",
    ),
)

KW_NON_PY_CONSUMING = _variant(
    variant_id="keyword-non-python-vectorcall-consuming",
    rocq_kind="KeywordNonPython",
    family="CALL_KW",
    construction_kind="non-python-keyword-vectorcall",
    installation="non-python-callable+keyword-vectorcall-selector",
    cache="no-semantic-cache+source-branch-selector",
    stability="python-function+bound-method-exclusion-guards",
    execution=(
        "pyobject-keyword-vectorcall+stackref-conversion+consuming-cleanup+"
        "periodic-exception"
    ),
    predicates=(None, None),
    semantic_kinds=(
        "python-function-exclusion",
        "bound-method-exclusion",
    ),
    exits=("EXIT_IF", "EXIT_IF"),
    offsets=((3,), (3,)),
    physical_offsets=(("oparg + 2",), ("oparg + 2",)),
    features=_KW_NON_PY_CONSUMING_FEATURES,
    runtime_effects=(
        ("ERROR_IF", "python_exception"),
        ("ERROR_IF", "python_exception"),
        ("ERROR_IF", "python_exception"),
    ),
    part_protocol=(
        "keyword-non-python-consuming-vectorcall+periodic-check"
    ),
    action_output_arity=1,
    action_kind="uop",
    action_boundary="direct-uop",
    conditions=(
        "PyFunction_Check ( callable_o )",
        "Py_TYPE ( callable_o ) == & PyMethod_Type",
    ),
)


EX_NON_PY = _variant(
    variant_id="extended-non-python-direct",
    rocq_kind="ExtendedNonPython",
    family="CALL_FUNCTION_EX",
    construction_kind="non-python-extended-direct-call",
    installation="non-python-callable+extended-call-fallback-selector",
    cache="no-semantic-cache+source-branch-selector",
    stability="default-python-callable-exclusion-guard",
    execution="tuple-normalization+direct-pyobject-call+periodic-exception",
    predicates=(None,),
    semantic_kinds=("default-python-callable-exclusion",),
    exits=("EXIT_IF",),
    offsets=((3,),),
    physical_offsets=(("3",),),
    features=_EX_NON_PY_FEATURES,
    runtime_effects=(
        ("ERROR_NO_POP", "python_exception"),
        ("ERROR_NO_POP", "python_exception"),
        ("ERROR_IF", "python_exception"),
        ("ERROR_IF", "python_exception"),
    ),
    part_protocol="extended-non-python-tuple+direct-call+periodic-check",
)


CALL_KEYWORD_FRAME = TemplateSpec(
    schema_version=TEMPLATE_SCHEMA_VERSION,
    template_id="call.keyword-python-frame-entry.v1",
    family="CALL_KW",
    value_domain="python-keyword-call-with-frame-and-exception-effects",
    semantic_boundary="keyword-python-frame-entry",
    action_kind="macro",
    guard_predicate="$keyword-python-frame-entry",
    operations=("python-keyword-call-with-frame-and-exception-effects",),
    helper_by_operation=(),
    required_runtime_effects=(),
    required_action_exit=None,
    proof_backend="call-keyword-python-frame",
    specificity=195,
    requires_installation_evidence=True,
    call_extended_variants=(
        KW_DIRECT,
        KW_BOUND,
        KW_DIRECT_IMPLICIT,
        KW_BOUND_IMPLICIT,
    ),
)


CALL_MISSING_RECURSION = TemplateSpec(
    schema_version=TEMPLATE_SCHEMA_VERSION,
    template_id="call.frame-entry-missing-recursion-guard.v1",
    family="CALL_FRAME",
    value_domain="python-frame-entry-recursion-observation",
    semantic_boundary="generic-recursion-check-vs-unchecked-frame-entry",
    action_kind="macro",
    guard_predicate="$missing-recursion-guard",
    operations=("python-frame-entry-recursion-observation",),
    helper_by_operation=(),
    required_runtime_effects=(),
    required_action_exit=None,
    proof_backend="call-missing-recursion-witness",
    specificity=205,
    requires_installation_evidence=True,
    call_extended_variants=(
        KW_BOUND_MISSING_RECURSION,
        KW_BOUND_MISSING_RECURSION_IMPLICIT,
        EX_PY_MISSING_RECURSION,
    ),
    claim_kind=ProofClaimKind.REFINEMENT_REFUTATION,
)


CALL_KEYWORD_NON_PY = TemplateSpec(
    schema_version=TEMPLATE_SCHEMA_VERSION,
    template_id="call.keyword-non-python-vectorcall.v1",
    family="CALL_KW",
    value_domain="non-python-keyword-call-with-vectorcall-and-periodic-effects",
    semantic_boundary="direct-uop",
    action_kind="uop",
    guard_predicate="$non-python-keyword-vectorcall",
    operations=(
        "non-python-keyword-call-with-vectorcall-and-periodic-effects",
    ),
    helper_by_operation=(),
    required_runtime_effects=(),
    required_action_exit=None,
    proof_backend="call-keyword-non-python-vectorcall",
    specificity=190,
    requires_installation_evidence=True,
    call_extended_variants=(KW_NON_PY, KW_NON_PY_CONSUMING),
)


CALL_EXTENDED_NON_PY = TemplateSpec(
    schema_version=TEMPLATE_SCHEMA_VERSION,
    template_id="call.extended-non-python-direct.v1",
    family="CALL_FUNCTION_EX",
    value_domain="non-python-extended-call-with-tuple-and-periodic-effects",
    semantic_boundary="expanded-macro",
    action_kind="macro",
    guard_predicate="$non-python-extended-direct",
    operations=(
        "non-python-extended-call-with-tuple-and-periodic-effects",
    ),
    helper_by_operation=(),
    required_runtime_effects=(),
    required_action_exit=None,
    proof_backend="call-extended-non-python-direct",
    specificity=190,
    requires_installation_evidence=True,
    call_extended_variants=(EX_NON_PY,),
)


CALL_EXTENDED_PYTHON_FRAME = TemplateSpec(
    schema_version=TEMPLATE_SCHEMA_VERSION,
    template_id="call.extended-python-frame-entry.v1",
    family="CALL_FUNCTION_EX",
    value_domain="python-extended-call-with-frame-and-exception-effects",
    semantic_boundary="expanded-macro",
    action_kind="macro",
    guard_predicate="$python-extended-frame-entry",
    operations=("python-extended-call-with-frame-and-exception-effects",),
    helper_by_operation=(),
    required_runtime_effects=(),
    required_action_exit=None,
    proof_backend="call-extended-python-frame",
    specificity=200,
    requires_installation_evidence=True,
    call_extended_variants=(EX_PY_GUARDED,),
)


CALL_EXTENDED_TEMPLATES = (
    CALL_KEYWORD_FRAME,
    CALL_EXTENDED_PYTHON_FRAME,
    CALL_MISSING_RECURSION,
    CALL_KEYWORD_NON_PY,
    CALL_EXTENDED_NON_PY,
)


def resolve_call_extended_variant(
    template: TemplateSpec, rule: NormalizedRule
) -> CallExtendedVariantSpec | None:
    matches = tuple(
        variant
        for variant in template.call_extended_variants
        if variant.variant_id == rule.construction_variant_id
    )
    return matches[0] if len(matches) == 1 else None


def match_call_extended(
    template: TemplateSpec, rule: NormalizedRule
) -> tuple[bool, str]:
    variant = resolve_call_extended_variant(template, rule)
    if variant is None:
        return False, "extended-call construction variant is missing"
    if rule.family != variant.family or rule.deopt_target != variant.deopt_target:
        return False, "extended-call family/deopt target changed"
    if rule.generic_operation not in template.operations:
        return False, "extended-call generic observation evidence is missing"
    if (
        rule.construction_kind != variant.construction_kind
        or rule.construction_installation_invariant
        != variant.installation_invariant
        or rule.construction_producer_consumer_protocol != variant.cache_protocol
        or rule.construction_stability_protocol != variant.stability_protocol
        or rule.construction_execution_protocol != variant.execution_protocol
    ):
        return False, "extended-call construction protocol changed"
    if (
        rule.action.kind != variant.action_kind
        or rule.action.semantic_boundary != variant.action_boundary
        or rule.action.semantic_operation is not None
        or rule.action.helper is not None
        or rule.action.input_arity != variant.action_input_arity
        or rule.action.output_arity != variant.action_output_arity
        or rule.action.semantic_features != variant.action_features
    ):
        return False, "extended-call frame action changed"
    if tuple(guard.predicate for guard in rule.guards) != variant.guard_predicates:
        return False, "extended-call guard predicates changed"
    if variant.guard_conditions and tuple(
        guard.condition for guard in rule.guards
    ) != variant.guard_conditions:
        return False, "extended-call guard conditions changed"
    if tuple(guard.semantic_kind for guard in rule.guards) != variant.guard_semantic_kinds:
        return False, "extended-call guard semantics changed"
    if tuple(guard.exit_kind for guard in rule.guards) != variant.guard_exit_kinds:
        return False, "extended-call guard exits changed"
    if tuple(guard.stack_offsets for guard in rule.guards) != variant.guard_offsets:
        return False, "extended-call logical guard offsets changed"
    if tuple(guard.physical_offsets for guard in rule.guards) != variant.guard_physical_offsets:
        return False, "extended-call physical guard offsets changed"
    if rule.parts != EXPECTED_PARTS[variant.variant_id]:
        return False, "extended-call stack/frame part protocol changed"
    if tuple(
        (item.role, item.exit_kind, item.classification) for item in rule.exits
    ) != variant.exit_protocol:
        return False, "extended-call exit protocol changed"
    if tuple(
        (effect.primitive, effect.classification)
        for effect in rule.runtime_effects
    ) != variant.runtime_effects:
        return False, "extended-call exception effects changed"
    if template.claim_kind is ProofClaimKind.REFINEMENT_REFUTATION:
        if (
            rule.construction_failure_witness_theorem != variant.witness_theorem
            or rule.construction_failure_state_predicate
            != variant.witness_state_predicate
            or rule.construction_failure_generic_observation
            != variant.generic_observation
            or rule.construction_failure_specialized_observation
            != variant.specialized_observation
            or rule.construction_bug_classification is not False
        ):
            return False, "extended-call negative witness evidence changed"
    elif any(
        item is not None
        for item in (
            rule.construction_failure_witness_theorem,
            rule.construction_failure_state_predicate,
            rule.construction_failure_generic_observation,
            rule.construction_failure_specialized_observation,
            rule.construction_bug_classification,
        )
    ):
        return False, "positive extended-call rule unexpectedly carries a witness"
    return True, "matched"
