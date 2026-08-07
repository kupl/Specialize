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


CONTAINS_OP_CONSTRUCTION_SCHEMA_VERSION = 1
INSTALL_FUNCTION = "_Py_Specialize_ContainsOp"
GENERIC_OP = "_CONTAINS_OP"
DICT_TARGET = "CONTAINS_OP_DICT"
SET_TARGET = "CONTAINS_OP_SET"
DICT_SELECTOR = "PyAnyDict_CheckExact ( value )"
SET_SELECTOR = "PySet_CheckExact ( value ) || PyFrozenSet_CheckExact ( value )"

EXPECTED_PATHS = {
    DICT_TARGET: ((DICT_SELECTOR, True),),
    SET_TARGET: ((DICT_SELECTOR, False), (SET_SELECTOR, True)),
}


@dataclass(frozen=True)
class InstallationPath:
    target: str
    source_line: int
    branch_facts: tuple[BranchFact, ...]


@dataclass(frozen=True)
class ContainsStepEvidence:
    source_file: str
    op: str
    source_line: int
    helper_call: str
    helper_line: int
    error_no_pop: bool
    boolean_xor_oparg: bool


@dataclass(frozen=True)
class ProtocolDispatchEvidence:
    abstract_source_file: str
    sequence_function: str
    sequence_function_line: int
    reads_sequence_slot: bool
    calls_sq_contains: bool
    iterator_fallback: bool
    dict_source_file: str
    dict_public_helper: str
    dict_public_helper_line: int
    dict_slot_helper: str
    dict_direct_and_slot_share_helper: bool
    dict_and_frozendict_share_sequence_table: bool
    set_source_file: str
    set_direct_helper: str
    set_direct_helper_line: int
    set_slot_helper: str
    set_slot_delegates_to_direct_helper: bool
    set_and_frozenset_share_sequence_table: bool


@dataclass(frozen=True)
class ContainsOpConstructionReport:
    schema_version: int
    cpython_version: str
    commit: str
    installation_source_file: str
    bytecode_source_file: str
    installation_function: str
    installation_paths: tuple[InstallationPath, ...]
    generic_step: ContainsStepEvidence
    dict_fast_step: ContainsStepEvidence
    set_fast_step: ContainsStepEvidence
    protocol_dispatch: ProtocolDispatchEvidence
    remaining_trusted_contracts: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _require_fragment(body: str, fragment: str, owner: str) -> None:
    if fragment not in body:
        raise CacheConstructionError(f"{owner} source fragment changed: {fragment}")


def _statement_line(tokens: list[Any], rendered: str) -> int:
    words = tuple(rendered.split())
    matches = [
        tokens[start].line
        for start in range(len(tokens) - len(words) + 1)
        if tuple(token.text for token in tokens[start : start + len(words)])
        == words
    ]
    if len(matches) != 1:
        raise CacheConstructionError(
            f"expected one CONTAINS_OP statement {rendered}, got {len(matches)}"
        )
    return matches[0]


def _installation_paths(
    cpython_root: Path, install_body: list[Any]
) -> tuple[InstallationPath, ...]:
    branches = _if_branches(install_body)
    dict_branch = _unique_branch(branches, DICT_SELECTOR)
    set_branch = _unique_branch(branches, SET_SELECTOR)
    for branch, target in (
        (dict_branch, DICT_TARGET),
        (set_branch, SET_TARGET),
    ):
        if (
            branch.direct_return_expression != ""
            or f"specialize ( instr , {target} )" not in branch.body
        ):
            raise CacheConstructionError(f"{target} selector body changed")
    if dict_branch.source_line >= set_branch.source_line:
        raise CacheConstructionError("CONTAINS_OP selector order changed")

    report = build_installation_report(cpython_root)
    sites = {}
    for target in (DICT_TARGET, SET_TARGET):
        matches = [
            site
            for site in report.sites
            if site.function == INSTALL_FUNCTION
            and site.target_candidates == (target,)
        ]
        if len(matches) != 1:
            raise CacheConstructionError(
                f"expected one {target} installation site, got {len(matches)}"
            )
        sites[target] = matches[0]
    if not (
        sites[DICT_TARGET].source_file == "Python/specialize.c"
        and sites[SET_TARGET].source_file == "Python/specialize.c"
        and dict_branch.source_line <= sites[DICT_TARGET].source_line
        < set_branch.source_line <= sites[SET_TARGET].source_line
    ):
        raise CacheConstructionError("CONTAINS_OP installation order changed")
    return (
        InstallationPath(
            target=DICT_TARGET,
            source_line=sites[DICT_TARGET].source_line,
            branch_facts=(BranchFact(DICT_SELECTOR, True),),
        ),
        InstallationPath(
            target=SET_TARGET,
            source_line=sites[SET_TARGET].source_line,
            branch_facts=(
                BranchFact(DICT_SELECTOR, False),
                BranchFact(SET_SELECTOR, True),
            ),
        ),
    )


def _step_evidence(
    bytecode_tokens: list[Any], op: str, helper: str
) -> ContainsStepEvidence:
    source_line, body_tokens = _op_body(bytecode_tokens, op)
    body = _render(body_tokens)
    helper_call = f"int res = {helper}"
    for fragment in (
        helper_call,
        "if ( res < 0 ) { ERROR_NO_POP ( ) ; }",
        "b = ( res ^ oparg ) ? PyStackRef_True : PyStackRef_False",
        "INPUTS_DEAD ( )",
    ):
        _require_fragment(body, fragment, op)
    return ContainsStepEvidence(
        source_file="Python/bytecodes.c",
        op=op,
        source_line=source_line,
        helper_call=helper_call,
        helper_line=_statement_line(body_tokens, helper),
        error_no_pop=True,
        boolean_xor_oparg=True,
    )


def _protocol_evidence(
    abstract_tokens: list[Any],
    dict_tokens: list[Any],
    set_tokens: list[Any],
    dict_text: str,
    set_text: str,
) -> ProtocolDispatchEvidence:
    sequence_tokens = _function_body(abstract_tokens, "PySequence_Contains")
    sequence = _render(sequence_tokens)
    for fragment in (
        "PySequenceMethods * sqm = Py_TYPE ( seq ) -> tp_as_sequence",
        "sqm != NULL && sqm -> sq_contains != NULL",
        "( * sqm -> sq_contains ) ( seq , ob )",
        "_PySequence_IterSearch ( seq , ob , PY_ITERSEARCH_CONTAINS )",
    ):
        _require_fragment(sequence, fragment, "PySequence_Contains")

    dict_public_tokens = _function_body(dict_tokens, "PyDict_Contains")
    dict_public = _render(dict_public_tokens)
    for fragment in (
        "! PyAnyDict_Check ( op )",
        "return dict_contains ( op , key )",
    ):
        _require_fragment(dict_public, fragment, "PyDict_Contains")
    for fragment in (
        "dict_contains,              /* sq_contains */",
        "&dict_as_sequence,                          /* tp_as_sequence */",
        ".tp_as_sequence = &dict_as_sequence",
    ):
        _require_fragment(dict_text, fragment, "dict sequence table")

    set_direct_tokens = _function_body(set_tokens, "_PySet_Contains")
    set_direct = _render(set_direct_tokens)
    set_slot_tokens = _function_body(set_tokens, "set_contains")
    set_slot = _render(set_slot_tokens)
    _require_fragment(
        set_direct, "return set_contains_entry ( so , key , hash )", "_PySet_Contains"
    )
    _require_fragment(
        set_slot, "return _PySet_Contains ( so , key )", "set_contains"
    )
    for fragment in (
        "set_contains,                       /* sq_contains */",
        "&set_as_sequence,                   /* tp_as_sequence */",
    ):
        _require_fragment(set_text, fragment, "set sequence table")
    if set_text.count(
        "&set_as_sequence,                   /* tp_as_sequence */"
    ) != 2:
        raise CacheConstructionError("set/frozenset sequence-table join changed")

    return ProtocolDispatchEvidence(
        abstract_source_file="Objects/abstract.c",
        sequence_function="PySequence_Contains",
        sequence_function_line=sequence_tokens[0].line,
        reads_sequence_slot=True,
        calls_sq_contains=True,
        iterator_fallback=True,
        dict_source_file="Objects/dictobject.c",
        dict_public_helper="PyDict_Contains",
        dict_public_helper_line=dict_public_tokens[0].line,
        dict_slot_helper="dict_contains",
        dict_direct_and_slot_share_helper=True,
        dict_and_frozendict_share_sequence_table=True,
        set_source_file="Objects/setobject.c",
        set_direct_helper="_PySet_Contains",
        set_direct_helper_line=set_direct_tokens[0].line,
        set_slot_helper="set_contains",
        set_slot_delegates_to_direct_helper=True,
        set_and_frozenset_share_sequence_table=True,
    )


def build_contains_op_construction_report(
    cpython_root: Path,
) -> ContainsOpConstructionReport:
    session = analyze_cpython(cpython_root)
    paths = {
        "specialize": session.cpython_root / "Python" / "specialize.c",
        "bytecodes": session.cpython_root / "Python" / "bytecodes.c",
        "abstract": session.cpython_root / "Objects" / "abstract.c",
        "dict": session.cpython_root / "Objects" / "dictobject.c",
        "set": session.cpython_root / "Objects" / "setobject.c",
    }
    for path in paths.values():
        if not path.is_file():
            raise ExtractionError(f"missing CONTAINS_OP source: {path}")
    lexer = session.analyzer.lexer

    def tokens(path: Path) -> list[Any]:
        return _significant(
            lexer.tokenize(path.read_text(), filename=str(path)), lexer
        )

    token_sets = {name: tokens(path) for name, path in paths.items()}
    install_body = _function_body(token_sets["specialize"], INSTALL_FUNCTION)
    generic = _step_evidence(
        token_sets["bytecodes"], GENERIC_OP, "PySequence_Contains ( right_o , left_o )"
    )
    dict_fast = _step_evidence(
        token_sets["bytecodes"],
        "_CONTAINS_OP_DICT",
        "PyDict_Contains ( right_o , left_o )",
    )
    set_fast = _step_evidence(
        token_sets["bytecodes"],
        "_CONTAINS_OP_SET",
        "_PySet_Contains ( ( PySetObject * ) right_o , left_o )",
    )
    return ContainsOpConstructionReport(
        schema_version=CONTAINS_OP_CONSTRUCTION_SCHEMA_VERSION,
        cpython_version=session.cpython_version,
        commit=session.commit,
        installation_source_file="Python/specialize.c",
        bytecode_source_file="Python/bytecodes.c",
        installation_function=INSTALL_FUNCTION,
        installation_paths=_installation_paths(cpython_root, install_body),
        generic_step=generic,
        dict_fast_step=dict_fast,
        set_fast_step=set_fast,
        protocol_dispatch=_protocol_evidence(
            token_sets["abstract"],
            token_sets["dict"],
            token_sets["set"],
            paths["dict"].read_text(),
            paths["set"].read_text(),
        ),
        remaining_trusted_contracts=(
            "PyDict_Contains/dict_contains implements the modeled dict/frozendict membership result, including hash and equality callbacks",
            "_PySet_Contains/set_contains implements the modeled set/frozenset membership result, including the unhashable-set conversion rule",
            "reference ownership, allocation failure, free-threaded interference, tracing, profiling, Tier 2/JIT, and signals are outside the current profile",
        ),
    )
