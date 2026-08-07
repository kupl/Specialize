from __future__ import annotations

import re
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Iterable

from .extractor import ExtractionError, ExtractionSession, analyze_cpython, extract_from_session
from .ir import FlushPart, SkipPart, SpecializationRule, UopPart


CACHE_CONSTRUCTION_SCHEMA_VERSION = 1


class CacheConstructionError(RuntimeError):
    pass


@dataclass(frozen=True)
class CacheField:
    name: str
    c_type: str
    offset: int
    size: int
    alternative_group: str | None
    source_line: int


@dataclass(frozen=True)
class FailureCheck:
    condition: str
    success_assumption: str
    failure_return: str
    specialization_failure: str | None
    feature_condition: tuple[str, ...]
    source_line: int


@dataclass(frozen=True)
class SourceBinding:
    name: str
    expression: str
    source_line: int


@dataclass(frozen=True)
class CacheWrite:
    writer: str
    cache_variable: str
    field: str
    value: str
    source_line: int


@dataclass(frozen=True)
class ExecutionCacheRead:
    uop: str
    name: str
    offset: int
    size: int
    source_line: int


@dataclass(frozen=True)
class CacheBinding:
    offset: int
    size: int
    layout_field: str
    written_value: str
    writer: str
    execution_uop: str
    execution_name: str


@dataclass(frozen=True)
class JoinedCacheConstruction:
    target_opcode: str
    family: str
    descriptor_case: str
    construction_function: str
    construction_source_line: int
    install_source_line: int
    cache_type: str
    cache_size: int
    layout: tuple[CacheField, ...]
    failure_checks: tuple[FailureCheck, ...]
    assertions: tuple[str, ...]
    source_bindings: tuple[SourceBinding, ...]
    cache_writes: tuple[CacheWrite, ...]
    execution_source_line: int
    execution_cache_reads: tuple[ExecutionCacheRead, ...]
    cache_bindings: tuple[CacheBinding, ...]
    execution_guards: tuple[str, ...]
    deopt_target: str
    fast_contract: str


@dataclass(frozen=True)
class CacheConstructionReport:
    schema_version: int
    cpython_version: str
    commit: str
    construction_source_file: str
    layout_source_file: str
    total_constructions: int
    constructions: tuple[JoinedCacheConstruction, ...]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def callable_construction_source_protocol(
    construction: JoinedCacheConstruction,
) -> str:
    """Classify callable LOAD_ATTR without consulting a version string."""

    bindings = tuple(
        (
            binding.offset,
            binding.size,
            binding.layout_field,
            binding.written_value,
            binding.execution_name,
        )
        for binding in construction.cache_bindings
    )
    conditions = tuple(check.condition for check in construction.failure_checks)
    guards = construction.execution_guards

    def checked(fragment: str) -> bool:
        return any(fragment in condition for condition in conditions)

    def guarded(fragment: str) -> bool:
        return any(fragment in guard for guard in guards)

    current_enabled = checked("_PyInterpreterState_IsSpecializationEnabled")
    tier1_enabled = checked("_PyInterpreterState_GET ( ) -> eval_frame")
    if current_enabled == tier1_enabled:
        raise CacheConstructionError(
            f"{construction.target_opcode} specialization-enabled protocol changed"
        )

    if construction.descriptor_case == "PROPERTY":
        current_bindings = (
            (1, 2, "type_version", "tp_version", "type_version"),
            (3, 2, "keys_version", "func_version", "func_version"),
            (5, 4, "descr", "fget", "fget"),
        )
        tier1_bindings = (
            (1, 2, "type_version", "tp_version", "type_version"),
            (5, 4, "descr", "fget", "fget"),
        )
        if (
            bindings == current_bindings
            and current_enabled
            and guarded("IS_PEP523_HOOKED")
            and guarded("func_version != func_version")
            and construction.fast_contract == "trusted:macro:LOAD_ATTR_PROPERTY"
        ):
            return "property-function-version-macro"
        if (
            bindings == tier1_bindings
            and tier1_enabled
            and guarded("tstate -> interp -> eval_frame")
            and not guarded("func_version != func_version")
            and all(
                guarded(fragment)
                for fragment in (
                    "co_flags",
                    "co_kwonlyargcount",
                    "co_argcount != 1",
                    "_PyThreadState_HasStackSpace",
                )
            )
            and construction.fast_contract == "trusted:macro:LOAD_ATTR_PROPERTY"
        ):
            return "property-live-code-shape-tier1"
    elif construction.descriptor_case == "GETATTRIBUTE_IS_PYTHON_FUNCTION":
        expected = (
            (1, 2, "type_version", "tp_version", "type_version"),
            (3, 2, "keys_version", "version", "func_version"),
            (5, 4, "descr", "descr", "getattribute"),
        )
        if bindings == expected and guarded("func_version != func_version"):
            if (
                current_enabled
                and guarded("IS_PEP523_HOOKED")
                and construction.fast_contract
                == "trusted:macro:LOAD_ATTR_GETATTRIBUTE_OVERRIDDEN"
            ):
                return "getattribute-function-version-macro"
            if (
                tier1_enabled
                and guarded("tstate -> interp -> eval_frame")
                and construction.fast_contract
                == "trusted:uop:_LOAD_ATTR_GETATTRIBUTE_OVERRIDDEN"
            ):
                return "getattribute-function-version-monolithic-tier1"
    raise CacheConstructionError(
        f"{construction.target_opcode} callable source protocol changed"
    )


TARGET_DESCRIPTOR_CASES = (
    "PROPERTY",
    "GETATTRIBUTE_IS_PYTHON_FUNCTION",
)

WRITE_SIZES = {
    "write_u32": 2,
    "write_ptr": 4,
}


def _significant(tokens: Iterable[Any], lexer: Any) -> list[Any]:
    return [
        token
        for token in tokens
        if token.kind != lexer.COMMENT and token.text != "\n"
    ]


def _matching(
    tokens: list[Any], index: int, opening: str, closing: str
) -> int:
    if tokens[index].text != opening:
        raise CacheConstructionError(
            f"expected {opening} at {tokens[index].line}, got {tokens[index].text}"
        )
    depth = 1
    for cursor in range(index + 1, len(tokens)):
        if tokens[cursor].text == opening:
            depth += 1
        elif tokens[cursor].text == closing:
            depth -= 1
            if depth == 0:
                return cursor
    raise CacheConstructionError(
        f"unterminated {opening} beginning at line {tokens[index].line}"
    )


def _matching_backwards(
    tokens: list[Any], index: int, opening: str, closing: str
) -> int:
    if tokens[index].text != closing:
        raise CacheConstructionError(f"expected closing token {closing}")
    depth = 1
    for cursor in range(index - 1, -1, -1):
        if tokens[cursor].text == closing:
            depth += 1
        elif tokens[cursor].text == opening:
            depth -= 1
            if depth == 0:
                return cursor
    raise CacheConstructionError(
        f"unmatched {closing} at line {tokens[index].line}"
    )


def _render(tokens: Iterable[Any]) -> str:
    return " ".join(token.text for token in tokens).strip()


def _split_arguments(tokens: list[Any]) -> tuple[tuple[Any, ...], ...]:
    arguments: list[list[Any]] = [[]]
    depths = {"(": 0, "[": 0, "{": 0}
    closes = {")": "(", "]": "[", "}": "{"}
    for token in tokens:
        if token.text in depths:
            depths[token.text] += 1
        elif token.text in closes:
            depths[closes[token.text]] -= 1
        if token.text == "," and all(depth == 0 for depth in depths.values()):
            arguments.append([])
        else:
            arguments[-1].append(token)
    return tuple(tuple(argument) for argument in arguments)


def _calls(tokens: list[Any], name: str) -> list[tuple[Any, tuple[tuple[Any, ...], ...]]]:
    result: list[tuple[Any, tuple[tuple[Any, ...], ...]]] = []
    for index, token in enumerate(tokens[:-1]):
        if token.text != name or tokens[index + 1].text != "(":
            continue
        close = _matching(tokens, index + 1, "(", ")")
        result.append((token, _split_arguments(tokens[index + 2 : close])))
    return result


def _function_body(tokens: list[Any], function_name: str) -> list[Any]:
    for index, token in enumerate(tokens[:-1]):
        if token.text != function_name or tokens[index + 1].text != "(":
            continue
        parameters_close = _matching(tokens, index + 1, "(", ")")
        if parameters_close + 1 >= len(tokens):
            continue
        if tokens[parameters_close + 1].text != "{":
            continue
        body_close = _matching(tokens, parameters_close + 1, "{", "}")
        return tokens[parameters_close + 2 : body_close]
    raise CacheConstructionError(f"function definition not found: {function_name}")


def _op_body(tokens: list[Any], op_name: str) -> tuple[int, list[Any]]:
    """Return the source line and body of a cases-generator ``op``.

    The CPython bytecode DSL permits prefixes such as ``tier1`` and
    ``replaced`` before ``op``.  Matching the parsed first argument avoids a
    textual substring search and keeps construction extractors sensitive to
    declaration and brace structure.
    """

    matches: list[tuple[int, list[Any]]] = []
    for index, token in enumerate(tokens[:-2]):
        if token.text != "op" or tokens[index + 1].text != "(":
            continue
        signature_close = _matching(tokens, index + 1, "(", ")")
        arguments = _split_arguments(tokens[index + 2 : signature_close])
        if not arguments or _render(arguments[0]) != op_name:
            continue
        body_open = signature_close + 1
        if body_open >= len(tokens) or tokens[body_open].text != "{":
            continue
        body_close = _matching(tokens, body_open, "{", "}")
        matches.append(
            (tokens[index + 2].line, tokens[body_open + 1 : body_close])
        )
    if len(matches) != 1:
        raise CacheConstructionError(
            f"expected one op definition {op_name}, got {len(matches)}"
        )
    return matches[0]


def _case_block(function_tokens: list[Any], case_name: str) -> tuple[int, list[Any]]:
    for index in range(len(function_tokens) - 3):
        if (
            function_tokens[index].text == "case"
            and function_tokens[index + 1].text == case_name
            and function_tokens[index + 2].text == ":"
            and function_tokens[index + 3].text == "{"
        ):
            close = _matching(function_tokens, index + 3, "{", "}")
            return function_tokens[index].line, function_tokens[index + 4 : close]
    raise CacheConstructionError(f"switch case not found: {case_name}")


def _macro_condition(text: str) -> str:
    stripped = text.strip()
    match = re.match(r"#\s*ifdef\s+(.+)", stripped)
    if match:
        return f"defined({match.group(1).strip()})"
    match = re.match(r"#\s*ifndef\s+(.+)", stripped)
    if match:
        return f"not defined({match.group(1).strip()})"
    match = re.match(r"#\s*if\s+(.+)", stripped)
    if match:
        return match.group(1).strip()
    return stripped


def _feature_contexts(tokens: list[Any]) -> tuple[tuple[str, ...], ...]:
    active: list[str] = []
    contexts: list[tuple[str, ...]] = []
    for token in tokens:
        if token.kind == "CMACRO_IF":
            active.append(_macro_condition(token.text))
            contexts.append(tuple(active))
        elif token.kind == "CMACRO_ELSE":
            if not active:
                raise CacheConstructionError("preprocessor else without if")
            active[-1] = f"not ({active[-1]})"
            contexts.append(tuple(active))
        elif token.kind == "CMACRO_ENDIF":
            contexts.append(tuple(active))
            if not active:
                raise CacheConstructionError("preprocessor endif without if")
            active.pop()
        else:
            contexts.append(tuple(active))
    if active:
        raise CacheConstructionError("unterminated preprocessor conditional")
    return tuple(contexts)


def _failure_checks(tokens: list[Any]) -> tuple[FailureCheck, ...]:
    contexts = _feature_contexts(tokens)
    checks: list[FailureCheck] = []
    for index, token in enumerate(tokens[:-1]):
        if token.text != "if" or tokens[index + 1].text != "(":
            continue
        condition_close = _matching(tokens, index + 1, "(", ")")
        condition = _render(tokens[index + 2 : condition_close])
        body_start = condition_close + 1
        if body_start >= len(tokens):
            continue
        if tokens[body_start].text == "{":
            body_close = _matching(tokens, body_start, "{", "}")
            body = tokens[body_start + 1 : body_close]
        else:
            body_close = next(
                (
                    cursor
                    for cursor in range(body_start, len(tokens))
                    if tokens[cursor].text == ";"
                ),
                None,
            )
            if body_close is None:
                raise CacheConstructionError(
                    f"unterminated if body at line {token.line}"
                )
            body = tokens[body_start : body_close + 1]
        returns = [i for i, item in enumerate(body) if item.text == "return"]
        if not returns:
            continue
        return_index = returns[0]
        return_end = next(
            (i for i in range(return_index + 1, len(body)) if body[i].text == ";"),
            len(body),
        )
        failure_return = _render(body[return_index + 1 : return_end])
        failure_calls = _calls(body, "SPECIALIZATION_FAIL")
        failure_reason = None
        if failure_calls:
            arguments = failure_calls[0][1]
            if len(arguments) >= 2:
                failure_reason = _render(arguments[1])
        checks.append(
            FailureCheck(
                condition=condition,
                success_assumption=f"not ({condition})",
                failure_return=failure_return,
                specialization_failure=failure_reason,
                feature_condition=contexts[index],
                source_line=token.line,
            )
        )
    return tuple(checks)


def _assertions(tokens: list[Any]) -> tuple[str, ...]:
    return tuple(
        _render(arguments[0])
        for _, arguments in _calls(tokens, "assert")
        if len(arguments) == 1
    )


def _cache_writes(tokens: list[Any]) -> tuple[CacheWrite, ...]:
    writes: list[CacheWrite] = []
    for writer in WRITE_SIZES:
        for token, arguments in _calls(tokens, writer):
            if len(arguments) != 2:
                raise CacheConstructionError(
                    f"{writer} at line {token.line} changed arity"
                )
            target = list(arguments[0])
            arrows = [i for i, item in enumerate(target) if item.text == "->"]
            if len(arrows) != 1 or arrows[0] == 0 or arrows[0] + 1 >= len(target):
                raise CacheConstructionError(
                    f"unsupported cache target at line {token.line}: {_render(target)}"
                )
            arrow = arrows[0]
            writes.append(
                CacheWrite(
                    writer=writer,
                    cache_variable=target[arrow - 1].text,
                    field=target[arrow + 1].text,
                    value=_render(arguments[1]),
                    source_line=token.line,
                )
            )
    return tuple(sorted(writes, key=lambda write: write.source_line))


def _source_bindings(
    tokens: list[Any], interesting_names: set[str]
) -> tuple[SourceBinding, ...]:
    bindings: list[SourceBinding] = []
    statement_start = 0
    for statement_end, token in enumerate(tokens):
        if token.text != ";":
            continue
        statement = tokens[statement_start:statement_end]
        statement_start = statement_end + 1
        equals = [i for i, item in enumerate(statement) if item.text == "="]
        if len(equals) != 1:
            continue
        equal = equals[0]
        if equal == 0:
            continue
        name = statement[equal - 1].text
        if name not in interesting_names:
            continue
        bindings.append(
            SourceBinding(
                name=name,
                expression=_render(statement[equal + 1 :]),
                source_line=statement[equal - 1].line,
            )
        )
    return tuple(bindings)


def _cache_type(tokens: list[Any], cache_variables: set[str]) -> str:
    for variable in cache_variables:
        for index, token in enumerate(tokens):
            if token.text != variable:
                continue
            window = tokens[max(0, index - 4) : index]
            candidates = [
                item.text for item in window if item.text.startswith("_Py")
            ]
            if candidates:
                return candidates[-1]
    raise CacheConstructionError("cache type declaration not found")


def _parse_declaration(
    tokens: list[Any], offset: int, source_line: int
) -> tuple[str, str, int] | None:
    if not tokens:
        return None
    brackets = [i for i, token in enumerate(tokens) if token.text == "["]
    if brackets:
        bracket = brackets[-1]
        if bracket == 0 or bracket + 2 >= len(tokens) or tokens[bracket + 2].text != "]":
            raise CacheConstructionError(
                f"unsupported cache array declaration at line {source_line}"
            )
        name = tokens[bracket - 1].text
        try:
            size = int(tokens[bracket + 1].text, 0)
        except ValueError as error:
            raise CacheConstructionError(
                f"non-constant cache array size at line {source_line}"
            ) from error
        c_type = _render(tokens[: bracket - 1])
    else:
        name = tokens[-1].text
        c_type = _render(tokens[:-1])
        base_sizes = {"uint16_t": 1, "_Py_BackoffCounter": 1}
        try:
            size = base_sizes[c_type]
        except KeyError as error:
            raise CacheConstructionError(
                f"unknown cache field type {c_type!r} at line {source_line}"
            ) from error
    if not name or not c_type:
        return None
    return name, c_type, size


def _simple_declarations(
    tokens: list[Any], base_offset: int, alternative_group: str | None
) -> tuple[list[CacheField], int]:
    fields: list[CacheField] = []
    offset = base_offset
    start = 0
    for end, token in enumerate(tokens):
        if token.text != ";":
            continue
        declaration = _parse_declaration(tokens[start:end], offset, token.line)
        start = end + 1
        if declaration is None:
            continue
        name, c_type, size = declaration
        fields.append(
            CacheField(
                name=name,
                c_type=c_type,
                offset=offset,
                size=size,
                alternative_group=alternative_group,
                source_line=token.line,
            )
        )
        offset += size
    return fields, offset


def _cache_layout(tokens: list[Any], cache_type: str) -> tuple[tuple[CacheField, ...], int]:
    for name_index, token in enumerate(tokens):
        if token.text != cache_type or name_index == 0:
            continue
        if tokens[name_index - 1].text != "}":
            continue
        close = name_index - 1
        opening = _matching_backwards(tokens, close, "{", "}")
        body = tokens[opening + 1 : close]
        fields: list[CacheField] = []
        offset = 0
        cursor = 0
        plain_start = 0
        while cursor < len(body):
            if body[cursor].text != "union":
                cursor += 1
                continue
            if plain_start < cursor:
                plain, offset = _simple_declarations(
                    body[plain_start:cursor], offset, None
                )
                fields.extend(plain)
            if cursor + 1 >= len(body) or body[cursor + 1].text != "{":
                raise CacheConstructionError("named cache unions are unsupported")
            union_close = _matching(body, cursor + 1, "{", "}")
            group = f"union@{offset}"
            alternatives: list[CacheField] = []
            alternative_tokens = body[cursor + 2 : union_close]
            start = 0
            for end, item in enumerate(alternative_tokens):
                if item.text != ";":
                    continue
                declaration = _parse_declaration(
                    alternative_tokens[start:end], offset, item.line
                )
                start = end + 1
                if declaration is None:
                    continue
                name, c_type, size = declaration
                alternatives.append(
                    CacheField(
                        name=name,
                        c_type=c_type,
                        offset=offset,
                        size=size,
                        alternative_group=group,
                        source_line=item.line,
                    )
                )
            if not alternatives:
                raise CacheConstructionError("empty cache layout union")
            fields.extend(alternatives)
            offset += max(field.size for field in alternatives)
            cursor = union_close + 1
            while cursor < len(body) and body[cursor].text != ";":
                cursor += 1
            cursor += 1
            plain_start = cursor
        if plain_start < len(body):
            plain, offset = _simple_declarations(body[plain_start:], offset, None)
            fields.extend(plain)
        return tuple(fields), offset
    raise CacheConstructionError(f"cache layout not found: {cache_type}")


def _execution_cache_reads(rule: SpecializationRule) -> tuple[ExecutionCacheRead, ...]:
    reads: list[ExecutionCacheRead] = []
    offset = 0
    for part in rule.parts:
        if isinstance(part, SkipPart):
            offset += part.size
        elif isinstance(part, UopPart):
            for cache in part.caches:
                reads.append(
                    ExecutionCacheRead(
                        uop=part.name,
                        name=cache.name,
                        offset=offset,
                        size=cache.size,
                        source_line=part.source_line,
                    )
                )
                offset += cache.size
        elif isinstance(part, FlushPart):
            continue
        else:  # pragma: no cover - the IR union is exhaustive.
            raise TypeError(type(part).__name__)
    return tuple(reads)


def _join_bindings(
    layout: tuple[CacheField, ...],
    writes: tuple[CacheWrite, ...],
    reads: tuple[ExecutionCacheRead, ...],
) -> tuple[CacheBinding, ...]:
    writes_by_field = {write.field: write for write in writes}
    bindings: list[CacheBinding] = []
    for read in reads:
        candidates = [
            field
            for field in layout
            if field.offset == read.offset
            and field.size == read.size
            and field.name in writes_by_field
        ]
        if len(candidates) != 1:
            raise CacheConstructionError(
                f"cache read {read.uop}:{read.name}@{read.offset}/{read.size} "
                f"has {len(candidates)} matching constructed fields"
            )
        field = candidates[0]
        write = writes_by_field[field.name]
        if WRITE_SIZES[write.writer] != field.size:
            raise CacheConstructionError(
                f"writer size mismatch for cache field {field.name}"
            )
        bindings.append(
            CacheBinding(
                offset=read.offset,
                size=read.size,
                layout_field=field.name,
                written_value=write.value,
                writer=write.writer,
                execution_uop=read.uop,
                execution_name=read.name,
            )
        )
    return tuple(bindings)


def _extract_construction(
    session: ExtractionSession,
    specialize_tokens: list[Any],
    layout_tokens: list[Any],
    descriptor_case: str,
) -> JoinedCacheConstruction:
    function_name = "do_specialize_instance_load_attr"
    function = _function_body(specialize_tokens, function_name)
    case_line, case = _case_block(function, descriptor_case)
    installs = _calls(case, "specialize")
    matching_installs = [
        (token, arguments)
        for token, arguments in installs
        if len(arguments) == 2
    ]
    if len(matching_installs) != 1:
        raise CacheConstructionError(
            f"expected one installer in descriptor case {descriptor_case}, "
            f"found {len(matching_installs)}"
        )
    install_token, install_arguments = matching_installs[0]
    target_opcode = _render(install_arguments[1])
    if not target_opcode:
        raise CacheConstructionError(
            f"empty specialization target in descriptor case {descriptor_case}"
        )
    writes = _cache_writes(case)
    expected_fields = {
        "PROPERTY": (
            frozenset({"type_version", "descr"}),
            frozenset({"type_version", "keys_version", "descr"}),
        ),
        "GETATTRIBUTE_IS_PYTHON_FUNCTION": (
            frozenset({"type_version", "keys_version", "descr"}),
        ),
    }[descriptor_case]
    actual_fields = frozenset(write.field for write in writes)
    if (
        actual_fields not in expected_fields
        or len(actual_fields) != len(writes)
    ):
        raise CacheConstructionError(
            f"{target_opcode} cache write set changed: "
            f"{tuple(write.field for write in writes)}"
        )
    cache_type = _cache_type(case, {write.cache_variable for write in writes})
    layout, cache_size = _cache_layout(layout_tokens, cache_type)
    execution = extract_from_session(session, target_opcode)
    reads = _execution_cache_reads(execution)
    bindings = _join_bindings(layout, writes, reads)
    write_values = {write.value for write in writes}
    return JoinedCacheConstruction(
        target_opcode=target_opcode,
        family=execution.family,
        descriptor_case=descriptor_case,
        construction_function=function_name,
        construction_source_line=case_line,
        install_source_line=install_token.line,
        cache_type=cache_type,
        cache_size=cache_size,
        layout=layout,
        failure_checks=_failure_checks(case),
        assertions=_assertions(case),
        source_bindings=_source_bindings(case, write_values),
        cache_writes=writes,
        execution_source_line=execution.source.line,
        execution_cache_reads=reads,
        cache_bindings=bindings,
        execution_guards=tuple(guard.condition for guard in execution.guards),
        deopt_target=execution.deopt.target,
        fast_contract=execution.fast_action.trusted_contract,
    )


def build_cache_construction_report(
    cpython_root: Path,
    *,
    descriptor_cases: tuple[str, ...] = TARGET_DESCRIPTOR_CASES,
) -> CacheConstructionReport:
    if (
        not descriptor_cases
        or len(set(descriptor_cases)) != len(descriptor_cases)
        or any(case not in TARGET_DESCRIPTOR_CASES for case in descriptor_cases)
    ):
        raise CacheConstructionError(
            f"unsupported callable LOAD_ATTR descriptor cases: {descriptor_cases}"
        )
    session = analyze_cpython(cpython_root)
    lexer = session.analyzer.lexer
    specialize_path = session.cpython_root / "Python" / "specialize.c"
    layout_path = session.cpython_root / "Include" / "internal" / "pycore_code.h"
    if not specialize_path.is_file():
        raise ExtractionError(f"missing specialization source: {specialize_path}")
    if not layout_path.is_file():
        raise ExtractionError(f"missing cache layout source: {layout_path}")
    specialize_tokens = _significant(
        lexer.tokenize(
            specialize_path.read_text(), filename=str(specialize_path)
        ),
        lexer,
    )
    layout_tokens = _significant(
        lexer.tokenize(layout_path.read_text(), filename=str(layout_path)), lexer
    )
    constructions = tuple(
        _extract_construction(
            session,
            specialize_tokens,
            layout_tokens,
            descriptor_case,
        )
        for descriptor_case in descriptor_cases
    )
    return CacheConstructionReport(
        schema_version=CACHE_CONSTRUCTION_SCHEMA_VERSION,
        cpython_version=session.cpython_version,
        commit=session.commit,
        construction_source_file="Python/specialize.c",
        layout_source_file="Include/internal/pycore_code.h",
        total_constructions=len(constructions),
        constructions=constructions,
    )
