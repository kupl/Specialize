from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from .cache_construction import (
    CacheConstructionError,
    CacheField,
    _cache_layout,
    _function_body,
    _matching,
    _op_body,
    _render,
    _significant,
    _split_arguments,
)
from .extractor import ExtractionError, analyze_cpython, extract_from_session
from .installations import BranchFact, build_installation_report
from .ir import RuntimeEffect, UopPart


CALL_EX_CONSTRUCTION_SCHEMA_VERSION = 2
PY_TARGET = "CALL_EX_PY"
NON_PY_TARGET = "CALL_EX_NON_PY_GENERAL"
TARGETS = (PY_TARGET, NON_PY_TARGET)


@dataclass(frozen=True)
class CallExTargets:
    python: str
    non_python: str


@dataclass(frozen=True)
class InstallationPath:
    target: str
    function: str
    source_line: int
    origin_line: int
    branch_facts: tuple[BranchFact, ...]


@dataclass(frozen=True)
class InstallerEvidence:
    source_file: str
    function: str
    function_line: int
    exact_python_selector: str
    requires_specialization_enabled_for_python: bool
    non_python_fallback: bool
    paths: tuple[InstallationPath, ...]


@dataclass(frozen=True)
class ExecutionEvidence:
    variant_id: str
    target: str
    source_file: str
    source_line: int
    opcode: int
    family: str
    deopt_target: str
    macro_parts: tuple[str, ...]
    guards: tuple[tuple[str, str, tuple[str, ...]], ...]
    runtime_effects: tuple[RuntimeEffect, ...]
    trusted_contract: str
    callargs_conversion_before_callable_guard: bool
    has_recursion_guard: bool


@dataclass(frozen=True)
class GenericExecutionEvidence:
    bytecode_source_file: str
    ceval_macro_source_file: str
    make_tuple_line: int
    generic_call_line: int
    python_frame_line: int
    start_frame_line: int
    push_frame_line: int
    enter_recursive_line: int
    generic_uses_inline_frame_entry: bool
    generic_entry_checks_recursion: bool
    specialized_push_decrements_without_check: bool
    tuple_conversion_argument_preservation_contract_required: bool


@dataclass(frozen=True)
class VerificationResult:
    target: str
    status: str
    theorem: str
    reason: str | None
    missing_source_guard: str | None
    counterexample_theorem: str | None


@dataclass(frozen=True)
class VerificationFailureRegion:
    target: str
    classification: str
    profile: str
    state_predicate: str
    generic_observation: str
    specialized_observation: str
    witness_theorem: str
    bug_classification: bool


@dataclass(frozen=True)
class CallExConstructionReport:
    schema_version: int
    cpython_version: str
    commit: str
    targets: CallExTargets
    cache_layout_source: str
    cache_layout: tuple[CacheField, ...]
    cache_size: int
    installer: InstallerEvidence
    generic_execution: GenericExecutionEvidence
    execution: tuple[ExecutionEvidence, ...]
    verification_results: tuple[VerificationResult, ...]
    verification_failure_regions: tuple[VerificationFailureRegion, ...]
    remaining_trusted_contracts: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _source_line(tokens: list[Any], name: str) -> int:
    for index, token in enumerate(tokens[:-1]):
        if token.text == name and tokens[index + 1].text == "(":
            return token.line
    raise CacheConstructionError(f"definition not found: {name}")


def _label_body(tokens: list[Any], label_name: str) -> tuple[int, list[Any]]:
    matches: list[tuple[int, list[Any]]] = []
    for index, token in enumerate(tokens[:-2]):
        if token.text != "label" or tokens[index + 1].text != "(":
            continue
        close = _matching(tokens, index + 1, "(", ")")
        args = _split_arguments(tokens[index + 2 : close])
        if not args or _render(args[0]) != label_name:
            continue
        if close + 1 >= len(tokens) or tokens[close + 1].text != "{":
            continue
        body_close = _matching(tokens, close + 1, "{", "}")
        matches.append((token.line, tokens[close + 2 : body_close]))
    if len(matches) != 1:
        raise CacheConstructionError(
            f"expected one label definition {label_name}, got {len(matches)}"
        )
    return matches[0]


def _require(body: str, fragment: str, owner: str) -> None:
    if fragment not in body:
        raise CacheConstructionError(f"{owner} source fragment changed: {fragment}")


def _discover_call_ex_targets(
    report: Any, selector: str
) -> CallExTargets:
    roles: dict[str, list[str]] = {"python": [], "non_python": []}
    for site in report.sites:
        if site.function != "_Py_Specialize_CallFunctionEx":
            continue
        for provenance in site.target_provenance:
            facts = tuple(
                (fact.condition, fact.branch_taken)
                for fact in provenance.branch_facts
            )
            if facts == ((selector, True),):
                roles["python"].append(provenance.target)
            elif facts == ():
                roles["non_python"].append(provenance.target)
    unique = {
        role: tuple(dict.fromkeys(targets)) for role, targets in roles.items()
    }
    if any(len(targets) != 1 for targets in unique.values()):
        raise CacheConstructionError(
            f"CALL_FUNCTION_EX selector paths do not determine targets: {unique}"
        )
    targets = CallExTargets(
        python=unique["python"][0], non_python=unique["non_python"][0]
    )
    if targets.python == targets.non_python:
        raise CacheConstructionError("CALL_FUNCTION_EX selector roles alias")
    return targets


def _installation_evidence(
    tokens: list[Any], report: Any, targets: CallExTargets, selector: str
) -> InstallerEvidence:
    function = "_Py_Specialize_CallFunctionEx"
    body = _render(_function_body(tokens, function))
    for fragment in (
        selector,
        "! _PyInterpreterState_IsSpecializationEnabled",
        "specialize ( instr ,",
        "unspecialize ( instr )",
    ):
        _require(body, fragment, function)

    paths: list[InstallationPath] = []
    expected_facts = {
        targets.python: ((selector, True),),
        targets.non_python: (),
    }
    for target in (targets.python, targets.non_python):
        matches = [
            (site, provenance)
            for site in report.sites
            for provenance in site.target_provenance
            if provenance.target == target
        ]
        if len(matches) != 1:
            raise CacheConstructionError(
                f"expected one {target} installation provenance, got {len(matches)}"
            )
        site, provenance = matches[0]
        facts = tuple(
            (fact.condition, fact.branch_taken)
            for fact in provenance.branch_facts
        )
        if (
            site.source_file != "Python/specialize.c"
            or site.function != function
            or facts != expected_facts[target]
        ):
            raise CacheConstructionError(f"{target} installation path changed")
        paths.append(
            InstallationPath(
                target=target,
                function=site.function,
                source_line=site.source_line,
                origin_line=provenance.origin_line,
                branch_facts=provenance.branch_facts,
            )
        )
    return InstallerEvidence(
        source_file="Python/specialize.c",
        function=function,
        function_line=_source_line(tokens, function),
        exact_python_selector=selector,
        requires_specialization_enabled_for_python=True,
        non_python_fallback=True,
        paths=tuple(paths),
    )


_PARTS_BY_VARIANT = {
    "extended-python": (
        "_RECORD_4OS",
        "unused/1",
        "_CHECK_PEP_523",
        "_MAKE_CALLARGS_A_TUPLE",
        "_CHECK_IS_PY_CALLABLE_EX",
        "_PY_FRAME_EX",
        "_SAVE_RETURN_OFFSET",
        "_PUSH_FRAME",
    ),
    "extended-python-guarded": (
        "_RECORD_4OS",
        "unused/1",
        "_CHECK_PEP_523",
        "_MAKE_CALLARGS_A_TUPLE",
        "_CHECK_IS_PY_CALLABLE_EX",
        "_CHECK_RECURSION_REMAINING",
        "_PY_FRAME_EX",
        "_SAVE_RETURN_OFFSET",
        "_PUSH_FRAME",
    ),
    "extended-non-python": (
        "unused/1",
        "_CHECK_IS_NOT_PY_CALLABLE_EX",
        "_MAKE_CALLARGS_A_TUPLE",
        "_CALL_FUNCTION_EX_NON_PY_GENERAL",
        "_CHECK_PERIODIC_AT_END",
    ),
}

_GUARDS_BY_VARIANT = {
    "extended-python": (
        ("_CHECK_PEP_523", "IS_PEP523_HOOKED ( tstate )", ()),
        ("_CHECK_IS_PY_CALLABLE_EX", "Py_TYPE ( func ) != & PyFunction_Type", ("3",)),
        ("_CHECK_IS_PY_CALLABLE_EX", "( ( PyFunctionObject * ) func ) -> vectorcall != _PyFunction_Vectorcall", ("3",)),
    ),
    "extended-python-guarded": (
        ("_CHECK_PEP_523", "IS_PEP523_HOOKED ( tstate )", ()),
        ("_CHECK_IS_PY_CALLABLE_EX", "Py_TYPE ( func ) != & PyFunction_Type", ("3",)),
        ("_CHECK_IS_PY_CALLABLE_EX", "( ( PyFunctionObject * ) func ) -> vectorcall != _PyFunction_Vectorcall", ("3",)),
        ("_CHECK_RECURSION_REMAINING", "tstate -> py_recursion_remaining <= 1", ()),
    ),
    "extended-non-python": (
        ("_CHECK_IS_NOT_PY_CALLABLE_EX", "Py_TYPE ( func ) == & PyFunction_Type && ( ( PyFunctionObject * ) func ) -> vectorcall == _PyFunction_Vectorcall", ("3",)),
    ),
}

_EFFECTS_BY_VARIANT = {
    "extended-python": (
        ("_MAKE_CALLARGS_A_TUPLE", "ERROR_NO_POP", None, "python_exception"),
        ("_MAKE_CALLARGS_A_TUPLE", "ERROR_NO_POP", None, "python_exception"),
        ("_PY_FRAME_EX", "ERROR_NO_POP", None, "python_exception"),
    ),
    "extended-python-guarded": (
        ("_MAKE_CALLARGS_A_TUPLE", "ERROR_NO_POP", None, "python_exception"),
        ("_MAKE_CALLARGS_A_TUPLE", "ERROR_NO_POP", None, "python_exception"),
        ("_PY_FRAME_EX", "ERROR_NO_POP", None, "python_exception"),
    ),
    "extended-non-python": (
        ("_MAKE_CALLARGS_A_TUPLE", "ERROR_NO_POP", None, "python_exception"),
        ("_MAKE_CALLARGS_A_TUPLE", "ERROR_NO_POP", None, "python_exception"),
        ("_CALL_FUNCTION_EX_NON_PY_GENERAL", "ERROR_IF", "result_o == NULL", "python_exception"),
        ("_CHECK_PERIODIC_AT_END", "ERROR_IF", "err != 0", "python_exception"),
    ),
}


def validate_call_ex_rule(
    rule: Any, variant_id: str | None = None
) -> ExecutionEvidence:
    target = rule.name
    parts = tuple(getattr(part, "name", "flush") for part in rule.parts)
    if variant_id is None:
        variants = tuple(
            variant
            for variant, expected in _PARTS_BY_VARIANT.items()
            if parts == expected
        )
        if len(variants) != 1:
            raise CacheConstructionError(
                f"CALL_FUNCTION_EX structure does not select one variant: {target}"
            )
        variant_id = variants[0]
    if parts != _PARTS_BY_VARIANT.get(variant_id):
        raise CacheConstructionError(f"{target} expanded macro changed")
    if rule.family != "CALL_FUNCTION_EX" or rule.deopt.target != "CALL_FUNCTION_EX":
        raise CacheConstructionError(f"{target} family/deopt changed")
    guards = tuple(
        (guard.uop, guard.condition, guard.stack_offset_expressions)
        for guard in rule.guards
    )
    if guards != _GUARDS_BY_VARIANT[variant_id]:
        raise CacheConstructionError(f"{target} execution guards changed")
    effects = tuple(
        (effect.uop, effect.primitive, effect.condition, effect.classification)
        for effect in rule.runtime_effects
    )
    if effects != _EFFECTS_BY_VARIANT[variant_id]:
        raise CacheConstructionError(f"{target} runtime effects changed")
    if any(exit_.classification != "specialization_guard" for exit_ in rule.exits):
        raise CacheConstructionError(f"{target} exit classification changed")
    action = rule.fast_action
    if (
        action.kind != "macro"
        or action.uop != f"macro:{target}"
        or action.trusted_contract != f"trusted:macro:{target}"
    ):
        raise CacheConstructionError(f"{target} fast action changed")
    required_body = (
        (
            "_PyEvalFramePushAndInit_Ex",
            "tstate -> py_recursion_remaining --",
            "PySequence_Tuple",
        )
        if variant_id in {"extended-python", "extended-python-guarded"}
        else (
            "PyObject_Call",
            "PySequence_Tuple",
            "check_periodics",
        )
    )
    for fragment in required_body:
        _require(action.body, fragment, target)

    conversion_index = parts.index("_MAKE_CALLARGS_A_TUPLE")
    callable_guard = (
        "_CHECK_IS_PY_CALLABLE_EX"
        if variant_id in {"extended-python", "extended-python-guarded"}
        else "_CHECK_IS_NOT_PY_CALLABLE_EX"
    )
    return ExecutionEvidence(
        variant_id=variant_id,
        target=target,
        source_file=rule.source.file,
        source_line=rule.source.line,
        opcode=rule.opcode,
        family=rule.family,
        deopt_target=rule.deopt.target,
        macro_parts=parts,
        guards=guards,
        runtime_effects=rule.runtime_effects,
        trusted_contract=action.trusted_contract,
        callargs_conversion_before_callable_guard=(
            conversion_index < parts.index(callable_guard)
        ),
        has_recursion_guard=any(
            isinstance(part, UopPart)
            and part.name == "_CHECK_RECURSION_REMAINING"
            for part in rule.parts
        ),
    )


def _generic_execution_evidence(
    bytecode_tokens: list[Any], ceval_tokens: list[Any]
) -> GenericExecutionEvidence:
    tuple_line, tuple_tokens = _op_body(bytecode_tokens, "_MAKE_CALLARGS_A_TUPLE")
    tuple_body = _render(tuple_tokens)
    for fragment in (
        "PyTuple_CheckExact",
        "_Py_Check_ArgsIterable",
        "PySequence_Tuple",
        "ERROR_NO_POP",
    ):
        _require(tuple_body, fragment, "_MAKE_CALLARGS_A_TUPLE")

    generic_line, generic_tokens = _op_body(bytecode_tokens, "_DO_CALL_FUNCTION_EX")
    generic = _render(generic_tokens)
    for fragment in (
        "Py_TYPE ( func ) == & PyFunction_Type",
        "! IS_PEP523_HOOKED ( tstate )",
        "_PyEvalFramePushAndInit_Ex",
        "DISPATCH_INLINED ( new_frame )",
        "PyObject_Call",
    ):
        _require(generic, fragment, "_DO_CALL_FUNCTION_EX")

    py_frame_line, py_frame_tokens = _op_body(bytecode_tokens, "_PY_FRAME_EX")
    for fragment in ("_PyEvalFramePushAndInit_Ex", "ERROR_NO_POP"):
        _require(_render(py_frame_tokens), fragment, "_PY_FRAME_EX")

    start_line, start_tokens = _label_body(bytecode_tokens, "start_frame")
    _require(_render(start_tokens), "_Py_EnterRecursivePy ( tstate )", "start_frame")

    push_line, push_tokens = _op_body(bytecode_tokens, "_PUSH_FRAME")
    push = _render(push_tokens)
    _require(push, "tstate -> py_recursion_remaining --", "_PUSH_FRAME")
    if "_Py_CheckRecursiveCallPy" in push:
        raise CacheConstructionError("_PUSH_FRAME gained a recursion check")

    enter = _render(_function_body(ceval_tokens, "_Py_EnterRecursivePy"))
    _require(enter, "tstate -> py_recursion_remaining -- <= 0", "_Py_EnterRecursivePy")
    _require(enter, "_Py_CheckRecursiveCallPy ( tstate )", "_Py_EnterRecursivePy")
    return GenericExecutionEvidence(
        bytecode_source_file="Python/bytecodes.c",
        ceval_macro_source_file="Python/ceval_macros.h",
        make_tuple_line=tuple_line,
        generic_call_line=generic_line,
        python_frame_line=py_frame_line,
        start_frame_line=start_line,
        push_frame_line=push_line,
        enter_recursive_line=_source_line(ceval_tokens, "_Py_EnterRecursivePy"),
        generic_uses_inline_frame_entry=True,
        generic_entry_checks_recursion=True,
        specialized_push_decrements_without_check=True,
        tuple_conversion_argument_preservation_contract_required=True,
    )


def build_call_ex_construction_report(
    cpython_root: Path,
) -> CallExConstructionReport:
    session = analyze_cpython(cpython_root)
    paths = {
        "specialize": session.cpython_root / "Python" / "specialize.c",
        "bytecodes": session.cpython_root / "Python" / "bytecodes.c",
        "ceval_macros": session.cpython_root / "Python" / "ceval_macros.h",
        "layout": session.cpython_root / "Include" / "internal" / "pycore_code.h",
    }
    for path in paths.values():
        if not path.is_file():
            raise ExtractionError(f"missing CALL_EX source: {path}")
    lexer = session.analyzer.lexer

    def tokens(path: Path) -> list[Any]:
        return _significant(
            lexer.tokenize(path.read_text(), filename=str(path)), lexer
        )

    token_sets = {name: tokens(path) for name, path in paths.items()}
    layout, cache_size = _cache_layout(token_sets["layout"], "_PyCallFunctionExCache")
    if tuple(
        (field.name, field.c_type, field.offset, field.size) for field in layout
    ) != (("counter", "_Py_BackoffCounter", 0, 1),) or cache_size != 1:
        raise CacheConstructionError("_PyCallFunctionExCache layout changed")

    selector = (
        "Py_TYPE ( func ) == & PyFunction_Type && "
        "( ( PyFunctionObject * ) func ) -> vectorcall == _PyFunction_Vectorcall"
    )
    installation_report = build_installation_report(session.cpython_root)
    targets = _discover_call_ex_targets(installation_report, selector)
    execution = tuple(
        validate_call_ex_rule(extract_from_session(session, target))
        for target in (targets.python, targets.non_python)
    )
    by_target = {item.target: item for item in execution}
    python_execution = by_target[targets.python]
    non_python_execution = by_target[targets.non_python]
    if python_execution.variant_id not in {
        "extended-python",
        "extended-python-guarded",
    }:
        raise CacheConstructionError(
            f"{targets.python} no longer has a supported Python-frame shape"
        )
    if non_python_execution.variant_id != "extended-non-python":
        raise CacheConstructionError(
            f"{targets.non_python} no longer has the non-Python direct shape"
        )
    if not python_execution.callargs_conversion_before_callable_guard:
        raise CacheConstructionError(f"{targets.python} guard/effect order changed")
    if non_python_execution.callargs_conversion_before_callable_guard:
        raise CacheConstructionError(f"{targets.non_python} guard/effect order changed")

    generic = _generic_execution_evidence(
        token_sets["bytecodes"], token_sets["ceval_macros"]
    )
    return CallExConstructionReport(
        schema_version=CALL_EX_CONSTRUCTION_SCHEMA_VERSION,
        cpython_version=session.cpython_version,
        commit=session.commit,
        targets=targets,
        cache_layout_source="Include/internal/pycore_code.h",
        cache_layout=layout,
        cache_size=cache_size,
        installer=_installation_evidence(
            token_sets["specialize"], installation_report, targets, selector
        ),
        generic_execution=generic,
        execution=execution,
        verification_results=(
            (
                VerificationResult(
                    target=targets.python,
                    status="proved",
                    theorem="CPythonCallEx.call_ex_py_guarded_refinement",
                    reason=None,
                    missing_source_guard=None,
                    counterexample_theorem=None,
                )
                if python_execution.has_recursion_guard
                else VerificationResult(
                    target=targets.python,
                    status="refuted",
                    theorem="CPythonCallEx.call_ex_py_refinement_in_safe_region",
                    reason=(
                        "the extracted guard admits recursion_remaining = 0; "
                        "generic inline entry observes RecursionError while the "
                        "specialized _PUSH_FRAME path has no recursion check"
                    ),
                    missing_source_guard="_CHECK_RECURSION_REMAINING",
                    counterexample_theorem=(
                        "CPythonCallEx."
                        "call_ex_py_extracted_guard_not_sufficient_for_refinement"
                    ),
                )
            ),
            VerificationResult(
                target=targets.non_python,
                status="proved",
                theorem="CPythonCallEx.call_ex_non_py_refinement",
                reason=None,
                missing_source_guard=None,
                counterexample_theorem=None,
            ),
        ),
        verification_failure_regions=(
            ()
            if python_execution.has_recursion_guard
            else (
                VerificationFailureRegion(
                    target=targets.python,
                    classification="contextual_refinement_failure",
                    profile="initial-in-profile",
                    state_predicate=(
                        "exact built-in Python function with default vectorcall, "
                        "PEP 523 disabled, well-formed CALL_FUNCTION_EX stack, "
                        "and py_recursion_remaining = 0"
                    ),
                    generic_observation="RecursionError at start_frame",
                    specialized_observation=(
                        "frame result through unchecked _PUSH_FRAME"
                    ),
                    witness_theorem=(
                        "CallExConstructionExtracted."
                        "source_call_ex_py_refinement_failure_region"
                    ),
                    bug_classification=False,
                ),
            )
        ),
        remaining_trusted_contracts=(
            "successful PySequence_Tuple conversion preserves the logical positional argument sequence; its allocation behavior is excluded",
            "the bytecode verifier supplies NULL in the reserved slot and NULL or an exact dict for kwargs",
            "_PyEvalFramePushAndInit_Ex and eventual generic Python execution have the same completion in the positive-recursion safe region",
            "direct PyObject_Call and the generic non-instrumented external-call branch have the same completion",
            "reference ownership, allocation failure, free-threaded mode, tracing/profiling, Tier 2/JIT, signals, and C stack exhaustion remain outside the current profile",
        ),
    )
