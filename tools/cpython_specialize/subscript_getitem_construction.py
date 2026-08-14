from __future__ import annotations

from dataclasses import asdict, dataclass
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


SUBSCRIPT_GETITEM_CONSTRUCTION_SCHEMA_VERSION = 3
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
    invalidation: InvalidationEvidence
    remaining_trusted_contracts: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _function_source_line(tokens: list[Any], name: str) -> int:
    for index, token in enumerate(tokens[:-1]):
        if token.text != name or tokens[index + 1].text != "(":
            continue
        return token.line
    raise CacheConstructionError(f"function definition not found: {name}")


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
    retained_parts = (
        "_RECORD_NOS",
        "unused/5",
        "_CHECK_PEP_523",
        "_BINARY_OP_SUBSCR_CHECK_FUNC",
        "_BINARY_OP_SUBSCR_INIT_CALL",
        "_PUSH_FRAME",
    )
    all_deopt_parts = retained_parts[1:]
    parts = tuple(part.name for part in rule.parts)
    if parts == retained_parts:
        execution_protocol = "python-frame-entry-two-positional"
        first_guard_condition = "IS_PEP523_HOOKED ( tstate )"
        guard_exit_kinds = ("DEOPT_IF", "EXIT_IF", "EXIT_IF", "EXIT_IF", "EXIT_IF")
        action_inputs = ("nos", "tos")
    elif parts == all_deopt_parts:
        execution_protocol = "python-frame-entry-two-positional-all-deopt"
        first_guard_condition = "tstate -> interp -> eval_frame"
        guard_exit_kinds = ("DEOPT_IF",) * 5
        action_inputs = ()
    else:
        raise CacheConstructionError(f"{target} macro expansion changed")
    if rule.family != "BINARY_OP" or rule.deopt.target != "BINARY_OP":
        raise CacheConstructionError(f"{target} family/deopt changed")
    expected_guards = (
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
    )
    actual_guards = tuple(
        (guard.uop, guard.condition, guard.stack_offsets, guard.exit_kind)
        for guard in rule.guards
    )
    if actual_guards != expected_guards:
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
    return SubscriptGetitemConstructionReport(
        schema_version=SUBSCRIPT_GETITEM_CONSTRUCTION_SCHEMA_VERSION,
        cpython_version=session.cpython_version,
        commit=session.commit,
        installation=_installation_evidence(session, target),
        cache_constructor=_cache_constructor_evidence(session),
        execution=_execution_evidence(session, target),
        invalidation=_invalidation_evidence(session),
        remaining_trusted_contracts=(
            "type modification and MRO invalidation preserve the semantic "
            "invariant that every non-null matching-version getitem cache "
            "pointer equals current generic __getitem__ lookup",
            "matching function versions preserve the exact two-positional-"
            "argument call behavior selected at cache construction",
            "the _PyFrame_PushUnchecked/_PUSH_FRAME sequence observes the same "
            "Python call outcome as generic descriptor invocation",
        ),
    )
