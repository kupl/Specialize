from __future__ import annotations

from dataclasses import asdict, dataclass
import hashlib
from pathlib import Path
from typing import Any

from .cache_construction import (
    CacheConstructionError,
    SourceBinding,
    _calls,
    _failure_checks,
    _feature_contexts,
    _function_body,
    _matching,
    _render,
    _significant,
    _source_bindings,
)
from .extractor import ExtractionError, analyze_cpython, extract_from_session
from .frame_stack_sync import FrameStackSyncError, analyze_frame_stack_sync
from .installations import BranchFact, build_installation_report
from .version_invalidation import build_version_invalidation_report


SUBSCRIPT_GETITEM_CONSTRUCTION_SCHEMA_VERSION = 4
TARGET = "BINARY_OP_SUBSCR_GETITEM"


@dataclass(frozen=True)
class CallEvidence:
    callee: str
    arguments: tuple[str, ...]
    source_line: int


@dataclass(frozen=True)
class StoreEvidence:
    writer: str
    target: str
    value: str
    source_line: int


@dataclass(frozen=True)
class InstallationEvidence:
    source_file: str
    function: str
    function_source_line: int
    install_source_line: int
    switch_cases: tuple[str, ...]
    branch_facts: tuple[BranchFact, ...]
    source_bindings: tuple[SourceBinding, ...]
    lookup_call: CallEvidence
    function_kind_call: CallEvidence
    specialization_enabled_call: CallEvidence
    cache_constructor_call: CallEvidence
    install_call: CallEvidence
    exact_function_condition: str
    simple_two_arg_condition: str
    specialization_gate_protocol: str


@dataclass(frozen=True)
class CacheConstructorEvidence:
    source_file: str
    function: str
    function_source_line: int
    rejection_condition: str
    rejection_return: str
    rejection_source_line: int
    lock_begin_line: int
    lock_end_line: int
    source_bindings: tuple[SourceBinding, ...]
    version_getter: CallEvidence
    version_validator: CallEvidence
    pointer_store: StoreEvidence
    version_store: StoreEvidence
    success_guard: str
    success_guard_line: int
    final_return: str
    final_return_line: int
    excluded_feature_condition: str
    excluded_feature_context: tuple[str, ...]


@dataclass(frozen=True)
class ExecutionEvidence:
    source_file: str
    opcode: str
    opcode_number: int
    source_line: int
    family: str
    deopt_target: str
    macro_parts: tuple[str, ...]
    guard_uops: tuple[str, ...]
    guard_conditions: tuple[str, ...]
    guard_offsets: tuple[tuple[int, ...], ...]
    pointer_load: CallEvidence
    version_load: CallEvidence
    assertions: tuple[str, ...]
    fast_inputs: tuple[str, ...]
    fast_outputs: tuple[str, ...]
    trusted_contract: str
    execution_protocol: str
    has_recursion_guard: bool


@dataclass(frozen=True)
class SelectedSourceSlice:
    role: str
    source_file: str
    start_line: int
    end_line: int
    content_sha256: str
    semantic_fact: str


@dataclass(frozen=True)
class GenericRecursionEvidence:
    selected_call_chain: tuple[str, ...]
    selected_source_slices: tuple[SelectedSourceSlice, ...]
    mapping_dispatch_line: int
    mapping_slot_line: int
    vectorcall_line: int
    eval_vector_line: int
    eval_frame_line: int
    start_frame_line: int
    enter_recursive_line: int
    recursive_check_line: int
    recursion_error_line: int
    generic_entry_checks_recursion: bool
    specialized_push_decrements_without_check: bool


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
    state_predicate: str
    generic_observation: str
    specialized_observation: str
    witness_theorem: str
    bug_classification: bool


@dataclass(frozen=True)
class TypeInvalidationSite:
    function: str
    function_source_line: int
    version_clear_line: int
    pointer_clear: StoreEvidence
    pointer_clear_guard: str
    pointer_clear_guard_line: int
    recursive_lines: tuple[int, ...]


@dataclass(frozen=True)
class InvalidationEvidence:
    type_source_file: str
    type_sites: tuple[TypeInvalidationSite, ...]
    function_source_file: str
    function_clearer: str
    function_clear_line: int
    function_mutators: tuple[str, ...]
    function_mutator_clear_lines: tuple[int, ...]


@dataclass(frozen=True)
class SubscriptGetitemConstructionReport:
    schema_version: int
    cpython_version: str
    commit: str
    installation: InstallationEvidence
    cache_constructor: CacheConstructorEvidence
    execution: ExecutionEvidence
    generic_execution: GenericRecursionEvidence
    invalidation: InvalidationEvidence
    verification_result: VerificationResult
    verification_failure_regions: tuple[VerificationFailureRegion, ...]
    remaining_trusted_contracts: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _function_source_line(tokens: list[Any], name: str) -> int:
    for index, token in enumerate(tokens[:-1]):
        if token.text != name or tokens[index + 1].text != "(":
            continue
        return token.line
    raise CacheConstructionError(f"function definition not found: {name}")


def _function_span(tokens: list[Any], name: str) -> tuple[int, int, list[Any]]:
    matches: list[tuple[int, int, list[Any]]] = []
    for index, token in enumerate(tokens[:-1]):
        if token.text != name or tokens[index + 1].text != "(":
            continue
        parameters_close = _matching(tokens, index + 1, "(", ")")
        if (
            parameters_close + 1 >= len(tokens)
            or tokens[parameters_close + 1].text != "{"
        ):
            continue
        body_close = _matching(tokens, parameters_close + 1, "{", "}")
        matches.append(
            (
                token.line,
                tokens[body_close].line,
                tokens[parameters_close + 2 : body_close],
            )
        )
    if len(matches) != 1:
        raise CacheConstructionError(
            f"expected one function definition {name}, got {len(matches)}"
        )
    return matches[0]


def _dsl_block_span(
    tokens: list[Any], construct: str, argument: str
) -> tuple[int, int, list[Any]]:
    matches: list[tuple[int, int, list[Any]]] = []
    for index, token in enumerate(tokens[:-1]):
        if token.text != construct or tokens[index + 1].text != "(":
            continue
        close = _matching(tokens, index + 1, "(", ")")
        if _render(tokens[index + 2 : close]) != argument:
            continue
        if close + 1 >= len(tokens) or tokens[close + 1].text != "{":
            continue
        body_close = _matching(tokens, close + 1, "{", "}")
        matches.append(
            (
                token.line,
                tokens[body_close].line,
                tokens[close + 2 : body_close],
            )
        )
    if len(matches) != 1:
        raise CacheConstructionError(
            f"expected one {construct}({argument}) block, got {len(matches)}"
        )
    return matches[0]


def _source_slice(
    root: Path,
    role: str,
    source_file: str,
    start_line: int,
    end_line: int,
    semantic_fact: str,
) -> SelectedSourceSlice:
    path = root / source_file
    lines = path.read_text().splitlines(keepends=True)
    if (
        start_line < 1
        or end_line < start_line
        or end_line > len(lines)
    ):
        raise CacheConstructionError(
            f"invalid selected source slice {source_file}:{start_line}-{end_line}"
        )
    content = "".join(lines[start_line - 1 : end_line])
    return SelectedSourceSlice(
        role=role,
        source_file=source_file,
        start_line=start_line,
        end_line=end_line,
        content_sha256=hashlib.sha256(content.encode()).hexdigest(),
        semantic_fact=semantic_fact,
    )


def _one_call_line(
    tokens: list[Any], name: str, expected_arguments: tuple[str, ...]
) -> int:
    matches = tuple(
        token.line
        for token, arguments in _calls(tokens, name)
        if tuple(_render(argument) for argument in arguments)
        == expected_arguments
    )
    if len(matches) != 1:
        raise CacheConstructionError(
            f"expected one selected call {name}{expected_arguments}, "
            f"got {len(matches)}"
        )
    return matches[0]


def _contains_in_order(text: str, fragments: tuple[str, ...]) -> bool:
    position = -1
    for fragment in fragments:
        following = text.find(fragment, position + 1)
        if following < 0:
            return False
        position = following
    return True


def _unique_call(
    tokens: list[Any], callee: str, expected_arguments: tuple[str, ...]
) -> CallEvidence:
    matches = [
        (token, tuple(_render(argument) for argument in arguments))
        for token, arguments in _calls(tokens, callee)
        if tuple(_render(argument) for argument in arguments)
        == expected_arguments
    ]
    if len(matches) != 1:
        raise CacheConstructionError(
            f"expected one {callee}{expected_arguments}, got {len(matches)}"
        )
    token, arguments = matches[0]
    return CallEvidence(callee, arguments, token.line)


def _call_in_line_range(
    tokens: list[Any], callee: str, expected_arguments: tuple[str, ...],
    first_line: int, last_line: int
) -> CallEvidence:
    matches = [
        (token, tuple(_render(argument) for argument in arguments))
        for token, arguments in _calls(tokens, callee)
        if first_line <= token.line <= last_line
        and tuple(_render(argument) for argument in arguments)
        == expected_arguments
    ]
    if len(matches) != 1:
        raise CacheConstructionError(
            f"expected one {callee}{expected_arguments} between "
            f"lines {first_line}-{last_line}, got {len(matches)}"
        )
    token, arguments = matches[0]
    return CallEvidence(callee, arguments, token.line)


def _token_index(tokens: list[Any], target: Any) -> int:
    for index, token in enumerate(tokens):
        if token is target:
            return index
    raise CacheConstructionError("source token disappeared from its token stream")


def _unique_token_index(tokens: list[Any], text: str) -> int:
    matches = [index for index, token in enumerate(tokens) if token.text == text]
    if len(matches) != 1:
        raise CacheConstructionError(f"expected one {text}, got {len(matches)}")
    return matches[0]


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


def _direct_returns(tokens: list[Any]) -> tuple[tuple[str, int, int], ...]:
    returns: list[tuple[str, int, int]] = []
    depth = 0
    for index, token in enumerate(tokens):
        if token.text == "{":
            depth += 1
            continue
        if token.text == "}":
            depth -= 1
            continue
        if token.text != "return" or depth != 0:
            continue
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


def _call_feature_context(
    tokens: list[Any], callee: str, expected_arguments: tuple[str, ...]
) -> tuple[str, ...]:
    matches = [
        (token, tuple(_render(argument) for argument in arguments))
        for token, arguments in _calls(tokens, callee)
        if tuple(_render(argument) for argument in arguments)
        == expected_arguments
    ]
    if len(matches) != 1:
        raise CacheConstructionError(
            f"expected one {callee}{expected_arguments}, got {len(matches)}"
        )
    token, _ = matches[0]
    return _feature_contexts(tokens)[_token_index(tokens, token)]


def _store(
    tokens: list[Any], writer: str, target: str, value: str
) -> StoreEvidence:
    call = _unique_call(tokens, writer, (target, value))
    return StoreEvidence(writer, target, value, call.source_line)


def _binding_map(bindings: tuple[SourceBinding, ...]) -> dict[str, list[str]]:
    result: dict[str, list[str]] = {}
    for binding in bindings:
        result.setdefault(binding.name, []).append(binding.expression)
    return result


def _installation_evidence(
    session: Any, target: str
) -> InstallationEvidence:
    path = session.cpython_root / "Python" / "specialize.c"
    lexer = session.analyzer.lexer
    tokens = _significant(
        lexer.tokenize(path.read_text(), filename=str(path)), lexer
    )
    function = "_Py_Specialize_BinaryOp"
    body = _function_body(tokens, function)
    installation_report = build_installation_report(session.cpython_root)
    sites = [
        site
        for site in installation_report.sites
        if site.function == function
        and site.target_candidates == (target,)
        and site.resolution == "direct"
    ]
    if len(sites) != 1:
        raise CacheConstructionError(
            f"expected one direct {target} installation, got {len(sites)}"
        )
    site = sites[0]
    if site.switch_cases != ("NB_SUBSCR",):
        raise CacheConstructionError(f"{target} installation switch changed")
    if len(site.target_provenance) != 1:
        raise CacheConstructionError(f"{target} target provenance changed")
    provenance = site.target_provenance[0]

    interesting = {
        "container_type",
        "descriptor",
        "func",
        "fcode",
        "kind",
        "ht",
    }
    bindings = _source_bindings(body, interesting)
    expected_bindings = {
        "container_type": ["Py_TYPE ( lhs )"],
        "descriptor": [
            "_PyType_LookupRefAndVersion ( container_type , "
            "& _Py_ID ( __getitem__ ) , & tp_version )"
        ],
        "func": ["( PyFunctionObject * ) descriptor"],
        "fcode": ["( PyCodeObject * ) func -> func_code"],
        "kind": ["function_kind ( fcode )"],
        "ht": ["( PyHeapTypeObject * ) container_type"],
    }
    if _binding_map(bindings) != expected_bindings:
        raise CacheConstructionError(f"{target} installation dataflow changed")

    exact_condition = (
        "descriptor && Py_TYPE ( descriptor ) == & PyFunction_Type && "
        "container_type -> tp_flags & Py_TPFLAGS_HEAPTYPE"
    )
    specialization_enabled_condition = (
        "kind == SIMPLE_FUNCTION && fcode -> co_argcount == 2 && "
        "_PyInterpreterState_IsSpecializationEnabled "
        "( _PyInterpreterState_GET ( ) ) && "
        "_PyType_CacheGetItemForSpecialization "
        "( ht , descriptor , ( uint32_t ) tp_version )"
    )
    eval_frame_condition = (
        "kind == SIMPLE_FUNCTION && fcode -> co_argcount == 2 && "
        "! _PyInterpreterState_GET ( ) -> eval_frame && "
        "_PyType_CacheGetItemForSpecialization "
        "( ht , descriptor , ( uint32_t ) tp_version )"
    )
    fact_pairs = tuple(
        (fact.condition, fact.branch_taken) for fact in provenance.branch_facts
    )
    if fact_pairs == ((exact_condition, True), (specialization_enabled_condition, True)):
        simple_condition = specialization_enabled_condition
        specialization_gate_protocol = "specialization-enabled-api"
        specialization_gate_call = _unique_call(
            body,
            "_PyInterpreterState_IsSpecializationEnabled",
            ("_PyInterpreterState_GET ( )",),
        )
    elif fact_pairs == ((exact_condition, True), (eval_frame_condition, True)):
        simple_condition = eval_frame_condition
        specialization_gate_protocol = "direct-eval-frame-null"
        _, specialization_gate_line, _, _ = _unique_if_block(
            body, eval_frame_condition
        )
        specialization_gate_call = CallEvidence(
            "_PyInterpreterState_GET", (), specialization_gate_line
        )
    else:
        raise CacheConstructionError(f"{target} installation guards changed")

    return InstallationEvidence(
        source_file="Python/specialize.c",
        function=function,
        function_source_line=_function_source_line(tokens, function),
        install_source_line=site.source_line,
        switch_cases=site.switch_cases,
        branch_facts=provenance.branch_facts,
        source_bindings=bindings,
        lookup_call=_unique_call(
            body,
            "_PyType_LookupRefAndVersion",
            ("container_type", "& _Py_ID ( __getitem__ )", "& tp_version"),
        ),
        function_kind_call=_unique_call(body, "function_kind", ("fcode",)),
        specialization_enabled_call=specialization_gate_call,
        cache_constructor_call=_unique_call(
            body,
            "_PyType_CacheGetItemForSpecialization",
            ("ht", "descriptor", "( uint32_t ) tp_version"),
        ),
        install_call=_unique_call(body, "specialize", ("instr", target)),
        exact_function_condition=exact_condition,
        simple_two_arg_condition=simple_condition,
        specialization_gate_protocol=specialization_gate_protocol,
    )


def _cache_constructor_evidence(session: Any) -> CacheConstructorEvidence:
    path = session.cpython_root / "Objects" / "typeobject.c"
    lexer = session.analyzer.lexer
    tokens = _significant(
        lexer.tokenize(path.read_text(), filename=str(path)), lexer
    )
    function = "_PyType_CacheGetItemForSpecialization"
    body = _function_body(tokens, function)
    bindings = _source_bindings(body, {"can_cache", "func", "version"})
    expected_bindings = {
        "can_cache": [
            "( ( PyTypeObject * ) ht ) -> tp_version_tag == tp_version",
            "can_cache && _PyFunction_IsVersionValid ( version )",
            "can_cache && _PyObject_HasDeferredRefcount ( descriptor )",
        ],
        "func": ["( PyFunctionObject * ) descriptor"],
        "version": ["_PyFunction_GetVersionForCurrentState ( func )"],
    }
    if _binding_map(bindings) != expected_bindings:
        raise CacheConstructionError("getitem cache-constructor dataflow changed")

    failure_checks = _failure_checks(body)
    actual_failures = tuple(
        (
            check.condition,
            check.failure_return,
            check.specialization_failure,
            check.feature_condition,
        )
        for check in failure_checks
    )
    if actual_failures != (("! descriptor || ! tp_version", "0", None, ()),):
        raise CacheConstructionError("getitem cache rejection branch changed")

    success_body, success_line, success_start, success_close = _unique_if_block(
        body, "can_cache"
    )
    direct_returns = _direct_returns(body)
    if tuple(value for value, _, _ in direct_returns) != ("can_cache",):
        raise CacheConstructionError("getitem cache final return changed")
    _, final_return_line, final_return_index = direct_returns[0]

    gil_context = _call_feature_context(
        body, "_PyObject_HasDeferredRefcount", ("descriptor",)
    )
    if gil_context != ("defined(Py_GIL_DISABLED)",):
        raise CacheConstructionError(
            "getitem cache free-threaded condition changed"
        )

    pointer_store = _store(
        success_body,
        "FT_ATOMIC_STORE_PTR_RELEASE",
        "ht -> _spec_cache . getitem",
        "descriptor",
    )
    version_store = _store(
        success_body,
        "FT_ATOMIC_STORE_UINT32_RELAXED",
        "ht -> _spec_cache . getitem_version",
        "version",
    )
    if pointer_store != _store(
        body,
        "FT_ATOMIC_STORE_PTR_RELEASE",
        "ht -> _spec_cache . getitem",
        "descriptor",
    ) or version_store != _store(
        body,
        "FT_ATOMIC_STORE_UINT32_RELAXED",
        "ht -> _spec_cache . getitem_version",
        "version",
    ):
        raise CacheConstructionError("getitem cache writes escaped success branch")
    if pointer_store.source_line >= version_store.source_line:
        raise CacheConstructionError("getitem cache write order changed")

    lock_begin_index = _unique_token_index(body, "BEGIN_TYPE_LOCK")
    lock_end_index = _unique_token_index(body, "END_TYPE_LOCK")
    if not (
        failure_checks[0].source_line
        < body[lock_begin_index].line
        <= min(binding.source_line for binding in bindings)
        <= max(binding.source_line for binding in bindings)
        < pointer_store.source_line
        < version_store.source_line
        <= body[lock_end_index].line
        < final_return_line
    ):
        raise CacheConstructionError("getitem cache lock/write ordering changed")
    if not (
        lock_begin_index < success_start < success_close < lock_end_index
        < final_return_index
    ):
        raise CacheConstructionError("getitem cache success branch escaped type lock")

    return CacheConstructorEvidence(
        source_file="Objects/typeobject.c",
        function=function,
        function_source_line=_function_source_line(tokens, function),
        rejection_condition="! descriptor || ! tp_version",
        rejection_return=failure_checks[0].failure_return,
        rejection_source_line=failure_checks[0].source_line,
        lock_begin_line=body[lock_begin_index].line,
        lock_end_line=body[lock_end_index].line,
        source_bindings=bindings,
        version_getter=_unique_call(
            body, "_PyFunction_GetVersionForCurrentState", ("func",)
        ),
        version_validator=_unique_call(
            body, "_PyFunction_IsVersionValid", ("version",)
        ),
        pointer_store=pointer_store,
        version_store=version_store,
        success_guard="can_cache",
        success_guard_line=success_line,
        final_return="can_cache",
        final_return_line=final_return_line,
        excluded_feature_condition="Py_GIL_DISABLED",
        excluded_feature_context=gil_context,
    )


def _execution_evidence(session: Any, target: str) -> ExecutionEvidence:
    rule = extract_from_session(session, target)
    retained_prefix = (
        "_RECORD_NOS",
        "unused/5",
        "_CHECK_PEP_523",
        "_BINARY_OP_SUBSCR_CHECK_FUNC",
    )
    retained_suffix = (
        "_BINARY_OP_SUBSCR_INIT_CALL",
        "_PUSH_FRAME",
    )
    parts = tuple(part.name for part in rule.parts)
    has_recursion_guard = "_CHECK_RECURSION_REMAINING" in parts
    expected_parts = (
        *retained_prefix,
        *(("_CHECK_RECURSION_REMAINING",) if has_recursion_guard else ()),
        *retained_suffix,
    )
    all_deopt_parts = expected_parts[1:]
    if parts == expected_parts:
        execution_protocol = (
            "python-frame-entry-two-positional-guarded"
            if has_recursion_guard
            else "python-frame-entry-two-positional"
        )
        first_guard_condition = "IS_PEP523_HOOKED ( tstate )"
        guard_exit_kinds = (
            "DEOPT_IF", "EXIT_IF", "EXIT_IF", "EXIT_IF", "EXIT_IF"
        )
        action_inputs = ("nos", "tos")
    elif parts == all_deopt_parts:
        execution_protocol = (
            "python-frame-entry-two-positional-guarded-all-deopt"
            if has_recursion_guard
            else "python-frame-entry-two-positional-all-deopt"
        )
        first_guard_condition = "tstate -> interp -> eval_frame"
        guard_exit_kinds = ("DEOPT_IF",) * 5
        action_inputs = ()
    else:
        raise CacheConstructionError(f"{target} macro expansion changed")
    if rule.family != "BINARY_OP" or rule.deopt.target != "BINARY_OP":
        raise CacheConstructionError(f"{target} family/deopt changed")
    expected_guards = [
        ("_CHECK_PEP_523", first_guard_condition, (), guard_exit_kinds[0]),
        (
            "_BINARY_OP_SUBSCR_CHECK_FUNC",
            "! PyType_HasFeature ( tp , Py_TPFLAGS_HEAPTYPE )",
            (1,), guard_exit_kinds[1],
        ),
        ("_BINARY_OP_SUBSCR_CHECK_FUNC", "getitem_o == NULL", (1,), guard_exit_kinds[2]),
        (
            "_BINARY_OP_SUBSCR_CHECK_FUNC",
            "( ( PyFunctionObject * ) getitem_o ) -> func_version != cached_version",
            (1,), guard_exit_kinds[3],
        ),
        (
            "_BINARY_OP_SUBSCR_CHECK_FUNC",
            "! _PyThreadState_HasStackSpace ( tstate , code -> co_framesize )",
            (1,), guard_exit_kinds[4],
        ),
    ]
    if has_recursion_guard:
        expected_guards.append(
            (
                "_CHECK_RECURSION_REMAINING",
                "tstate -> py_recursion_remaining <= 1",
                (),
                "DEOPT_IF",
            )
        )
    actual_guards = tuple(
        (guard.uop, guard.condition, guard.stack_offsets, guard.exit_kind)
        for guard in rule.guards
    )
    if actual_guards != tuple(expected_guards):
        raise CacheConstructionError(f"{target} execution guards changed")
    if rule.runtime_effects:
        raise CacheConstructionError(f"{target} gained a modeled runtime effect")
    action = rule.fast_action
    if (
        action.kind != "macro"
        or action.uop != f"macro:{target}"
        or action.inputs != action_inputs
        or action.outputs != ()
        or action.trusted_contract != f"trusted:macro:{target}"
    ):
        raise CacheConstructionError(f"{target} control-transfer action changed")
    for fragment in (
        "FT_ATOMIC_LOAD_PTR_ACQUIRE ( ht -> _spec_cache . getitem )",
        "FT_ATOMIC_LOAD_UINT32_RELAXED ( ht -> _spec_cache . getitem_version )",
        "assert ( PyFunction_Check ( getitem_o ) )",
        "assert ( code -> co_argcount == 2 )",
        "_PyFrame_PushUnchecked ( tstate , getitem , 2 , frame )",
        "localsplus [ 0 ] = container",
        "localsplus [ 1 ] = sub",
        "frame -> return_offset = INSTRUCTION_SIZE",
        "frame = tstate -> current_frame = temp",
    ):
        if fragment not in action.body:
            raise CacheConstructionError(f"{target} lost action evidence: {fragment}")
    try:
        analyze_frame_stack_sync(action.body)
    except FrameStackSyncError as error:
        raise CacheConstructionError(
            f"{target} frame stack synchronization changed"
        ) from error

    source_path = session.cpython_root / rule.source.file
    lexer = session.analyzer.lexer
    tokens = _significant(
        lexer.tokenize(source_path.read_text(), filename=str(source_path)), lexer
    )
    expected_assertions = (
        "PyFunction_Check ( getitem_o )",
        "code -> co_argcount == 2",
    )
    for assertion in expected_assertions:
        _call_in_line_range(
            tokens,
            "assert",
            (assertion,),
            max(1, rule.source.line - 40),
            rule.source.line + 40,
        )
    return ExecutionEvidence(
        source_file=rule.source.file,
        opcode=rule.name,
        opcode_number=rule.opcode,
        source_line=rule.source.line,
        family=rule.family,
        deopt_target=rule.deopt.target,
        macro_parts=parts,
        guard_uops=tuple(guard.uop for guard in rule.guards),
        guard_conditions=tuple(guard.condition for guard in rule.guards),
        guard_offsets=tuple(guard.stack_offsets for guard in rule.guards),
        pointer_load=_unique_call(
            tokens,
            "FT_ATOMIC_LOAD_PTR_ACQUIRE",
            ("ht -> _spec_cache . getitem",),
        ),
        version_load=_unique_call(
            tokens,
            "FT_ATOMIC_LOAD_UINT32_RELAXED",
            ("ht -> _spec_cache . getitem_version",),
        ),
        assertions=expected_assertions,
        fast_inputs=action.inputs,
        fast_outputs=action.outputs,
        trusted_contract=action.trusted_contract,
        execution_protocol=execution_protocol,
        has_recursion_guard=has_recursion_guard,
    )


def _generic_recursion_evidence(
    session: Any, execution: ExecutionEvidence
) -> GenericRecursionEvidence:
    """Bind only the generic path reachable under the getitem installer.

    The path is intentionally not a whole-implementation parse.  The cache
    construction already restricts the descriptor to an exact, version-valid
    Python function.  Starting from that fact, this extractor follows only
    the NB_SUBSCR mapping slot, the generated ``slot_mp_subscript`` wrapper,
    Python vectorcall, frame evaluation, and its recursion boundary.
    """

    root = session.cpython_root
    lexer = session.analyzer.lexer

    def tokens(relative: str) -> list[Any]:
        path = root / relative
        return _significant(
            lexer.tokenize(path.read_text(), filename=str(path)), lexer
        )

    ceval_tokens = tokens("Python/ceval.c")
    bytecode_tokens = tokens("Python/bytecodes.c")
    macro_tokens = tokens("Python/ceval_macros.h")
    abstract_tokens = tokens("Objects/abstract.c")
    type_tokens = tokens("Objects/typeobject.c")
    call_tokens = tokens("Objects/call.c")
    call_header_tokens = tokens("Include/internal/pycore_call.h")

    dispatch_candidates = tuple(
        token.line
        for index, token in enumerate(ceval_tokens[:-4])
        if tuple(item.text for item in ceval_tokens[index : index + 5])
        == ("[", "NB_SUBSCR", "]", "=", "PyObject_GetItem")
    )
    if len(dispatch_candidates) != 1:
        raise CacheConstructionError("NB_SUBSCR dispatch binding changed")
    dispatch_line = dispatch_candidates[0]

    getitem_start, getitem_end, getitem_body = _function_span(
        abstract_tokens, "PyObject_GetItem"
    )
    getitem_text = _render(getitem_body)
    if not _contains_in_order(
        getitem_text,
        (
            "m = Py_TYPE ( o ) -> tp_as_mapping",
            "if ( m && m -> mp_subscript )",
            "item = m -> mp_subscript ( o , key )",
            "_Py_CheckSlotResult ( o , \"__getitem__\" , item != NULL )",
            "return item",
        ),
    ):
        raise CacheConstructionError(
            "guard-selected PyObject_GetItem mapping path changed"
        )
    mapping_slot_line = next(
        token.line
        for index, token in enumerate(getitem_body[:-3])
        if tuple(item.text for item in getitem_body[index : index + 4])
        == ("m", "->", "mp_subscript", "(")
    )

    slot_lines = tuple(
        token.line
        for token, arguments in _calls(type_tokens, "SLOT1")
        if tuple(_render(argument) for argument in arguments)
        == ("slot_mp_subscript", "__getitem__", "PyObject *")
    )
    if len(slot_lines) != 1:
        raise CacheConstructionError("slot_mp_subscript SLOT1 expansion changed")
    slot_line = slot_lines[0]

    method_start, method_end, method_body = _function_span(
        type_tokens, "vectorcall_method"
    )
    method_text = _render(method_body)
    if not _contains_in_order(
        method_text,
        (
            "self = args [ 0 ]",
            "unbound = lookup_method ( self , name , & cref . ref )",
            "if ( unbound >= 0 )",
            "func = PyStackRef_AsPyObjectBorrow ( cref . ref )",
            "retval = vectorcall_unbound ( tstate , unbound , func , args , nargs )",
            "return retval",
        ),
    ):
        raise CacheConstructionError("selected vectorcall_method path changed")

    unbound_start, unbound_end, unbound_body = _function_span(
        type_tokens, "vectorcall_unbound"
    )
    unbound_text = _render(unbound_body)
    if not _contains_in_order(
        unbound_text,
        (
            "nargsf = nargs",
            "if ( ! unbound )",
            "args ++",
            "nargsf = nargsf - 1 + PY_VECTORCALL_ARGUMENTS_OFFSET",
            "return _PyObject_VectorcallTstate ( tstate , func , args , nargsf , NULL )",
        ),
    ):
        raise CacheConstructionError("selected vectorcall_unbound path changed")
    vectorcall_line = _one_call_line(
        unbound_body,
        "_PyObject_VectorcallTstate",
        ("tstate", "func", "args", "nargsf", "NULL"),
    )

    object_vector_start, object_vector_end, object_vector_body = _function_span(
        call_header_tokens, "_PyObject_VectorcallTstate"
    )
    object_vector_text = _render(object_vector_body)
    if not _contains_in_order(
        object_vector_text,
        (
            "func = _PyVectorcall_FunctionInline ( callable )",
            "if ( func == NULL )",
            "res = func ( callable , args , nargsf , kwnames )",
            "return _Py_CheckFunctionResult ( tstate , callable , res , NULL )",
        ),
    ):
        raise CacheConstructionError("selected object vectorcall path changed")

    function_start, function_end, function_body = _function_span(
        call_tokens, "_PyFunction_Vectorcall"
    )
    function_text = _render(function_body)
    if (
        "assert ( PyFunction_Check ( func ) )" not in function_text
        or function_text.count("_PyEval_Vector ( tstate , f") != 2
    ):
        raise CacheConstructionError("Python function vectorcall path changed")
    eval_vector_line = min(
        token.line for token, _ in _calls(function_body, "_PyEval_Vector")
    )

    eval_start, eval_end, eval_body = _function_span(
        ceval_tokens, "_PyEval_Vector"
    )
    eval_text = _render(eval_body)
    if not _contains_in_order(
        eval_text,
        (
            "frame = _PyEvalFramePushAndInit",
            "if ( frame == NULL )",
            "return NULL",
            "return _PyEval_EvalFrame ( tstate , frame , 0 )",
        ),
    ):
        raise CacheConstructionError("selected Python frame evaluation changed")
    eval_frame_line = _one_call_line(
        eval_body, "_PyEval_EvalFrame", ("tstate", "frame", "0")
    )

    start_line, start_end, start_body = _dsl_block_span(
        bytecode_tokens, "label", "start_frame"
    )
    start_text = _render(start_body)
    if not _contains_in_order(
        start_text,
        (
            "too_deep = _Py_EnterRecursivePy ( tstate )",
            "if ( too_deep )",
            "goto exit_unwind_notrace",
        ),
    ):
        raise CacheConstructionError("start_frame recursion boundary changed")
    enter_line = _one_call_line(
        start_body, "_Py_EnterRecursivePy", ("tstate",)
    )

    enter_start, enter_end, enter_body = _function_span(
        macro_tokens, "_Py_EnterRecursivePy"
    )
    enter_text = _render(enter_body)
    if not _contains_in_order(
        enter_text,
        (
            "tstate -> py_recursion_remaining -- <= 0",
            "_Py_CheckRecursiveCallPy ( tstate )",
        ),
    ):
        raise CacheConstructionError("Python recursion entry predicate changed")
    recursive_check_line = _one_call_line(
        enter_body, "_Py_CheckRecursiveCallPy", ("tstate",)
    )

    check_start, check_end, check_body = _function_span(
        ceval_tokens, "_Py_CheckRecursiveCallPy"
    )
    check_text = _render(check_body)
    if not _contains_in_order(
        check_text,
        (
            "if ( tstate -> py_recursion_remaining <= 0 )",
            "PyExc_RecursionError",
            "return - 1",
        ),
    ):
        raise CacheConstructionError("RecursionError construction path changed")
    recursion_error_lines = tuple(
        token.line for token in check_body if token.text == "PyExc_RecursionError"
    )
    if len(recursion_error_lines) != 1:
        raise CacheConstructionError("RecursionError source site is ambiguous")

    selected = (
        _source_slice(
            root, "nb-subscr-dispatch", "Python/ceval.c",
            dispatch_line, dispatch_line,
            "NB_SUBSCR selects PyObject_GetItem",
        ),
        _source_slice(
            root, "mapping-slot-dispatch", "Objects/abstract.c",
            getitem_start, getitem_end,
            "the selected mapping branch calls mp_subscript",
        ),
        _source_slice(
            root, "generated-getitem-slot", "Objects/typeobject.c",
            slot_line, slot_line,
            "slot_mp_subscript is the SLOT1 __getitem__ wrapper",
        ),
        _source_slice(
            root, "method-lookup-vectorcall", "Objects/typeobject.c",
            method_start, method_end,
            "the selected descriptor is invoked by vectorcall_unbound",
        ),
        _source_slice(
            root, "unbound-vectorcall", "Objects/typeobject.c",
            unbound_start, unbound_end,
            "the descriptor call reaches object vectorcall",
        ),
        _source_slice(
            root, "object-vectorcall", "Include/internal/pycore_call.h",
            object_vector_start, object_vector_end,
            "the exact Python function dispatches through its vectorcall",
        ),
        _source_slice(
            root, "python-function-vectorcall", "Objects/call.c",
            function_start, function_end,
            "Python function vectorcall reaches _PyEval_Vector",
        ),
        _source_slice(
            root, "python-frame-evaluation", "Python/ceval.c",
            eval_start, eval_end,
            "generic invocation creates and evaluates a Python frame",
        ),
        _source_slice(
            root, "generic-start-frame", "Python/bytecodes.c",
            start_line, start_end,
            "generic frame entry checks _Py_EnterRecursivePy",
        ),
        _source_slice(
            root, "python-recursion-entry", "Python/ceval_macros.h",
            enter_start, enter_end,
            "recursion entry decrements then checks exhaustion",
        ),
        _source_slice(
            root, "recursion-error-construction", "Python/ceval.c",
            check_start, check_end,
            "an exhausted Python recursion budget raises RecursionError",
        ),
    )
    chain = tuple(item.role for item in selected)
    return GenericRecursionEvidence(
        selected_call_chain=chain,
        selected_source_slices=selected,
        mapping_dispatch_line=mapping_slot_line,
        mapping_slot_line=slot_line,
        vectorcall_line=vectorcall_line,
        eval_vector_line=eval_vector_line,
        eval_frame_line=eval_frame_line,
        start_frame_line=start_line,
        enter_recursive_line=enter_line,
        recursive_check_line=recursive_check_line,
        recursion_error_line=recursion_error_lines[0],
        generic_entry_checks_recursion=True,
        specialized_push_decrements_without_check=(
            not execution.has_recursion_guard
        ),
    )


def _type_invalidation_site(
    tokens: list[Any], function: str, recursive: bool
) -> TypeInvalidationSite:
    body = _function_body(tokens, function)
    version_call = _unique_call(body, "set_version_unlocked", ("type", "0"))
    heap_guard = "PyType_HasFeature ( type , Py_TPFLAGS_HEAPTYPE )"
    heap_body, heap_line, heap_start, _ = _unique_if_block(
        body, heap_guard
    )
    pointer_clear = _store(
        heap_body,
        "FT_ATOMIC_STORE_PTR_RELAXED",
        "( ( PyHeapTypeObject * ) type ) -> _spec_cache . getitem",
        "NULL",
    )
    if pointer_clear != _store(
        body,
        "FT_ATOMIC_STORE_PTR_RELAXED",
        "( ( PyHeapTypeObject * ) type ) -> _spec_cache . getitem",
        "NULL",
    ):
        raise CacheConstructionError(
            "getitem pointer clear escaped heap-type invalidation branch"
        )
    version_index = next(
        index
        for index, token in enumerate(body)
        if token.line == version_call.source_line
        and token.text == "set_version_unlocked"
    )
    if not version_index < heap_start:
        raise CacheConstructionError(
            "getitem pointer clear moved before type-version invalidation"
        )
    recursive_lines: tuple[int, ...] = ()
    if recursive:
        recursive_calls = [
            token.line
            for token, arguments in _calls(body, function)
            if tuple(_render(argument) for argument in arguments)
            == ("subclass",)
        ]
        if len(recursive_calls) != 1:
            raise CacheConstructionError(
                "getitem type invalidation lost recursive subclass clear"
            )
        recursive_lines = tuple(recursive_calls)
    return TypeInvalidationSite(
        function=function,
        function_source_line=_function_source_line(tokens, function),
        version_clear_line=version_call.source_line,
        pointer_clear=pointer_clear,
        pointer_clear_guard=heap_guard,
        pointer_clear_guard_line=heap_line,
        recursive_lines=recursive_lines,
    )


def _invalidation_evidence(session: Any) -> InvalidationEvidence:
    type_path = session.cpython_root / "Objects" / "typeobject.c"
    lexer = session.analyzer.lexer
    type_tokens = _significant(
        lexer.tokenize(type_path.read_text(), filename=str(type_path)), lexer
    )
    version_report = build_version_invalidation_report(session.cpython_root)
    type_invalidator = version_report.type_invalidation.invalidator_function
    function = version_report.function_invalidation
    return InvalidationEvidence(
        type_source_file="Objects/typeobject.c",
        type_sites=(
            _type_invalidation_site(type_tokens, type_invalidator, True),
            _type_invalidation_site(type_tokens, "type_mro_modified", False),
        ),
        function_source_file=function.source_file,
        function_clearer=function.clear_function,
        function_clear_line=function.cleared_assignment.source_line,
        function_mutators=tuple(mutator.function for mutator in function.mutators),
        function_mutator_clear_lines=tuple(
            line
            for mutator in function.mutators
            for line in mutator.clear_version_lines
        ),
    )


def build_subscript_getitem_construction_report(
    cpython_root: Path, target: str = TARGET,
) -> SubscriptGetitemConstructionReport:
    session = analyze_cpython(cpython_root)
    for relative in (
        "Python/specialize.c",
        "Python/bytecodes.c",
        "Objects/typeobject.c",
        "Objects/funcobject.c",
    ):
        if not (session.cpython_root / relative).is_file():
            raise ExtractionError(f"missing GETITEM source: {relative}")
    execution = _execution_evidence(session, target)
    generic = _generic_recursion_evidence(session, execution)
    if execution.has_recursion_guard:
        verification = VerificationResult(
            target=target,
            status="proved",
            theorem=(
                "CPythonSubscriptGetitem."
                "guarded_getitem_refinement"
            ),
            reason=None,
            missing_source_guard=None,
            counterexample_theorem=None,
        )
        failure_regions: tuple[VerificationFailureRegion, ...] = ()
        frame_contract = (
            "the guarded _PyFrame_PushUnchecked/_PUSH_FRAME sequence "
            "observes the same Python call outcome as the selected generic "
            "descriptor invocation"
        )
    else:
        verification = VerificationResult(
            target=target,
            status="refuted",
            theorem=(
                "CPythonSubscriptGetitem."
                "getitem_refinement_in_safe_recursion_region"
            ),
            reason=(
                "generic selected descriptor invocation reaches "
                "_Py_EnterRecursivePy/RecursionError while the specialized "
                "_PUSH_FRAME path decrements py_recursion_remaining without "
                "a preceding check"
            ),
            missing_source_guard="_CHECK_RECURSION_REMAINING",
            counterexample_theorem=(
                "SubscriptGetitemConstructionExtracted."
                "source_getitem_refinement_failure_region"
            ),
        )
        failure_regions = (
            VerificationFailureRegion(
                target=target,
                classification="contextual_refinement_failure",
                state_predicate=(
                    "exact heap type with a cached version-valid two-argument "
                    "Python __getitem__, PEP 523 disabled, sufficient frame "
                    "stack space, and py_recursion_remaining = 0"
                ),
                generic_observation=(
                    "RecursionError at the selected generic start_frame"
                ),
                specialized_observation=(
                    "unchecked frame entry through _PUSH_FRAME"
                ),
                witness_theorem=(
                    "SubscriptGetitemConstructionExtracted."
                    "source_getitem_refinement_failure_region"
                ),
                bug_classification=False,
            ),
        )
        frame_contract = None

    remaining = (
        "type modification and MRO invalidation preserve the semantic "
        "invariant that every non-null matching-version getitem cache "
        "pointer equals current generic __getitem__ lookup",
        "matching function versions preserve the exact two-positional-"
        "argument call behavior selected at cache construction",
        *((frame_contract,) if frame_contract is not None else ()),
    )
    return SubscriptGetitemConstructionReport(
        schema_version=SUBSCRIPT_GETITEM_CONSTRUCTION_SCHEMA_VERSION,
        cpython_version=session.cpython_version,
        commit=session.commit,
        installation=_installation_evidence(session, target),
        cache_constructor=_cache_constructor_evidence(session),
        execution=execution,
        generic_execution=generic,
        invalidation=_invalidation_evidence(session),
        verification_result=verification,
        verification_failure_regions=failure_regions,
        remaining_trusted_contracts=remaining,
    )
