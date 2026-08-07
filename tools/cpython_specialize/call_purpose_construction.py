from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from .cache_construction import (
    CacheConstructionError,
    _function_body,
    _render,
    _significant,
)
from .extractor import analyze_cpython, extract_from_session
from .installations import BranchFact, build_installation_report
from .ir import RuntimeEffect


CALL_PURPOSE_CONSTRUCTION_SCHEMA_VERSION = 3
BUILTIN_CLASS = "CALL_BUILTIN_CLASS"
ISINSTANCE = "CALL_ISINSTANCE"
LIST_APPEND = "CALL_LIST_APPEND"
TARGETS = (BUILTIN_CLASS, ISINSTANCE, LIST_APPEND)


@dataclass(frozen=True)
class InstallationPath:
    target: str
    source_file: str
    function: str
    source_line: int
    resolution: str
    branch_facts: tuple[BranchFact, ...]
    switch_cases: tuple[str, ...]
    protocol: str


@dataclass(frozen=True)
class ExecutionEvidence:
    target: str
    source_line: int
    opcode: int
    family: str
    deopt_target: str
    macro_parts: tuple[str, ...]
    guards: tuple[tuple[str, str, tuple[str, ...]], ...]
    runtime_effects: tuple[RuntimeEffect, ...]
    trusted_contract: str
    observes_heap: bool
    has_periodic_check: bool
    protocol: str


@dataclass(frozen=True)
class GenericCallEvidence:
    source_line: int
    macro_parts: tuple[str, ...]
    uses_instrumented_vectorcall: bool
    checks_periodic_at_end: bool
    periodic_helper: str
    periodic_definition_source_file: str
    periodic_definition_line: int
    handles_pending_events: bool
    periodic_suppression_condition: str | None
    protocol: str


@dataclass(frozen=True)
class VerificationFailureRegion:
    target: str
    scope: str
    failed_claim: str
    missing_premise: str
    generic_observation: str
    specialized_observation: str
    counterexample_theorem: str


@dataclass(frozen=True)
class CallPurposeConstructionReport:
    schema_version: int
    cpython_version: str
    commit: str
    bytecode_source_file: str
    specialization_source_file: str
    installations: tuple[InstallationPath, ...]
    execution: tuple[ExecutionEvidence, ...]
    generic_call: GenericCallEvidence
    verification_failure_regions: tuple[VerificationFailureRegion, ...]
    remaining_trusted_contracts: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


_EXPECTED_PARTS = {
    BUILTIN_CLASS: (
        "_RECORD_CALLABLE",
        "unused/1",
        "unused/2",
        "_GUARD_CALLABLE_BUILTIN_CLASS",
        "_CALL_BUILTIN_CLASS",
        "_POP_TOP_OPARG",
        "_POP_TOP",
        "_CHECK_PERIODIC_AT_END",
    ),
    ISINSTANCE: (
        "unused/1",
        "unused/2",
        "_GUARD_THIRD_NULL",
        "_GUARD_CALLABLE_ISINSTANCE",
        "_CALL_ISINSTANCE",
    ),
    LIST_APPEND: (
        "unused/1",
        "unused/2",
        "_GUARD_CALLABLE_LIST_APPEND",
        "_GUARD_NOS_NOT_NULL",
        "_GUARD_NOS_LIST",
        "_CALL_LIST_APPEND",
        "_POP_TOP",
        "_POP_TOP",
    ),
}

_EXPECTED_GUARDS = {
    BUILTIN_CLASS: (
        ("_GUARD_CALLABLE_BUILTIN_CLASS", "! PyType_Check ( callable_o )", ("oparg + 1",)),
        ("_GUARD_CALLABLE_BUILTIN_CLASS", "tp -> tp_vectorcall == NULL", ("oparg + 1",)),
    ),
    ISINSTANCE: (
        ("_GUARD_THIRD_NULL", "! PyStackRef_IsNull ( null )", ("2",)),
        ("_GUARD_CALLABLE_ISINSTANCE", "callable_o != interp -> callable_cache . isinstance", ("3",)),
    ),
    LIST_APPEND: (
        ("_GUARD_CALLABLE_LIST_APPEND", "callable_o != interp -> callable_cache . list_append", ("2",)),
        ("_GUARD_NOS_NOT_NULL", "PyStackRef_IsNull ( nos )", ("1",)),
        ("_GUARD_NOS_LIST", "! PyList_CheckExact ( o )", ("1",)),
        ("_CALL_LIST_APPEND", "! LOCK_OBJECT ( self_o )", ("2", "1", "0")),
    ),
}

_EXPECTED_EFFECTS = {
    BUILTIN_CLASS: (
        ("_CALL_BUILTIN_CLASS", "ERROR_NO_POP", None, "python_exception"),
        ("_CHECK_PERIODIC_AT_END", "ERROR_IF", "err != 0", "python_exception"),
    ),
    ISINSTANCE: (
        ("_CALL_ISINSTANCE", "ERROR_NO_POP", None, "python_exception"),
    ),
    LIST_APPEND: (
        ("_CALL_LIST_APPEND", "ERROR_NO_POP", None, "python_exception"),
    ),
}

_EXPECTED_ACTIONS = {
    BUILTIN_CLASS: ("_CALL_BUILTIN_CLASS", ("callable", "self_or_null", "args"), ("callable", "self_or_null", "args")),
    ISINSTANCE: ("_CALL_ISINSTANCE", ("callable", "null", "instance", "cls"), ("res",)),
    LIST_APPEND: ("_CALL_LIST_APPEND", ("callable", "self", "arg"), ("none", "c", "s")),
}

_BODY_FRAGMENTS = {
    BUILTIN_CLASS: (
        "_Py_CallBuiltinClass_StackRef",
        "if ( res_o == NULL )",
    ),
    ISINSTANCE: (
        "PyObject_IsInstance",
        "if ( retval < 0 )",
        "PyStackRef_True",
        "PyStackRef_False",
    ),
    LIST_APPEND: (
        "DEOPT_IF ( ! LOCK_OBJECT ( self_o ) )",
        "_PyList_AppendTakeRef",
        "UNLOCK_OBJECT ( self_o )",
        "none = PyStackRef_None",
    ),
}

_CONSUMING_PARTS = {
    BUILTIN_CLASS: (
        "unused/1", "unused/2", "_CALL_BUILTIN_CLASS", "_CHECK_PERIODIC",
    ),
    ISINSTANCE: ("unused/1", "unused/2", "_CALL_ISINSTANCE"),
    LIST_APPEND: ("unused/1", "unused/2", "_CALL_LIST_APPEND"),
}

_CONSUMING_GUARDS = {
    BUILTIN_CLASS: (
        (
            "_CALL_BUILTIN_CLASS", "! PyType_Check ( callable_o )",
            ("oparg + 1", "oparg", "0"),
        ),
        (
            "_CALL_BUILTIN_CLASS", "tp -> tp_vectorcall == NULL",
            ("oparg + 1", "oparg", "0"),
        ),
    ),
    ISINSTANCE: (
        (
            "_CALL_ISINSTANCE", "total_args != 2",
            ("oparg + 1", "oparg", "0"),
        ),
        (
            "_CALL_ISINSTANCE",
            "callable_o != interp -> callable_cache . isinstance",
            ("oparg + 1", "oparg", "0"),
        ),
    ),
    LIST_APPEND: (
        (
            "_CALL_LIST_APPEND",
            "callable_o != interp -> callable_cache . list_append",
            ("2", "1", "0"),
        ),
        ("_CALL_LIST_APPEND", "self_o == NULL", ("2", "1", "0")),
        (
            "_CALL_LIST_APPEND", "! PyList_Check ( self_o )",
            ("2", "1", "0"),
        ),
        (
            "_CALL_LIST_APPEND", "! LOCK_OBJECT ( self_o )",
            ("2", "1", "0"),
        ),
    ),
}

_CONSUMING_EFFECTS = {
    BUILTIN_CLASS: (
        ("_CALL_BUILTIN_CLASS", "ERROR_IF", "true", "python_exception"),
        (
            "_CALL_BUILTIN_CLASS", "ERROR_IF", "res_o == NULL",
            "python_exception",
        ),
        ("_CHECK_PERIODIC", "ERROR_IF", "err != 0", "python_exception"),
    ),
    ISINSTANCE: _EXPECTED_EFFECTS[ISINSTANCE],
    LIST_APPEND: (
        ("_CALL_LIST_APPEND", "ERROR_IF", "err", "python_exception"),
    ),
}

_CONSUMING_ACTIONS = {
    BUILTIN_CLASS: (
        "_CALL_BUILTIN_CLASS", ("callable", "self_or_null", "args"), ("res",),
    ),
    ISINSTANCE: (
        "_CALL_ISINSTANCE", ("callable", "self_or_null", "args"), ("res",),
    ),
    LIST_APPEND: ("_CALL_LIST_APPEND", ("callable", "self", "arg"), ()),
}

_CONSUMING_BODY_FRAGMENTS = {
    BUILTIN_CLASS: (
        "tp -> tp_vectorcall", "STACKREFS_TO_PYOBJECTS",
        "DECREF_INPUTS ( )",
    ),
    ISINSTANCE: _BODY_FRAGMENTS[ISINSTANCE] + ("DECREF_INPUTS ( )",),
    LIST_APPEND: (
        "DEOPT_IF ( ! LOCK_OBJECT ( self_o ) )",
        "_PyList_AppendTakeRef",
        "UNLOCK_OBJECT ( self_o )",
        "ERROR_IF ( err )",
    ),
}


_CHECK_PERIODICS_BODY = (
    "_Py_CHECK_EMSCRIPTEN_SIGNALS_PERIODICALLY ( ) ; "
    "QSBR_QUIESCENT_STATE ( tstate ) ; "
    "if ( _Py_atomic_load_uintptr_relaxed ( & tstate -> eval_breaker ) "
    "& _PY_EVAL_EVENTS_MASK ) { return _Py_HandlePending ( tstate ) ; } "
    "return 0 ;"
)

_LOAD_SPECIAL_SUPPRESSION = (
    "frame -> instr_ptr [ - 1 ] . op . code == LOAD_SPECIAL"
)

_CHECK_PERIODICS_AT_END_BODY = (
    "_Py_CHECK_EMSCRIPTEN_SIGNALS_PERIODICALLY ( ) ; "
    "QSBR_QUIESCENT_STATE ( tstate ) ; "
    "if ( _Py_atomic_load_uintptr_relaxed ( & tstate -> eval_breaker ) "
    "& _PY_EVAL_EVENTS_MASK ) { if ( "
    + _LOAD_SPECIAL_SUPPRESSION
    + " ) { return 0 ; } return _Py_HandlePending ( tstate ) ; } return 0 ;"
)


def _function_source_line(tokens: list[Any], name: str) -> int:
    matches = [
        token.line
        for index, token in enumerate(tokens[:-1])
        if token.text == name and tokens[index + 1].text == "("
    ]
    if len(matches) != 1:
        raise CacheConstructionError(
            f"periodic helper definition count changed for {name}: "
            f"{len(matches)}"
        )
    return matches[0]


def _periodic_helper_evidence(
    session: Any, helper: str
) -> tuple[str, int, bool, str | None]:
    source_file = "Python/ceval_macros.h"
    path = session.cpython_root / source_file
    if not path.is_file():
        raise CacheConstructionError(f"missing periodic helper source: {path}")
    lexer = session.analyzer.lexer
    tokens = _significant(
        lexer.tokenize(path.read_text(), filename=str(path)), lexer
    )
    body = _render(_function_body(tokens, helper))
    if helper == "check_periodics":
        expected_body = _CHECK_PERIODICS_BODY
        suppression = None
    elif helper == "check_periodics_at_end":
        expected_body = _CHECK_PERIODICS_AT_END_BODY
        suppression = _LOAD_SPECIAL_SUPPRESSION
    else:
        raise CacheConstructionError(
            f"unsupported generic CALL periodic helper: {helper}"
        )
    if body != expected_body:
        raise CacheConstructionError(
            f"generic CALL periodic helper body changed: {helper}"
        )
    return (
        source_file,
        _function_source_line(tokens, helper),
        True,
        suppression,
    )


def generic_call_evidence_is_supported(evidence: GenericCallEvidence) -> bool:
    retained_parts = (
        "_SPECIALIZE_CALL",
        "unused/2",
        "_MAYBE_EXPAND_METHOD",
        "_DO_CALL",
        "_CHECK_PERIODIC_AT_END",
    )
    consuming_parts = retained_parts[:-1] + ("_CHECK_PERIODIC",)
    protocols = {
        (
            retained_parts,
            "retained-instrumented-vectorcall",
            "check_periodics",
            "Python/ceval_macros.h",
            None,
        ),
        (
            retained_parts,
            "retained-instrumented-vectorcall-load-special-suppression",
            "check_periodics_at_end",
            "Python/ceval_macros.h",
            _LOAD_SPECIAL_SUPPRESSION,
        ),
        (
            consuming_parts,
            "consuming-vectorcall-with-instrumentation-events",
            "inline-handle-pending",
            "Python/bytecodes.c",
            None,
        ),
    }
    identity = (
        evidence.macro_parts,
        evidence.protocol,
        evidence.periodic_helper,
        evidence.periodic_definition_source_file,
        evidence.periodic_suppression_condition,
    )
    return (
        evidence.uses_instrumented_vectorcall
        and evidence.checks_periodic_at_end
        and evidence.handles_pending_events
        and evidence.periodic_definition_line > 0
        and identity in protocols
    )


def _rule_parts(rule: Any) -> tuple[str, ...]:
    return tuple(getattr(part, "name", "flush") for part in rule.parts)


def validate_call_purpose_rule(rule: Any) -> ExecutionEvidence:
    if rule.name not in TARGETS:
        raise CacheConstructionError(f"unexpected call-purpose target: {rule.name}")
    if rule.family != "CALL" or rule.deopt.target != "CALL":
        raise CacheConstructionError(f"{rule.name} family/deopt changed")
    parts = _rule_parts(rule)
    if parts == _EXPECTED_PARTS[rule.name]:
        protocol = "retained-split-guards"
        expected_guards = _EXPECTED_GUARDS[rule.name]
        expected_effects = _EXPECTED_EFFECTS[rule.name]
        expected_action = _EXPECTED_ACTIONS[rule.name]
        body_fragments = _BODY_FRAGMENTS[rule.name]
    elif parts == _CONSUMING_PARTS[rule.name]:
        protocol = "consuming-inline-guards"
        expected_guards = _CONSUMING_GUARDS[rule.name]
        expected_effects = _CONSUMING_EFFECTS[rule.name]
        expected_action = _CONSUMING_ACTIONS[rule.name]
        body_fragments = _CONSUMING_BODY_FRAGMENTS[rule.name]
    else:
        raise CacheConstructionError(f"{rule.name} expanded macro changed")

    guards = tuple(
        (guard.uop, guard.condition, guard.stack_offset_expressions)
        for guard in rule.guards
    )
    if guards != expected_guards:
        raise CacheConstructionError(f"{rule.name} execution guards changed")
    if any(exit_.classification != "specialization_guard" for exit_ in rule.exits):
        raise CacheConstructionError(f"{rule.name} exit classification changed")

    effects = tuple(
        (effect.uop, effect.primitive, effect.condition, effect.classification)
        for effect in rule.runtime_effects
    )
    if effects != expected_effects:
        raise CacheConstructionError(f"{rule.name} runtime effects changed")

    action = rule.fast_action
    expected_uop, expected_inputs, expected_outputs = expected_action
    if (
        action.kind != "uop"
        or action.uop != expected_uop
        or action.inputs != expected_inputs
        or action.outputs != expected_outputs
        or action.trusted_contract != f"trusted:uop:{expected_uop}"
    ):
        raise CacheConstructionError(f"{rule.name} fast action changed")
    for fragment in body_fragments:
        if fragment not in action.body:
            raise CacheConstructionError(
                f"{rule.name} fast body changed: {fragment}"
            )

    return ExecutionEvidence(
        target=rule.name,
        source_line=rule.source.line,
        opcode=rule.opcode,
        family=rule.family,
        deopt_target=rule.deopt.target,
        macro_parts=parts,
        guards=guards,
        runtime_effects=rule.runtime_effects,
        trusted_contract=action.trusted_contract,
        observes_heap=rule.name == LIST_APPEND,
        has_periodic_check=any(
            part in {"_CHECK_PERIODIC", "_CHECK_PERIODIC_AT_END"}
            for part in parts
        ),
        protocol=protocol,
    )


_INSTALLATION_EXPECTATIONS = {
    BUILTIN_CLASS: (
        "specialize_class_call",
        (
            ("tp -> tp_flags & Py_TPFLAGS_IMMUTABLETYPE", True),
            ("tp -> tp_vectorcall != NULL", True),
        ),
        (),
    ),
    ISINSTANCE: (
        "specialize_c_call",
        (
            ("nargs == 2", True),
            (
                "callable == interp -> callable_cache . isinstance && instr -> op . arg == 2",
                True,
            ),
        ),
        ("METH_FASTCALL",),
    ),
    LIST_APPEND: (
        "specialize_method_descriptor",
        (
            ("( PyObject * ) descr == list_append && oparg == 1", True),
            ("PyList_CheckExact ( self_or_null )", True),
        ),
        ("METH_O",),
    ),
}

_CONSUMING_INSTALLATION_EXPECTATIONS = {
    BUILTIN_CLASS: _INSTALLATION_EXPECTATIONS[BUILTIN_CLASS],
    ISINSTANCE: (
        "specialize_c_call",
        (
            ("nargs == 2", True),
            ("callable == interp -> callable_cache . isinstance", True),
        ),
        ("METH_FASTCALL",),
    ),
    LIST_APPEND: (
        "specialize_method_descriptor",
        (
            (
                "( PyObject * ) descr == list_append && oparg == 1 && pop",
                True,
            ),
        ),
        ("METH_O",),
    ),
}


def _installation_paths(cpython_root: Path) -> tuple[InstallationPath, ...]:
    report = build_installation_report(cpython_root)
    paths: list[InstallationPath] = []
    for target in TARGETS:
        matches = [
            (site, provenance)
            for site in report.sites
            for provenance in site.target_provenance
            if provenance.target == target
        ]
        if len(matches) != 1:
            raise CacheConstructionError(
                f"{target} installation path count changed: {len(matches)}"
            )
        site, provenance = matches[0]
        actual_facts = tuple(
            (fact.condition, fact.branch_taken)
            for fact in provenance.branch_facts
        )
        retained = _INSTALLATION_EXPECTATIONS[target]
        consuming = _CONSUMING_INSTALLATION_EXPECTATIONS[target]
        actual_route = (site.function, actual_facts, provenance.switch_cases)
        if actual_route == retained:
            protocol = "retained-split-guards"
        elif actual_route == consuming:
            protocol = "consuming-inline-guards"
        else:
            raise CacheConstructionError(f"{target} installation path changed")
        if (
            site.source_file != "Python/specialize.c"
            or site.resolution != "direct"
        ):
            raise CacheConstructionError(f"{target} installation path changed")
        paths.append(
            InstallationPath(
                target=target,
                source_file=site.source_file,
                function=site.function,
                source_line=site.source_line,
                resolution=site.resolution,
                branch_facts=provenance.branch_facts,
                switch_cases=provenance.switch_cases,
                protocol=protocol,
            )
        )
    return tuple(paths)


def _generic_call_evidence(session: Any) -> GenericCallEvidence:
    try:
        instruction = session.analysis.instructions["CALL"]
    except KeyError as error:
        raise CacheConstructionError("missing generic CALL") from error
    parts = tuple(getattr(part, "name", "flush") for part in instruction.parts)
    retained = (
        "_SPECIALIZE_CALL",
        "unused/2",
        "_MAYBE_EXPAND_METHOD",
        "_DO_CALL",
        "_CHECK_PERIODIC_AT_END",
    )
    consuming = retained[:-1] + ("_CHECK_PERIODIC",)
    if parts == retained:
        required_vectorcall_fragment = "_Py_VectorCallInstrumentation_StackRefSteal"
        try:
            periodic_uop = session.analysis.uops["_CHECK_PERIODIC_AT_END"]
        except KeyError as error:
            raise CacheConstructionError(
                "missing generic CALL periodic uop"
            ) from error
        periodic_body = _render(list(periodic_uop.body.tokens()))
        old_uop_body = (
            "{ int err = check_periodics ( tstate ) ; "
            "ERROR_IF ( err != 0 ) ; }"
        )
        load_special_uop_body = (
            "{ int err = check_periodics_at_end ( tstate , frame ) ; "
            "ERROR_IF ( err != 0 ) ; }"
        )
        if periodic_body == old_uop_body:
            helper = "check_periodics"
            protocol = "retained-instrumented-vectorcall"
        elif periodic_body == load_special_uop_body:
            helper = "check_periodics_at_end"
            protocol = (
                "retained-instrumented-vectorcall-load-special-suppression"
            )
        else:
            raise CacheConstructionError(
                "generic CALL periodic uop body changed"
            )
        required_periodic_fragment = (
            f"{helper} ( tstate"
            + (" , frame )" if helper == "check_periodics_at_end" else " )")
        )
        (
            periodic_definition_source_file,
            periodic_definition_line,
            handles_pending_events,
            periodic_suppression_condition,
        ) = _periodic_helper_evidence(session, helper)
    elif parts == consuming:
        protocol = "consuming-vectorcall-with-instrumentation-events"
        required_vectorcall_fragment = "PyObject_Vectorcall"
        required_periodic_fragment = "_Py_HandlePending ( tstate )"
        helper = "inline-handle-pending"
        try:
            periodic_uop = session.analysis.uops["_CHECK_PERIODIC"]
        except KeyError as error:
            raise CacheConstructionError(
                "missing generic CALL inline periodic uop"
            ) from error
        periodic_tokens = list(periodic_uop.body.tokens())
        periodic_definition_source_file = "Python/bytecodes.c"
        periodic_definition_line = periodic_tokens[0].line
        handles_pending_events = True
        periodic_suppression_condition = None
    else:
        raise CacheConstructionError("generic CALL expanded macro changed")
    body = " ".join(
        " ".join(token.text for token in part.body.tokens())
        for part in instruction.parts
        if hasattr(part, "body")
    )
    for fragment in (
        required_vectorcall_fragment,
        "ERROR_IF ( res_o == NULL )",
        required_periodic_fragment,
    ):
        if fragment not in body:
            raise CacheConstructionError(
                f"generic CALL source fragment changed: {fragment}"
            )
    evidence = GenericCallEvidence(
        source_line=instruction.where.line,
        macro_parts=parts,
        uses_instrumented_vectorcall=True,
        checks_periodic_at_end=True,
        periodic_helper=helper,
        periodic_definition_source_file=periodic_definition_source_file,
        periodic_definition_line=periodic_definition_line,
        handles_pending_events=handles_pending_events,
        periodic_suppression_condition=periodic_suppression_condition,
        protocol=protocol,
    )
    if not generic_call_evidence_is_supported(evidence):
        raise CacheConstructionError(
            "generic CALL periodic protocol is internally inconsistent"
        )
    return evidence


def _verification_failure_regions(
    generic: GenericCallEvidence,
) -> tuple[VerificationFailureRegion, ...]:
    if generic.periodic_suppression_condition is None:
        scope = "outside_initial_signal_quiescent_profile"
    else:
        scope = (
            "outside_initial_signal_quiescent_profile_when_"
            "previous_opcode_is_not_load_special"
        )
    return (
        VerificationFailureRegion(
            target=ISINSTANCE,
            scope=scope,
            failed_claim=(
                "guarded_refinement_without_periodic_quiescence"
            ),
            missing_premise="purpose_periodic_exception = None",
            generic_observation=(
                "successful call followed by a periodic exception"
            ),
            specialized_observation=(
                "successful return without a final periodic check"
            ),
            counterexample_theorem=(
                "CPythonCallPurpose."
                "isinstance_without_periodic_quiescence_is_refuted"
            ),
        ),
        VerificationFailureRegion(
            target=LIST_APPEND,
            scope=scope,
            failed_claim=(
                "guarded_refinement_without_periodic_quiescence"
            ),
            missing_premise="purpose_periodic_exception = None",
            generic_observation=(
                "heap mutation followed by a periodic exception"
            ),
            specialized_observation=(
                "heap mutation and successful return without a final periodic check"
            ),
            counterexample_theorem=(
                "CPythonCallPurpose."
                "list_append_without_periodic_quiescence_is_refuted"
            ),
        ),
    )


def build_call_purpose_construction_report(
    cpython_root: Path,
) -> CallPurposeConstructionReport:
    session = analyze_cpython(cpython_root)
    execution = tuple(
        validate_call_purpose_rule(extract_from_session(session, target))
        for target in TARGETS
    )
    generic_call = _generic_call_evidence(session)
    return CallPurposeConstructionReport(
        schema_version=CALL_PURPOSE_CONSTRUCTION_SCHEMA_VERSION,
        cpython_version=session.cpython_version,
        commit=session.commit,
        bytecode_source_file="Python/bytecodes.c",
        specialization_source_file="Python/specialize.c",
        installations=_installation_paths(cpython_root),
        execution=execution,
        generic_call=generic_call,
        verification_failure_regions=_verification_failure_regions(generic_call),
        remaining_trusted_contracts=(
            "direct helper completion equals generic instrumentation-aware vectorcall completion",
            "CALL_ISINSTANCE and CALL_LIST_APPEND execute with no pending periodic exception",
            "CALL_LIST_APPEND completion preserves the same observable heap mutation and exception",
            "reference counting, allocation failure details, free-threaded contention, tracing, and signals outside the quiescent profile",
        ),
    )
