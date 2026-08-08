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
from .versioned_property import (
    PropertyCacheBinding,
    PropertyCacheWrite,
    _join,
    _writes,
)


LOAD_METHOD_CONSTRUCTION_SCHEMA_VERSION = 2
CONSTRUCTION_FUNCTION = "specialize_attr_loadclassattr"


@dataclass(frozen=True)
class LoadMethodTarget:
    opcode: str
    profile: str
    is_method: bool
    written_fields: tuple[str, ...]


def _discover_targets(installation_report: Any) -> tuple[LoadMethodTarget, ...]:
    """Derive cache profiles from installer control flow, not opcode names."""

    targets: list[LoadMethodTarget] = []
    for site in installation_report.sites:
        if site.function != CONSTRUCTION_FUNCTION:
            continue
        for provenance in site.target_provenance:
            facts = {
                fact.condition: fact.branch_taken
                for fact in provenance.branch_facts
            }
            inline = facts.get("tp_flags & Py_TPFLAGS_INLINE_VALUES")
            dict_zero = facts.get("dictoffset == 0")
            is_method = facts.get("is_method")
            if not isinstance(is_method, bool):
                raise CacheConstructionError(
                    f"{provenance.target} lacks descriptor classification provenance"
                )
            if inline is True and dict_zero is None:
                profile = "WITH_VALUES"
                fields = ("type_version", "keys_version", "descr")
            elif inline is False and dict_zero is True:
                profile = "NO_DICT"
                fields = ("type_version", "descr")
            elif inline is False and dict_zero is False:
                profile = "LAZY_DICT"
                fields = ("type_version", "dict_offset", "descr")
            else:
                raise CacheConstructionError(
                    f"{provenance.target} has an unknown load-method route: {facts}"
                )
            targets.append(
                LoadMethodTarget(
                    provenance.target, profile, is_method, fields
                )
            )
    if not targets or len({target.opcode for target in targets}) != len(targets):
        raise CacheConstructionError(
            "load-method installer targets are absent or non-unique"
        )
    order = {"WITH_VALUES": 0, "NO_DICT": 1, "LAZY_DICT": 2}
    return tuple(
        sorted(
            targets,
            key=lambda target: (
                order[target.profile], not target.is_method, target.opcode
            ),
        )
    )


@dataclass(frozen=True)
class LoadMethodConstruction:
    target_opcode: str
    profile: str
    is_method: bool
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
class LoadMethodConstructionReport:
    schema_version: int
    cpython_version: str
    commit: str
    construction_source_file: str
    layout_source_file: str
    cache_layout: tuple[CacheField, ...]
    cache_size: int
    constructions: tuple[LoadMethodConstruction, ...]
    remaining_trusted_contracts: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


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


def _construction(
    *,
    session: Any,
    target: LoadMethodTarget,
    body: list[Any],
    function_line: int,
    layout: tuple[CacheField, ...],
    cache_size: int,
    installation_report: Any,
) -> LoadMethodConstruction:
    rule = extract_from_session(session, target.opcode)
    site, provenance = _installation_for_target(installation_report, target.opcode)
    reads = _execution_cache_reads(rule)
    read_shape = tuple((read.name, read.offset, read.size) for read in reads)
    written_fields = target.written_fields
    if target.profile == "WITH_VALUES":
        if read_shape == (
            ("type_version", 1, 2),
            ("keys_version", 3, 2),
            ("descr", 5, 4),
        ):
            written_fields = ("type_version", "keys_version", "descr")
        elif read_shape == (
            ("type_version", 1, 2),
            ("descr", 5, 4),
        ):
            written_fields = ("type_version", "descr")
        else:
            raise CacheConstructionError(
                f"{target.opcode} WITH_VALUES cache read path changed: "
                f"{list(read_shape)}"
            )
    all_writes = _writes(body, "cache")
    writes_by_field = {write.field: write for write in all_writes}
    writes = tuple(
        writes_by_field[field]
        for field in written_fields
        if field in writes_by_field
    )
    if tuple(write.field for write in writes) != written_fields:
        raise CacheConstructionError(
            f"{target.opcode} cache write path changed: "
            f"{[write.field for write in writes]}"
        )
    bindings = _join(layout, writes, reads)
    values = {write.value for write in writes}
    excluded = tuple(
        item for item in rule.exits if item.classification != "specialization_guard"
    )
    return LoadMethodConstruction(
        target_opcode=target.opcode,
        profile=target.profile,
        is_method=target.is_method,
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
            values | {"tp_flags", "dictoffset", "dict", "owner_cls"},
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


def build_load_method_construction_report(
    cpython_root: Path,
) -> LoadMethodConstructionReport:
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
    targets = _discover_targets(installation_report)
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
    return LoadMethodConstructionReport(
        schema_version=LOAD_METHOD_CONSTRUCTION_SCHEMA_VERSION,
        cpython_version=session.cpython_version,
        commit=session.commit,
        construction_source_file="Python/specialize.c",
        layout_source_file="Include/internal/pycore_code.h",
        cache_layout=layout,
        cache_size=cache_size,
        constructions=constructions,
        remaining_trusted_contracts=(
            "descriptor-classification+type-version-invalidation",
            "borrowed-descriptor-lifetime-under-mro-invalidation",
            "instance-dict-layout+keys-version-invalidation",
        ),
    )
