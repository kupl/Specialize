from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from .cache_construction import (
    CacheConstructionError,
    _function_body,
    _matching,
    _op_body,
    _render,
    _significant,
)
from .extractor import ExtractionError, analyze_cpython
from .get_iter_construction import _if_branches, _unique_branch
from .installations import BranchFact, build_installation_report


SEND_CONSTRUCTION_SCHEMA_VERSION = 2
INSTALL_FUNCTION = "_Py_Specialize_Send"
GENERIC_OP = "_SEND"

GEN_CORO_CONDITION = "tp == & PyGen_Type || tp == & PyCoro_Type"
VIRTUAL_CONDITION = "tp -> _tp_iteritem != NULL"
ASYNC_CONDITION = "tp == & _PyAsyncGenASend_Type"

EXPECTED_PATHS: dict[str, tuple[tuple[str, bool], ...]] = {
    "SEND_GEN": ((GEN_CORO_CONDITION, True),),
    "SEND_VIRTUAL": (
        (GEN_CORO_CONDITION, False),
        (VIRTUAL_CONDITION, True),
    ),
    "SEND_ASYNC_GEN": (
        (GEN_CORO_CONDITION, False),
        (VIRTUAL_CONDITION, False),
        (ASYNC_CONDITION, True),
    ),
}

GENERIC_GEN_CONDITION = (
    "! IS_PEP523_HOOKED ( tstate ) && "
    "( Py_TYPE ( receiver_o ) == & PyGen_Type || "
    "Py_TYPE ( receiver_o ) == & PyCoro_Type ) && "
    "gen_try_set_executing ( ( PyGenObject * ) receiver_o )"
)
GENERIC_VIRTUAL_CONDITION = (
    "! PyStackRef_IsNull ( null_or_index ) && PyStackRef_IsNone ( v )"
)


@dataclass(frozen=True)
class InstallationPath:
    target: str
    source_line: int
    branch_facts: tuple[BranchFact, ...]


@dataclass(frozen=True)
class GenericSendEvidence:
    source_file: str
    op: str
    op_source_line: int
    generator_condition: str
    generator_condition_line: int
    dispatches_inlined_frame: bool
    virtual_condition: str
    virtual_condition_line: int
    virtual_helper_call: str
    distinguishes_virtual_error_from_return: bool
    iter_send_call: str
    iter_send_is_virtual_else: bool
    distinguishes_send_error_from_return: bool


@dataclass(frozen=True)
class MarkerOriginEvidence:
    get_iter_function: str
    get_iter_tagged_zero_line: int
    await_codegen_function: str
    await_case_line: int
    await_null_push_line: int
    await_sequence: str


@dataclass(frozen=True)
class SendConstructionReport:
    schema_version: int
    cpython_version: str
    commit: str
    installation_source_file: str
    installation_function: str
    installation_paths: tuple[InstallationPath, ...]
    generic_send: GenericSendEvidence
    marker_origin: MarkerOriginEvidence
    remaining_trusted_contracts: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _statement_line(tokens: list[Any], rendered: str) -> int:
    words = tuple(rendered.split())
    for start in range(len(tokens) - len(words) + 1):
        if tuple(token.text for token in tokens[start : start + len(words)]) == words:
            return tokens[start].line
    raise CacheConstructionError(f"SEND source statement changed: {rendered}")


def _require_fragment(body: str, fragment: str, owner: str) -> None:
    if fragment not in body:
        raise CacheConstructionError(f"{owner} source fragment changed: {fragment}")


def _if_span(tokens: list[Any], condition: str) -> tuple[int, int, int, int]:
    matches: list[tuple[int, int, int, int]] = []
    for index, token in enumerate(tokens[:-1]):
        if token.text != "if" or tokens[index + 1].text != "(":
            continue
        condition_close = _matching(tokens, index + 1, "(", ")")
        if _render(tokens[index + 2 : condition_close]) != condition:
            continue
        body_open = condition_close + 1
        if body_open >= len(tokens) or tokens[body_open].text != "{":
            continue
        body_close = _matching(tokens, body_open, "{", "}")
        matches.append((index, condition_close, body_open, body_close))
    if len(matches) != 1:
        raise CacheConstructionError(
            f"expected one SEND branch {condition}, got {len(matches)}"
        )
    return matches[0]


def _installation_paths(
    cpython_root: Path, install_body: list[Any]
) -> tuple[InstallationPath, ...]:
    branches = _if_branches(install_body)
    gen_branch = _unique_branch(branches, GEN_CORO_CONDITION)
    virtual_branch = _unique_branch(branches, VIRTUAL_CONDITION)
    async_branch = _unique_branch(branches, ASYNC_CONDITION)
    for branch, target in (
        (gen_branch, "SEND_GEN"),
        (virtual_branch, "SEND_VIRTUAL"),
        (async_branch, "SEND_ASYNC_GEN"),
    ):
        _require_fragment(
            branch.body,
            f"specialize ( instr , {target} ) ; return ;",
            INSTALL_FUNCTION,
        )
    if not (
        gen_branch.source_line
        < virtual_branch.source_line
        < async_branch.source_line
    ):
        raise CacheConstructionError("SEND installer selector order changed")

    report = build_installation_report(cpython_root)
    paths: list[InstallationPath] = []
    direct_positive = {
        "SEND_GEN": (GEN_CORO_CONDITION, True),
        "SEND_VIRTUAL": (VIRTUAL_CONDITION, True),
        "SEND_ASYNC_GEN": (ASYNC_CONDITION, True),
    }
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
        if (
            site.source_file != "Python/specialize.c"
            or site.target_candidates != (target,)
            or tuple(
                (fact.condition, fact.branch_taken)
                for fact in provenance.branch_facts
            )
            != (direct_positive[target],)
        ):
            raise CacheConstructionError(f"{target} direct provenance changed")
        paths.append(
            InstallationPath(
                target=target,
                source_line=site.source_line,
                branch_facts=tuple(
                    BranchFact(condition, taken) for condition, taken in expected
                ),
            )
        )
    return tuple(paths)


def _generic_evidence(bytecode_tokens: list[Any]) -> GenericSendEvidence:
    op_line, body_tokens = _op_body(bytecode_tokens, GENERIC_OP)
    body = _render(body_tokens)
    gen_branch = _unique_branch(_if_branches(body_tokens), GENERIC_GEN_CONDITION)
    virtual_branch = _unique_branch(
        _if_branches(body_tokens), GENERIC_VIRTUAL_CONDITION
    )
    gen_dispatch = "DISPATCH_INLINED ( gen_frame )"
    virtual_call = (
        "_PyForIter_VirtualIteratorNext "
        "( tstate , frame , receiver , & null_or_index )"
    )
    virtual_invalid = "if ( ! PyStackRef_IsValid ( item ) )"
    virtual_error = "if ( PyStackRef_IsError ( item ) )"
    iter_send = "_PyIter_Send ( receiver_o , v_o )"
    send_error = "if ( res . kind == PYGEN_ERROR )"
    send_return = "if ( res . kind == PYGEN_RETURN )"
    for fragment in (
        gen_dispatch,
        virtual_call,
        virtual_invalid,
        virtual_error,
        "ERROR_NO_POP ( )",
        "JUMPBY ( oparg )",
        iter_send,
        send_error,
        send_return,
    ):
        _require_fragment(body, fragment, GENERIC_OP)
    if gen_dispatch not in gen_branch.body or virtual_call not in virtual_branch.body:
        raise CacheConstructionError("SEND generic branch action moved")

    _, _, _, virtual_close = _if_span(
        body_tokens, GENERIC_VIRTUAL_CONDITION
    )
    if (
        virtual_close + 2 >= len(body_tokens)
        or body_tokens[virtual_close + 1].text != "else"
        or body_tokens[virtual_close + 2].text != "{"
    ):
        raise CacheConstructionError("SEND generic virtual branch lost else")
    else_close = _matching(body_tokens, virtual_close + 2, "{", "}")
    else_body = _render(body_tokens[virtual_close + 3 : else_close])
    if iter_send not in else_body or send_error not in else_body or send_return not in else_body:
        raise CacheConstructionError("SEND generic _PyIter_Send else path changed")
    if not (
        op_line < gen_branch.source_line < virtual_branch.source_line
        < _statement_line(body_tokens, iter_send)
    ):
        raise CacheConstructionError("SEND generic dispatch order changed")

    return GenericSendEvidence(
        source_file="Python/bytecodes.c",
        op=GENERIC_OP,
        op_source_line=op_line,
        generator_condition=GENERIC_GEN_CONDITION,
        generator_condition_line=gen_branch.source_line,
        dispatches_inlined_frame=True,
        virtual_condition=GENERIC_VIRTUAL_CONDITION,
        virtual_condition_line=virtual_branch.source_line,
        virtual_helper_call=virtual_call,
        distinguishes_virtual_error_from_return=True,
        iter_send_call=iter_send,
        iter_send_is_virtual_else=True,
        distinguishes_send_error_from_return=True,
    )


def _marker_origin(
    cpython_root: Path, codegen_tokens: list[Any]
) -> MarkerOriginEvidence:
    # Import lazily to avoid a construction-module cycle at import time.
    from .get_iter_construction import build_get_iter_construction_report

    get_iter = build_get_iter_construction_report(cpython_root)
    virtual = get_iter.generic_helper.virtual_branch
    if (
        virtual.condition != VIRTUAL_CONDITION
        or "PyStackRef_TagInt ( 0 )" not in virtual.body
    ):
        raise CacheConstructionError("SEND virtual marker producer changed")

    function_names = (
        "codegen_visit_expr",
        "codegen_visit_expr_impl",
    )
    await_sequence = (
        "case Await_kind : VISIT ( c , expr , e -> v . Await . value ) ; "
        "ADDOP_I ( c , loc , GET_AWAITABLE , 0 ) ; "
        "ADDOP ( c , loc , PUSH_NULL ) ; "
        "ADDOP_LOAD_CONST ( c , loc , Py_None ) ; "
        "ADD_YIELD_FROM ( c , loc , 1 ) ;"
    )
    candidates: list[tuple[str, list[Any]]] = []
    for function_name in function_names:
        try:
            body_tokens = _function_body(codegen_tokens, function_name)
        except CacheConstructionError:
            continue
        if await_sequence in _render(body_tokens):
            candidates.append((function_name, body_tokens))
    if len(candidates) != 1:
        raise CacheConstructionError(
            "expected exactly one supported await marker producer, "
            f"got {[name for name, _ in candidates]}"
        )
    function_name, body_tokens = candidates[0]
    await_case_line = _statement_line(body_tokens, "case Await_kind")
    null_line = _statement_line(body_tokens, "ADDOP ( c , loc , PUSH_NULL )")
    if await_case_line >= null_line:
        raise CacheConstructionError("await SEND marker producer order changed")
    return MarkerOriginEvidence(
        get_iter_function=get_iter.generic_helper.function,
        get_iter_tagged_zero_line=virtual.source_line,
        await_codegen_function=function_name,
        await_case_line=await_case_line,
        await_null_push_line=null_line,
        await_sequence=await_sequence,
    )


def build_send_construction_report(cpython_root: Path) -> SendConstructionReport:
    session = analyze_cpython(cpython_root)
    specialize_path = session.cpython_root / "Python" / "specialize.c"
    bytecode_path = session.cpython_root / "Python" / "bytecodes.c"
    codegen_path = session.cpython_root / "Python" / "codegen.c"
    for path in (specialize_path, bytecode_path, codegen_path):
        if not path.is_file():
            raise ExtractionError(f"missing SEND source: {path}")
    lexer = session.analyzer.lexer

    def tokens(path: Path) -> list[Any]:
        return _significant(
            lexer.tokenize(path.read_text(), filename=str(path)), lexer
        )

    specialize_tokens = tokens(specialize_path)
    bytecode_tokens = tokens(bytecode_path)
    codegen_tokens = tokens(codegen_path)
    install_body = _function_body(specialize_tokens, INSTALL_FUNCTION)

    return SendConstructionReport(
        schema_version=SEND_CONSTRUCTION_SCHEMA_VERSION,
        cpython_version=session.cpython_version,
        commit=session.commit,
        installation_source_file="Python/specialize.c",
        installation_function=INSTALL_FUNCTION,
        installation_paths=_installation_paths(cpython_root, install_body),
        generic_send=_generic_evidence(bytecode_tokens),
        marker_origin=_marker_origin(cpython_root, codegen_tokens),
        remaining_trusted_contracts=(
            "reachable SEND stacks preserve the GET_ITER/GET_AWAITABLE marker protocol checked at bytecode construction",
            "runtime type slots still correspond to the type selected by the specialization installer",
            "generator frame push and resumption has the modeled yield/return/error behavior",
            "the virtual _tp_iteritem helper has the modeled indexed behavior",
            "_PyIter_Send and _PyAsyncGenASend_Send agree on exact async-asend outcomes",
        ),
    )
