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
    _execution_cache_reads,
    _failure_checks,
    _function_body,
    _significant,
    _source_bindings,
)
from .extractor import ExtractionError, analyze_cpython, extract_from_session
from .installations import BranchFact, build_installation_report
from .versioned_property import PropertyCacheBinding, PropertyCacheWrite, _join, _writes


LOAD_CLASS_CONSTRUCTION_SCHEMA_VERSION = 1
CONSTRUCTION_FUNCTION = "specialize_class_load_attr"


@dataclass(frozen=True)
class LoadClassTarget:
    opcode: str
    metaclass_check: bool


def _discover_targets(
    installation_report: Any,
    metaclass_checks: tuple[bool, ...] = (False, True),
) -> tuple[LoadClassTarget, ...]:
    """Recover the class/metaclass route from installer provenance."""

    if (
        not metaclass_checks
        or len(set(metaclass_checks)) != len(metaclass_checks)
        or any(not isinstance(value, bool) for value in metaclass_checks)
    ):
        raise CacheConstructionError(
            f"unsupported class LOAD_ATTR routes: {metaclass_checks}"
        )

    targets: list[LoadClassTarget] = []
    for site in installation_report.sites:
        if site.function != CONSTRUCTION_FUNCTION:
            continue
        for provenance in site.target_provenance:
            facts = tuple(
                (fact.condition, fact.branch_taken)
                for fact in provenance.branch_facts
            )
            if facts not in {
                (("metaclass_check", False),),
                (("metaclass_check", True),),
            }:
                continue
            metaclass_check = facts[0][1]
            if metaclass_check not in metaclass_checks:
                continue
            targets.append(LoadClassTarget(provenance.target, metaclass_check))
    if (
        len(targets) != len(metaclass_checks)
        or len({target.opcode for target in targets}) != len(targets)
    ):
        raise CacheConstructionError("class installer targets are absent or non-unique")
    if {target.metaclass_check for target in targets} != set(metaclass_checks):
        raise CacheConstructionError("class installer routes are non-unique")
    return tuple(sorted(targets, key=lambda target: target.metaclass_check))


@dataclass(frozen=True)
class LoadClassConstruction:
    target_opcode: str
    metaclass_check: bool
    construction_function: str
    construction_source_line: int
    install_source_line: int
    target_expression: str
    target_origin_line: int
    installation_branch_facts: tuple[BranchFact, ...]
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
class LoadClassConstructionReport:
    schema_version: int
    cpython_version: str
    commit: str
    construction_source_file: str
    layout_source_file: str
    cache_layout: tuple[CacheField, ...]
    cache_size: int
    constructions: tuple[LoadClassConstruction, ...]
    remaining_trusted_contracts: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def load_class_source_protocol(item: LoadClassConstruction) -> str:
    """Name the exact physical cache producer/consumer protocol."""

    bindings = tuple(
        (
            binding.offset,
            binding.size,
            binding.layout_field,
            binding.written_value,
            binding.execution_uop,
            binding.execution_name,
        )
        for binding in item.cache_bindings
    )
    if not item.metaclass_check and bindings == (
        (1, 2, "type_version", "tp_version", "_CHECK_ATTR_CLASS", "type_version"),
        (5, 4, "descr", "descr", "_LOAD_ATTR_CLASS", "descr"),
    ):
        return "immutable-class-version@type-version"
    if item.metaclass_check and bindings == (
        (1, 2, "type_version", "meta_version", "_GUARD_TYPE_VERSION", "type_version"),
        (3, 2, "keys_version", "tp_version", "_CHECK_ATTR_CLASS", "type_version"),
        (5, 4, "descr", "descr", "_LOAD_ATTR_CLASS", "descr"),
    ):
        return "metaclass@type-version+class@keys-version"
    if item.metaclass_check and bindings == (
        (1, 2, "type_version", "tp_version", "_CHECK_ATTR_CLASS", "type_version"),
        (3, 2, "keys_version", "meta_version", "_GUARD_TYPE_VERSION", "type_version"),
        (5, 4, "descr", "descr", "_LOAD_ATTR_CLASS", "descr"),
    ):
        return "class@type-version+metaclass@keys-version"
    raise CacheConstructionError(
        f"{item.target_opcode} class cache protocol changed: {bindings}"
    )


def _function_source_line(tokens: list[Any], function_name: str) -> int:
    for index, token in enumerate(tokens[:-1]):
        if token.text == function_name and tokens[index + 1].text == "(":
            return token.line
    raise CacheConstructionError(f"function definition not found: {function_name}")


def _installation_for_target(report: Any, target: str) -> tuple[Any, Any]:
    matches = []
    for site in report.sites:
        if site.function != CONSTRUCTION_FUNCTION or target not in site.target_candidates:
            continue
        for provenance in site.target_provenance:
            if provenance.target == target:
                matches.append((site, provenance))
    if len(matches) != 1:
        raise CacheConstructionError(
            f"expected one {CONSTRUCTION_FUNCTION} installation for {target}, "
            f"got {len(matches)}"
        )
    return matches[0]


def _select_writes(
    body: list[Any], target: LoadClassTarget
) -> tuple[PropertyCacheWrite, ...]:
    all_writes = _writes(body, "cache")
    available = {(write.field, write.value) for write in all_writes}
    if not target.metaclass_check:
        selected_writes = (
            ("type_version", "tp_version"),
            ("descr", "descr"),
        )
    elif {
        ("type_version", "meta_version"),
        ("keys_version", "tp_version"),
        ("descr", "descr"),
    } <= available:
        selected_writes = (
            ("type_version", "meta_version"),
            ("keys_version", "tp_version"),
            ("descr", "descr"),
        )
    elif {
        ("type_version", "tp_version"),
        ("keys_version", "meta_version"),
        ("descr", "descr"),
    } <= available:
        selected_writes = (
            ("type_version", "tp_version"),
            ("keys_version", "meta_version"),
            ("descr", "descr"),
        )
    else:
        raise CacheConstructionError(
            f"{target.opcode} has no supported class/metaclass cache protocol"
        )
    selected = []
    for field, value in selected_writes:
        matches = [
            write
            for write in all_writes
            if write.field == field and write.value == value
        ]
        if len(matches) != 1:
            raise CacheConstructionError(
                f"{target.opcode} expected one {field} <- {value} write, "
                f"got {len(matches)}"
            )
        selected.append(matches[0])
    return tuple(sorted(selected, key=lambda write: write.source_line))


def _construction(
    *,
    session: Any,
    target: LoadClassTarget,
    body: list[Any],
    function_line: int,
    layout: tuple[CacheField, ...],
    cache_size: int,
    installation_report: Any,
) -> LoadClassConstruction:
    rule = extract_from_session(session, target.opcode)
    site, provenance = _installation_for_target(installation_report, target.opcode)
    writes = _select_writes(body, target)
    reads = _execution_cache_reads(rule)
    bindings = _join(layout, writes, reads)
    excluded = tuple(
        item for item in rule.exits if item.classification != "specialization_guard"
    )
    return LoadClassConstruction(
        target_opcode=target.opcode,
        metaclass_check=target.metaclass_check,
        construction_function=CONSTRUCTION_FUNCTION,
        construction_source_line=function_line,
        install_source_line=site.source_line,
        target_expression=site.target_expression,
        target_origin_line=provenance.origin_line,
        installation_branch_facts=provenance.branch_facts,
        cache_type="_PyLoadMethodCache",
        cache_size=cache_size,
        failure_checks=_failure_checks(body),
        assertions=_assertions(body),
        source_bindings=_source_bindings(
            body,
            {"cls", "meta_version", "tp_version", "metakind", "kind", "descr"},
        ),
        cache_writes=writes,
        execution_source_line=rule.source.line,
        execution_cache_reads=reads,
        cache_bindings=bindings,
        execution_guards=tuple(guard.condition for guard in rule.guards),
        excluded_exit_classes=tuple(item.classification for item in excluded),
        excluded_exit_conditions=tuple(item.condition for item in excluded),
        deopt_target=rule.deopt.target,
        fast_contract=rule.fast_action.trusted_contract,
    )


def build_load_class_construction_report(
    cpython_root: Path,
    *,
    metaclass_checks: tuple[bool, ...] = (False, True),
) -> LoadClassConstructionReport:
    session = analyze_cpython(cpython_root)
    lexer = session.analyzer.lexer
    specialize_path = session.cpython_root / "Python" / "specialize.c"
    layout_path = session.cpython_root / "Include" / "internal" / "pycore_code.h"
    if not specialize_path.is_file() or not layout_path.is_file():
        raise ExtractionError("missing CPython specialization/cache-layout source")
    specialize_tokens = _significant(
        lexer.tokenize(specialize_path.read_text(), filename=str(specialize_path)), lexer
    )
    layout_tokens = _significant(
        lexer.tokenize(layout_path.read_text(), filename=str(layout_path)), lexer
    )
    layout, cache_size = _cache_layout(layout_tokens, "_PyLoadMethodCache")
    body = _function_body(specialize_tokens, CONSTRUCTION_FUNCTION)
    function_line = _function_source_line(specialize_tokens, CONSTRUCTION_FUNCTION)
    installation_report = build_installation_report(cpython_root)
    targets = _discover_targets(installation_report, metaclass_checks)
    constructions = tuple(
        _construction(
            session=session,
            target=target,
            body=body,
            function_line=function_line,
            layout=layout,
            cache_size=cache_size,
            installation_report=installation_report,
        )
        for target in targets
    )
    return LoadClassConstructionReport(
        schema_version=LOAD_CLASS_CONSTRUCTION_SCHEMA_VERSION,
        cpython_version=session.cpython_version,
        commit=session.commit,
        construction_source_file="Python/specialize.c",
        layout_source_file="Include/internal/pycore_code.h",
        cache_layout=layout,
        cache_size=cache_size,
        constructions=constructions,
        remaining_trusted_contracts=(
            "metaclass-descriptor-classification+recursive-version-invalidation",
            "class-descriptor-classification+recursive-version-invalidation",
            "borrowed-class-descriptor-lifetime-under-mro-invalidation",
        ),
    )
