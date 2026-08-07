from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from .cache_construction import (
    CacheConstructionError,
    CacheField,
    ExecutionCacheRead,
    _cache_layout,
    _execution_cache_reads,
    _function_body,
    _op_body,
    _render,
    _significant,
)
from .extractor import ExtractionError, analyze_cpython, extract_from_session
from .get_iter_construction import _if_branches, _unique_branch
from .installations import BranchFact, build_installation_report


LOAD_GLOBAL_CONSTRUCTION_SCHEMA_VERSION = 1
CONSTRUCTION_FUNCTION = "specialize_load_global_lock_held"
WRAPPER_FUNCTION = "_Py_Specialize_LoadGlobal"
GENERIC_OP = "_LOAD_GLOBAL"
MODULE_TARGET = "LOAD_GLOBAL_MODULE"
BUILTIN_TARGET = "LOAD_GLOBAL_BUILTIN"
MODULE_SELECTOR = "index != DKIX_EMPTY"

EXPECTED_PATHS = {
    MODULE_TARGET: ((MODULE_SELECTOR, True),),
    BUILTIN_TARGET: ((MODULE_SELECTOR, False),),
}


@dataclass(frozen=True)
class InstallationPath:
    target: str
    source_line: int
    branch_facts: tuple[BranchFact, ...]
    required_checks: tuple[str, ...]


@dataclass(frozen=True)
class CacheWrite:
    target: str
    field: str
    value: str
    source_line: int


@dataclass(frozen=True)
class CacheBinding:
    target: str
    field: str
    written_value: str
    writer_line: int
    reader_uop: str
    reader_name: str
    offset: int
    size: int


@dataclass(frozen=True)
class GenericLoadEvidence:
    source_file: str
    op: str
    source_line: int
    helper_call: str
    helper_line: int
    error_check: str
    error_line: int


@dataclass(frozen=True)
class LoadGlobalConstructionReport:
    schema_version: int
    cpython_version: str
    commit: str
    construction_source_file: str
    layout_source_file: str
    bytecode_source_file: str
    construction_function: str
    wrapper_function: str
    wrapper_uses_two_object_critical_section: bool
    cache_layout: tuple[CacheField, ...]
    cache_size: int
    installation_paths: tuple[InstallationPath, ...]
    cache_writes: tuple[CacheWrite, ...]
    cache_bindings: tuple[CacheBinding, ...]
    generic_load: GenericLoadEvidence
    remaining_trusted_contracts: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _statement_matches(tokens: list[Any], rendered: str) -> list[int]:
    words = tuple(rendered.split())
    return [
        tokens[start].line
        for start in range(len(tokens) - len(words) + 1)
        if tuple(token.text for token in tokens[start : start + len(words)])
        == words
    ]


def _statement_line(tokens: list[Any], rendered: str) -> int:
    matches = _statement_matches(tokens, rendered)
    if len(matches) != 1:
        raise CacheConstructionError(
            f"expected one LOAD_GLOBAL statement {rendered}, got {len(matches)}"
        )
    return matches[0]


def _require_fragment(body: str, fragment: str, owner: str) -> None:
    if fragment not in body:
        raise CacheConstructionError(f"{owner} source fragment changed: {fragment}")


def _assignments(tokens: list[Any], field: str) -> tuple[tuple[str, int], ...]:
    prefix = f"cache -> {field} ="
    words = tuple(prefix.split())
    matches: list[tuple[str, int]] = []
    for start in range(len(tokens) - len(words)):
        if tuple(token.text for token in tokens[start : start + len(words)]) != words:
            continue
        end = start + len(words)
        while end < len(tokens) and tokens[end].text != ";":
            end += 1
        if end == len(tokens):
            raise CacheConstructionError(f"unterminated cache write for {field}")
        matches.append(
            (_render(tokens[start + len(words) : end]), tokens[start].line)
        )
    return tuple(matches)


def _cache_writes(
    tokens: list[Any], paths: tuple[InstallationPath, ...]
) -> tuple[CacheWrite, ...]:
    install_lines = {path.target: path.source_line for path in paths}
    module_install = install_lines[MODULE_TARGET]
    builtin_install = install_lines[BUILTIN_TARGET]
    raw = {
        field: _assignments(tokens, field)
        for field in ("index", "module_keys_version", "builtin_keys_version")
    }
    if {field: len(items) for field, items in raw.items()} != {
        "index": 2,
        "module_keys_version": 2,
        "builtin_keys_version": 1,
    }:
        raise CacheConstructionError("LOAD_GLOBAL cache write count changed")

    expected = {
        (MODULE_TARGET, "index"): "( uint16_t ) index",
        (MODULE_TARGET, "module_keys_version"): "( uint16_t ) keys_version",
        (BUILTIN_TARGET, "index"): "( uint16_t ) index",
        (BUILTIN_TARGET, "module_keys_version"): "( uint16_t ) globals_version",
        (BUILTIN_TARGET, "builtin_keys_version"): "( uint16_t ) builtins_version",
    }
    writes: list[CacheWrite] = []
    for field, items in raw.items():
        for value, source_line in items:
            if source_line < module_install:
                target = MODULE_TARGET
            elif module_install < source_line < builtin_install:
                target = BUILTIN_TARGET
            else:
                raise CacheConstructionError(
                    f"LOAD_GLOBAL {field} write is outside an installation path"
                )
            key = (target, field)
            if key not in expected or value != expected[key]:
                raise CacheConstructionError(
                    f"LOAD_GLOBAL {target}:{field} writer changed: {value}"
                )
            writes.append(
                CacheWrite(
                    target=target,
                    field=field,
                    value=value,
                    source_line=source_line,
                )
            )
    if {(write.target, write.field) for write in writes} != set(expected):
        raise CacheConstructionError("LOAD_GLOBAL target-specific writers changed")
    return tuple(sorted(writes, key=lambda write: write.source_line))


def _installation_paths(
    cpython_root: Path, construction_body: list[Any]
) -> tuple[InstallationPath, ...]:
    body = _render(construction_body)
    module_branch = _unique_branch(
        _if_branches(construction_body), MODULE_SELECTOR
    )
    if (
        module_branch.direct_return_expression != ""
        or f"specialize ( instr , {MODULE_TARGET} )" not in module_branch.body
    ):
        raise CacheConstructionError("LOAD_GLOBAL module selector changed")
    _require_fragment(
        body,
        f"specialize ( instr , {BUILTIN_TARGET} ) ; return ;",
        CONSTRUCTION_FUNCTION,
    )

    module_checks = (
        "! PyDict_CheckExact ( globals )",
        "globals_keys -> dk_kind != DICT_KEYS_UNICODE",
        "index == DKIX_ERROR",
        "value != NULL && PyLazyImport_CheckExact ( value )",
        MODULE_SELECTOR,
        "index != ( uint16_t ) index",
        "keys_version == 0",
        "keys_version != ( uint16_t ) keys_version",
    )
    builtin_checks = (
        "! PyDict_CheckExact ( builtins )",
        "builtin_keys -> dk_kind != DICT_KEYS_UNICODE",
        "index == DKIX_ERROR",
        "value != NULL && PyLazyImport_CheckExact ( value )",
        "index != ( uint16_t ) index",
        "globals_version == 0",
        "globals_version != ( uint16_t ) globals_version",
        "builtins_version == 0",
        "builtins_version > UINT16_MAX",
    )
    for check in module_checks + builtin_checks:
        _require_fragment(body, check, CONSTRUCTION_FUNCTION)

    report = build_installation_report(cpython_root)
    found: dict[str, tuple[Any, Any]] = {}
    for target in (MODULE_TARGET, BUILTIN_TARGET):
        matches = []
        for site in report.sites:
            if (
                site.function == CONSTRUCTION_FUNCTION
                and target in site.target_candidates
            ):
                for provenance in site.target_provenance:
                    if provenance.target == target:
                        matches.append((site, provenance))
        if len(matches) != 1:
            raise CacheConstructionError(
                f"expected one {target} installation site, got {len(matches)}"
            )
        found[target] = matches[0]
    module_site, module_provenance = found[MODULE_TARGET]
    builtin_site, builtin_provenance = found[BUILTIN_TARGET]
    if (
        module_site.source_file != "Python/specialize.c"
        or builtin_site.source_file != "Python/specialize.c"
        or module_site.target_candidates != (MODULE_TARGET,)
        or builtin_site.target_candidates != (BUILTIN_TARGET,)
        or module_provenance.branch_facts
        != (BranchFact(MODULE_SELECTOR, True),)
        or builtin_provenance.branch_facts != ()
        or not (
            module_branch.source_line
            < module_site.source_line
            < builtin_site.source_line
        )
    ):
        raise CacheConstructionError("LOAD_GLOBAL installation provenance changed")
    return (
        InstallationPath(
            target=MODULE_TARGET,
            source_line=module_site.source_line,
            branch_facts=(BranchFact(MODULE_SELECTOR, True),),
            required_checks=module_checks,
        ),
        InstallationPath(
            target=BUILTIN_TARGET,
            source_line=builtin_site.source_line,
            branch_facts=(BranchFact(MODULE_SELECTOR, False),),
            required_checks=builtin_checks,
        ),
    )


def _cache_bindings(
    session: Any,
    layout: tuple[CacheField, ...],
    writes: tuple[CacheWrite, ...],
) -> tuple[CacheBinding, ...]:
    layout_by_field = {field.name: field for field in layout}
    writes_by_target_field = {
        (write.target, write.field): write for write in writes
    }
    expectations = {
        MODULE_TARGET: {
            ("_LOAD_GLOBAL_MODULE", "version"): "module_keys_version",
            ("_LOAD_GLOBAL_MODULE", "index"): "index",
        },
        BUILTIN_TARGET: {
            ("_GUARD_GLOBALS_VERSION", "version"): "module_keys_version",
            ("_LOAD_GLOBAL_BUILTINS", "version"): "builtin_keys_version",
            ("_LOAD_GLOBAL_BUILTINS", "index"): "index",
        },
    }
    bindings: list[CacheBinding] = []
    for target, expected in expectations.items():
        reads = tuple(
            read
            for read in _execution_cache_reads(extract_from_session(session, target))
            if read.name != "unused"
        )
        actual_keys = {(read.uop, read.name) for read in reads}
        if actual_keys != set(expected):
            raise CacheConstructionError(f"{target} cache read set changed")
        for read in reads:
            field_name = expected[(read.uop, read.name)]
            field = layout_by_field[field_name]
            write = writes_by_target_field[(target, field_name)]
            if field.offset != read.offset or field.size != read.size:
                raise CacheConstructionError(
                    f"{target}:{read.uop}:{read.name} cache offset changed"
                )
            bindings.append(
                CacheBinding(
                    target=target,
                    field=field_name,
                    written_value=write.value,
                    writer_line=write.source_line,
                    reader_uop=read.uop,
                    reader_name=read.name,
                    offset=read.offset,
                    size=read.size,
                )
            )
    return tuple(bindings)


def _generic_evidence(bytecode_tokens: list[Any]) -> GenericLoadEvidence:
    source_line, body_tokens = _op_body(bytecode_tokens, GENERIC_OP)
    body = _render(body_tokens)
    helper = (
        "_PyEval_LoadGlobalStackRef ( GLOBALS ( ) , BUILTINS ( ) , name , res )"
    )
    error = "ERROR_IF ( PyStackRef_IsNull ( * res ) )"
    _require_fragment(body, helper, GENERIC_OP)
    _require_fragment(body, error, GENERIC_OP)
    helper_line = _statement_line(body_tokens, "_PyEval_LoadGlobalStackRef")
    error_line = _statement_line(body_tokens, error)
    if not (source_line < helper_line < error_line):
        raise CacheConstructionError("generic LOAD_GLOBAL order changed")
    return GenericLoadEvidence(
        source_file="Python/bytecodes.c",
        op=GENERIC_OP,
        source_line=source_line,
        helper_call=helper,
        helper_line=helper_line,
        error_check=error,
        error_line=error_line,
    )


def build_load_global_construction_report(
    cpython_root: Path,
) -> LoadGlobalConstructionReport:
    session = analyze_cpython(cpython_root)
    specialize_path = session.cpython_root / "Python" / "specialize.c"
    layout_path = session.cpython_root / "Include" / "internal" / "pycore_code.h"
    bytecode_path = session.cpython_root / "Python" / "bytecodes.c"
    for path in (specialize_path, layout_path, bytecode_path):
        if not path.is_file():
            raise ExtractionError(f"missing LOAD_GLOBAL source: {path}")
    lexer = session.analyzer.lexer

    def tokens(path: Path) -> list[Any]:
        return _significant(
            lexer.tokenize(path.read_text(), filename=str(path)), lexer
        )

    specialize_tokens = tokens(specialize_path)
    layout_tokens = tokens(layout_path)
    bytecode_tokens = tokens(bytecode_path)
    construction_body = _function_body(
        specialize_tokens, CONSTRUCTION_FUNCTION
    )
    wrapper_body = _function_body(specialize_tokens, WRAPPER_FUNCTION)
    wrapper_rendered = _render(wrapper_body)
    for fragment in (
        "Py_BEGIN_CRITICAL_SECTION2 ( globals , builtins )",
        f"{CONSTRUCTION_FUNCTION} ( globals , builtins , instr , name )",
        "Py_END_CRITICAL_SECTION2 ( )",
    ):
        _require_fragment(wrapper_rendered, fragment, WRAPPER_FUNCTION)

    layout, cache_size = _cache_layout(layout_tokens, "_PyLoadGlobalCache")
    expected_layout = (
        ("counter", 0, 1),
        ("module_keys_version", 1, 1),
        ("builtin_keys_version", 2, 1),
        ("index", 3, 1),
    )
    if tuple((field.name, field.offset, field.size) for field in layout) != expected_layout:
        raise CacheConstructionError("_PyLoadGlobalCache layout changed")
    installation_paths = _installation_paths(cpython_root, construction_body)
    writes = _cache_writes(construction_body, installation_paths)

    return LoadGlobalConstructionReport(
        schema_version=LOAD_GLOBAL_CONSTRUCTION_SCHEMA_VERSION,
        cpython_version=session.cpython_version,
        commit=session.commit,
        construction_source_file="Python/specialize.c",
        layout_source_file="Include/internal/pycore_code.h",
        bytecode_source_file="Python/bytecodes.c",
        construction_function=CONSTRUCTION_FUNCTION,
        wrapper_function=WRAPPER_FUNCTION,
        wrapper_uses_two_object_critical_section=True,
        cache_layout=layout,
        cache_size=cache_size,
        installation_paths=installation_paths,
        cache_writes=writes,
        cache_bindings=_cache_bindings(session, layout, writes),
        generic_load=_generic_evidence(bytecode_tokens),
        remaining_trusted_contracts=(
            "a nonzero watched dictionary keys version changes whenever name-to-index routing or globals absence changes",
            "the cached index selected at installation continues to denote the bytecode name while the corresponding keys version matches",
            "_PyEval_LoadGlobalStackRef implements ordered globals-then-builtins lookup with the modeled NameError outcome",
            "lazy-import resolution, reference ownership, allocation failure, free-threaded retry, tracing, profiling, Tier 2/JIT, and signals are outside the current profile",
        ),
    )
