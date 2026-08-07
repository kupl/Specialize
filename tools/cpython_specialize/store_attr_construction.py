from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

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
from .extractor import ExtractionError, analyze_cpython, extract_from_session
from .installations import build_installation_report
from .versioned_property import PropertyCacheBinding, PropertyCacheWrite, _join, _writes


STORE_ATTR_CONSTRUCTION_SCHEMA_VERSION = 2


@dataclass(frozen=True)
class StoreAttrSlotConstruction:
    target_opcode: str
    construction_function: str
    construction_case: str
    construction_source_line: int
    install_source_line: int
    descriptor_analysis_function: str
    cache_type: str
    cache_size: int
    cache_writes: tuple[PropertyCacheWrite, ...]
    execution_source_line: int
    execution_cache_reads: tuple[ExecutionCacheRead, ...]
    cache_bindings: tuple[PropertyCacheBinding, ...]
    failure_checks: tuple["StoreFailureCheck", ...]
    assertions: tuple[str, ...]
    execution_guards: tuple[str, ...]
    macro_parts: tuple[str, ...]
    deopt_target: str
    fast_contract: str


@dataclass(frozen=True)
class StorePathCondition:
    condition: str
    branch_taken: bool
    source_line: int


@dataclass(frozen=True)
class StoreAttrManagedConstruction:
    target_opcode: str
    construction_kind: str
    construction_function: str
    construction_source_line: int
    install_source_line: int
    target_expression: str
    target_origin_line: int
    target_origin_switch_cases: tuple[str, ...]
    routing_function: str
    routing_path_conditions: tuple[StorePathCondition, ...]
    cache_type: str
    cache_size: int
    cache_writes: tuple[PropertyCacheWrite, ...]
    failure_checks: tuple[FailureCheck, ...]
    assertions: tuple[str, ...]
    source_bindings: tuple[SourceBinding, ...]
    execution_source_line: int
    execution_cache_reads: tuple[ExecutionCacheRead, ...]
    cache_bindings: tuple[PropertyCacheBinding, ...]
    execution_guards: tuple[str, ...]
    execution_guard_stack_offsets: tuple[tuple[int, ...], ...]
    macro_parts: tuple[str, ...]
    deopt_target: str
    fast_contract: str


@dataclass(frozen=True)
class StoreAttrConstructionReport:
    schema_version: int
    cpython_version: str
    commit: str
    construction_source_file: str
    execution_source_file: str
    layout_source_file: str
    cache_layout: tuple[CacheField, ...]
    slot: StoreAttrSlotConstruction
    instance_value: StoreAttrManagedConstruction
    with_hint: StoreAttrManagedConstruction
    remaining_trusted_contracts: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class StoreFailureCheck:
    condition: str
    source_line: int
    failure_goto: str


def _goto_fail_checks(tokens: list[Any]) -> tuple[StoreFailureCheck, ...]:
    checks: list[StoreFailureCheck] = []
    for index, token in enumerate(tokens[:-1]):
        if token.text != "if" or tokens[index + 1].text != "(":
            continue
        close = _matching(tokens, index + 1, "(", ")")
        body_start = close + 1
        if body_start >= len(tokens):
            continue
        if tokens[body_start].text == "{":
            body_close = _matching(tokens, body_start, "{", "}")
            body = tokens[body_start + 1 : body_close]
        else:
            body_end = next(
                (
                    cursor
                    for cursor in range(body_start, len(tokens))
                    if tokens[cursor].text == ";"
                ),
                None,
            )
            if body_end is None:
                raise CacheConstructionError(
                    f"unterminated STORE_ATTR condition at line {token.line}"
                )
            body = tokens[body_start : body_end + 1]
        has_goto_fail = any(
            body[cursor].text == "goto"
            and cursor + 1 < len(body)
            and body[cursor + 1].text == "fail"
            for cursor in range(len(body))
        )
        if has_goto_fail:
            checks.append(
                StoreFailureCheck(
                    condition=_render(tokens[index + 2 : close]),
                    source_line=token.line,
                    failure_goto="fail",
                )
            )
    return tuple(checks)


def _function_source_line(tokens: list[Any], function_name: str) -> int:
    for index, token in enumerate(tokens[:-1]):
        if token.text != function_name or tokens[index + 1].text != "(":
            continue
        close = _matching(tokens, index + 1, "(", ")")
        if close + 1 < len(tokens) and tokens[close + 1].text == "{":
            return token.line
    raise CacheConstructionError(f"function definition not found: {function_name}")


def _if_conditions(tokens: list[Any]) -> tuple[StorePathCondition, ...]:
    result: list[StorePathCondition] = []
    for index, token in enumerate(tokens[:-1]):
        if token.text != "if" or tokens[index + 1].text != "(":
            continue
        close = _matching(tokens, index + 1, "(", ")")
        result.append(
            StorePathCondition(
                condition=_render(tokens[index + 2 : close]),
                branch_taken=True,
                source_line=token.line,
            )
        )
    return tuple(result)


def _path_condition(
    conditions: tuple[StorePathCondition, ...],
    fragment: str,
    branch_taken: bool,
) -> StorePathCondition:
    exact = [item for item in conditions if fragment == item.condition]
    matches = exact or [item for item in conditions if fragment in item.condition]
    if len(matches) != 1:
        raise CacheConstructionError(
            f"expected one STORE_ATTR routing condition containing {fragment!r}, "
            f"got {len(matches)}"
        )
    match = matches[0]
    return StorePathCondition(match.condition, branch_taken, match.source_line)


def _managed_construction(
    *,
    session: Any,
    specialize_tokens: list[Any],
    layout: tuple[CacheField, ...],
    cache_size: int,
    installations: Any,
    routing_conditions: tuple[StorePathCondition, ...],
    target: str,
    kind: str,
    function_name: str,
    target_expression: str,
    path_fragments: tuple[tuple[str, bool], ...],
) -> StoreAttrManagedConstruction:
    body = _function_body(specialize_tokens, function_name)
    writes = _writes(body, "cache")
    if {write.field for write in writes} != {"version", "index"}:
        raise CacheConstructionError(
            f"{target} cache writes changed: {[item.field for item in writes]}"
        )
    rule = extract_from_session(session, target)
    reads = _execution_cache_reads(rule)
    bindings = _join(layout, writes, reads)

    sites = [
        site
        for site in installations.sites
        if site.function == function_name
        and site.target_expression == target_expression
        and target in site.target_candidates
        and site.resolution == "dataflow"
    ]
    if len(sites) != 1:
        raise CacheConstructionError(
            f"expected one {target} dataflow installation, got {len(sites)}"
        )
    site = sites[0]
    origins = [
        origin for origin in site.target_provenance if origin.target == target
    ]
    if len(origins) != 1:
        raise CacheConstructionError(
            f"expected one {target} target origin, got {len(origins)}"
        )
    origin = origins[0]
    if origin.switch_cases != ("ABSENT",):
        raise CacheConstructionError(f"{target} descriptor routing changed")
    if site.source_line <= max(write.source_line for write in writes):
        raise CacheConstructionError(f"{target} install/write ordering changed")

    values = {write.value for write in writes}
    return StoreAttrManagedConstruction(
        target_opcode=target,
        construction_kind=kind,
        construction_function=function_name,
        construction_source_line=_function_source_line(
            specialize_tokens, function_name
        ),
        install_source_line=site.source_line,
        target_expression=target_expression,
        target_origin_line=origin.origin_line,
        target_origin_switch_cases=origin.switch_cases,
        routing_function="specialize_dict_access",
        routing_path_conditions=tuple(
            _path_condition(routing_conditions, fragment, branch_taken)
            for fragment, branch_taken in path_fragments
        ),
        cache_type="_PyAttrCache",
        cache_size=cache_size,
        cache_writes=writes,
        failure_checks=_failure_checks(body),
        assertions=_assertions(body),
        source_bindings=_source_bindings(
            body,
            values | {"keys", "index", "value_addr", "offset"},
        ),
        execution_source_line=rule.source.line,
        execution_cache_reads=reads,
        cache_bindings=bindings,
        execution_guards=tuple(guard.condition for guard in rule.guards),
        execution_guard_stack_offsets=tuple(
            guard.stack_offsets for guard in rule.guards
        ),
        macro_parts=tuple(part.name for part in rule.parts),
        deopt_target=rule.deopt.target,
        fast_contract=rule.fast_action.trusted_contract,
    )


def _discovered_dataflow_target(
    session: Any,
    installations: Any,
    *,
    function_name: str,
    target_expression: str,
) -> str:
    sites = tuple(
        site
        for site in installations.sites
        if site.function == function_name
        and site.target_expression == target_expression
        and site.resolution == "dataflow"
    )
    if len(sites) != 1:
        raise CacheConstructionError(
            f"expected one discovered target for {function_name}:{target_expression}"
        )
    targets = tuple(
        target
        for target in sites[0].target_candidates
        if session.analysis.instructions[target].family is not None
        and session.analysis.instructions[target].family.name == "STORE_ATTR"
    )
    if len(targets) != 1:
        raise CacheConstructionError(
            f"expected one STORE_ATTR-family target for "
            f"{function_name}:{target_expression}, got {targets}"
        )
    return targets[0]


def build_store_attr_construction_report(
    cpython_root: Path,
) -> StoreAttrConstructionReport:
    session = analyze_cpython(cpython_root)
    lexer = session.analyzer.lexer
    specialize_path = session.cpython_root / "Python" / "specialize.c"
    layout_path = session.cpython_root / "Include" / "internal" / "pycore_code.h"
    if not specialize_path.is_file() or not layout_path.is_file():
        raise ExtractionError("missing CPython STORE_ATTR construction source")
    specialize_tokens = _significant(
        lexer.tokenize(
            specialize_path.read_text(), filename=str(specialize_path)
        ),
        lexer,
    )
    layout_tokens = _significant(
        lexer.tokenize(layout_path.read_text(), filename=str(layout_path)), lexer
    )
    layout, cache_size = _cache_layout(layout_tokens, "_PyAttrCache")

    function_name = "_Py_Specialize_StoreAttr"
    dispatcher = _function_body(specialize_tokens, function_name)
    case_line, case_body = _case_block(dispatcher, "OBJECT_SLOT")
    if not any(token.text == "analyze_descriptor_store" for token in dispatcher):
        raise CacheConstructionError("STORE_ATTR lost descriptor analysis")

    writes = _writes(case_body, "cache")
    if {write.field for write in writes} != {"version", "index"}:
        raise CacheConstructionError(
            f"STORE_ATTR_SLOT cache writes changed: {[item.field for item in writes]}"
        )
    installations = build_installation_report(cpython_root)
    sites = [
        site
        for site in installations.sites
        if site.function == function_name
        and site.switch_cases == ("OBJECT_SLOT",)
        and len(site.target_candidates) == 1
    ]
    if len(sites) != 1:
        raise CacheConstructionError(
            f"expected one object-slot STORE_ATTR installation, got {len(sites)}"
        )
    site = sites[0]
    slot_target = site.target_candidates[0]
    rule = extract_from_session(session, slot_target)
    reads = _execution_cache_reads(rule)
    bindings = _join(layout, writes, reads)
    if site.switch_cases != ("OBJECT_SLOT",):
        raise CacheConstructionError("STORE_ATTR_SLOT installation case changed")
    if site.source_line != next(
        write.source_line for write in writes if write.field == "version"
    ) + 1:
        raise CacheConstructionError("STORE_ATTR_SLOT install/write ordering changed")

    slot = StoreAttrSlotConstruction(
        target_opcode=slot_target,
        construction_function=function_name,
        construction_case="OBJECT_SLOT",
        construction_source_line=case_line,
        install_source_line=site.source_line,
        descriptor_analysis_function="analyze_descriptor_store",
        cache_type="_PyAttrCache",
        cache_size=cache_size,
        cache_writes=writes,
        execution_source_line=rule.source.line,
        execution_cache_reads=reads,
        cache_bindings=bindings,
        # The successful OBJECT_SLOT path is dominated by function-level
        # readiness/module/version checks as well as the checks inside the
        # switch arm.  Preserve the full path prefix so the generated
        # certificate does not merely assume that the installed version is
        # nonzero.
        failure_checks=_goto_fail_checks(dispatcher),
        assertions=_assertions(case_body),
        execution_guards=tuple(guard.condition for guard in rule.guards),
        macro_parts=tuple(part.name for part in rule.parts),
        deopt_target=rule.deopt.target,
        fast_contract=rule.fast_action.trusted_contract,
    )
    routing_body = _function_body(specialize_tokens, "specialize_dict_access")
    routing_conditions = _if_conditions(routing_body)
    common_managed_dict_check = (
        "( type -> tp_flags & Py_TPFLAGS_MANAGED_DICT ) == 0",
        False,
    )
    inline_branch = (
        "type -> tp_flags & Py_TPFLAGS_INLINE_VALUES",
        True,
    )
    instance_target = _discovered_dataflow_target(
        session,
        installations,
        function_name="specialize_dict_access_inline",
        target_expression="values_op",
    )
    instance_value = _managed_construction(
        session=session,
        specialize_tokens=specialize_tokens,
        layout=layout,
        cache_size=cache_size,
        installations=installations,
        routing_conditions=routing_conditions,
        target=instance_target,
        kind="MANAGED_INLINE",
        function_name="specialize_dict_access_inline",
        target_expression="values_op",
        path_fragments=(
            common_managed_dict_check,
            inline_branch,
            ("dict == NULL", True),
        ),
    )
    hint_target = _discovered_dataflow_target(
        session,
        installations,
        function_name="specialize_dict_access_hint",
        target_expression="hint_op",
    )
    with_hint = _managed_construction(
        session=session,
        specialize_tokens=specialize_tokens,
        layout=layout,
        cache_size=cache_size,
        installations=installations,
        routing_conditions=routing_conditions,
        target=hint_target,
        kind="MATERIALIZED_DICT_HINT",
        function_name="specialize_dict_access_hint",
        target_expression="hint_op",
        path_fragments=(
            common_managed_dict_check,
            (inline_branch[0], False),
            ("dict == NULL || ! PyDict_CheckExact", False),
        ),
    )
    return StoreAttrConstructionReport(
        schema_version=STORE_ATTR_CONSTRUCTION_SCHEMA_VERSION,
        cpython_version=session.cpython_version,
        commit=session.commit,
        construction_source_file="Python/specialize.c",
        execution_source_file="Python/bytecodes.c",
        layout_source_file="Include/internal/pycore_code.h",
        cache_layout=layout,
        slot=slot,
        instance_value=instance_value,
        with_hint=with_hint,
        remaining_trusted_contracts=(
            "descriptor-store-classification+type-version-invalidation",
            "object-slot-offset+raw-pointer-write",
            "managed-inline-layout+insertion-order",
            "managed-dict-routing+hint-name-index-stability",
            "reference-counting+free-threaded-lock-effects",
        ),
    )
