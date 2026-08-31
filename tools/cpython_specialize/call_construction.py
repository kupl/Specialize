from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from .cache_construction import (
    CacheConstructionError,
    CacheField,
    FailureCheck,
    SourceBinding,
    _cache_layout,
    _calls,
    _failure_checks,
    _function_body,
    _matching,
    _render,
    _significant,
    _source_bindings,
)
from .extractor import ExtractionError, analyze_cpython, extract_from_session
from .frame_stack_sync import FrameStackSyncError, analyze_frame_stack_sync
from .installations import BranchFact, InstallationReport, build_installation_report
from .ir import RuntimeEffect, UopPart
from .version_invalidation import build_version_invalidation_report
from .source_effect_ir import (
    ProofCapabilityQuery,
    SourceEffectIndex,
    SourceEvidenceBinding,
)


CALL_CONSTRUCTION_SCHEMA_VERSION = 9
TARGET = "CALL_PY_EXACT_ARGS"
BOUND_METHOD_TARGET = "CALL_BOUND_METHOD_EXACT_ARGS"
GENERAL_TARGET = "CALL_PY_GENERAL"
BOUND_METHOD_GENERAL_TARGET = "CALL_BOUND_METHOD_GENERAL"
NON_PY_TARGET = "CALL_NON_PY_GENERAL"
BUILTIN_FAST_TARGET = "CALL_BUILTIN_FAST"
BUILTIN_FAST_KEYWORDS_TARGET = "CALL_BUILTIN_FAST_WITH_KEYWORDS"
METHOD_DESCRIPTOR_FAST_TARGET = "CALL_METHOD_DESCRIPTOR_FAST"
METHOD_DESCRIPTOR_FAST_KEYWORDS_TARGET = (
    "CALL_METHOD_DESCRIPTOR_FAST_WITH_KEYWORDS"
)
METHOD_DESCRIPTOR_NOARGS_TARGET = "CALL_METHOD_DESCRIPTOR_NOARGS"
METHOD_DESCRIPTOR_O_TARGET = "CALL_METHOD_DESCRIPTOR_O"
ONE_ARG_TYPE_TARGET = "CALL_TYPE_1"
ONE_ARG_STR_TARGET = "CALL_STR_1"
ONE_ARG_TUPLE_TARGET = "CALL_TUPLE_1"
FIXED_BUILTIN_O_TARGET = "CALL_BUILTIN_O"
FIXED_LEN_TARGET = "CALL_LEN"


@dataclass(frozen=True)
class PythonCallTargets:
    direct_exact: str
    bound_exact: str
    direct_general: str
    bound_general: str


@dataclass(frozen=True)
class CallEvidence:
    callee: str
    arguments: tuple[str, ...]
    source_line: int


@dataclass(frozen=True)
class CacheWriteEvidence:
    writer: str
    target: str
    value: str
    source_line: int


@dataclass(frozen=True)
class DispatcherEvidence:
    source_file: str
    function: str
    function_source_line: int
    callable_binding: SourceBinding
    exact_function_condition: str
    exact_function_branch_line: int
    specialize_py_call: CallEvidence


@dataclass(frozen=True)
class BoundMethodDispatcherEvidence:
    source_file: str
    function: str
    function_source_line: int
    callable_binding: SourceBinding
    method_condition: str
    method_branch_line: int
    function_binding: SourceBinding
    function_condition: str
    function_branch_line: int
    specialize_py_call: CallEvidence


@dataclass(frozen=True)
class InstallationEvidence:
    source_file: str
    function: str
    function_source_line: int
    source_bindings: tuple[SourceBinding, ...]
    failure_checks: tuple[FailureCheck, ...]
    simple_function_condition: str
    simple_function_branch_line: int
    selector_facts: tuple[BranchFact, ...]
    selector_origin_line: int
    bound_method_selector_facts: tuple[BranchFact, ...]
    bound_method_selector_origin_line: int
    general_selector_facts: tuple[BranchFact, ...]
    general_selector_origin_line: int
    bound_method_general_selector_facts: tuple[BranchFact, ...]
    bound_method_general_selector_origin_line: int
    cache_write: CacheWriteEvidence
    install_call: CallEvidence
    final_return: str
    final_return_line: int


@dataclass(frozen=True)
class ExecutionEvidence:
    source_file: str
    opcode: str
    opcode_number: int
    source_line: int
    family: str
    deopt_target: str
    macro_parts: tuple[str, ...]
    guard_conditions: tuple[str, ...]
    guard_offset_expressions: tuple[tuple[str, ...], ...]
    runtime_effects: tuple[RuntimeEffect, ...]
    cache_name: str
    cache_size: int
    cache_uop: str
    fast_inputs: tuple[str, ...]
    fast_outputs: tuple[str, ...]
    trusted_contract: str


@dataclass(frozen=True)
class NonPyInstallationSiteEvidence:
    source_file: str
    function: str
    source_line: int
    branch_facts: tuple[BranchFact, ...]
    switch_cases: tuple[str, ...]


@dataclass(frozen=True)
class NonPyInstallationEvidence:
    sites: tuple[NonPyInstallationSiteEvidence, ...]


@dataclass(frozen=True)
class NonPyExecutionEvidence:
    source_file: str
    opcode: str
    opcode_number: int
    source_line: int
    family: str
    deopt_target: str
    macro_parts: tuple[str, ...]
    guard_conditions: tuple[str, ...]
    guard_offset_expressions: tuple[tuple[str, ...], ...]
    runtime_effects: tuple[RuntimeEffect, ...]
    fast_inputs: tuple[str, ...]
    fast_outputs: tuple[str, ...]
    trusted_contract: str


@dataclass(frozen=True)
class BuiltinInstallationEvidence:
    fast: NonPyInstallationSiteEvidence
    fast_with_keywords: NonPyInstallationSiteEvidence


@dataclass(frozen=True)
class BuiltinExecutionEvidence:
    fast: NonPyExecutionEvidence
    fast_with_keywords: NonPyExecutionEvidence


@dataclass(frozen=True)
class MethodDescriptorInstallationEvidence:
    fast: NonPyInstallationSiteEvidence
    fast_with_keywords: NonPyInstallationSiteEvidence
    noargs: NonPyInstallationSiteEvidence
    one_arg: NonPyInstallationSiteEvidence


@dataclass(frozen=True)
class MethodDescriptorExecutionEvidence:
    fast: NonPyExecutionEvidence
    fast_with_keywords: NonPyExecutionEvidence
    noargs: NonPyExecutionEvidence
    one_arg: NonPyExecutionEvidence


@dataclass(frozen=True)
class OneArgInstallationEvidence:
    type_one: NonPyInstallationSiteEvidence
    str_one: NonPyInstallationSiteEvidence
    tuple_one: NonPyInstallationSiteEvidence


@dataclass(frozen=True)
class OneArgExecutionEvidence:
    type_one: NonPyExecutionEvidence
    str_one: NonPyExecutionEvidence
    tuple_one: NonPyExecutionEvidence


@dataclass(frozen=True)
class FixedPurposeInstallationEvidence:
    function: str
    function_nonnull_check: FailureCheck
    one_argument_check: FailureCheck
    len_selector_check: FailureCheck
    builtin_o: NonPyInstallationSiteEvidence
    length: NonPyInstallationSiteEvidence


@dataclass(frozen=True)
class FixedPurposeExecutionEvidence:
    builtin_o: NonPyExecutionEvidence
    length: NonPyExecutionEvidence


@dataclass(frozen=True)
class InvalidationEvidence:
    source_file: str
    clear_function: str
    clear_line: int
    mutators: tuple[str, ...]
    mutator_clear_lines: tuple[int, ...]
    relevant_fields: tuple[str, ...]


@dataclass(frozen=True)
class CallConstructionReport:
    schema_version: int
    cpython_version: str
    commit: str
    dispatcher: DispatcherEvidence
    bound_method_dispatcher: BoundMethodDispatcherEvidence
    cache_layout_source: str
    cache_layout: tuple[CacheField, ...]
    cache_size: int
    installation: InstallationEvidence
    execution: ExecutionEvidence
    bound_method_execution: ExecutionEvidence
    general_execution: ExecutionEvidence
    bound_method_general_execution: ExecutionEvidence
    non_py_installation: NonPyInstallationEvidence
    non_py_execution: NonPyExecutionEvidence
    builtin_installation: BuiltinInstallationEvidence
    builtin_execution: BuiltinExecutionEvidence
    method_descriptor_installation: MethodDescriptorInstallationEvidence
    method_descriptor_execution: MethodDescriptorExecutionEvidence
    one_arg_installation: OneArgInstallationEvidence
    one_arg_execution: OneArgExecutionEvidence
    fixed_purpose_installation: FixedPurposeInstallationEvidence
    fixed_purpose_execution: FixedPurposeExecutionEvidence
    invalidation: InvalidationEvidence
    remaining_trusted_contracts: tuple[str, ...]
    source_effect_bindings: tuple[SourceEvidenceBinding, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _function_source_line(tokens: list[Any], name: str) -> int:
    for index, token in enumerate(tokens[:-1]):
        if token.text == name and tokens[index + 1].text == "(":
            return token.line
    raise CacheConstructionError(f"function definition not found: {name}")


def _if_blocks(
    tokens: list[Any],
) -> tuple[tuple[str, list[Any], int, int, int], ...]:
    blocks: list[tuple[str, list[Any], int, int, int]] = []
    for index, token in enumerate(tokens[:-1]):
        if token.text != "if" or tokens[index + 1].text != "(":
            continue
        condition_close = _matching(tokens, index + 1, "(", ")")
        body_open = condition_close + 1
        if body_open >= len(tokens) or tokens[body_open].text != "{":
            continue
        body_close = _matching(tokens, body_open, "{", "}")
        blocks.append(
            (
                _render(tokens[index + 2 : condition_close]),
                tokens[body_open + 1 : body_close],
                token.line,
                index,
                body_close,
            )
        )
    return tuple(blocks)


def _unique_if_block(
    tokens: list[Any], condition: str
) -> tuple[list[Any], int, int, int]:
    matches = [block for block in _if_blocks(tokens) if block[0] == condition]
    if len(matches) != 1:
        raise CacheConstructionError(
            f"expected one if ({condition}) block, got {len(matches)}"
        )
    _, body, line, start, close = matches[0]
    return body, line, start, close


def _unique_call(
    tokens: list[Any], callee: str, arguments: tuple[str, ...]
) -> CallEvidence:
    matches = [
        (token, tuple(_render(argument) for argument in call_arguments))
        for token, call_arguments in _calls(tokens, callee)
        if tuple(_render(argument) for argument in call_arguments) == arguments
    ]
    if len(matches) != 1:
        raise CacheConstructionError(
            f"expected one {callee}{arguments}, got {len(matches)}"
        )
    token, rendered = matches[0]
    return CallEvidence(callee, rendered, token.line)


def _binding_map(bindings: tuple[SourceBinding, ...]) -> dict[str, list[str]]:
    result: dict[str, list[str]] = {}
    for binding in bindings:
        result.setdefault(binding.name, []).append(binding.expression)
    return result


def _direct_returns(tokens: list[Any]) -> tuple[tuple[str, int, int], ...]:
    returns: list[tuple[str, int, int]] = []
    depth = 0
    for index, token in enumerate(tokens):
        if token.text == "{":
            depth += 1
        elif token.text == "}":
            depth -= 1
        elif token.text == "return" and depth == 0:
            end = next(
                (
                    cursor
                    for cursor in range(index + 1, len(tokens))
                    if tokens[cursor].text == ";"
                ),
                None,
            )
            if end is None:
                raise CacheConstructionError(
                    f"unterminated return at line {token.line}"
                )
            returns.append((_render(tokens[index + 1 : end]), token.line, index))
    return tuple(returns)


def _dispatcher_evidence(tokens: list[Any]) -> DispatcherEvidence:
    function = "_Py_Specialize_Call"
    body = _function_body(tokens, function)
    bindings = _source_bindings(body, {"callable"})
    if _binding_map(bindings) != {
        "callable": ["PyStackRef_AsPyObjectBorrow ( callable_st )"]
    }:
        raise CacheConstructionError("CALL dispatcher callable binding changed")
    condition = "PyFunction_Check ( callable )"
    branch, line, _, _ = _unique_if_block(body, condition)
    call = _unique_call(
        branch,
        "specialize_py_call",
        ("( PyFunctionObject * ) callable", "instr", "nargs", "false"),
    )
    return DispatcherEvidence(
        source_file="Python/specialize.c",
        function=function,
        function_source_line=_function_source_line(tokens, function),
        callable_binding=bindings[0],
        exact_function_condition=condition,
        exact_function_branch_line=line,
        specialize_py_call=call,
    )


def _bound_method_dispatcher_evidence(
    tokens: list[Any],
) -> BoundMethodDispatcherEvidence:
    function = "_Py_Specialize_Call"
    body = _function_body(tokens, function)
    bindings = _source_bindings(body, {"callable"})
    if _binding_map(bindings) != {
        "callable": ["PyStackRef_AsPyObjectBorrow ( callable_st )"]
    }:
        raise CacheConstructionError("CALL dispatcher callable binding changed")

    method_condition = "PyMethod_Check ( callable )"
    method_body, method_line, _, _ = _unique_if_block(body, method_condition)
    function_bindings = _source_bindings(method_body, {"func"})
    if _binding_map(function_bindings) != {
        "func": ["( ( PyMethodObject * ) callable ) -> im_func"]
    }:
        raise CacheConstructionError("CALL bound-method function binding changed")
    function_condition = "PyFunction_Check ( func )"
    function_body, function_line, _, _ = _unique_if_block(
        method_body, function_condition
    )
    call = _unique_call(
        function_body,
        "specialize_py_call",
        ("( PyFunctionObject * ) func", "instr", "nargs", "true"),
    )
    return BoundMethodDispatcherEvidence(
        source_file="Python/specialize.c",
        function=function,
        function_source_line=_function_source_line(tokens, function),
        callable_binding=bindings[0],
        method_condition=method_condition,
        method_branch_line=method_line,
        function_binding=function_bindings[0],
        function_condition=function_condition,
        function_branch_line=function_line,
        specialize_py_call=call,
    )
def _discover_python_call_targets(
    installation_report: InstallationReport,
) -> PythonCallTargets:
    expected_paths = {
        (
            ("argcount == nargs + bound_method", True),
            ("bound_method", False),
        ): "direct_exact",
        (
            ("argcount == nargs + bound_method", True),
            ("bound_method", True),
        ): "bound_exact",
        (
            ("argcount == nargs + bound_method", False),
            ("bound_method", False),
        ): "direct_general",
        (
            ("argcount == nargs + bound_method", False),
            ("bound_method", True),
        ): "bound_general",
    }
    sites = tuple(
        site
        for site in installation_report.sites
        if site.function == "specialize_py_call"
    )
    if len(sites) != 1:
        raise CacheConstructionError(
            f"expected one Python-call installation site, got {len(sites)}"
        )
    discovered: dict[str, str] = {}
    for provenance in sites[0].target_provenance:
        path = tuple(
            (fact.condition, fact.branch_taken)
            for fact in provenance.branch_facts
        )
        field = expected_paths.get(path)
        if field is None:
            continue
        if field in discovered:
            raise CacheConstructionError(
                f"duplicate Python-call selector path: {field}"
            )
        discovered[field] = provenance.target
    if set(discovered) != set(expected_paths.values()):
        raise CacheConstructionError(
            f"Python-call selector routes incomplete: {sorted(discovered)}"
        )
    if len(set(discovered.values())) != 4:
        raise CacheConstructionError("Python-call selector targets are not distinct")
    return PythonCallTargets(**discovered)


def _installation_evidence(
    cpython_root: Path,
    tokens: list[Any],
    installation_report: InstallationReport,
    targets: PythonCallTargets,
) -> InstallationEvidence:
    function = "specialize_py_call"
    body = _function_body(tokens, function)
    bindings = _source_bindings(
        body, {"cache", "code", "kind", "argcount", "version", "opcode"}
    )
    expected_bindings = {
        "cache": ["( _PyCallCache * ) ( instr + 1 )"],
        "code": ["( PyCodeObject * ) func -> func_code"],
        "kind": ["function_kind ( code )"],
        "argcount": ["- 1", "code -> co_argcount"],
        "version": ["_PyFunction_GetVersionForCurrentState ( func )"],
        "opcode": [
            f"bound_method ? {targets.bound_exact} : {targets.direct_exact}",
            f"bound_method ? {targets.bound_general} : {targets.direct_general}",
        ],
    }
    if _binding_map(bindings) != expected_bindings:
        raise CacheConstructionError("CALL Python installation dataflow changed")

    failures = _failure_checks(body)
    retained_failures = (
        (
            "! _PyInterpreterState_IsSpecializationEnabled "
            "( _PyInterpreterState_GET ( ) )",
            "- 1",
            "SPEC_FAIL_CALL_PEP_523",
        ),
        (
            "func -> vectorcall != _PyFunction_Vectorcall",
            "- 1",
            "SPEC_FAIL_CALL_VECTORCALL",
        ),
        (
            "kind == SPEC_FAIL_CODE_NOT_OPTIMIZED",
            "- 1",
            "SPEC_FAIL_CODE_NOT_OPTIMIZED",
        ),
        (
            "! _PyFunction_IsVersionValid ( version )",
            "- 1",
            "SPEC_FAIL_OUT_OF_VERSIONS",
        ),
    )
    direct_eval_frame_failures = (
        (
            "_PyInterpreterState_GET ( ) -> eval_frame",
            "- 1",
            "SPEC_FAIL_CALL_PEP_523",
        ),
        *retained_failures[1:],
    )
    actual_failures = tuple(
        (
            check.condition,
            check.failure_return,
            check.specialization_failure,
        )
        for check in failures
    )
    if actual_failures not in {
        retained_failures,
        direct_eval_frame_failures,
    }:
        raise CacheConstructionError("CALL Python installation failures changed")

    simple_condition = "kind == SIMPLE_FUNCTION"
    simple_body, simple_line, _, _ = _unique_if_block(body, simple_condition)
    simple_bindings = _source_bindings(simple_body, {"argcount"})
    if _binding_map(simple_bindings) != {"argcount": ["code -> co_argcount"]}:
        raise CacheConstructionError("CALL exact-arity source branch changed")

    sites = [
        site
        for site in installation_report.sites
        if site.function == function
        and set(site.target_candidates)
        == {
            targets.direct_exact,
            targets.bound_exact,
            targets.direct_general,
            targets.bound_general,
        }
    ]
    if len(sites) != 1:
        raise CacheConstructionError(
            f"expected one Python-call installation site, got {len(sites)}"
        )
    site = sites[0]
    def selector_path(
        target: str, expected: tuple[tuple[str, bool], ...]
    ) -> Any:
        provenance = [
            item for item in site.target_provenance if item.target == target
        ]
        if len(provenance) != 1:
            raise CacheConstructionError(
                f"{target} selector provenance changed"
            )
        path = provenance[0]
        actual = tuple(
            (fact.condition, fact.branch_taken)
            for fact in path.branch_facts
        )
        if actual != expected:
            raise CacheConstructionError(f"{target} selector facts changed")
        return path

    target_path = selector_path(
        targets.direct_exact,
        (
            ("argcount == nargs + bound_method", True),
            ("bound_method", False),
        ),
    )
    bound_method_path = selector_path(
        targets.bound_exact,
        (
            ("argcount == nargs + bound_method", True),
            ("bound_method", True),
        ),
    )
    general_path = selector_path(
        targets.direct_general,
        (
            ("argcount == nargs + bound_method", False),
            ("bound_method", False),
        ),
    )
    bound_method_general_path = selector_path(
        targets.bound_general,
        (
            ("argcount == nargs + bound_method", False),
            ("bound_method", True),
        ),
    )

    cache_call = _unique_call(
        body, "write_u32", ("cache -> func_version", "version")
    )
    cache_write = CacheWriteEvidence(
        writer=cache_call.callee,
        target=cache_call.arguments[0],
        value=cache_call.arguments[1],
        source_line=cache_call.source_line,
    )
    install_call = _unique_call(body, "specialize", ("instr", "opcode"))
    direct_returns = _direct_returns(body)
    if tuple(value for value, _, _ in direct_returns) != ("0",):
        raise CacheConstructionError("CALL Python installation final return changed")
    final_return, final_line, _ = direct_returns[0]
    version_line = next(
        binding.source_line for binding in bindings if binding.name == "version"
    )
    version_failure_line = failures[-1].source_line
    if not (
        version_line
        < version_failure_line
        < cache_write.source_line
        < target_path.origin_line
        < install_call.source_line
        < final_line
    ):
        raise CacheConstructionError("CALL cache/selector/install ordering changed")

    return InstallationEvidence(
        source_file="Python/specialize.c",
        function=function,
        function_source_line=_function_source_line(tokens, function),
        source_bindings=bindings,
        failure_checks=failures,
        simple_function_condition=simple_condition,
        simple_function_branch_line=simple_line,
        selector_facts=target_path.branch_facts,
        selector_origin_line=target_path.origin_line,
        bound_method_selector_facts=bound_method_path.branch_facts,
        bound_method_selector_origin_line=bound_method_path.origin_line,
        general_selector_facts=general_path.branch_facts,
        general_selector_origin_line=general_path.origin_line,
        bound_method_general_selector_facts=
            bound_method_general_path.branch_facts,
        bound_method_general_selector_origin_line=
            bound_method_general_path.origin_line,
        cache_write=cache_write,
        install_call=install_call,
        final_return=final_return,
        final_return_line=final_line,
    )


def _validate_frame_stack_protocol(body: str, target: str) -> None:
    """Compatibility wrapper around the shared atomic stack-sync contract."""

    try:
        analyze_frame_stack_sync(body)
    except FrameStackSyncError as error:
        raise CacheConstructionError(
            f"{target} frame stack synchronization changed"
        ) from error


def _execution_evidence(
    session: Any, target: str, variant: str
) -> ExecutionEvidence:
    rule = extract_from_session(session, target)
    recorded_exact_direct_parts = (
        "_RECORD_CALLABLE", "unused/1", "_CHECK_PEP_523",
        "_CHECK_FUNCTION_VERSION", "_CHECK_FUNCTION_EXACT_ARGS",
        "_CHECK_STACK_SPACE", "_CHECK_RECURSION_REMAINING",
        "_INIT_CALL_PY_EXACT_ARGS", "_SAVE_RETURN_OFFSET", "_PUSH_FRAME",
    )
    recorded_exact_bound_parts = (
        "_RECORD_BOUND_METHOD", "unused/1", "_CHECK_PEP_523",
        "_CHECK_CALL_BOUND_METHOD_EXACT_ARGS",
        "_INIT_CALL_BOUND_METHOD_EXACT_ARGS", "flush",
        "_CHECK_FUNCTION_VERSION", "_CHECK_FUNCTION_EXACT_ARGS",
        "_CHECK_STACK_SPACE", "_CHECK_RECURSION_REMAINING",
        "_INIT_CALL_PY_EXACT_ARGS", "_SAVE_RETURN_OFFSET", "_PUSH_FRAME",
    )
    recorded_general_direct_parts = (
        "_RECORD_CALLABLE", "unused/1", "_CHECK_PEP_523",
        "_CHECK_FUNCTION_VERSION", "_CHECK_RECURSION_REMAINING",
        "_PY_FRAME_GENERAL", "_SAVE_RETURN_OFFSET", "_PUSH_FRAME",
    )
    recorded_general_bound_parts = (
        "_RECORD_BOUND_METHOD", "unused/1", "_CHECK_PEP_523",
        "_CHECK_METHOD_VERSION", "_EXPAND_METHOD", "flush",
        "_CHECK_RECURSION_REMAINING", "_PY_FRAME_GENERAL",
        "_SAVE_RETURN_OFFSET", "_PUSH_FRAME",
    )
    recorded_parts_by_variant = {
        "direct-exact": recorded_exact_direct_parts,
        "bound-exact": recorded_exact_bound_parts,
        "direct-general": recorded_general_direct_parts,
        "bound-general": recorded_general_bound_parts,
    }
    try:
        recorded_parts = recorded_parts_by_variant[variant]
    except KeyError as error:
        raise CacheConstructionError(
            f"unsupported CALL construction target: {target}"
        ) from error
    actual_parts = tuple(getattr(part, "name", "flush") for part in rule.parts)
    implicit_parts = recorded_parts[1:]
    if actual_parts == recorded_parts:
        expected_parts = recorded_parts
        pep523_condition = "IS_PEP523_HOOKED ( tstate )"
        expected_inputs = (
            ("func", "self", "args")
            if variant in ("direct-exact", "direct-general")
            else ("callable", "self", "args")
        )
        exact_frame_local = "pushed_frame"
    elif actual_parts == implicit_parts:
        expected_parts = implicit_parts
        pep523_condition = "tstate -> interp -> eval_frame"
        expected_inputs = ()
        exact_frame_local = "new_frame"
    else:
        raise CacheConstructionError(f"{target} expanded macro changed")
    if rule.family != "CALL" or rule.deopt.target != "CALL":
        raise CacheConstructionError(f"{target} family/deopt changed")
    exact_direct_guards = (
        (pep523_condition, ()),
        ("! PyFunction_Check ( callable_o )", ("oparg + 1",)),
        ("func -> func_version != func_version", ("oparg + 1",)),
        (
            "code -> co_argcount != oparg + "
            "( ! PyStackRef_IsNull ( self_or_null ) )",
            ("oparg + 1", "oparg"),
        ),
        (
            "! _PyThreadState_HasStackSpace "
            "( tstate , code -> co_framesize )",
            ("oparg + 1",),
        ),
        ("tstate -> py_recursion_remaining <= 1", ()),
    )
    exact_bound_guards = (
        (pep523_condition, ()),
        (
            "! PyStackRef_IsNull ( null )",
            ("oparg + 1", "oparg"),
        ),
        (
            "Py_TYPE ( PyStackRef_AsPyObjectBorrow ( callable ) ) "
            "!= & PyMethod_Type",
            ("oparg + 1", "oparg"),
        ),
    ) + exact_direct_guards[1:]
    general_direct_guards = (
        (pep523_condition, ()),
        ("! PyFunction_Check ( callable_o )", ("oparg + 1",)),
        ("func -> func_version != func_version", ("oparg + 1",)),
        ("tstate -> py_recursion_remaining <= 1", ()),
    )
    bound_offsets = ("oparg + 1", "oparg")
    general_bound_guards = (
        (pep523_condition, ()),
        ("Py_TYPE ( callable_o ) != & PyMethod_Type", bound_offsets),
        ("! PyFunction_Check ( func )", bound_offsets),
        (
            "( ( PyFunctionObject * ) func ) -> func_version "
            "!= func_version",
            bound_offsets,
        ),
        ("! PyStackRef_IsNull ( null )", bound_offsets),
        ("tstate -> py_recursion_remaining <= 1", ()),
    )
    expected_guards = {
        "direct-exact": exact_direct_guards,
        "bound-exact": exact_bound_guards,
        "direct-general": general_direct_guards,
        "bound-general": general_bound_guards,
    }[variant]
    actual_guards = tuple(
        (guard.condition, guard.stack_offset_expressions)
        for guard in rule.guards
    )
    if actual_guards != expected_guards:
        raise CacheConstructionError(f"{target} execution guards changed")
    if any(
        exit_condition.classification != "specialization_guard"
        for exit_condition in rule.exits
    ):
        raise CacheConstructionError(f"{target} exit classification changed")
    actual_runtime_effects = tuple(
        (
            effect.uop,
            effect.primitive,
            effect.condition,
            effect.classification,
        )
        for effect in rule.runtime_effects
    )
    expected_runtime_effects = (
        ()
        if variant in ("direct-exact", "bound-exact")
        else (("_PY_FRAME_GENERAL", "ERROR_NO_POP", None, "python_exception"),)
    )
    if actual_runtime_effects != expected_runtime_effects:
        raise CacheConstructionError(f"{target} runtime effects changed")

    cache_uop = (
        "_CHECK_METHOD_VERSION"
        if variant == "bound-general"
        else "_CHECK_FUNCTION_VERSION"
    )
    cache_parts = [
        part
        for part in rule.parts
        if isinstance(part, UopPart) and part.name == cache_uop
    ]
    if len(cache_parts) != 1 or tuple(
        (entry.name, entry.size) for entry in cache_parts[0].caches
    ) != (("func_version", 2),):
        raise CacheConstructionError(f"{target} cache operand changed")

    action = rule.fast_action
    if (
        action.kind != "macro"
        or action.uop != f"macro:{target}"
        or action.inputs != expected_inputs
        or action.outputs != ()
        or action.trusted_contract != f"trusted:macro:{target}"
    ):
        raise CacheConstructionError(f"{target} frame action changed")
    if variant in ("bound-exact", "bound-general"):
        for fragment in (
            "( ( PyMethodObject * ) callable_o ) -> im_self",
            "( ( PyMethodObject * ) callable_o ) -> im_func",
            "PyStackRef_CLOSE ( temp )",
        ):
            if fragment not in action.body:
                raise CacheConstructionError(
                    f"{target} lost bound-method evidence: {fragment}"
                )
    exact_frame_fragments = (
        "_PyFrame_PushUnchecked "
        "( tstate , callable , oparg + has_self , frame )",
        f"{exact_frame_local} -> localsplus [ 0 ] = self_or_null",
        "first_non_self_local [ i ] = args [ i ]",
    )
    general_frame_fragments = (
        "_PyEvalFramePushAndInit ( tstate , callable , locals , args , "
        "total_args , NULL , frame )",
        "if ( temp == NULL ) { ERROR_NO_POP ( ) ; }",
        "code_flags & CO_OPTIMIZED ? NULL",
    )
    shared_frame_fragments = (
        "frame -> return_offset = ( uint16_t ) "
        "( next_instr - this_instr )",
        "frame = tstate -> current_frame = temp",
        "tstate -> py_recursion_remaining --",
        "LOAD_IP ( 0 )",
    )
    frame_fragments = (
        exact_frame_fragments
        if variant in ("direct-exact", "bound-exact")
        else general_frame_fragments
    ) + shared_frame_fragments
    for fragment in frame_fragments:
        if fragment not in action.body:
            raise CacheConstructionError(f"{target} lost frame evidence: {fragment}")

    _validate_frame_stack_protocol(action.body, target)

    return ExecutionEvidence(
        source_file=rule.source.file,
        opcode=rule.name,
        opcode_number=rule.opcode,
        source_line=rule.source.line,
        family=rule.family,
        deopt_target=rule.deopt.target,
        macro_parts=expected_parts,
        guard_conditions=tuple(guard.condition for guard in rule.guards),
        guard_offset_expressions=tuple(
            guard.stack_offset_expressions for guard in rule.guards
        ),
        runtime_effects=rule.runtime_effects,
        cache_name="func_version",
        cache_size=2,
        cache_uop=cache_uop,
        fast_inputs=action.inputs,
        fast_outputs=action.outputs,
        trusted_contract=action.trusted_contract,
    )


def _non_py_installation_evidence(
    cpython_root: Path,
    installation_report: Any | None = None,
) -> NonPyInstallationEvidence:
    report = (
        build_installation_report(cpython_root)
        if installation_report is None
        else installation_report
    )
    sites = tuple(
        site
        for site in report.sites
        if NON_PY_TARGET in site.target_candidates
    )
    expected_functions = (
        "specialize_class_call",
        "specialize_method_descriptor",
        "specialize_c_call",
        "_Py_Specialize_Call",
    )
    if tuple(site.function for site in sites) != expected_functions:
        raise CacheConstructionError(
            f"{NON_PY_TARGET} installation routes changed"
        )
    expected_dispatch_facts = (
        ("PyCFunction_CheckExact ( callable )", False),
        ("PyFunction_Check ( callable )", False),
        ("PyType_Check ( callable )", False),
        ("Py_IS_TYPE ( callable , & PyMethodDescr_Type )", False),
        ("PyMethod_Check ( callable )", False),
    )
    evidence: list[NonPyInstallationSiteEvidence] = []
    for site in sites:
        if (
            site.source_file != "Python/specialize.c"
            or site.target_expression != NON_PY_TARGET
            or site.target_candidates != (NON_PY_TARGET,)
            or site.resolution != "direct"
        ):
            raise CacheConstructionError(
                f"{NON_PY_TARGET} direct installation changed in "
                f"{site.function}"
            )
        provenance = tuple(
            item for item in site.target_provenance
            if item.target == NON_PY_TARGET
        )
        if len(provenance) != 1:
            raise CacheConstructionError(
                f"{NON_PY_TARGET} provenance changed in {site.function}"
            )
        path = provenance[0]
        actual_facts = tuple(
            (fact.condition, fact.branch_taken)
            for fact in path.branch_facts
        )
        expected_facts = (
            expected_dispatch_facts
            if site.function == "_Py_Specialize_Call"
            else ()
        )
        if actual_facts != expected_facts:
            raise CacheConstructionError(
                f"{NON_PY_TARGET} branch facts changed in {site.function}"
            )
        evidence.append(
            NonPyInstallationSiteEvidence(
                source_file=site.source_file,
                function=site.function,
                source_line=site.source_line,
                branch_facts=path.branch_facts,
                switch_cases=path.switch_cases,
            )
        )
    return NonPyInstallationEvidence(sites=tuple(evidence))


def _non_py_execution_evidence(session: Any) -> NonPyExecutionEvidence:
    rule = extract_from_session(session, NON_PY_TARGET)
    retained_parts = (
        "_RECORD_CALLABLE",
        "unused/1",
        "unused/2",
        "_CHECK_IS_NOT_PY_CALLABLE",
        "_CALL_NON_PY_GENERAL",
        "_CHECK_PERIODIC_AT_END",
    )
    consuming_parts = (
        "unused/1",
        "unused/2",
        "_CHECK_IS_NOT_PY_CALLABLE",
        "_CALL_NON_PY_GENERAL",
        "_CHECK_PERIODIC",
    )
    actual_parts = tuple(getattr(part, "name", "flush") for part in rule.parts)
    if actual_parts == retained_parts:
        expected_parts = retained_parts
        expected_effects = (
            (
                "_CALL_NON_PY_GENERAL",
                "ERROR_IF",
                "res_o == NULL",
                "python_exception",
            ),
            (
                "_CHECK_PERIODIC_AT_END",
                "ERROR_IF",
                "err != 0",
                "python_exception",
            ),
        )
        action_fragments = (
            "assert ( opcode != INSTRUMENTED_CALL )",
            "if ( ! PyStackRef_IsNull ( self_or_null ) )",
            "arguments --",
            "total_args ++",
            "_Py_VectorCall_StackRefSteal",
            "PyStackRef_NULL",
            "ERROR_IF ( res_o == NULL )",
            "PyStackRef_FromPyObjectSteal ( res_o )",
        )
    elif actual_parts == consuming_parts:
        expected_parts = consuming_parts
        expected_effects = (
            (
                "_CALL_NON_PY_GENERAL",
                "ERROR_IF",
                "true",
                "python_exception",
            ),
            (
                "_CALL_NON_PY_GENERAL",
                "ERROR_IF",
                "res_o == NULL",
                "python_exception",
            ),
            (
                "_CHECK_PERIODIC",
                "ERROR_IF",
                "err != 0",
                "python_exception",
            ),
        )
        action_fragments = (
            "assert ( opcode != INSTRUMENTED_CALL )",
            "PyStackRef_AsPyObjectBorrow ( callable )",
            "if ( ! PyStackRef_IsNull ( self_or_null ) )",
            "arguments --",
            "total_args ++",
            "STACKREFS_TO_PYOBJECTS ( arguments , total_args , args_o )",
            "CONVERSION_FAILED ( args_o )",
            "DECREF_INPUTS ( )",
            "PyObject_Vectorcall",
            "PY_VECTORCALL_ARGUMENTS_OFFSET",
            "STACKREFS_TO_PYOBJECTS_CLEANUP ( args_o )",
            "ERROR_IF ( res_o == NULL )",
            "PyStackRef_FromPyObjectSteal ( res_o )",
        )
    else:
        raise CacheConstructionError(f"{NON_PY_TARGET} expanded macro changed")
    if rule.family != "CALL" or rule.deopt.target != "CALL":
        raise CacheConstructionError(f"{NON_PY_TARGET} family/deopt changed")
    expected_guards = (
        (
            "PyFunction_Check ( callable_o )",
            ("oparg + 1",),
        ),
        (
            "Py_TYPE ( callable_o ) == & PyMethod_Type",
            ("oparg + 1",),
        ),
    )
    actual_guards = tuple(
        (guard.condition, guard.stack_offset_expressions)
        for guard in rule.guards
    )
    if actual_guards != expected_guards:
        raise CacheConstructionError(
            f"{NON_PY_TARGET} execution guards changed"
        )
    if any(
        exit_condition.classification != "specialization_guard"
        for exit_condition in rule.exits
    ):
        raise CacheConstructionError(
            f"{NON_PY_TARGET} exit classification changed"
        )
    actual_effects = tuple(
        (
            effect.uop,
            effect.primitive,
            effect.condition,
            effect.classification,
        )
        for effect in rule.runtime_effects
    )
    if actual_effects != expected_effects:
        raise CacheConstructionError(
            f"{NON_PY_TARGET} runtime effects changed"
        )
    action = rule.fast_action
    if (
        action.kind != "uop"
        or action.uop != "_CALL_NON_PY_GENERAL"
        or action.inputs != ("callable", "self_or_null", "args")
        or action.outputs != ("res",)
        or action.trusted_contract != "trusted:uop:_CALL_NON_PY_GENERAL"
    ):
        raise CacheConstructionError(f"{NON_PY_TARGET} fast action changed")
    for fragment in action_fragments:
        if fragment not in action.body:
            raise CacheConstructionError(
                f"{NON_PY_TARGET} lost action evidence: {fragment}"
            )
    return NonPyExecutionEvidence(
        source_file=rule.source.file,
        opcode=rule.name,
        opcode_number=rule.opcode,
        source_line=rule.source.line,
        family=rule.family,
        deopt_target=rule.deopt.target,
        macro_parts=expected_parts,
        guard_conditions=tuple(guard.condition for guard in rule.guards),
        guard_offset_expressions=tuple(
            guard.stack_offset_expressions for guard in rule.guards
        ),
        runtime_effects=rule.runtime_effects,
        fast_inputs=action.inputs,
        fast_outputs=action.outputs,
        trusted_contract=action.trusted_contract,
    )


def _builtin_installation_evidence(
    cpython_root: Path,
    installation_report: Any | None = None,
) -> BuiltinInstallationEvidence:
    report = (
        build_installation_report(cpython_root)
        if installation_report is None
        else installation_report
    )

    def site_for(
        target: str, expected_switch_case: str
    ) -> NonPyInstallationSiteEvidence:
        matches = tuple(
            site for site in report.sites
            if target in site.target_candidates
        )
        if len(matches) != 1:
            raise CacheConstructionError(
                f"expected one {target} installation site, got {len(matches)}"
            )
        site = matches[0]
        if (
            site.source_file != "Python/specialize.c"
            or site.function != "specialize_c_call"
            or site.target_expression != target
            or site.target_candidates != (target,)
            or site.resolution != "direct"
            or site.switch_cases != (expected_switch_case,)
        ):
            raise CacheConstructionError(f"{target} installation changed")
        provenance = tuple(
            item for item in site.target_provenance if item.target == target
        )
        if len(provenance) != 1:
            raise CacheConstructionError(f"{target} provenance changed")
        path = provenance[0]
        if path.branch_facts or path.switch_cases != (expected_switch_case,):
            raise CacheConstructionError(f"{target} selector path changed")
        return NonPyInstallationSiteEvidence(
            source_file=site.source_file,
            function=site.function,
            source_line=site.source_line,
            branch_facts=path.branch_facts,
            switch_cases=path.switch_cases,
        )

    return BuiltinInstallationEvidence(
        fast=site_for(BUILTIN_FAST_TARGET, "METH_FASTCALL"),
        fast_with_keywords=site_for(
            BUILTIN_FAST_KEYWORDS_TARGET,
            "METH_FASTCALL | METH_KEYWORDS",
        ),
    )


def _builtin_execution_evidence_for(
    session: Any, target: str
) -> NonPyExecutionEvidence:
    specs = {
        BUILTIN_FAST_TARGET: (
            "_GUARD_CALLABLE_BUILTIN_FAST",
            "_CALL_BUILTIN_FAST",
            "METH_FASTCALL",
            "_Py_BuiltinCallFast_StackRef",
        ),
        BUILTIN_FAST_KEYWORDS_TARGET: (
            "_GUARD_CALLABLE_BUILTIN_FAST_WITH_KEYWORDS",
            "_CALL_BUILTIN_FAST_WITH_KEYWORDS",
            "( METH_FASTCALL | METH_KEYWORDS )",
            "_Py_BuiltinCallFastWithKeywords_StackRef",
        ),
    }
    try:
        guard_uop, action_uop, flags, helper = specs[target]
    except KeyError as error:
        raise CacheConstructionError(
            f"unsupported builtin CALL construction target: {target}"
        ) from error

    rule = extract_from_session(session, target)
    retained_parts = (
        "_RECORD_CALLABLE",
        "unused/1",
        "unused/2",
        guard_uop,
        action_uop,
        "_POP_TOP_OPARG",
        "_POP_TOP",
        "_CHECK_PERIODIC_AT_END",
    )
    actual_parts = tuple(getattr(part, "name", "flush") for part in rule.parts)
    consuming_parts = (
        "unused/1",
        "unused/2",
        action_uop,
        "_CHECK_PERIODIC",
    )
    if actual_parts == retained_parts:
        protocol = "retained-stackref-helper"
    elif actual_parts == consuming_parts:
        protocol = "consuming-pyobject-array"
    else:
        raise CacheConstructionError(f"{target} expanded macro changed")
    if rule.family != "CALL" or rule.deopt.target != "CALL":
        raise CacheConstructionError(f"{target} family/deopt changed")
    guard_offsets = (
        ("oparg + 1",)
        if protocol == "retained-stackref-helper"
        else ("oparg + 1", "oparg", "0")
    )
    expected_guards = (
        (
            f"! PyCFunction_CheckExact ( callable_o )",
            guard_offsets,
        ),
        (
            f"PyCFunction_GET_FLAGS ( callable_o ) != {flags}",
            guard_offsets,
        ),
    )
    actual_guards = tuple(
        (guard.condition, guard.stack_offset_expressions)
        for guard in rule.guards
    )
    if actual_guards != expected_guards:
        raise CacheConstructionError(f"{target} execution guards changed")
    exit_uop = (
        guard_uop if protocol == "retained-stackref-helper" else action_uop
    )
    exit_kind = (
        "EXIT_IF" if protocol == "retained-stackref-helper" else "DEOPT_IF"
    )
    if tuple(
        (item.uop, item.exit_kind, item.classification) for item in rule.exits
    ) != (
        (exit_uop, exit_kind, "specialization_guard"),
        (exit_uop, exit_kind, "specialization_guard"),
    ):
        raise CacheConstructionError(f"{target} exit classification changed")
    expected_effects = (
        (
            (action_uop, "ERROR_NO_POP", None, "python_exception"),
            (
                "_CHECK_PERIODIC_AT_END",
                "ERROR_IF",
                "err != 0",
                "python_exception",
            ),
        )
        if protocol == "retained-stackref-helper"
        else (
            (action_uop, "ERROR_IF", "true", "python_exception"),
            (action_uop, "ERROR_IF", "res_o == NULL", "python_exception"),
            (
                "_CHECK_PERIODIC",
                "ERROR_IF",
                "err != 0",
                "python_exception",
            ),
        )
    )
    actual_effects = tuple(
        (
            effect.uop,
            effect.primitive,
            effect.condition,
            effect.classification,
        )
        for effect in rule.runtime_effects
    )
    if actual_effects != expected_effects:
        raise CacheConstructionError(f"{target} runtime effects changed")
    action = rule.fast_action
    expected_outputs = (
        ("callable", "self_or_null", "args")
        if protocol == "retained-stackref-helper"
        else ("res",)
    )
    if (
        action.kind != "uop"
        or action.uop != action_uop
        or action.inputs != ("callable", "self_or_null", "args")
        or action.outputs != expected_outputs
        or action.trusted_contract != f"trusted:uop:{action_uop}"
    ):
        raise CacheConstructionError(f"{target} fast action changed")
    direct_helper = (
        "_PyCFunctionFast_CAST ( cfunc )"
        if target == BUILTIN_FAST_TARGET
        else "_PyCFunctionFastWithKeywords_CAST"
    )
    required_fragments = (
        (
            "if ( ! PyStackRef_IsNull ( self_or_null ) )",
            "arguments --",
            "total_args ++",
            helper,
            "if ( res_o == NULL ) { ERROR_NO_POP ( ) ; }",
            "callable = PyStackRef_FromPyObjectSteal ( res_o )",
            "PyStackRef_CLOSE ( temp )",
        )
        if protocol == "retained-stackref-helper"
        else (
            "if ( ! PyStackRef_IsNull ( self_or_null ) )",
            "arguments --",
            "total_args ++",
            direct_helper,
            "STACKREFS_TO_PYOBJECTS ( arguments , total_args , args_o )",
            "STACKREFS_TO_PYOBJECTS_CLEANUP ( args_o )",
            "DECREF_INPUTS ( )",
            "ERROR_IF ( res_o == NULL )",
            "res = PyStackRef_FromPyObjectSteal ( res_o )",
        )
    )
    for fragment in required_fragments:
        if fragment not in action.body:
            raise CacheConstructionError(
                f"{target} lost action evidence: {fragment}"
            )
    return NonPyExecutionEvidence(
        source_file=rule.source.file,
        opcode=rule.name,
        opcode_number=rule.opcode,
        source_line=rule.source.line,
        family=rule.family,
        deopt_target=rule.deopt.target,
        macro_parts=actual_parts,
        guard_conditions=tuple(guard.condition for guard in rule.guards),
        guard_offset_expressions=tuple(
            guard.stack_offset_expressions for guard in rule.guards
        ),
        runtime_effects=rule.runtime_effects,
        fast_inputs=action.inputs,
        fast_outputs=action.outputs,
        trusted_contract=action.trusted_contract,
    )


def _builtin_execution_evidence(session: Any) -> BuiltinExecutionEvidence:
    return BuiltinExecutionEvidence(
        fast=_builtin_execution_evidence_for(session, BUILTIN_FAST_TARGET),
        fast_with_keywords=_builtin_execution_evidence_for(
            session, BUILTIN_FAST_KEYWORDS_TARGET
        ),
    )


def _method_descriptor_installation_evidence(
    cpython_root: Path,
    installation_report: Any | None = None,
) -> MethodDescriptorInstallationEvidence:
    report = (
        build_installation_report(cpython_root)
        if installation_report is None
        else installation_report
    )

    def site_for(
        target: str, expected_switch_case: str
    ) -> NonPyInstallationSiteEvidence:
        matches = tuple(
            site for site in report.sites
            if target in site.target_candidates
        )
        if len(matches) != 1:
            raise CacheConstructionError(
                f"expected one {target} installation site, got {len(matches)}"
            )
        site = matches[0]
        if (
            site.source_file != "Python/specialize.c"
            or site.function != "specialize_method_descriptor"
            or site.target_expression != target
            or site.target_candidates != (target,)
            or site.resolution != "direct"
            or site.switch_cases != (expected_switch_case,)
        ):
            raise CacheConstructionError(f"{target} installation changed")
        provenance = tuple(
            item for item in site.target_provenance if item.target == target
        )
        if len(provenance) != 1:
            raise CacheConstructionError(f"{target} provenance changed")
        path = provenance[0]
        if path.branch_facts or path.switch_cases != (expected_switch_case,):
            raise CacheConstructionError(f"{target} selector path changed")
        return NonPyInstallationSiteEvidence(
            source_file=site.source_file,
            function=site.function,
            source_line=site.source_line,
            branch_facts=path.branch_facts,
            switch_cases=path.switch_cases,
        )

    return MethodDescriptorInstallationEvidence(
        fast=site_for(METHOD_DESCRIPTOR_FAST_TARGET, "METH_FASTCALL"),
        fast_with_keywords=site_for(
            METHOD_DESCRIPTOR_FAST_KEYWORDS_TARGET,
            "METH_FASTCALL | METH_KEYWORDS",
        ),
        noargs=site_for(METHOD_DESCRIPTOR_NOARGS_TARGET, "METH_NOARGS"),
        one_arg=site_for(METHOD_DESCRIPTOR_O_TARGET, "METH_O"),
    )


def _method_descriptor_execution_evidence_for(
    session: Any, target: str
) -> NonPyExecutionEvidence:
    retained_specs = {
        METHOD_DESCRIPTOR_FAST_TARGET: (
            "_GUARD_CALLABLE_METHOD_DESCRIPTOR_FAST",
            "_CALL_METHOD_DESCRIPTOR_FAST",
            "METH_FASTCALL",
            "total_args == 0",
            False,
            (
                "unused/1", "unused/2",
                "_GUARD_CALLABLE_METHOD_DESCRIPTOR_FAST",
                "_CALL_METHOD_DESCRIPTOR_FAST", "_POP_TOP_OPARG",
                "_POP_TOP", "_CHECK_PERIODIC_AT_END",
            ),
            ("callable", "self_or_null", "args"),
            (
                "_PyCFunctionFast_CAST",
                "_PyCallMethodDescriptorFast_StackRef",
            ),
        ),
        METHOD_DESCRIPTOR_FAST_KEYWORDS_TARGET: (
            "_GUARD_CALLABLE_METHOD_DESCRIPTOR_FAST_WITH_KEYWORDS",
            "_CALL_METHOD_DESCRIPTOR_FAST_WITH_KEYWORDS",
            "( METH_FASTCALL | METH_KEYWORDS )",
            "total_args == 0",
            False,
            (
                "_RECORD_CALLABLE", "unused/1", "unused/2",
                "_GUARD_CALLABLE_METHOD_DESCRIPTOR_FAST_WITH_KEYWORDS",
                "_CALL_METHOD_DESCRIPTOR_FAST_WITH_KEYWORDS",
                "_POP_TOP_OPARG", "_POP_TOP", "_CHECK_PERIODIC_AT_END",
            ),
            ("callable", "self_or_null", "args"),
            (
                "_PyCFunctionFastWithKeywords_CAST",
                "_PyCallMethodDescriptorFastWithKeywords_StackRef",
            ),
        ),
        METHOD_DESCRIPTOR_NOARGS_TARGET: (
            "_GUARD_CALLABLE_METHOD_DESCRIPTOR_NOARGS",
            "_CALL_METHOD_DESCRIPTOR_NOARGS",
            "METH_NOARGS",
            "total_args != 1",
            True,
            (
                "_RECORD_CALLABLE", "unused/1", "unused/2",
                "_GUARD_CALLABLE_METHOD_DESCRIPTOR_NOARGS",
                "_CHECK_RECURSION_LIMIT", "_CALL_METHOD_DESCRIPTOR_NOARGS",
                "_POP_TOP", "_POP_TOP", "_CHECK_PERIODIC_AT_END",
            ),
            ("res", "c", "s"),
            (
                "_PyCFunction_TrampolineCall ( cfunc , self , NULL )",
                "_Py_LeaveRecursiveCallTstate",
            ),
        ),
        METHOD_DESCRIPTOR_O_TARGET: (
            "_GUARD_CALLABLE_METHOD_DESCRIPTOR_O",
            "_CALL_METHOD_DESCRIPTOR_O",
            "METH_O",
            "total_args != 2",
            True,
            (
                "_RECORD_CALLABLE", "unused/1", "unused/2",
                "_GUARD_CALLABLE_METHOD_DESCRIPTOR_O",
                "_CHECK_RECURSION_LIMIT", "_CALL_METHOD_DESCRIPTOR_O",
                "_POP_TOP", "_POP_TOP", "_POP_TOP",
                "_CHECK_PERIODIC_AT_END",
            ),
            ("res", "c", "s", "a"),
            (
                "PyObject * arg = PyStackRef_AsPyObjectBorrow",
                "_PyCFunction_TrampolineCall ( cfunc , self , arg )",
                "_Py_LeaveRecursiveCallTstate",
            ),
        ),
    }
    try:
        (
            guard_uop,
            action_uop,
            flags,
            arity_condition,
            recursion_guard,
            expected_parts,
            expected_outputs,
            specific_fragments,
        ) = retained_specs[target]
    except KeyError as error:
        raise CacheConstructionError(
            f"unsupported method-descriptor CALL target: {target}"
        ) from error

    rule = extract_from_session(session, target)
    actual_parts = tuple(getattr(part, "name", "flush") for part in rule.parts)
    consuming_parts = (
        "unused/1",
        "unused/2",
        action_uop,
        "_CHECK_PERIODIC",
    )
    retained = actual_parts == expected_parts
    consuming = actual_parts == consuming_parts
    if not retained and not consuming:
        raise CacheConstructionError(f"{target} expanded macro changed")
    if rule.family != "CALL" or rule.deopt.target != "CALL":
        raise CacheConstructionError(f"{target} family/deopt changed")
    descriptor_offsets = ("oparg + 1", "oparg", "0")
    if retained:
        expected_guards = (
            (
                "! Py_IS_TYPE ( method , & PyMethodDescr_Type )",
                descriptor_offsets,
            ),
            (
                f"method -> d_method -> ml_flags != {flags}",
                descriptor_offsets,
            ),
            (arity_condition, descriptor_offsets),
            (
                "! Py_IS_TYPE ( self , method -> d_common . d_type )",
                descriptor_offsets,
            ),
        ) + (
            (("_Py_ReachedRecursionLimit ( tstate )", ()),)
            if recursion_guard else ()
        )
        expected_effects = (
            (action_uop, "ERROR_NO_POP", None, "python_exception"),
            (
                "_CHECK_PERIODIC_AT_END",
                "ERROR_IF",
                "err != 0",
                "python_exception",
            ),
        )
        required_fragments = (
            "PyMethodDescrObject * method",
            "PyObject * self",
            "if ( res_o == NULL ) { ERROR_NO_POP ( ) ; }",
        ) + specific_fragments
    else:
        consuming_specs = {
            METHOD_DESCRIPTOR_FAST_TARGET: (
                (
                    ("total_args == 0", descriptor_offsets),
                    (
                        "! Py_IS_TYPE ( method , & PyMethodDescr_Type )",
                        descriptor_offsets,
                    ),
                    ("meth -> ml_flags != METH_FASTCALL", descriptor_offsets),
                    (
                        "! Py_IS_TYPE ( self , method -> d_common . d_type )",
                        descriptor_offsets,
                    ),
                ),
                (
                    (action_uop, "ERROR_IF", "true", "python_exception"),
                    (
                        action_uop,
                        "ERROR_IF",
                        "res_o == NULL",
                        "python_exception",
                    ),
                    (
                        "_CHECK_PERIODIC",
                        "ERROR_IF",
                        "err != 0",
                        "python_exception",
                    ),
                ),
                (
                    "_PyCFunctionFast_CAST ( meth -> ml_meth )",
                    "STACKREFS_TO_PYOBJECTS ( arguments , total_args , args_o )",
                    "STACKREFS_TO_PYOBJECTS_CLEANUP ( args_o )",
                    "DECREF_INPUTS ( )",
                ),
            ),
            METHOD_DESCRIPTOR_FAST_KEYWORDS_TARGET: (
                (
                    ("total_args == 0", descriptor_offsets),
                    (
                        "! Py_IS_TYPE ( method , & PyMethodDescr_Type )",
                        descriptor_offsets,
                    ),
                    (
                        "meth -> ml_flags != ( METH_FASTCALL | METH_KEYWORDS )",
                        descriptor_offsets,
                    ),
                    ("! Py_IS_TYPE ( self , d_type )", descriptor_offsets),
                ),
                (
                    (action_uop, "ERROR_IF", "true", "python_exception"),
                    (
                        action_uop,
                        "ERROR_IF",
                        "res_o == NULL",
                        "python_exception",
                    ),
                    (
                        "_CHECK_PERIODIC",
                        "ERROR_IF",
                        "err != 0",
                        "python_exception",
                    ),
                ),
                (
                    "_PyCFunctionFastWithKeywords_CAST ( meth -> ml_meth )",
                    "STACKREFS_TO_PYOBJECTS ( arguments , total_args , args_o )",
                    "STACKREFS_TO_PYOBJECTS_CLEANUP ( args_o )",
                    "DECREF_INPUTS ( )",
                ),
            ),
            METHOD_DESCRIPTOR_NOARGS_TARGET: (
                (
                    ("total_args != 1", descriptor_offsets),
                    (
                        "! Py_IS_TYPE ( method , & PyMethodDescr_Type )",
                        descriptor_offsets,
                    ),
                    (
                        "! Py_IS_TYPE ( self , method -> d_common . d_type )",
                        descriptor_offsets,
                    ),
                    ("meth -> ml_flags != METH_NOARGS", descriptor_offsets),
                    (
                        "_Py_ReachedRecursionLimit ( tstate )",
                        descriptor_offsets,
                    ),
                ),
                (
                    (
                        action_uop,
                        "ERROR_IF",
                        "res_o == NULL",
                        "python_exception",
                    ),
                    (
                        "_CHECK_PERIODIC",
                        "ERROR_IF",
                        "err != 0",
                        "python_exception",
                    ),
                ),
                (
                    "assert ( oparg == 0 || oparg == 1 )",
                    "_PyCFunction_TrampolineCall ( cfunc , self , NULL )",
                    "_Py_LeaveRecursiveCallTstate ( tstate )",
                    "PyStackRef_CLOSE ( self_stackref )",
                    "DEAD ( args )",
                ),
            ),
            METHOD_DESCRIPTOR_O_TARGET: (
                (
                    ("total_args != 2", descriptor_offsets),
                    (
                        "! Py_IS_TYPE ( method , & PyMethodDescr_Type )",
                        descriptor_offsets,
                    ),
                    ("meth -> ml_flags != METH_O", descriptor_offsets),
                    (
                        "_Py_ReachedRecursionLimit ( tstate )",
                        descriptor_offsets,
                    ),
                    (
                        "! Py_IS_TYPE ( PyStackRef_AsPyObjectBorrow "
                        "( self_stackref ) , method -> d_common . d_type )",
                        descriptor_offsets,
                    ),
                ),
                (
                    (
                        action_uop,
                        "ERROR_IF",
                        "res_o == NULL",
                        "python_exception",
                    ),
                    (
                        "_CHECK_PERIODIC",
                        "ERROR_IF",
                        "err != 0",
                        "python_exception",
                    ),
                ),
                (
                    "_PyCFunction_TrampolineCall ( cfunc , "
                    "PyStackRef_AsPyObjectBorrow ( self_stackref ) , "
                    "PyStackRef_AsPyObjectBorrow ( arg_stackref ) )",
                    "_Py_LeaveRecursiveCallTstate ( tstate )",
                    "DECREF_INPUTS ( )",
                ),
            ),
        }
        expected_guards, expected_effects, specific_consuming = (
            consuming_specs[target]
        )
        expected_outputs = ("res",)
        required_fragments = (
            "PyMethodDescrObject * method",
            "ERROR_IF ( res_o == NULL )",
        ) + specific_consuming
    actual_guards = tuple(
        (guard.condition, guard.stack_offset_expressions)
        for guard in rule.guards
    )
    if actual_guards != expected_guards:
        raise CacheConstructionError(f"{target} execution guards changed")
    if any(
        exit_condition.classification != "specialization_guard"
        for exit_condition in rule.exits
    ):
        raise CacheConstructionError(f"{target} exit classification changed")
    actual_effects = tuple(
        (
            effect.uop,
            effect.primitive,
            effect.condition,
            effect.classification,
        )
        for effect in rule.runtime_effects
    )
    if actual_effects != expected_effects:
        raise CacheConstructionError(f"{target} runtime effects changed")
    action = rule.fast_action
    if (
        action.kind != "uop"
        or action.uop != action_uop
        or action.inputs != ("callable", "self_or_null", "args")
        or action.outputs != expected_outputs
        or action.trusted_contract != f"trusted:uop:{action_uop}"
    ):
        raise CacheConstructionError(f"{target} fast action changed")
    for fragment in required_fragments:
        if fragment not in action.body:
            raise CacheConstructionError(
                f"{target} lost action evidence: {fragment}"
            )
    return NonPyExecutionEvidence(
        source_file=rule.source.file,
        opcode=rule.name,
        opcode_number=rule.opcode,
        source_line=rule.source.line,
        family=rule.family,
        deopt_target=rule.deopt.target,
        macro_parts=actual_parts,
        guard_conditions=tuple(guard.condition for guard in rule.guards),
        guard_offset_expressions=tuple(
            guard.stack_offset_expressions for guard in rule.guards
        ),
        runtime_effects=rule.runtime_effects,
        fast_inputs=action.inputs,
        fast_outputs=action.outputs,
        trusted_contract=action.trusted_contract,
    )


def _method_descriptor_execution_evidence(
    session: Any,
) -> MethodDescriptorExecutionEvidence:
    return MethodDescriptorExecutionEvidence(
        fast=_method_descriptor_execution_evidence_for(
            session, METHOD_DESCRIPTOR_FAST_TARGET
        ),
        fast_with_keywords=_method_descriptor_execution_evidence_for(
            session, METHOD_DESCRIPTOR_FAST_KEYWORDS_TARGET
        ),
        noargs=_method_descriptor_execution_evidence_for(
            session, METHOD_DESCRIPTOR_NOARGS_TARGET
        ),
        one_arg=_method_descriptor_execution_evidence_for(
            session, METHOD_DESCRIPTOR_O_TARGET
        ),
    )


def _one_arg_installation_evidence(
    cpython_root: Path,
    installation_report: Any | None = None,
) -> OneArgInstallationEvidence:
    report = (
        build_installation_report(cpython_root)
        if installation_report is None
        else installation_report
    )
    expected_paths = {
        ONE_ARG_STR_TARGET: (
            ("tp -> tp_flags & Py_TPFLAGS_IMMUTABLETYPE", True),
            ("nargs == 1 && oparg == 1", True),
            ("tp == & PyUnicode_Type", True),
        ),
        ONE_ARG_TYPE_TARGET: (
            ("tp -> tp_flags & Py_TPFLAGS_IMMUTABLETYPE", True),
            ("nargs == 1 && oparg == 1", True),
            ("tp == & PyUnicode_Type", False),
            ("tp == & PyType_Type", True),
        ),
        ONE_ARG_TUPLE_TARGET: (
            ("tp -> tp_flags & Py_TPFLAGS_IMMUTABLETYPE", True),
            ("nargs == 1 && oparg == 1", True),
            ("tp == & PyUnicode_Type", False),
            ("tp == & PyType_Type", False),
            ("tp == & PyTuple_Type", True),
        ),
    }

    def site_for(target: str) -> NonPyInstallationSiteEvidence:
        matches = tuple(
            site for site in report.sites
            if target in site.target_candidates
        )
        if len(matches) != 1:
            raise CacheConstructionError(
                f"expected one {target} installation site, got {len(matches)}"
            )
        site = matches[0]
        if (
            site.source_file != "Python/specialize.c"
            or site.function != "specialize_class_call"
            or site.target_expression != target
            or site.target_candidates != (target,)
            or site.resolution != "direct"
            or site.switch_cases
        ):
            raise CacheConstructionError(f"{target} installation changed")
        provenance = tuple(
            item for item in site.target_provenance if item.target == target
        )
        if len(provenance) != 1:
            raise CacheConstructionError(f"{target} provenance changed")
        path = provenance[0]
        actual_path = tuple(
            (fact.condition, fact.branch_taken)
            for fact in path.branch_facts
        )
        if actual_path != expected_paths[target] or path.switch_cases:
            raise CacheConstructionError(f"{target} selector path changed")
        return NonPyInstallationSiteEvidence(
            source_file=site.source_file,
            function=site.function,
            source_line=site.source_line,
            branch_facts=path.branch_facts,
            switch_cases=path.switch_cases,
        )

    return OneArgInstallationEvidence(
        type_one=site_for(ONE_ARG_TYPE_TARGET),
        str_one=site_for(ONE_ARG_STR_TARGET),
        tuple_one=site_for(ONE_ARG_TUPLE_TARGET),
    )


def _one_arg_execution_evidence_for(
    session: Any, target: str
) -> NonPyExecutionEvidence:
    specs = {
        ONE_ARG_TYPE_TARGET: (
            "_GUARD_CALLABLE_TYPE_1",
            "_CALL_TYPE_1",
            "callable_o != ( PyObject * ) & PyType_Type",
            (
                "unused/1", "unused/2", "_GUARD_NOS_NULL",
                "_GUARD_CALLABLE_TYPE_1", "_CALL_TYPE_1", "_POP_TOP",
            ),
            (),
            ("Py_TYPE ( arg_o )",),
        ),
        ONE_ARG_STR_TARGET: (
            "_GUARD_CALLABLE_STR_1",
            "_CALL_STR_1",
            "callable_o != ( PyObject * ) & PyUnicode_Type",
            (
                "unused/1", "unused/2", "_GUARD_NOS_NULL",
                "_GUARD_CALLABLE_STR_1", "_CALL_STR_1", "_POP_TOP",
                "_CHECK_PERIODIC_AT_END",
            ),
            (
                ("_CALL_STR_1", "ERROR_NO_POP", None, "python_exception"),
                (
                    "_CHECK_PERIODIC_AT_END", "ERROR_IF", "err != 0",
                    "python_exception",
                ),
            ),
            ("PyObject_Str ( arg_o )", "PyStackRef_FromPyObjectSteal"),
        ),
        ONE_ARG_TUPLE_TARGET: (
            "_GUARD_CALLABLE_TUPLE_1",
            "_CALL_TUPLE_1",
            "callable_o != ( PyObject * ) & PyTuple_Type",
            (
                "unused/1", "unused/2", "_GUARD_NOS_NULL",
                "_GUARD_CALLABLE_TUPLE_1", "_CALL_TUPLE_1", "_POP_TOP",
                "_CHECK_PERIODIC_AT_END",
            ),
            (
                (
                    "_CALL_TUPLE_1", "ERROR_NO_POP", None,
                    "python_exception",
                ),
                (
                    "_CHECK_PERIODIC_AT_END", "ERROR_IF", "err != 0",
                    "python_exception",
                ),
            ),
            ("PySequence_Tuple ( arg_o )", "PyStackRef_FromPyObjectSteal"),
        ),
    }
    try:
        (
            callable_guard_uop,
            action_uop,
            callable_condition,
            expected_parts,
            expected_effects,
            action_fragments,
        ) = specs[target]
    except KeyError as error:
        raise CacheConstructionError(
            f"unsupported one-argument CALL target: {target}"
        ) from error

    rule = extract_from_session(session, target)
    actual_parts = tuple(getattr(part, "name", "flush") for part in rule.parts)
    consuming_parts = {
        ONE_ARG_TYPE_TARGET: (
            "unused/1", "unused/2", "_GUARD_NOS_NULL",
            "_GUARD_CALLABLE_TYPE_1", "_CALL_TYPE_1",
        ),
        ONE_ARG_STR_TARGET: (
            "unused/1", "unused/2", "_GUARD_NOS_NULL",
            "_GUARD_CALLABLE_STR_1", "_CALL_STR_1", "_CHECK_PERIODIC",
        ),
        ONE_ARG_TUPLE_TARGET: (
            "unused/1", "unused/2", "_GUARD_NOS_NULL",
            "_GUARD_CALLABLE_TUPLE_1", "_CALL_TUPLE_1", "_CHECK_PERIODIC",
        ),
    }[target]
    consuming = actual_parts == consuming_parts
    if actual_parts != expected_parts and not consuming:
        raise CacheConstructionError(f"{target} effect order changed")
    if rule.family != "CALL" or rule.deopt.target != "CALL":
        raise CacheConstructionError(f"{target} family/deopt changed")
    expected_guards = (
        ("_GUARD_NOS_NULL", "! PyStackRef_IsNull ( null )", ("1",)),
        (callable_guard_uop, callable_condition, ("2",)),
    )
    actual_guards = tuple(
        (guard.uop, guard.condition, guard.stack_offset_expressions)
        for guard in rule.guards
    )
    if actual_guards != expected_guards:
        raise CacheConstructionError(f"{target} execution guards changed")
    if any(
        exit_condition.classification != "specialization_guard"
        for exit_condition in rule.exits
    ):
        raise CacheConstructionError(f"{target} exit classification changed")
    actual_effects = tuple(
        (
            effect.uop,
            effect.primitive,
            effect.condition,
            effect.classification,
        )
        for effect in rule.runtime_effects
    )
    if consuming:
        expected_effects = (
            () if target == ONE_ARG_TYPE_TARGET else (
                (action_uop, "ERROR_IF", "res_o == NULL", "python_exception"),
                ("_CHECK_PERIODIC", "ERROR_IF", "err != 0", "python_exception"),
            )
        )
    if actual_effects != expected_effects:
        raise CacheConstructionError(f"{target} runtime effects changed")
    action = rule.fast_action
    if (
        action.kind != "uop"
        or action.uop != action_uop
        or action.inputs != ("callable", "null", "arg")
        or action.outputs != (("res",) if consuming else ("res", "a"))
        or action.trusted_contract != f"trusted:uop:{action_uop}"
    ):
        raise CacheConstructionError(f"{target} direct action changed")
    for fragment in ("assert ( oparg == 1 )",) + action_fragments:
        if fragment not in action.body:
            raise CacheConstructionError(
                f"{target} lost action evidence: {fragment}"
            )
    return NonPyExecutionEvidence(
        source_file=rule.source.file,
        opcode=rule.name,
        opcode_number=rule.opcode,
        source_line=rule.source.line,
        family=rule.family,
        deopt_target=rule.deopt.target,
        macro_parts=actual_parts,
        guard_conditions=tuple(guard.condition for guard in rule.guards),
        guard_offset_expressions=tuple(
            guard.stack_offset_expressions for guard in rule.guards
        ),
        runtime_effects=rule.runtime_effects,
        fast_inputs=action.inputs,
        fast_outputs=action.outputs,
        trusted_contract=action.trusted_contract,
    )


def _one_arg_execution_evidence(session: Any) -> OneArgExecutionEvidence:
    return OneArgExecutionEvidence(
        type_one=_one_arg_execution_evidence_for(
            session, ONE_ARG_TYPE_TARGET
        ),
        str_one=_one_arg_execution_evidence_for(session, ONE_ARG_STR_TARGET),
        tuple_one=_one_arg_execution_evidence_for(
            session, ONE_ARG_TUPLE_TARGET
        ),
    )


def _fixed_purpose_installation_evidence(
    cpython_root: Path,
    specialize_tokens: list[Any],
    installation_report: Any | None = None,
) -> FixedPurposeInstallationEvidence:
    report = (
        build_installation_report(cpython_root)
        if installation_report is None
        else installation_report
    )
    function_body = _function_body(specialize_tokens, "specialize_c_call")
    failures = _failure_checks(function_body)

    def unique_check(
        condition: str, failure_return: str, specialization_failure: str | None
    ) -> FailureCheck:
        matches = tuple(
            check for check in failures
            if check.condition == condition
            and check.failure_return == failure_return
            and check.specialization_failure == specialization_failure
            and not check.feature_condition
        )
        if len(matches) != 1:
            raise CacheConstructionError(
                f"specialize_c_call check changed: {condition}"
            )
        return matches[0]

    function_nonnull = unique_check(
        "PyCFunction_GET_FUNCTION ( callable ) == NULL",
        "1",
        "SPEC_FAIL_OTHER",
    )
    one_argument = unique_check(
        "nargs != 1",
        "1",
        "SPEC_FAIL_WRONG_NUMBER_ARGUMENTS",
    )
    selector_condition = (
        "callable == interp -> callable_cache . len && "
        "instr -> op . arg == 1"
    )
    len_selector = unique_check(selector_condition, "0", None)

    def site_for(target: str) -> NonPyInstallationSiteEvidence:
        matches = tuple(
            site for site in report.sites
            if target in site.target_candidates
        )
        if len(matches) != 1:
            raise CacheConstructionError(
                f"expected one {target} installation site, got {len(matches)}"
            )
        site = matches[0]
        if (
            site.source_file != "Python/specialize.c"
            or site.function != "specialize_c_call"
            or site.target_expression != target
            or site.target_candidates != (target,)
            or site.resolution != "direct"
            or site.switch_cases != ("METH_O",)
        ):
            raise CacheConstructionError(f"{target} installation changed")
        provenance = tuple(
            item for item in site.target_provenance if item.target == target
        )
        if len(provenance) != 1:
            raise CacheConstructionError(f"{target} provenance changed")
        path = provenance[0]
        expected_facts = (
            (BranchFact(selector_condition, True),)
            if target == FIXED_LEN_TARGET else ()
        )
        if (
            path.branch_facts != expected_facts
            or path.switch_cases != ("METH_O",)
        ):
            raise CacheConstructionError(f"{target} selector path changed")
        # The generic installation report records lexical branches.  The
        # preceding true branch returns, so reaching CALL_BUILTIN_O carries
        # the negative selector fact; the checked FailureCheck above makes
        # this dominance edge explicit in the construction certificate.
        branch_facts = (
            path.branch_facts
            if target == FIXED_LEN_TARGET
            else (BranchFact(selector_condition, False),)
        )
        return NonPyInstallationSiteEvidence(
            source_file=site.source_file,
            function=site.function,
            source_line=site.source_line,
            branch_facts=branch_facts,
            switch_cases=path.switch_cases,
        )

    length = site_for(FIXED_LEN_TARGET)
    builtin_o = site_for(FIXED_BUILTIN_O_TARGET)
    if not (
        function_nonnull.source_line < one_argument.source_line
        < len_selector.source_line < length.source_line
        < builtin_o.source_line
    ):
        raise CacheConstructionError(
            "specialize_c_call fixed-purpose dominance order changed"
        )
    return FixedPurposeInstallationEvidence(
        function="specialize_c_call",
        function_nonnull_check=function_nonnull,
        one_argument_check=one_argument,
        len_selector_check=len_selector,
        builtin_o=builtin_o,
        length=length,
    )


def _fixed_purpose_execution_evidence_for(
    session: Any, target: str
) -> NonPyExecutionEvidence:
    specs = {
        FIXED_BUILTIN_O_TARGET: (
            (
                "_RECORD_CALLABLE", "unused/1", "unused/2",
                "_GUARD_CALLABLE_BUILTIN_O", "_CHECK_RECURSION_LIMIT",
                "_CALL_BUILTIN_O", "_POP_TOP", "_POP_TOP",
                "_CHECK_PERIODIC_AT_END",
            ),
            (
                (
                    "_GUARD_CALLABLE_BUILTIN_O",
                    "! PyCFunction_CheckExact ( callable_o )",
                    ("oparg + 1", "oparg"),
                ),
                (
                    "_GUARD_CALLABLE_BUILTIN_O",
                    "PyCFunction_GET_FLAGS ( callable_o ) != METH_O",
                    ("oparg + 1", "oparg"),
                ),
                (
                    "_GUARD_CALLABLE_BUILTIN_O", "total_args != 1",
                    ("oparg + 1", "oparg"),
                ),
                (
                    "_CHECK_RECURSION_LIMIT",
                    "_Py_ReachedRecursionLimit ( tstate )", (),
                ),
            ),
            (
                (
                    "_CALL_BUILTIN_O", "ERROR_NO_POP", None,
                    "python_exception",
                ),
                (
                    "_CHECK_PERIODIC_AT_END", "ERROR_IF", "err != 0",
                    "python_exception",
                ),
            ),
            "_CALL_BUILTIN_O",
            ("callable", "self_or_null", "args"),
            ("res", "c", "s"),
            (
                "PyCFunction_GET_FUNCTION ( callable_o )",
                "_PyCFunction_TrampolineCall",
                "_Py_LeaveRecursiveCallTstate",
            ),
        ),
        FIXED_LEN_TARGET: (
            (
                "unused/1", "unused/2", "_GUARD_NOS_NULL",
                "_GUARD_CALLABLE_LEN", "_CALL_LEN", "_POP_TOP",
                "_POP_TOP",
            ),
            (
                (
                    "_GUARD_NOS_NULL", "! PyStackRef_IsNull ( null )",
                    ("1",),
                ),
                (
                    "_GUARD_CALLABLE_LEN",
                    "callable_o != interp -> callable_cache . len",
                    ("2",),
                ),
            ),
            (
                ("_CALL_LEN", "ERROR_NO_POP", None, "python_exception"),
                ("_CALL_LEN", "ERROR_NO_POP", None, "python_exception"),
            ),
            "_CALL_LEN",
            ("callable", "null", "arg"),
            ("res", "a", "c"),
            ("PyObject_Length ( arg_o )", "PyLong_FromSsize_t ( len_i )"),
        ),
    }
    try:
        (
            expected_parts, expected_guards, expected_effects, action_uop,
            action_inputs, action_outputs, action_fragments,
        ) = specs[target]
    except KeyError as error:
        raise CacheConstructionError(
            f"unsupported fixed-purpose CALL target: {target}"
        ) from error

    rule = extract_from_session(session, target)
    actual_parts = tuple(getattr(part, "name", "flush") for part in rule.parts)
    consuming_parts = {
        FIXED_BUILTIN_O_TARGET: (
            "unused/1", "unused/2", "_CALL_BUILTIN_O", "_CHECK_PERIODIC",
        ),
        FIXED_LEN_TARGET: (
            "unused/1", "unused/2", "_GUARD_NOS_NULL",
            "_GUARD_CALLABLE_LEN", "_CALL_LEN",
        ),
    }[target]
    consuming = actual_parts == consuming_parts
    if actual_parts != expected_parts and not consuming:
        raise CacheConstructionError(f"{target} effect order changed")
    if rule.family != "CALL" or rule.deopt.target != "CALL":
        raise CacheConstructionError(f"{target} family/deopt changed")
    actual_guards = tuple(
        (guard.uop, guard.condition, guard.stack_offset_expressions)
        for guard in rule.guards
    )
    if consuming and target == FIXED_BUILTIN_O_TARGET:
        expected_guards = (
            ("_CALL_BUILTIN_O", "total_args != 1", ("oparg + 1", "oparg", "0")),
            ("_CALL_BUILTIN_O", "! PyCFunction_CheckExact ( callable_o )", ("oparg + 1", "oparg", "0")),
            ("_CALL_BUILTIN_O", "PyCFunction_GET_FLAGS ( callable_o ) != METH_O", ("oparg + 1", "oparg", "0")),
            ("_CALL_BUILTIN_O", "_Py_ReachedRecursionLimit ( tstate )", ("oparg + 1", "oparg", "0")),
        )
    if actual_guards != expected_guards:
        raise CacheConstructionError(f"{target} execution guards changed")
    if any(
        exit_condition.classification != "specialization_guard"
        for exit_condition in rule.exits
    ):
        raise CacheConstructionError(f"{target} exit classification changed")
    actual_effects = tuple(
        (
            effect.uop, effect.primitive, effect.condition,
            effect.classification,
        )
        for effect in rule.runtime_effects
    )
    if consuming and target == FIXED_BUILTIN_O_TARGET:
        expected_effects = (
            ("_CALL_BUILTIN_O", "ERROR_IF", "res_o == NULL", "python_exception"),
            ("_CHECK_PERIODIC", "ERROR_IF", "err != 0", "python_exception"),
        )
    if actual_effects != expected_effects:
        raise CacheConstructionError(f"{target} runtime effects changed")
    action = rule.fast_action
    if (
        action.kind != "uop"
        or action.uop != action_uop
        or action.inputs != action_inputs
        or action.outputs != (("res",) if consuming else action_outputs)
        or action.trusted_contract != f"trusted:uop:{action_uop}"
    ):
        raise CacheConstructionError(f"{target} direct action changed")
    for fragment in action_fragments:
        if fragment not in action.body:
            raise CacheConstructionError(
                f"{target} lost action evidence: {fragment}"
            )
    return NonPyExecutionEvidence(
        source_file=rule.source.file,
        opcode=rule.name,
        opcode_number=rule.opcode,
        source_line=rule.source.line,
        family=rule.family,
        deopt_target=rule.deopt.target,
        macro_parts=actual_parts,
        guard_conditions=tuple(guard.condition for guard in rule.guards),
        guard_offset_expressions=tuple(
            guard.stack_offset_expressions for guard in rule.guards
        ),
        runtime_effects=rule.runtime_effects,
        fast_inputs=action.inputs,
        fast_outputs=action.outputs,
        trusted_contract=action.trusted_contract,
    )


def _fixed_purpose_execution_evidence(
    session: Any,
) -> FixedPurposeExecutionEvidence:
    return FixedPurposeExecutionEvidence(
        builtin_o=_fixed_purpose_execution_evidence_for(
            session, FIXED_BUILTIN_O_TARGET
        ),
        length=_fixed_purpose_execution_evidence_for(
            session, FIXED_LEN_TARGET
        ),
    )


def _invalidation_evidence(
    cpython_root: Path,
    *,
    bytecodes_source: Path | None = None,
    function_source: Path | None = None,
) -> InvalidationEvidence:
    report = build_version_invalidation_report(
        cpython_root,
        bytecodes_source=bytecodes_source,
        function_source=function_source,
    )
    function = report.function_invalidation
    mutators = tuple(mutator.function for mutator in function.mutators)
    expected_mutators = (
        "PyFunction_SetDefaults",
        "PyFunction_SetVectorcall",
        "PyFunction_SetKwDefaults",
        "PyFunction_SetClosure",
        "func_set_code",
        "func_set_defaults",
        "func_set_kwdefaults",
    )
    accepted_mutator_sets = (
        expected_mutators,
        expected_mutators + ("func_clear",),
    )
    if mutators not in accepted_mutator_sets:
        raise CacheConstructionError("CALL function invalidation set changed")
    return InvalidationEvidence(
        source_file=function.source_file,
        clear_function=function.clear_function,
        clear_line=function.cleared_assignment.source_line,
        mutators=mutators,
        mutator_clear_lines=tuple(
            line
            for mutator in function.mutators
            for line in mutator.clear_version_lines
        ),
        relevant_fields=tuple(
            sorted(
                {
                    field
                    for mutator in function.mutators
                    for field in mutator.relevant_fields
                }
            )
        ),
    )


def build_call_construction_report(cpython_root: Path) -> CallConstructionReport:
    session = analyze_cpython(cpython_root)
    for relative in (
        "Python/specialize.c",
        "Python/bytecodes.c",
        "Objects/funcobject.c",
        "Include/internal/pycore_code.h",
    ):
        if not (session.cpython_root / relative).is_file():
            raise ExtractionError(f"missing CALL source: {relative}")

    lexer = session.analyzer.lexer
    specialize_path = session.cpython_root / "Python" / "specialize.c"
    specialize_tokens = _significant(
        lexer.tokenize(
            specialize_path.read_text(), filename=str(specialize_path)
        ),
        lexer,
    )
    layout_path = session.cpython_root / "Include" / "internal" / "pycore_code.h"
    layout_tokens = _significant(
        lexer.tokenize(layout_path.read_text(), filename=str(layout_path)),
        lexer,
    )
    layout, cache_size = _cache_layout(layout_tokens, "_PyCallCache")
    if tuple(
        (field.name, field.c_type, field.offset, field.size) for field in layout
    ) != (
        ("counter", "_Py_BackoffCounter", 0, 1),
        ("func_version", "uint16_t", 1, 2),
    ) or cache_size != 3:
        raise CacheConstructionError("_PyCallCache layout changed")

    installation_report = build_installation_report(session.cpython_root)
    python_targets = _discover_python_call_targets(installation_report)

    non_py_execution = _non_py_execution_evidence(session)
    builtin_execution = _builtin_execution_evidence(session)
    method_descriptor_execution = _method_descriptor_execution_evidence(session)
    one_arg_execution = _one_arg_execution_evidence(session)
    fixed_purpose_execution = _fixed_purpose_execution_evidence(session)

    effect_index = SourceEffectIndex.build_all(
        session.cpython_root, lexer
    )
    frame_targets = (
        python_targets.direct_exact,
        python_targets.bound_exact,
        python_targets.direct_general,
        python_targets.bound_general,
    )
    source_effect_bindings = (
        *effect_index.bind_installed_targets("python-frame-call", frame_targets),
        *(
            effect_index.query_capability(ProofCapabilityQuery(
                capability=capability,
                installed_target=target,
                max_call_depth=3,
            ))
            for target in frame_targets
            for capability in (
                "recursion-counter-transition",
                "frame-entry-safety",
            )
        ),
        *effect_index.bind_installed_targets(
            "non-python-general-call", (non_py_execution.opcode,)
        ),
        *effect_index.bind_installed_targets(
            "builtin-fast-call",
            (
                builtin_execution.fast.opcode,
                builtin_execution.fast_with_keywords.opcode,
            ),
        ),
        *effect_index.bind_installed_targets(
            "method-descriptor-call",
            (
                method_descriptor_execution.fast.opcode,
                method_descriptor_execution.fast_with_keywords.opcode,
                method_descriptor_execution.noargs.opcode,
                method_descriptor_execution.one_arg.opcode,
            ),
        ),
        *effect_index.bind_installed_targets(
            "one-arg-builtin-class-call",
            (
                one_arg_execution.type_one.opcode,
                one_arg_execution.str_one.opcode,
                one_arg_execution.tuple_one.opcode,
            ),
        ),
        *effect_index.bind_installed_targets(
            "fixed-purpose-one-arg-call",
            (
                fixed_purpose_execution.builtin_o.opcode,
                fixed_purpose_execution.length.opcode,
            ),
        ),
    )

    return CallConstructionReport(
        schema_version=CALL_CONSTRUCTION_SCHEMA_VERSION,
        cpython_version=session.cpython_version,
        commit=session.commit,
        dispatcher=_dispatcher_evidence(specialize_tokens),
        bound_method_dispatcher=_bound_method_dispatcher_evidence(
            specialize_tokens
        ),
        cache_layout_source="Include/internal/pycore_code.h",
        cache_layout=layout,
        cache_size=cache_size,
        installation=_installation_evidence(
            session.cpython_root,
            specialize_tokens,
            installation_report,
            python_targets,
        ),
        execution=_execution_evidence(
            session, python_targets.direct_exact, "direct-exact"
        ),
        bound_method_execution=_execution_evidence(
            session, python_targets.bound_exact, "bound-exact"
        ),
        general_execution=_execution_evidence(
            session, python_targets.direct_general, "direct-general"
        ),
        bound_method_general_execution=_execution_evidence(
            session, python_targets.bound_general, "bound-general"
        ),
        non_py_installation=_non_py_installation_evidence(
            session.cpython_root
        ),
        non_py_execution=non_py_execution,
        builtin_installation=_builtin_installation_evidence(
            session.cpython_root
        ),
        builtin_execution=builtin_execution,
        method_descriptor_installation=
            _method_descriptor_installation_evidence(session.cpython_root),
        method_descriptor_execution=method_descriptor_execution,
        one_arg_installation=_one_arg_installation_evidence(
            session.cpython_root
        ),
        one_arg_execution=one_arg_execution,
        fixed_purpose_installation=_fixed_purpose_installation_evidence(
            session.cpython_root, specialize_tokens
        ),
        fixed_purpose_execution=fixed_purpose_execution,
        invalidation=_invalidation_evidence(session.cpython_root),
        remaining_trusted_contracts=(
            "matching function versions preserve the default Python "
            "vectorcall path and all call-critical function attributes",
            "_PyFrame_PushUnchecked argument transfer, return-offset save, "
            "and _PUSH_FRAME observe the same eventual Python result as "
            "generic vectorcall",
            "_PyEvalFramePushAndInit argument/default binding, including "
            "its Python exception outcome, plus frame transfer observes "
            "the same result as generic vectorcall",
            "with monitoring inactive, _Py_VectorCall_StackRefSteal and "
            "the generic CALL instrumentation wrapper have the same "
            "return or Python-exception outcome",
            "the shared _CHECK_PERIODIC_AT_END contract preserves its "
            "post-call Python exception outcome",
            "the exact-C-function fast and guard-selected generic routes "
            "present the same native entrypoint, self, argument vector, "
            "positional arity, and keyword names",
            "generic vectorcall recursion entry succeeds and its recursion "
            "state restoration is observationally balanced",
            "generic vectorcall function-result validation preserves the "
            "native result or produces an equivalent Python exception",
            "for an exact PyMethodDescr_Type callable, matching receiver "
            "type, arity, flags, and recursion guard make the direct "
            "method-descriptor helper equivalent to generic vectorcall",
            "for exact type/str/tuple builtin classes installed with one "
            "argument, the direct Py_TYPE/PyObject_Str/PySequence_Tuple "
            "path has the generic vectorcall outcome; CALL_TYPE_1 also "
            "relies on the excluded pending-periodic-exception profile",
            "for CALL_BUILTIN_O, specialize_c_call's non-null function "
            "check plus the direct METH_O trampoline has the generic "
            "vectorcall outcome",
            "for the source-identified builtin len callable installed at "
            "oparg one, PyObject_Length followed by exact-int boxing has "
            "the generic vectorcall outcome under the excluded allocation "
            "and pending-periodic-exception profile",
        ),
        source_effect_bindings=tuple(sorted(
            source_effect_bindings,
            key=lambda binding: (
                binding.capability,
                binding.source_effect_semantic_hash,
                binding.interprocedural_binding_hash,
            ),
        )),
    )
