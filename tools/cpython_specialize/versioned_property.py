from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Iterable

from .cache_construction import (
    CacheConstructionError,
    CacheField,
    ExecutionCacheRead,
    FailureCheck,
    SourceBinding,
    _assertions,
    _cache_layout,
    _case_block,
    _execution_cache_reads,
    _failure_checks,
    _function_body,
    _matching,
    _render,
    _significant,
    _source_bindings,
)
from .extractor import (
    ExtractionError,
    analyze_cpython,
    analyze_cpython_source_file,
    extract_from_session,
)
from .installations import build_installation_report


VERSIONED_PROPERTY_SCHEMA_VERSION = 4

VERSIONED_PROPERTY_CONSTRUCTION_GROUPS = {
    "inline-values": ("INLINE_VALUES",),
    "object-slot": ("OBJECT_SLOT", "DUNDER_CLASS"),
    "materialized-dict-hint": ("MATERIALIZED_DICT_HINT",),
    "module-dict": ("MODULE_DICT",),
}


@dataclass(frozen=True)
class PropertyCacheWrite:
    writer: str
    cache_variable: str
    field: str
    value: str
    size: int
    source_line: int


@dataclass(frozen=True)
class PropertyCacheBinding:
    offset: int
    size: int
    layout_field: str
    written_value: str
    writer: str
    execution_uop: str
    execution_name: str


@dataclass(frozen=True)
class VersionedPropertyConstruction:
    target_opcode: str
    construction_kind: str
    construction_function: str
    construction_source_line: int
    install_source_line: int
    target_expression: str
    target_origin_line: int
    cache_type: str
    cache_size: int
    failure_checks: tuple[FailureCheck, ...]
    assertions: tuple[str, ...]
    source_bindings: tuple[SourceBinding, ...]
    cache_writes: tuple[PropertyCacheWrite, ...]
    execution_source_line: int
    execution_cache_reads: tuple[ExecutionCacheRead, ...]
    cache_bindings: tuple[PropertyCacheBinding, ...]
    execution_guards: tuple[str, ...]
    excluded_exit_classes: tuple[str, ...]
    excluded_exit_conditions: tuple[str, ...]
    deopt_target: str
    fast_contract: str


@dataclass(frozen=True)
class VersionedPropertyReport:
    schema_version: int
    cpython_version: str
    commit: str
    construction_source_file: str
    layout_source_file: str
    cache_layout: tuple[CacheField, ...]
    cache_size: int
    constructions: tuple[VersionedPropertyConstruction, ...]
    remaining_trusted_contracts: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def versioned_property_source_protocol(
    construction: VersionedPropertyConstruction,
) -> str:
    """Classify an exact, source-derived direct LOAD_ATTR producer protocol.

    This deliberately does not branch on a CPython version string.  The two
    historical protocols differ in checks which are semantically relevant:
    older slot specialization did not reject ``_Py_AFTER_ITEMS`` layouts and
    older module specialization rejected a module-level ``__getattr__``
    instead of rejecting an exact lazy-import value.
    """

    conditions = tuple(check.condition for check in construction.failure_checks)

    def has(fragment: str) -> bool:
        return any(fragment in condition for condition in conditions)

    if construction.construction_kind == "OBJECT_SLOT":
        if not all(
            has(fragment)
            for fragment in (
                "PyObject_TypeCheck",
                "Py_AUDIT_READ",
                "offset != ( uint16_t ) offset",
            )
        ):
            raise CacheConstructionError("OBJECT_SLOT construction checks changed")
        return (
            "object-slot-after-items+audit"
            if has("_Py_AFTER_ITEMS")
            else "object-slot-audit-only"
        )

    if construction.construction_kind == "DUNDER_CLASS":
        if conditions:
            raise CacheConstructionError("DUNDER_CLASS gained a failure check")
        return "dunder-class-ob-type-offset"

    if construction.construction_kind == "MODULE_DICT":
        if not all(
            has(fragment)
            for fragment in (
                "dk_kind != DICT_KEYS_UNICODE",
                "index != ( uint16_t ) index",
                "keys_version == 0",
            )
        ):
            raise CacheConstructionError("MODULE_DICT construction checks changed")
        bindings = tuple(
            (binding.name, binding.expression)
            for binding in construction.source_bindings
            if binding.name == "index"
        )
        lazy_value = has("PyLazyImport_CheckExact")
        lookup_and_value = any(
            "_PyDict_LookupIndexAndValue ( dict , name , & value )" in expression
            for _, expression in bindings
        )
        getattr_absence = has("index != DKIX_EMPTY") and any(
            "_PyDict_LookupIndex ( dict , & _Py_ID ( __getattr__ ) )" in expression
            for _, expression in bindings
        )
        name_lookup = any(
            expression == "_PyDict_LookupIndex ( dict , name )"
            for _, expression in bindings
        )
        if lazy_value and lookup_and_value and not getattr_absence:
            return "module-lazy-value-rejection"
        if getattr_absence and name_lookup and not lazy_value and not lookup_and_value:
            return "module-getattr-absence"
        raise CacheConstructionError("MODULE_DICT lookup protocol changed")

    return "current"


def _calls(tokens: list[Any], name: str) -> list[tuple[Any, tuple[tuple[Any, ...], ...]]]:
    result: list[tuple[Any, tuple[tuple[Any, ...], ...]]] = []
    for index, token in enumerate(tokens[:-1]):
        if token.text != name or tokens[index + 1].text != "(":
            continue
        close = _matching(tokens, index + 1, "(", ")")
        arguments: list[list[Any]] = [[]]
        depth = 0
        for item in tokens[index + 2 : close]:
            if item.text in {"(", "[", "{"}:
                depth += 1
            elif item.text in {")", "]", "}"}:
                depth -= 1
            if item.text == "," and depth == 0:
                arguments.append([])
            else:
                arguments[-1].append(item)
        result.append((token, tuple(tuple(arg) for arg in arguments)))
    return result


def _direct_writes(tokens: list[Any], cache_variable: str) -> tuple[PropertyCacheWrite, ...]:
    writes: list[PropertyCacheWrite] = []
    for index in range(len(tokens) - 4):
        if (
            tokens[index].text == cache_variable
            and tokens[index + 1].text == "->"
            and tokens[index + 3].text == "="
        ):
            end = next(
                (cursor for cursor in range(index + 4, len(tokens)) if tokens[cursor].text == ";"),
                None,
            )
            if end is None:
                raise CacheConstructionError(
                    f"unterminated cache assignment at line {tokens[index].line}"
                )
            writes.append(
                PropertyCacheWrite(
                    writer="direct_uint16",
                    cache_variable=cache_variable,
                    field=tokens[index + 2].text,
                    value=_render(tokens[index + 4 : end]),
                    size=1,
                    source_line=tokens[index].line,
                )
            )
    return tuple(writes)


def _u32_writes(tokens: list[Any], cache_variable: str) -> tuple[PropertyCacheWrite, ...]:
    writes: list[PropertyCacheWrite] = []
    for token, arguments in _calls(tokens, "write_u32"):
        if len(arguments) != 2:
            raise CacheConstructionError(f"write_u32 changed arity at line {token.line}")
        target = list(arguments[0])
        if len(target) != 3 or [item.text for item in target[:2]] != [cache_variable, "->"]:
            continue
        writes.append(
            PropertyCacheWrite(
                writer="write_u32",
                cache_variable=cache_variable,
                field=target[2].text,
                value=_render(arguments[1]),
                size=2,
                source_line=token.line,
            )
        )
    return tuple(writes)


def _pointer_writes(
    tokens: list[Any], cache_variable: str
) -> tuple[PropertyCacheWrite, ...]:
    writes: list[PropertyCacheWrite] = []
    for token, arguments in _calls(tokens, "write_ptr"):
        if len(arguments) != 2:
            raise CacheConstructionError(f"write_ptr changed arity at line {token.line}")
        target = list(arguments[0])
        if len(target) != 3 or [item.text for item in target[:2]] != [cache_variable, "->"]:
            continue
        writes.append(
            PropertyCacheWrite(
                writer="write_ptr",
                cache_variable=cache_variable,
                field=target[2].text,
                value=_render(arguments[1]),
                size=4,
                source_line=token.line,
            )
        )
    return tuple(writes)


def _writes(tokens: list[Any], cache_variable: str) -> tuple[PropertyCacheWrite, ...]:
    writes = (
        _direct_writes(tokens, cache_variable)
        + _u32_writes(tokens, cache_variable)
        + _pointer_writes(tokens, cache_variable)
    )
    return tuple(sorted(writes, key=lambda item: item.source_line))


def _join(
    layout: tuple[CacheField, ...],
    writes: tuple[PropertyCacheWrite, ...],
    reads: tuple[ExecutionCacheRead, ...],
) -> tuple[PropertyCacheBinding, ...]:
    by_field = {write.field: write for write in writes}
    result: list[PropertyCacheBinding] = []
    for read in reads:
        candidates = [
            field
            for field in layout
            if field.offset == read.offset
            and field.size == read.size
            and field.name in by_field
        ]
        if len(candidates) != 1:
            raise CacheConstructionError(
                f"{read.uop}:{read.name}@{read.offset}/{read.size} has "
                f"{len(candidates)} construction matches"
            )
        field = candidates[0]
        write = by_field[field.name]
        if write.size != field.size:
            raise CacheConstructionError(f"writer size changed for {field.name}")
        result.append(
            PropertyCacheBinding(
                offset=read.offset,
                size=read.size,
                layout_field=field.name,
                written_value=write.value,
                writer=write.writer,
                execution_uop=read.uop,
                execution_name=read.name,
            )
        )
    return tuple(result)


def _unique_install(tokens: list[Any], expression: str) -> int:
    matches = [
        token.line
        for token, arguments in _calls(tokens, "specialize")
        if len(arguments) == 2 and _render(arguments[1]) == expression
    ]
    if len(matches) != 1:
        raise CacheConstructionError(
            f"expected one specialize(..., {expression}), got {len(matches)}"
        )
    return matches[0]


def _construction(
    *,
    session: Any,
    tokens: list[Any],
    layout: tuple[CacheField, ...],
    cache_size: int,
    target: str,
    kind: str,
    function_name: str,
    body: list[Any],
    source_line: int,
    install_expression: str,
    target_origin_line: int,
) -> VersionedPropertyConstruction:
    rule = extract_from_session(session, target)
    writes = _writes(body, "cache")
    if {write.field for write in writes} != {"version", "index"}:
        raise CacheConstructionError(
            f"{kind} cache write set changed: {[write.field for write in writes]}"
        )
    reads = _execution_cache_reads(rule)
    bindings = _join(layout, writes, reads)
    values = {write.value for write in writes}
    return VersionedPropertyConstruction(
        target_opcode=target,
        construction_kind=kind,
        construction_function=function_name,
        construction_source_line=source_line,
        install_source_line=_unique_install(body, install_expression),
        target_expression=install_expression,
        target_origin_line=target_origin_line,
        cache_type="_PyAttrCache",
        cache_size=cache_size,
        failure_checks=_failure_checks(body),
        assertions=_assertions(body),
        source_bindings=_source_bindings(body, values | {"offset", "index"}),
        cache_writes=writes,
        execution_source_line=rule.source.line,
        execution_cache_reads=reads,
        cache_bindings=bindings,
        execution_guards=tuple(guard.condition for guard in rule.guards),
        excluded_exit_classes=tuple(
            item.classification
            for item in rule.exits
            if item.classification != "specialization_guard"
        ),
        excluded_exit_conditions=tuple(
            item.condition
            for item in rule.exits
            if item.classification != "specialization_guard"
        ),
        deopt_target=rule.deopt.target,
        fast_contract=rule.fast_action.trusted_contract,
    )


def build_versioned_property_report(
    cpython_root: Path,
    *,
    bytecodes_source: Path | None = None,
    specialize_source: Path | None = None,
    layout_source: Path | None = None,
    construction_groups: tuple[str, ...] = tuple(
        VERSIONED_PROPERTY_CONSTRUCTION_GROUPS
    ),
) -> VersionedPropertyReport:
    if (
        not construction_groups
        or len(set(construction_groups)) != len(construction_groups)
        or any(
            group not in VERSIONED_PROPERTY_CONSTRUCTION_GROUPS
            for group in construction_groups
        )
    ):
        raise CacheConstructionError(
            f"unsupported versioned LOAD_ATTR groups: {construction_groups}"
        )
    session = (
        analyze_cpython(cpython_root)
        if bytecodes_source is None
        else analyze_cpython_source_file(cpython_root, bytecodes_source)
    )
    lexer = session.analyzer.lexer
    specialize_path = (
        session.cpython_root / "Python" / "specialize.c"
        if specialize_source is None
        else specialize_source.resolve()
    )
    layout_path = (
        session.cpython_root / "Include" / "internal" / "pycore_code.h"
        if layout_source is None
        else layout_source.resolve()
    )
    if not specialize_path.is_file() or not layout_path.is_file():
        raise ExtractionError("missing CPython specialization/cache-layout source")
    specialize_tokens = _significant(
        lexer.tokenize(specialize_path.read_text(), filename=str(specialize_path)), lexer
    )
    layout_tokens = _significant(
        lexer.tokenize(layout_path.read_text(), filename=str(layout_path)), lexer
    )
    layout, cache_size = _cache_layout(layout_tokens, "_PyAttrCache")

    installations = build_installation_report(
        cpython_root,
        bytecodes_source=bytecodes_source,
        specialize_source=specialize_source,
    )
    constructions: list[VersionedPropertyConstruction] = []

    def unique_origin(function: str, target: str) -> int:
        matches = [
            origin.origin_line
            for site in installations.sites
            if site.function == function and target in site.target_candidates
            for origin in site.target_provenance
            if origin.target == target
        ]
        if len(matches) != 1:
            raise CacheConstructionError(
                f"{target} provenance changed: {len(matches)} matches"
            )
        return matches[0]

    if "inline-values" in construction_groups:
        inline_function = "specialize_dict_access_inline"
        inline_body = _function_body(specialize_tokens, inline_function)
        inline_function_line = next(
            token.line
            for token in specialize_tokens
            if token.text == inline_function
        )
        constructions.append(
            _construction(
                session=session,
                tokens=specialize_tokens,
                layout=layout,
                cache_size=cache_size,
                target="LOAD_ATTR_INSTANCE_VALUE",
                kind="INLINE_VALUES",
                function_name=inline_function,
                body=inline_body,
                source_line=inline_function_line,
                install_expression="values_op",
                target_origin_line=unique_origin(
                    inline_function, "LOAD_ATTR_INSTANCE_VALUE"
                ),
            )
        )

    if "object-slot" in construction_groups:
        dispatcher_function = "do_specialize_instance_load_attr"
        dispatcher = _function_body(specialize_tokens, dispatcher_function)
        for case_name in ("OBJECT_SLOT", "DUNDER_CLASS"):
            case_line, case_body = _case_block(dispatcher, case_name)
            constructions.append(
                _construction(
                    session=session,
                    tokens=specialize_tokens,
                    layout=layout,
                    cache_size=cache_size,
                    target="LOAD_ATTR_SLOT",
                    kind=case_name,
                    function_name=dispatcher_function,
                    body=case_body,
                    source_line=case_line,
                    install_expression="LOAD_ATTR_SLOT",
                    target_origin_line=case_line,
                )
            )

    if "materialized-dict-hint" in construction_groups:
        hint_function = "specialize_dict_access_hint"
        hint_body = _function_body(specialize_tokens, hint_function)
        hint_function_line = next(
            token.line
            for token in specialize_tokens
            if token.text == hint_function
        )
        constructions.append(
            _construction(
                session=session,
                tokens=specialize_tokens,
                layout=layout,
                cache_size=cache_size,
                target="LOAD_ATTR_WITH_HINT",
                kind="MATERIALIZED_DICT_HINT",
                function_name=hint_function,
                body=hint_body,
                source_line=hint_function_line,
                install_expression="hint_op",
                target_origin_line=unique_origin(
                    hint_function, "LOAD_ATTR_WITH_HINT"
                ),
            )
        )

    if "module-dict" in construction_groups:
        module_function = "specialize_module_load_attr_lock_held"
        module_body = _function_body(specialize_tokens, module_function)
        module_function_line = next(
            token.line
            for token in specialize_tokens
            if token.text == module_function
        )
        constructions.append(
            _construction(
                session=session,
                tokens=specialize_tokens,
                layout=layout,
                cache_size=cache_size,
                target="LOAD_ATTR_MODULE",
                kind="MODULE_DICT",
                function_name=module_function,
                body=module_body,
                source_line=module_function_line,
                install_expression="LOAD_ATTR_MODULE",
                target_origin_line=module_function_line,
            )
        )
    return VersionedPropertyReport(
        schema_version=VERSIONED_PROPERTY_SCHEMA_VERSION,
        cpython_version=session.cpython_version,
        commit=session.commit,
        construction_source_file="Python/specialize.c",
        layout_source_file="Include/internal/pycore_code.h",
        cache_layout=layout,
        cache_size=cache_size,
        constructions=tuple(constructions),
        remaining_trusted_contracts=(
            "descriptor-classification+type-version-invalidation",
            "inline-values-routing+offset+shared-keys-stability",
            "object-slot-offset+raw-pointer-read",
            "managed-dict-routing+hint-revalidation",
            "module-getattro+dict-keys-version-index-invalidation",
        ),
    )
