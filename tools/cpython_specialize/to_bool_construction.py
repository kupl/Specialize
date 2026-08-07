from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from .cache_construction import (
    CacheConstructionError,
    _calls,
    _function_body,
    _matching,
    _render,
    _significant,
)
from .extractor import ExtractionError, analyze_cpython, extract_from_session
from .ir import SkipPart, UopPart
from .version_invalidation import build_type_invalidation_report


TO_BOOL_CONSTRUCTION_SCHEMA_VERSION = 3


@dataclass(frozen=True)
class TruthSlotCheck:
    table_binding: str
    slot: str
    condition: str
    rejection_code: str
    source_line: int


@dataclass(frozen=True)
class ValidatorEvidence:
    source_file: str
    function: str
    source_line: int
    slot_checks: tuple[TruthSlotCheck, ...]
    accepted_return: str
    accepted_return_line: int


@dataclass(frozen=True)
class TypeValidateEvidence:
    source_file: str
    function: str
    source_line: int
    validator_call: str
    version_assignment: str
    version_assignment_line: int
    assignment_guard: str
    lock_begin_line: int
    lock_end_line: int


@dataclass(frozen=True)
class InstallationEvidence:
    source_file: str
    function: str
    source_line: int
    heap_type_condition: str
    validation_callee: str
    validation_arguments: tuple[str, ...]
    validation_call_line: int
    version_initializer: str
    version_initializer_line: int
    failure_conditions: tuple[str, ...]
    success_assertions: tuple[str, ...]
    cache_writer: str
    cache_field: str
    cache_value: str
    cache_write_line: int
    target: str
    target_assignment_line: int
    install_call_line: int


@dataclass(frozen=True)
class ExecutionEvidence:
    source_file: str
    opcode: str
    source_line: int
    family: str
    macro_parts: tuple[str, ...]
    cache_name: str
    cache_size: int
    guard_uop: str
    guard_condition: str
    guard_line: int
    fast_uop: str
    protocol_variant: str
    deopt_target: str


@dataclass(frozen=True)
class InvalidationLink:
    source_file: str
    invalidator_function: str
    recursive_invalidation_lines: tuple[int, ...]
    version_clear_lines: tuple[int, ...]


@dataclass(frozen=True)
class ToBoolAlwaysTrueConstructionReport:
    schema_version: int
    cpython_version: str
    commit: str
    validator: ValidatorEvidence
    type_validate: TypeValidateEvidence
    installation: InstallationEvidence
    execution: ExecutionEvidence
    invalidation: InvalidationLink
    remaining_trusted_contract: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _if_blocks(tokens: list[Any]) -> tuple[tuple[str, list[Any], int], ...]:
    result: list[tuple[str, list[Any], int]] = []
    for index, token in enumerate(tokens[:-1]):
        if token.text != "if" or tokens[index + 1].text != "(":
            continue
        condition_close = _matching(tokens, index + 1, "(", ")")
        body_open = condition_close + 1
        if body_open >= len(tokens) or tokens[body_open].text != "{":
            continue
        body_close = _matching(tokens, body_open, "{", "}")
        result.append(
            (
                _render(tokens[index + 2 : condition_close]),
                tokens[body_open + 1 : body_close],
                token.line,
            )
        )
    return tuple(result)


def _unique_call(
    body: list[Any], callee: str
) -> tuple[Any, tuple[tuple[Any, ...], ...]]:
    calls = _calls(body, callee)
    if len(calls) != 1:
        raise CacheConstructionError(f"expected one {callee} call, got {len(calls)}")
    return calls[0]


def _assignment(
    tokens: list[Any], left: tuple[str, ...], right: tuple[str, ...]
) -> int:
    expected = (*left, "=", *right, ";")
    for index in range(len(tokens) - len(expected) + 1):
        if tuple(token.text for token in tokens[index : index + len(expected)]) == expected:
            return tokens[index].line
    raise CacheConstructionError(
        f"assignment changed: {' '.join(left)} = {' '.join(right)}"
    )


def _macro_line(tokens: list[Any], name: str) -> int:
    matches = [token.line for token in tokens if token.text == name]
    if len(matches) != 1:
        raise CacheConstructionError(f"expected one {name}, got {len(matches)}")
    return matches[0]


def _validator_evidence(tokens: list[Any]) -> ValidatorEvidence:
    function = "check_type_always_true"
    body = _function_body(tokens, function)
    bindings = {
        "nb": "ty -> tp_as_number",
        "mp": "ty -> tp_as_mapping",
        "sq": "ty -> tp_as_sequence",
    }
    for variable, expression in bindings.items():
        _assignment(
            body,
            ({"nb": "PyNumberMethods", "mp": "PyMappingMethods", "sq": "PySequenceMethods"}[variable], "*", variable),
            tuple(expression.split()),
        )

    expected = (
        ("nb", "nb_bool", "SPEC_FAIL_TO_BOOL_NUMBER"),
        ("mp", "mp_length", "SPEC_FAIL_TO_BOOL_MAPPING"),
        ("sq", "sq_length", "SPEC_FAIL_TO_BOOL_SEQUENCE"),
    )
    blocks = _if_blocks(body)
    checks: list[TruthSlotCheck] = []
    for table, slot, rejection in expected:
        condition = f"{table} && {table} -> {slot}"
        matching = [item for item in blocks if item[0] == condition]
        if len(matching) != 1:
            raise CacheConstructionError(f"truth-slot check changed: {condition}")
        _, block, line = matching[0]
        rendered = _render(block)
        if rendered != f"return {rejection} ;":
            raise CacheConstructionError(f"truth-slot rejection changed: {condition}")
        checks.append(
            TruthSlotCheck(
                table_binding=bindings[table],
                slot=slot,
                condition=condition,
                rejection_code=rejection,
                source_line=line,
            )
        )
    return_zero = [
        token.line
        for index, token in enumerate(body[:-2])
        if token.text == "return"
        and body[index + 1].text == "0"
        and body[index + 2].text == ";"
    ]
    if len(return_zero) != 1:
        raise CacheConstructionError("validator success return changed")
    function_lines = [token.line for token in tokens if token.text == function]
    if not function_lines:
        raise CacheConstructionError("validator definition missing")
    return ValidatorEvidence(
        source_file="Python/specialize.c",
        function=function,
        source_line=function_lines[0],
        slot_checks=tuple(checks),
        accepted_return="0",
        accepted_return_line=return_zero[0],
    )


def _type_validate_evidence(tokens: list[Any]) -> TypeValidateEvidence:
    function = "_PyType_Validate"
    body = _function_body(tokens, function)
    validate_token, validate_args = _unique_call(body, "validate")
    if tuple(_render(arg) for arg in validate_args) != ("ty",):
        raise CacheConstructionError("_PyType_Validate validator arguments changed")
    _assignment(body, ("err",), ("validate", "(", "ty", ")"))
    blocks = [item for item in _if_blocks(body) if item[0] == "! err"]
    if len(blocks) != 1:
        raise CacheConstructionError("_PyType_Validate success guard changed")
    _, success_body, _ = blocks[0]
    assign_calls = _calls(success_body, "assign_version_tag")
    if len(assign_calls) != 1:
        raise CacheConstructionError("_PyType_Validate version assignment changed")
    if tuple(_render(arg) for arg in assign_calls[0][1]) != (
        "_PyInterpreterState_GET ( )",
        "ty",
    ):
        raise CacheConstructionError("assign_version_tag arguments changed")
    assignment_line = _assignment(
        success_body,
        ("*", "tp_version"),
        ("ty", "->", "tp_version_tag"),
    )
    _assignment(success_body, ("err",), ("-", "1"))
    if not any(
        token.text == "return"
        and index + 2 < len(body)
        and body[index + 1].text == "err"
        and body[index + 2].text == ";"
        for index, token in enumerate(body)
    ):
        raise CacheConstructionError("_PyType_Validate return value changed")
    begin = _macro_line(body, "BEGIN_TYPE_LOCK")
    end = _macro_line(body, "END_TYPE_LOCK")
    function_lines = [token.line for token in tokens if token.text == function]
    return TypeValidateEvidence(
        source_file="Objects/typeobject.c",
        function=function,
        source_line=function_lines[0],
        validator_call=_render([validate_token]) + " ( ty )",
        version_assignment="* tp_version = ty -> tp_version_tag",
        version_assignment_line=assignment_line,
        assignment_guard="! err && assign_version_tag ( _PyInterpreterState_GET ( ) , ty )",
        lock_begin_line=begin,
        lock_end_line=end,
    )


def _installation_evidence(tokens: list[Any]) -> InstallationEvidence:
    function = "_Py_Specialize_ToBool"
    body = _function_body(tokens, function)
    blocks = [
        item
        for item in _if_blocks(body)
        if item[0]
        == "PyType_HasFeature ( Py_TYPE ( value ) , Py_TPFLAGS_HEAPTYPE )"
    ]
    if len(blocks) != 1:
        raise CacheConstructionError("TO_BOOL heap-type installation branch changed")
    heap_condition, heap_body, heap_line = blocks[0]
    validate_token, validate_args = _unique_call(heap_body, "_PyType_Validate")
    arguments = tuple(_render(arg) for arg in validate_args)
    expected_args = ("Py_TYPE ( value )", "check_type_always_true", "& version")
    if arguments != expected_args:
        raise CacheConstructionError("TO_BOOL validator call arguments changed")
    version_init_line = _assignment(
        heap_body, ("unsigned", "int", "version"), ("0",)
    )
    failure_blocks = tuple(
        (condition, block)
        for condition, block, _ in _if_blocks(heap_body)
        if condition in {"err < 0", "err > 0"}
    )
    failure_conditions = tuple(condition for condition, _ in failure_blocks)
    if failure_conditions != ("err < 0", "err > 0"):
        raise CacheConstructionError("TO_BOOL validator failure branches changed")
    if any("goto failure ;" not in _render(block) for _, block in failure_blocks):
        raise CacheConstructionError("TO_BOOL validator failure no longer deopts")
    assertion_calls = _calls(heap_body, "assert")
    assertions = tuple(_render(args[0]) for _, args in assertion_calls)
    if assertions != ("err == 0", "version"):
        raise CacheConstructionError("TO_BOOL validator success assertions changed")
    write_token, write_args = _unique_call(heap_body, "write_u32")
    write_arguments = tuple(_render(arg) for arg in write_args)
    if write_arguments != ("cache -> version", "version"):
        raise CacheConstructionError("TO_BOOL version cache write changed")
    target_line = _assignment(
        heap_body, ("specialized_op",), ("TO_BOOL_ALWAYS_TRUE",)
    )
    specialize_token, specialize_args = _unique_call(body, "specialize")
    if tuple(_render(arg) for arg in specialize_args) != ("instr", "specialized_op"):
        raise CacheConstructionError("TO_BOOL install call changed")
    function_lines = [token.line for token in tokens if token.text == function]
    return InstallationEvidence(
        source_file="Python/specialize.c",
        function=function,
        source_line=function_lines[0],
        heap_type_condition=heap_condition,
        validation_callee=validate_token.text,
        validation_arguments=arguments,
        validation_call_line=validate_token.line,
        version_initializer="0",
        version_initializer_line=version_init_line,
        failure_conditions=failure_conditions,
        success_assertions=assertions,
        cache_writer=write_token.text,
        cache_field="version",
        cache_value="version",
        cache_write_line=write_token.line,
        target="TO_BOOL_ALWAYS_TRUE",
        target_assignment_line=target_line,
        install_call_line=specialize_token.line,
    )


def _execution_evidence(session: Any) -> ExecutionEvidence:
    rule = extract_from_session(session, "TO_BOOL_ALWAYS_TRUE")
    parts = tuple(part.name for part in rule.parts)
    if len(rule.guards) != 1:
        raise CacheConstructionError("TO_BOOL_ALWAYS_TRUE guard count changed")
    guard = rule.guards[0]
    if (
        guard.condition
        != "FT_ATOMIC_LOAD_UINT_RELAXED ( tp -> tp_version_tag ) != type_version"
        or guard.stack_offsets != (0,)
        or guard.exit_kind != "EXIT_IF"
        or guard.predicate is not None
    ):
        raise CacheConstructionError("TO_BOOL_ALWAYS_TRUE execution guard changed")
    guard_parts = [
        part
        for part in rule.parts
        if isinstance(part, UopPart) and part.name == guard.uop
    ]
    if len(guard_parts) != 1 or len(guard_parts[0].caches) != 1:
        raise CacheConstructionError("TO_BOOL_ALWAYS_TRUE cache read changed")
    cache = guard_parts[0].caches[0]
    if (cache.name, cache.size) != ("type_version", 2):
        raise CacheConstructionError("TO_BOOL_ALWAYS_TRUE version operand changed")

    def peek_one(part: UopPart) -> bool:
        return (
            len(part.stack.inputs) == 1
            and len(part.stack.outputs) == 1
            and part.stack.inputs[0].peek
            and part.stack.outputs[0].peek
        )

    if (
        len(rule.parts) == 5
        and isinstance(rule.parts[0], SkipPart)
        and rule.parts[0].size == 1
        and isinstance(rule.parts[1], UopPart)
        and tuple(rule.parts[1].annotations) == ("tier2",)
        and peek_one(rule.parts[1])
        and rule.parts[2] is guard_parts[0]
        and peek_one(guard_parts[0])
        and isinstance(rule.parts[3], UopPart)
        and len(rule.parts[3].stack.inputs) == 1
        and len(rule.parts[3].stack.outputs) == 2
        and isinstance(rule.parts[4], UopPart)
        and len(rule.parts[4].stack.inputs) == 1
        and not rule.parts[4].stack.outputs
    ):
        fast_part = rule.parts[3]
        protocol_variant = "validated-heap-type-always-true"
    elif (
        len(rule.parts) == 3
        and isinstance(rule.parts[0], SkipPart)
        and rule.parts[0].size == 1
        and rule.parts[1] is guard_parts[0]
        and peek_one(guard_parts[0])
        and isinstance(rule.parts[2], UopPart)
        and len(rule.parts[2].stack.inputs) == 1
        and len(rule.parts[2].stack.outputs) == 1
        and not rule.parts[2].stack.inputs[0].peek
        and not rule.parts[2].stack.outputs[0].peek
    ):
        fast_part = rule.parts[2]
        protocol_variant = (
            "validated-heap-type-always-true-compact-consuming"
        )
    else:
        raise CacheConstructionError("TO_BOOL_ALWAYS_TRUE macro expansion changed")
    if "res = PyStackRef_True" not in rule.fast_action.body:
        raise CacheConstructionError("TO_BOOL_ALWAYS_TRUE fast result changed")
    return ExecutionEvidence(
        source_file=rule.source.file,
        opcode=rule.name,
        source_line=rule.source.line,
        family=rule.family,
        macro_parts=parts,
        cache_name=cache.name,
        cache_size=cache.size,
        guard_uop=guard.uop,
        guard_condition=guard.condition,
        guard_line=guard.source_line,
        fast_uop=fast_part.name,
        protocol_variant=protocol_variant,
        deopt_target=rule.deopt.target,
    )


def build_to_bool_always_true_construction_report(
    cpython_root: Path,
) -> ToBoolAlwaysTrueConstructionReport:
    session = analyze_cpython(cpython_root)
    specialize_path = session.cpython_root / "Python" / "specialize.c"
    type_path = session.cpython_root / "Objects" / "typeobject.c"
    if not specialize_path.is_file() or not type_path.is_file():
        raise ExtractionError("missing TO_BOOL construction source")
    specialize_tokens = _significant(
        session.analyzer.lexer.tokenize(
            specialize_path.read_text(), filename=str(specialize_path)
        ),
        session.analyzer.lexer,
    )
    type_tokens = _significant(
        session.analyzer.lexer.tokenize(
            type_path.read_text(), filename=str(type_path)
        ),
        session.analyzer.lexer,
    )
    invalidation = build_type_invalidation_report(cpython_root).type_invalidation
    report = ToBoolAlwaysTrueConstructionReport(
        schema_version=TO_BOOL_CONSTRUCTION_SCHEMA_VERSION,
        cpython_version=session.cpython_version,
        commit=session.commit,
        validator=_validator_evidence(specialize_tokens),
        type_validate=_type_validate_evidence(type_tokens),
        installation=_installation_evidence(specialize_tokens),
        execution=_execution_evidence(session),
        invalidation=InvalidationLink(
            source_file=invalidation.source_file,
            invalidator_function=invalidation.invalidator_function,
            recursive_invalidation_lines=tuple(
                call.source_line for call in invalidation.recursive_calls
            ),
            version_clear_lines=tuple(
                call.source_line for call in invalidation.version_clear_calls
            ),
        ),
        remaining_trusted_contract=(
            "matching valid type-version tags preserve absence of nb_bool, "
            "mp_length, and sq_length"
        ),
    )
    return report
