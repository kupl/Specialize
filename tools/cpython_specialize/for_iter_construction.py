from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from .cache_construction import (
    CacheConstructionError,
    _function_body,
    _render,
    _significant,
)
from .extractor import ExtractionError, analyze_cpython
from .get_iter_construction import build_get_iter_construction_report
from .installations import BranchFact, build_installation_report


FOR_ITER_CONSTRUCTION_SCHEMA_VERSION = 1
INSTALL_FUNCTION = "_Py_Specialize_ForIter"
GENERIC_FUNCTION = "_PyForIter_VirtualIteratorNext"

EXPECTED_PATHS: dict[str, tuple[tuple[str, bool], ...]] = {
    "FOR_ITER_RANGE": (
        ("PyStackRef_IsNull ( null_or_index )", True),
        ("tp == & PyRangeIter_Type", True),
    ),
    "FOR_ITER_GEN": (
        ("PyStackRef_IsNull ( null_or_index )", True),
        ("tp == & PyRangeIter_Type", False),
        ("tp == & PyGen_Type && oparg <= SHRT_MAX", True),
    ),
    "FOR_ITER_LIST": (
        ("PyStackRef_IsNull ( null_or_index )", False),
        ("tp -> _tp_iteritem != NULL", True),
        ("tp == & PyList_Type", True),
    ),
    "FOR_ITER_TUPLE": (
        ("PyStackRef_IsNull ( null_or_index )", False),
        ("tp -> _tp_iteritem != NULL", True),
        ("tp == & PyList_Type", False),
        ("tp == & PyTuple_Type", True),
    ),
    "FOR_ITER_VIRTUAL": (
        ("PyStackRef_IsNull ( null_or_index )", False),
    ),
}


@dataclass(frozen=True)
class InstallationPath:
    target: str
    source_line: int
    branch_facts: tuple[BranchFact, ...]


@dataclass(frozen=True)
class GenericNextEvidence:
    source_file: str
    function: str
    function_source_line: int
    tagged_selector: str
    tagged_selector_line: int
    virtual_call: str
    updates_tagged_index: bool
    distinguishes_error_from_exhaustion: bool
    tp_iternext_call: str
    clears_stop_iteration: bool


@dataclass(frozen=True)
class MarkerOriginEvidence:
    source_file: str
    function: str
    virtual_branch_line: int
    tagged_zero_assignment: str
    virtual_selector: str


@dataclass(frozen=True)
class ForIterConstructionReport:
    schema_version: int
    cpython_version: str
    commit: str
    installation_source_file: str
    installation_function: str
    installation_paths: tuple[InstallationPath, ...]
    generic_next: GenericNextEvidence
    marker_origin: MarkerOriginEvidence
    remaining_trusted_contracts: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _statement_line(tokens: list[Any], rendered: str) -> int:
    words = tuple(rendered.split())
    for start in range(len(tokens) - len(words) + 1):
        if tuple(token.text for token in tokens[start : start + len(words)]) == words:
            return tokens[start].line
    raise CacheConstructionError(f"FOR_ITER source statement changed: {rendered}")


def _require_fragment(body: str, fragment: str) -> None:
    if fragment not in body:
        raise CacheConstructionError(
            f"{GENERIC_FUNCTION} source fragment changed: {fragment}"
        )


def _installation_paths(cpython_root: Path) -> tuple[InstallationPath, ...]:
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
            raise CacheConstructionError(
                f"{target} FOR_ITER selector path changed"
            )
        paths.append(
            InstallationPath(
                target=target,
                source_line=site.source_line,
                branch_facts=tuple(
                    BranchFact(condition, taken) for condition, taken in expected
                ),
            )
        )
    ordered = tuple(paths)
    if tuple(path.target for path in ordered) != tuple(EXPECTED_PATHS):
        raise CacheConstructionError("FOR_ITER construction target order changed")
    return ordered


def build_for_iter_construction_report(
    cpython_root: Path,
) -> ForIterConstructionReport:
    session = analyze_cpython(cpython_root)
    ceval_path = session.cpython_root / "Python" / "ceval.c"
    specialize_path = session.cpython_root / "Python" / "specialize.c"
    for path in (ceval_path, specialize_path):
        if not path.is_file():
            raise ExtractionError(f"missing FOR_ITER source: {path}")

    lexer = session.analyzer.lexer
    ceval_tokens = _significant(
        lexer.tokenize(ceval_path.read_text(), filename=str(ceval_path)), lexer
    )
    helper_body_tokens = _function_body(ceval_tokens, GENERIC_FUNCTION)
    helper_body = _render(helper_body_tokens)
    tagged_selector = "PyStackRef_IsTaggedInt ( index )"
    virtual_call = "Py_TYPE ( iter_o ) -> _tp_iteritem ( iter_o , i )"
    tagged_update = "* index_ptr = PyStackRef_TagInt ( i )"
    error_split = "return i < 0 ? PyStackRef_ERROR : PyStackRef_NULL"
    tp_iternext_call = "( * Py_TYPE ( iter_o ) -> tp_iternext ) ( iter_o )"
    stop_match = "_PyErr_ExceptionMatches ( tstate , PyExc_StopIteration )"
    stop_clear = "_PyErr_Clear ( tstate )"
    for fragment in (
        tagged_selector,
        virtual_call,
        tagged_update,
        error_split,
        tp_iternext_call,
        stop_match,
        stop_clear,
    ):
        _require_fragment(helper_body, fragment)

    helper_line = next(
        token.line for token in ceval_tokens if token.text == GENERIC_FUNCTION
    )
    selector_line = _statement_line(helper_body_tokens, tagged_selector)
    if not helper_line < selector_line:
        raise CacheConstructionError("FOR_ITER generic helper order changed")

    get_iter = build_get_iter_construction_report(cpython_root)
    marker = get_iter.generic_helper.virtual_branch
    expected_marker_body = (
        "* index_or_null = PyStackRef_TagInt ( 0 ) ; return iterable ;"
    )
    if (
        marker.condition != "tp -> _tp_iteritem != NULL"
        or marker.body != expected_marker_body
    ):
        raise CacheConstructionError("GET_ITER tagged marker origin changed")

    return ForIterConstructionReport(
        schema_version=FOR_ITER_CONSTRUCTION_SCHEMA_VERSION,
        cpython_version=session.cpython_version,
        commit=session.commit,
        installation_source_file="Python/specialize.c",
        installation_function=INSTALL_FUNCTION,
        installation_paths=_installation_paths(cpython_root),
        generic_next=GenericNextEvidence(
            source_file="Python/ceval.c",
            function=GENERIC_FUNCTION,
            function_source_line=helper_line,
            tagged_selector=tagged_selector,
            tagged_selector_line=selector_line,
            virtual_call=virtual_call,
            updates_tagged_index=True,
            distinguishes_error_from_exhaustion=True,
            tp_iternext_call=tp_iternext_call,
            clears_stop_iteration=True,
        ),
        marker_origin=MarkerOriginEvidence(
            source_file="Python/ceval.c",
            function="_PyEval_GetIter",
            virtual_branch_line=marker.source_line,
            tagged_zero_assignment="* index_or_null = PyStackRef_TagInt ( 0 )",
            virtual_selector=marker.condition,
        ),
        remaining_trusted_contracts=(
            "the FOR_ITER stack pair originates from GET_ITER and current type slots preserve the selected protocol",
            "exact list and tuple direct item access agrees with _tp_iteritem",
            "the range direct state update agrees with range tp_iternext",
            "the generator frame-push path agrees with generator tp_iternext through resumption",
            "PyLong_FromLong allocation succeeds in the selected verification profile",
        ),
    )
