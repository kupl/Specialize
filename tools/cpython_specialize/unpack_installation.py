from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from .cache_construction import (
    CacheConstructionError,
    _function_body,
    _matching,
    _render,
    _significant,
)
from .extractor import ExtractionError, analyze_cpython
from .installations import BranchFact, build_installation_report


UNPACK_INSTALLATION_SCHEMA_VERSION = 1
FUNCTION = "_Py_Specialize_UnpackSequence"


@dataclass(frozen=True)
class InstallerGate:
    condition: str
    source_line: int
    failure_branch_returns: bool


@dataclass(frozen=True)
class UnpackInstallation:
    target_opcode: str
    install_source_line: int
    exact_type_predicate: str
    exact_type_branch: bool
    arity_gate: InstallerGate
    fixed_arity_condition: str | None
    fixed_arity_branch: bool | None
    fixed_arity: int | None
    installation_branch_facts: tuple[BranchFact, ...]


@dataclass(frozen=True)
class UnpackInstallationReport:
    schema_version: int
    cpython_version: str
    commit: str
    source_file: str
    function: str
    constructions: tuple[UnpackInstallation, ...]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _if_blocks(tokens: list[Any]) -> tuple[tuple[str, int, int, int, bool], ...]:
    blocks = []
    for index, token in enumerate(tokens[:-1]):
        if token.text != "if" or tokens[index + 1].text != "(":
            continue
        close = _matching(tokens, index + 1, "(", ")")
        body_open = close + 1
        if body_open >= len(tokens) or tokens[body_open].text != "{":
            continue
        body_close = _matching(tokens, body_open, "{", "}")
        depth = 0
        direct_return = False
        for item in tokens[body_open + 1 : body_close]:
            if item.text == "{":
                depth += 1
            elif item.text == "}":
                depth -= 1
            elif depth == 0 and item.text == "return":
                direct_return = True
        blocks.append(
            (
                _render(tokens[index + 2 : close]),
                token.line,
                body_open,
                body_close,
                direct_return,
            )
        )
    return tuple(blocks)


def _unique_block(
    blocks: tuple[tuple[str, int, int, int, bool], ...], fragment: str
) -> tuple[str, int, int, int, bool]:
    matches = [block for block in blocks if fragment in block[0]]
    if len(matches) != 1:
        raise CacheConstructionError(
            f"expected one unpack installer gate containing {fragment}, got {len(matches)}"
        )
    return matches[0]


def _target_provenance(report: Any, target: str) -> tuple[Any, Any]:
    matches = []
    for site in report.sites:
        if site.function != FUNCTION or target not in site.target_candidates:
            continue
        for provenance in site.target_provenance:
            if provenance.target == target:
                matches.append((site, provenance))
    if len(matches) != 1:
        raise CacheConstructionError(
            f"expected one {FUNCTION} installation for {target}, got {len(matches)}"
        )
    return matches[0]


def build_unpack_installation_report(cpython_root: Path) -> UnpackInstallationReport:
    session = analyze_cpython(cpython_root)
    source_path = session.cpython_root / "Python" / "specialize.c"
    if not source_path.is_file():
        raise ExtractionError(f"missing specialization source: {source_path}")
    lexer = session.analyzer.lexer
    tokens = _significant(
        lexer.tokenize(source_path.read_text(), filename=str(source_path)), lexer
    )
    body = _function_body(tokens, FUNCTION)
    blocks = _if_blocks(body)
    tuple_type = _unique_block(blocks, "PyTuple_CheckExact ( seq )")
    tuple_arity = _unique_block(blocks, "PyTuple_GET_SIZE ( seq ) != oparg")
    tuple_two = _unique_block(blocks, "PyTuple_GET_SIZE ( seq ) == 2")
    list_type = _unique_block(blocks, "PyList_CheckExact ( seq )")
    list_arity = _unique_block(blocks, "PyList_GET_SIZE ( seq ) != oparg")
    if not tuple_arity[4] or not tuple_two[4] or not list_arity[4]:
        raise CacheConstructionError("unpack installer arity gate stopped returning")

    installation_report = build_installation_report(cpython_root)
    specifications = (
        (
            "UNPACK_SEQUENCE_TUPLE",
            tuple_type,
            tuple_arity,
            tuple_two,
            False,
            None,
        ),
        (
            "UNPACK_SEQUENCE_TWO_TUPLE",
            tuple_type,
            tuple_arity,
            tuple_two,
            True,
            2,
        ),
        (
            "UNPACK_SEQUENCE_LIST",
            list_type,
            list_arity,
            None,
            None,
            None,
        ),
    )
    constructions = []
    for target, type_block, arity_block, fixed_block, fixed_branch, fixed in specifications:
        site, provenance = _target_provenance(installation_report, target)
        if not (type_block[1] < arity_block[1] < site.source_line):
            raise CacheConstructionError(f"{target} lost dominating arity gate")
        if fixed_block is not None and not (arity_block[1] < fixed_block[1] <= site.source_line):
            raise CacheConstructionError(f"{target} fixed-arity branch moved")
        constructions.append(
            UnpackInstallation(
                target_opcode=target,
                install_source_line=site.source_line,
                exact_type_predicate=type_block[0],
                exact_type_branch=True,
                arity_gate=InstallerGate(
                    condition=arity_block[0],
                    source_line=arity_block[1],
                    failure_branch_returns=arity_block[4],
                ),
                fixed_arity_condition=fixed_block[0] if fixed_block else None,
                fixed_arity_branch=fixed_branch,
                fixed_arity=fixed,
                installation_branch_facts=provenance.branch_facts,
            )
        )
    return UnpackInstallationReport(
        schema_version=UNPACK_INSTALLATION_SCHEMA_VERSION,
        cpython_version=session.cpython_version,
        commit=session.commit,
        source_file="Python/specialize.c",
        function=FUNCTION,
        constructions=tuple(constructions),
    )
