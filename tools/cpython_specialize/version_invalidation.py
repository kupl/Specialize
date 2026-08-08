from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from .cache_construction import (
    CacheConstructionError,
    _calls,
    _function_body,
    _render,
    _significant,
)
from .extractor import (
    ExtractionError,
    analyze_cpython,
    analyze_cpython_source_file,
)
from .installations import _function_spans


VERSION_INVALIDATION_SCHEMA_VERSION = 4


TYPE_INVALIDATOR_FUNCTIONS = (
    "type_modified_unlocked",
    "_PyType_Modified_Unlocked",
)


@dataclass(frozen=True)
class CallEvidence:
    function: str
    callee: str
    arguments: tuple[str, ...]
    source_line: int


@dataclass(frozen=True)
class AssignmentEvidence:
    function: str
    target: str
    value: str
    source_line: int


@dataclass(frozen=True)
class FunctionMutatorEvidence:
    function: str
    source_line: int
    clear_version_lines: tuple[int, ...]
    relevant_fields: tuple[str, ...]


@dataclass(frozen=True)
class TypeInvalidationEvidence:
    source_file: str
    invalidator_function: str
    recursive_calls: tuple[CallEvidence, ...]
    version_clear_calls: tuple[CallEvidence, ...]
    lookup_function: str
    guarded_version_returns: tuple[AssignmentEvidence, ...]
    shared_keys_source_file: str
    shared_keys_mutator_function: str
    shared_keys_owner_invalidation_calls: tuple[CallEvidence, ...]


@dataclass(frozen=True)
class FunctionInvalidationEvidence:
    source_file: str
    clear_function: str
    cleared_assignment: AssignmentEvidence
    synchronized_clear_function: str
    clear_protocol: str
    delegated_clear_calls: tuple[CallEvidence, ...]
    mutators: tuple[FunctionMutatorEvidence, ...]


@dataclass(frozen=True)
class TypeInvalidationReport:
    schema_version: int
    cpython_version: str
    commit: str
    type_invalidation: TypeInvalidationEvidence

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class VersionInvalidationReport:
    schema_version: int
    cpython_version: str
    commit: str
    type_invalidation: TypeInvalidationEvidence
    function_invalidation: FunctionInvalidationEvidence

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _mask_c_literals(source: str) -> str:
    """Hide literal contents unsupported by cases_generator's C lexer.

    This preserves every newline and quote, so token source locations remain
    exact. CPython's lexer still performs all tokenization and brace matching.
    """

    output = list(source)
    quote: str | None = None
    continuation = False
    escaped = False
    for index, character in enumerate(source):
        if quote is None:
            if character in {'"', "'"}:
                quote = character
            continue
        if character == "\n":
            if not continuation:
                quote = None
            continuation = False
            escaped = False
            continue
        if escaped:
            output[index] = " "
            escaped = False
            continue
        if character == "\\":
            if index + 1 < len(source) and source[index + 1] == "\n":
                continuation = True
                continue
            output[index] = " "
            escaped = True
            continue
        if character == quote:
            quote = None
            continue
        output[index] = " "
    return "".join(output)


def _tokens(path: Path, lexer: Any) -> list[Any]:
    return _significant(
        lexer.tokenize(
            _mask_c_literals(path.read_text()), filename=str(path)
        ),
        lexer,
    )


def _call_evidence(
    body: list[Any], function: str, callee: str
) -> tuple[CallEvidence, ...]:
    return tuple(
        CallEvidence(
            function=function,
            callee=callee,
            arguments=tuple(_render(argument) for argument in arguments),
            source_line=token.line,
        )
        for token, arguments in _calls(body, callee)
    )


def _assignments(
    body: list[Any], function: str, target_suffix: tuple[str, ...]
) -> tuple[AssignmentEvidence, ...]:
    result: list[AssignmentEvidence] = []
    width = len(target_suffix)
    for index in range(len(body) - width - 1):
        if tuple(token.text for token in body[index : index + width]) != target_suffix:
            continue
        equal = index + width
        if body[equal].text != "=":
            continue
        end = equal + 1
        while end < len(body) and body[end].text != ";":
            end += 1
        result.append(
            AssignmentEvidence(
                function=function,
                target=_render(body[index:equal]),
                value=_render(body[equal + 1 : end]),
                source_line=body[index].line,
            )
        )
    return tuple(result)


def _version_returns(body: list[Any], function: str) -> tuple[AssignmentEvidence, ...]:
    result: list[AssignmentEvidence] = []
    rendered = _render(body)
    cache_result_protocol = (
        "struct _PyTypeCacheLookupResult r = "
        "_PyTypeCache_Lookup ( type , name )" in rendered
        and "if ( r . cache_hit )" in rendered
    )
    for index, token in enumerate(body[:-1]):
        if token.text != "return":
            continue
        source_value = body[index + 1].text
        value = source_value
        if source_value not in {"entry_version", "version_tag"}:
            if (
                cache_result_protocol
                and tuple(
                    item.text for item in body[index + 1 : index + 4]
                )
                == ("r", ".", "version_tag")
            ):
                value = "entry_version"
            else:
                continue
        result.append(
            AssignmentEvidence(
                function=function,
                target="return",
                value=value,
                source_line=token.line,
            )
        )
    return tuple(result)


def _function_mutators(
    tokens: list[Any], clear_callee: str
) -> tuple[tuple[FunctionMutatorEvidence, ...], tuple[CallEvidence, ...]]:
    relevant = {
        "func_code",
        "func_defaults",
        "func_kwdefaults",
        "func_closure",
        "vectorcall",
    }
    result: list[FunctionMutatorEvidence] = []
    clear_calls: list[CallEvidence] = []
    for function in _function_spans(tokens):
        body = tokens[function.body_open + 1 : function.body_close]
        calls = _calls(body, clear_callee)
        if not calls:
            continue
        clear_calls.extend(
            CallEvidence(
                function=function.name,
                callee=clear_callee,
                arguments=tuple(_render(argument) for argument in arguments),
                source_line=token.line,
            )
            for token, arguments in calls
        )
        result.append(
            FunctionMutatorEvidence(
                function=function.name,
                source_line=function.source_line,
                clear_version_lines=tuple(token.line for token, _ in calls),
                relevant_fields=tuple(
                    sorted({token.text for token in body if token.text in relevant})
                ),
            )
        )
    return tuple(result), tuple(clear_calls)


def _validate_type(type_evidence: TypeInvalidationEvidence) -> None:
    if not any(
        call.arguments == ("subclass",) for call in type_evidence.recursive_calls
    ):
        raise CacheConstructionError("type invalidation lost recursive subclass call")
    if not any(
        call.arguments == ("type", "0")
        for call in type_evidence.version_clear_calls
    ):
        raise CacheConstructionError("type invalidation no longer clears version to zero")
    if {item.value for item in type_evidence.guarded_version_returns} != {
        "entry_version",
        "version_tag",
    }:
        raise CacheConstructionError("type lookup version-return shape changed")


def _validate(report: VersionInvalidationReport) -> None:
    _validate_type(report.type_invalidation)
    function_evidence = report.function_invalidation
    if function_evidence.cleared_assignment.value != "FUNC_VERSION_CLEARED":
        raise CacheConstructionError("function invalidation clear value changed")
    if function_evidence.clear_protocol == "synchronized-wrapper-delegation":
        if not any(
            call.arguments == ("interp", "func")
            for call in function_evidence.delegated_clear_calls
        ):
            raise CacheConstructionError(
                "synchronized function clear lost delegation"
            )
    elif function_evidence.clear_protocol == "direct-interpreter-clear":
        if not function_evidence.delegated_clear_calls or not all(
            len(call.arguments) == 2
            for call in function_evidence.delegated_clear_calls
        ):
            raise CacheConstructionError(
                "direct function clear lost interpreter/function arguments"
            )
    else:
        raise CacheConstructionError("unknown function clear protocol")
    covered_fields = {
        field for mutator in function_evidence.mutators for field in mutator.relevant_fields
    }
    required_fields = {
        "func_code",
        "func_defaults",
        "func_kwdefaults",
        "func_closure",
        "vectorcall",
    }
    if not required_fields <= covered_fields:
        raise CacheConstructionError(
            "function version mutators no longer cover all callable fields"
        )


def _shared_keys_owner_invalidation(
    *,
    session: Any,
    dict_source: Path | None,
    invalidator_function: str,
) -> tuple[str, str, tuple[CallEvidence, ...]]:
    """Extract the optional shared-keys-to-owning-type invalidation edge.

    CPython 3.16 can omit a separate keys-version execution guard because a
    new key in a split dictionary invalidates the version of the type owning
    those shared keys.  Merely finding a call to the type invalidator is not
    enough: bind it to ``insert_split_key``, the shared-keys conversion, the
    owning-type load, and the non-null branch that dominates the call.

    Older revisions have the same mutator without this protocol.  They
    intentionally produce an empty call tuple and continue to rely on their
    explicit keys-version guard.
    """

    source_file = "Objects/dictobject.c"
    function = "insert_split_key"
    dict_path = (
        session.cpython_root / "Objects" / "dictobject.c"
        if dict_source is None
        else dict_source.resolve()
    )
    if not dict_path.is_file():
        raise ExtractionError("missing CPython shared-keys invalidation source")
    body = _function_body(_tokens(dict_path, session.analyzer.lexer), function)
    calls = _call_evidence(body, function, invalidator_function)
    rendered = _render(body)
    protocol = (
        "struct _instancekeysobject * shared_keys = "
        "_PyDictKeys_AsSharedKeys ( keys ) ; "
        "PyTypeObject * type = FT_ATOMIC_LOAD_PTR_ACQUIRE ( "
        "shared_keys -> dsk_owning_type ) ; "
        f"if ( type ) {{ {invalidator_function} ( type ) ; }}"
    )
    if calls:
        if len(calls) != 1 or calls[0].arguments != ("type",):
            raise CacheConstructionError(
                "shared-keys owning-type invalidation call shape changed"
            )
        if protocol not in rendered:
            raise CacheConstructionError(
                "shared-keys owning-type provenance/control flow changed"
            )
    elif protocol in rendered:
        raise CacheConstructionError(
            "shared-keys invalidation protocol exists without a unique call"
        )
    return source_file, function, calls


def _type_invalidation_evidence(
    session: Any,
    type_source: Path | None = None,
    dict_source: Path | None = None,
) -> TypeInvalidationEvidence:
    type_path = (
        session.cpython_root / "Objects" / "typeobject.c"
        if type_source is None
        else type_source.resolve()
    )
    if not type_path.is_file():
        raise ExtractionError("missing CPython type invalidation source")
    lexer = session.analyzer.lexer
    type_tokens = _tokens(type_path, lexer)
    candidates: list[tuple[str, list[Any]]] = []
    for function in TYPE_INVALIDATOR_FUNCTIONS:
        try:
            body = _function_body(type_tokens, function)
        except CacheConstructionError:
            continue
        candidates.append((function, body))
    if len(candidates) != 1:
        raise CacheConstructionError(
            "expected exactly one supported recursive type invalidator, "
            f"got {[function for function, _ in candidates]}"
        )
    type_invalidator, type_body = candidates[0]
    lookup_function = "_PyType_LookupStackRefAndVersion"
    lookup_body = _function_body(type_tokens, lookup_function)
    (
        shared_keys_source_file,
        shared_keys_mutator_function,
        shared_keys_owner_invalidation_calls,
    ) = _shared_keys_owner_invalidation(
        session=session,
        dict_source=dict_source,
        invalidator_function=type_invalidator,
    )
    return TypeInvalidationEvidence(
        source_file="Objects/typeobject.c",
        invalidator_function=type_invalidator,
        recursive_calls=_call_evidence(
            type_body, type_invalidator, type_invalidator
        ),
        version_clear_calls=_call_evidence(
            type_body, type_invalidator, "set_version_unlocked"
        ),
        lookup_function=lookup_function,
        guarded_version_returns=_version_returns(lookup_body, lookup_function),
        shared_keys_source_file=shared_keys_source_file,
        shared_keys_mutator_function=shared_keys_mutator_function,
        shared_keys_owner_invalidation_calls=(
            shared_keys_owner_invalidation_calls
        ),
    )


def build_type_invalidation_report(
    cpython_root: Path,
    *,
    bytecodes_source: Path | None = None,
    type_source: Path | None = None,
    dict_source: Path | None = None,
) -> TypeInvalidationReport:
    session = (
        analyze_cpython(cpython_root)
        if bytecodes_source is None
        else analyze_cpython_source_file(cpython_root, bytecodes_source)
    )
    type_evidence = _type_invalidation_evidence(
        session, type_source, dict_source
    )
    _validate_type(type_evidence)
    return TypeInvalidationReport(
        schema_version=VERSION_INVALIDATION_SCHEMA_VERSION,
        cpython_version=session.cpython_version,
        commit=session.commit,
        type_invalidation=type_evidence,
    )


def build_version_invalidation_report(
    cpython_root: Path,
    *,
    bytecodes_source: Path | None = None,
    type_source: Path | None = None,
    dict_source: Path | None = None,
    function_source: Path | None = None,
) -> VersionInvalidationReport:
    session = (
        analyze_cpython(cpython_root)
        if bytecodes_source is None
        else analyze_cpython_source_file(cpython_root, bytecodes_source)
    )
    function_path = (
        session.cpython_root / "Objects" / "funcobject.c"
        if function_source is None
        else function_source.resolve()
    )
    if not function_path.is_file():
        raise ExtractionError("missing CPython function invalidation source")
    function_tokens = _tokens(function_path, session.analyzer.lexer)
    type_evidence = _type_invalidation_evidence(
        session, type_source, dict_source
    )

    clear_function = "func_clear_version"
    clear_body = _function_body(function_tokens, clear_function)
    clear_assignments = _assignments(
        clear_body, clear_function, ("func", "->", "func_version")
    )
    if len(clear_assignments) != 1:
        raise CacheConstructionError("expected one function-version clear assignment")
    function_names = {function.name for function in _function_spans(function_tokens)}
    synchronized = "_PyFunction_ClearVersion"
    if synchronized in function_names:
        clear_protocol = "synchronized-wrapper-delegation"
        synchronized_body = _function_body(function_tokens, synchronized)
        delegated_clear_calls = _call_evidence(
            synchronized_body, synchronized, clear_function
        )
        mutators, _ = _function_mutators(function_tokens, synchronized)
    else:
        clear_protocol = "direct-interpreter-clear"
        synchronized = clear_function
        mutators, delegated_clear_calls = _function_mutators(
            function_tokens, clear_function
        )

    report = VersionInvalidationReport(
        schema_version=VERSION_INVALIDATION_SCHEMA_VERSION,
        cpython_version=session.cpython_version,
        commit=session.commit,
        type_invalidation=type_evidence,
        function_invalidation=FunctionInvalidationEvidence(
            source_file="Objects/funcobject.c",
            clear_function=clear_function,
            cleared_assignment=clear_assignments[0],
            synchronized_clear_function=synchronized,
            clear_protocol=clear_protocol,
            delegated_clear_calls=delegated_clear_calls,
            mutators=mutators,
        ),
    )
    _validate(report)
    return report
