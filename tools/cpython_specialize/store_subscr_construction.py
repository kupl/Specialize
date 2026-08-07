from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from .cache_construction import (
    CacheConstructionError,
    _function_body,
    _op_body,
    _render,
    _significant,
)
from .extractor import ExtractionError, analyze_cpython
from .get_iter_construction import _if_branches, _unique_branch
from .installations import BranchFact, build_installation_report


STORE_SUBSCR_CONSTRUCTION_SCHEMA_VERSION = 1
INSTALL_FUNCTION = "_Py_Specialize_StoreSubscr"
GENERIC_OP = "_STORE_SUBSCR"
LIST_TARGET = "STORE_SUBSCR_LIST_INT"
DICT_TARGET = "STORE_SUBSCR_DICT"

LIST_TYPE_CONDITION = "container_type == & PyList_Type"
LIST_INDEX_CONDITION = "PyLong_CheckExact ( sub )"
LIST_BOUNDS_CONDITION = (
    "_PyLong_IsNonNegativeCompact ( ( PyLongObject * ) sub ) && "
    "( ( PyLongObject * ) sub ) -> long_value . ob_digit [ 0 ] < "
    "( size_t ) PyList_GET_SIZE ( container )"
)
DICT_SLOT_CONDITION = (
    "container_type -> tp_as_mapping != NULL && "
    "container_type -> tp_as_mapping -> mp_ass_subscript == "
    "_PyDict_StoreSubscript"
)

EXPECTED_PATHS: dict[str, tuple[tuple[str, bool], ...]] = {
    LIST_TARGET: (
        (LIST_TYPE_CONDITION, True),
        (LIST_INDEX_CONDITION, True),
        (LIST_BOUNDS_CONDITION, True),
    ),
    DICT_TARGET: ((DICT_SLOT_CONDITION, True),),
}


@dataclass(frozen=True)
class InstallationPath:
    target: str
    source_line: int
    branch_facts: tuple[BranchFact, ...]


@dataclass(frozen=True)
class GenericStoreEvidence:
    source_file: str
    op: str
    source_line: int
    setitem_call: str
    setitem_line: int
    decref_inputs_line: int
    error_check_line: int
    decref_precedes_error_check: bool


@dataclass(frozen=True)
class FastStoreEvidence:
    source_file: str
    list_op: str
    list_source_line: int
    list_lock_guard: str
    list_bounds_guard: str
    list_update: str
    list_unlock_precedes_decref: bool
    dict_op: str
    dict_source_line: int
    dict_slot_assertion: str
    dict_update_call: str
    dict_error_check: str
    dict_error_is_preserved: bool


@dataclass(frozen=True)
class StoreSubscrConstructionReport:
    schema_version: int
    cpython_version: str
    commit: str
    installation_source_file: str
    installation_function: str
    installation_paths: tuple[InstallationPath, ...]
    generic_store: GenericStoreEvidence
    fast_store: FastStoreEvidence
    remaining_trusted_contracts: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _statement_line(tokens: list[Any], rendered: str) -> int:
    words = tuple(rendered.split())
    for start in range(len(tokens) - len(words) + 1):
        if tuple(token.text for token in tokens[start : start + len(words)]) == words:
            return tokens[start].line
    raise CacheConstructionError(
        f"STORE_SUBSCR source statement changed: {rendered}"
    )


def _require_fragment(body: str, fragment: str, owner: str) -> None:
    if fragment not in body:
        raise CacheConstructionError(f"{owner} source fragment changed: {fragment}")


def _installation_paths(
    cpython_root: Path, install_body: list[Any]
) -> tuple[InstallationPath, ...]:
    branches = _if_branches(install_body)
    selectors = {
        LIST_TYPE_CONDITION: _unique_branch(branches, LIST_TYPE_CONDITION),
        LIST_INDEX_CONDITION: _unique_branch(branches, LIST_INDEX_CONDITION),
        LIST_BOUNDS_CONDITION: _unique_branch(branches, LIST_BOUNDS_CONDITION),
        DICT_SLOT_CONDITION: _unique_branch(branches, DICT_SLOT_CONDITION),
    }
    _require_fragment(
        selectors[LIST_BOUNDS_CONDITION].body,
        f"specialize ( instr , {LIST_TARGET} ) ; return ;",
        INSTALL_FUNCTION,
    )
    _require_fragment(
        selectors[DICT_SLOT_CONDITION].body,
        f"specialize ( instr , {DICT_TARGET} ) ; return ;",
        INSTALL_FUNCTION,
    )
    if not (
        selectors[LIST_TYPE_CONDITION].source_line
        < selectors[LIST_INDEX_CONDITION].source_line
        < selectors[LIST_BOUNDS_CONDITION].source_line
    ):
        raise CacheConstructionError("STORE_SUBSCR list selector order changed")

    report = build_installation_report(cpython_root)
    paths: list[InstallationPath] = []
    for target, expected in EXPECTED_PATHS.items():
        matches = []
        for site in report.sites:
            if site.function != INSTALL_FUNCTION or target not in site.target_candidates:
                continue
            for provenance in site.target_provenance:
                if provenance.target == target:
                    matches.append((site, provenance))
        if len(matches) != 1:
            raise CacheConstructionError(
                f"expected one {target} installation site, got {len(matches)}"
            )
        site, provenance = matches[0]
        actual = tuple(
            (fact.condition, fact.branch_taken)
            for fact in provenance.branch_facts
        )
        if (
            site.source_file != "Python/specialize.c"
            or site.target_candidates != (target,)
            or actual != expected
        ):
            raise CacheConstructionError(f"{target} installation provenance changed")
        paths.append(
            InstallationPath(
                target=target,
                source_line=site.source_line,
                branch_facts=provenance.branch_facts,
            )
        )
    if not (
        selectors[LIST_BOUNDS_CONDITION].source_line
        <= paths[0].source_line
        < selectors[DICT_SLOT_CONDITION].source_line
        <= paths[1].source_line
    ):
        raise CacheConstructionError("STORE_SUBSCR installation order changed")
    return tuple(paths)


def _generic_evidence(bytecode_tokens: list[Any]) -> GenericStoreEvidence:
    source_line, body_tokens = _op_body(bytecode_tokens, GENERIC_OP)
    body = _render(body_tokens)
    setitem_call = (
        "PyObject_SetItem ( PyStackRef_AsPyObjectBorrow ( container ) , "
        "PyStackRef_AsPyObjectBorrow ( sub ) , "
        "PyStackRef_AsPyObjectBorrow ( v ) )"
    )
    decref = "DECREF_INPUTS ( )"
    error = "ERROR_IF ( err )"
    for fragment in (f"int err = {setitem_call} ;", f"{decref} ;", f"{error} ;"):
        _require_fragment(body, fragment, GENERIC_OP)
    setitem_line = _statement_line(body_tokens, "PyObject_SetItem")
    decref_line = _statement_line(body_tokens, decref)
    error_line = _statement_line(body_tokens, error)
    if not (source_line < setitem_line <= decref_line <= error_line):
        raise CacheConstructionError("generic STORE_SUBSCR effect order changed")
    return GenericStoreEvidence(
        source_file="Python/bytecodes.c",
        op=GENERIC_OP,
        source_line=source_line,
        setitem_call=setitem_call,
        setitem_line=setitem_line,
        decref_inputs_line=decref_line,
        error_check_line=error_line,
        decref_precedes_error_check=True,
    )


def _fast_evidence(bytecode_tokens: list[Any]) -> FastStoreEvidence:
    list_op = "_STORE_SUBSCR_LIST_INT"
    dict_op = "_STORE_SUBSCR_DICT"
    list_line, list_tokens = _op_body(bytecode_tokens, list_op)
    dict_line, dict_tokens = _op_body(bytecode_tokens, dict_op)
    list_body = _render(list_tokens)
    dict_body = _render(dict_tokens)

    list_lock = "DEOPT_IF ( ! LOCK_OBJECT ( list ) )"
    list_bounds = "if ( index < 0 || index >= len )"
    list_update = (
        "FT_ATOMIC_STORE_PTR_RELEASE ( _PyList_ITEMS ( list ) [ index ] , "
        "PyStackRef_AsPyObjectSteal ( value ) )"
    )
    for fragment in (
        "assert ( PyLong_CheckExact ( sub ) )",
        "assert ( PyList_CheckExact ( list ) )",
        "_PyLong_CompactValue ( ( PyLongObject * ) sub )",
        list_lock,
        "if ( index < 0 ) { index += len ; }",
        list_bounds,
        "UNLOCK_OBJECT ( list ) ; DEOPT_IF ( true )",
        list_update,
        "UNLOCK_OBJECT ( list )",
        "Py_DECREF ( old_value )",
    ):
        _require_fragment(list_body, fragment, list_op)
    unlock_line = _statement_line(list_tokens, "UNLOCK_OBJECT ( list )")
    decref_line = _statement_line(list_tokens, "Py_DECREF ( old_value )")
    if unlock_line >= decref_line:
        raise CacheConstructionError("list unlock/decref order changed")

    dict_assertion = (
        "assert ( Py_TYPE ( dict ) -> tp_as_mapping -> mp_ass_subscript == "
        "_PyDict_StoreSubscript )"
    )
    dict_call = (
        "_PyDict_SetItem_Take2 ( ( PyDictObject * ) dict , "
        "PyStackRef_AsPyObjectSteal ( sub ) , "
        "PyStackRef_AsPyObjectSteal ( value ) )"
    )
    dict_error = "if ( err ) { PyStackRef_CLOSE ( dict_st ) ; ERROR_IF ( 1 ) ; }"
    for fragment in (dict_assertion, dict_call, dict_error):
        _require_fragment(dict_body, fragment, dict_op)
    if not (
        _statement_line(dict_tokens, dict_call)
        <= _statement_line(dict_tokens, dict_error)
    ):
        raise CacheConstructionError("dict update/error order changed")

    return FastStoreEvidence(
        source_file="Python/bytecodes.c",
        list_op=list_op,
        list_source_line=list_line,
        list_lock_guard=list_lock,
        list_bounds_guard=list_bounds,
        list_update=list_update,
        list_unlock_precedes_decref=True,
        dict_op=dict_op,
        dict_source_line=dict_line,
        dict_slot_assertion=dict_assertion,
        dict_update_call=dict_call,
        dict_error_check=dict_error,
        dict_error_is_preserved=True,
    )


def build_store_subscr_construction_report(
    cpython_root: Path,
) -> StoreSubscrConstructionReport:
    session = analyze_cpython(cpython_root)
    specialize_path = session.cpython_root / "Python" / "specialize.c"
    bytecode_path = session.cpython_root / "Python" / "bytecodes.c"
    for path in (specialize_path, bytecode_path):
        if not path.is_file():
            raise ExtractionError(f"missing STORE_SUBSCR source: {path}")
    lexer = session.analyzer.lexer

    def tokens(path: Path) -> list[Any]:
        return _significant(
            lexer.tokenize(path.read_text(), filename=str(path)), lexer
        )

    specialize_tokens = tokens(specialize_path)
    bytecode_tokens = tokens(bytecode_path)
    install_body = _function_body(specialize_tokens, INSTALL_FUNCTION)
    return StoreSubscrConstructionReport(
        schema_version=STORE_SUBSCR_CONSTRUCTION_SCHEMA_VERSION,
        cpython_version=session.cpython_version,
        commit=session.commit,
        installation_source_file="Python/specialize.c",
        installation_function=INSTALL_FUNCTION,
        installation_paths=_installation_paths(cpython_root, install_body),
        generic_store=_generic_evidence(bytecode_tokens),
        fast_store=_fast_evidence(bytecode_tokens),
        remaining_trusted_contracts=(
            "for an exact list and an in-bounds exact compact integer, the direct atomic slot replacement has the same alias-visible result as PyObject_SetItem",
            "when mp_ass_subscript is _PyDict_StoreSubscript, _PyDict_SetItem_Take2 has the same mutation and Python-exception outcomes as PyObject_SetItem",
            "reference ownership and decref side effects are outside the current profile",
            "allocation failure, free-threaded interference, tracing, Tier 2/JIT, signals, and profiling are outside the current profile",
        ),
    )
