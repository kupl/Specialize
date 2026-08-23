from __future__ import annotations

from dataclasses import asdict, dataclass, replace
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
from .source_effect_ir import (
    CapabilityQuery,
    SourceEffectIndex,
    SourceEvidenceBinding,
)


GET_ITER_CONSTRUCTION_SCHEMA_VERSION = 2
INSTALL_FUNCTION = "_Py_Specialize_GetIter"
GENERIC_FUNCTION = "_PyEval_GetIter"
SELF_TARGET = "GET_ITER_SELF"
VIRTUAL_TARGET = "GET_ITER_VIRTUAL"
VIRTUAL_CONDITION = "tp -> _tp_iteritem != NULL"
SELF_CONDITION = "tp -> tp_iter == PyObject_SelfIter"


@dataclass(frozen=True)
class IfBranch:
    condition: str
    source_line: int
    body: str
    direct_return_expression: str | None


@dataclass(frozen=True)
class InstallationPath:
    target: str
    source_line: int
    branch_facts: tuple[BranchFact, ...]
    generic_binding_capability: str = ""
    action_binding_capability: str = ""
    route_binding_capability: str = ""
    atomic_contract_ids: tuple[str, ...] = ()


@dataclass(frozen=True)
class GenericHelperEvidence:
    source_file: str
    function: str
    function_source_line: int
    virtual_branch: IfBranch
    null_assignment_line: int
    self_branch: IfBranch


@dataclass(frozen=True)
class GetIterConstructionReport:
    schema_version: int
    cpython_version: str
    commit: str
    installation_source_file: str
    installation_function: str
    virtual_installation: InstallationPath
    self_installation: InstallationPath
    generic_helper: GenericHelperEvidence
    remaining_trusted_contracts: tuple[str, ...]
    source_effect_bindings: tuple[SourceEvidenceBinding, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _if_branches(tokens: list[Any]) -> tuple[IfBranch, ...]:
    branches: list[IfBranch] = []
    for index, token in enumerate(tokens[:-1]):
        if token.text != "if" or tokens[index + 1].text != "(":
            continue
        close = _matching(tokens, index + 1, "(", ")")
        body_open = close + 1
        if body_open >= len(tokens) or tokens[body_open].text != "{":
            continue
        body_close = _matching(tokens, body_open, "{", "}")
        direct_return = None
        depth = 0
        for offset, item in enumerate(tokens[body_open + 1 : body_close]):
            if item.text == "{":
                depth += 1
            elif item.text == "}":
                depth -= 1
            elif depth == 0 and item.text == "return":
                absolute = body_open + 1 + offset
                end = absolute + 1
                while end < body_close and tokens[end].text != ";":
                    end += 1
                expression = _render(tokens[absolute + 1 : end])
                if direct_return is not None:
                    raise CacheConstructionError(
                        "GET_ITER source branch gained multiple direct returns"
                    )
                direct_return = expression
        branches.append(
            IfBranch(
                condition=_render(tokens[index + 2 : close]),
                source_line=token.line,
                body=_render(tokens[body_open + 1 : body_close]),
                direct_return_expression=direct_return,
            )
        )
    return tuple(branches)


def _unique_branch(
    branches: tuple[IfBranch, ...], condition: str
) -> IfBranch:
    matches = tuple(branch for branch in branches if branch.condition == condition)
    if len(matches) != 1:
        raise CacheConstructionError(
            f"expected one GET_ITER branch {condition}, got {len(matches)}"
        )
    return matches[0]


def _installation_path(report: Any, target: str) -> tuple[Any, Any]:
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
    return matches[0]


def _statement_line(tokens: list[Any], rendered: str) -> int:
    words = tuple(rendered.split())
    for start in range(len(tokens) - len(words) + 1):
        if tuple(token.text for token in tokens[start : start + len(words)]) == words:
            return tokens[start].line
    raise CacheConstructionError(f"GET_ITER source statement changed: {rendered}")


def build_get_iter_construction_report(
    cpython_root: Path,
) -> GetIterConstructionReport:
    session = analyze_cpython(cpython_root)
    specialize_path = session.cpython_root / "Python" / "specialize.c"
    ceval_path = session.cpython_root / "Python" / "ceval.c"
    for path in (specialize_path, ceval_path):
        if not path.is_file():
            raise ExtractionError(f"missing GET_ITER source: {path}")
    lexer = session.analyzer.lexer
    specialize_tokens = _significant(
        lexer.tokenize(
            specialize_path.read_text(), filename=str(specialize_path)
        ),
        lexer,
    )
    ceval_tokens = _significant(
        lexer.tokenize(ceval_path.read_text(), filename=str(ceval_path)),
        lexer,
    )

    install_body = _function_body(specialize_tokens, INSTALL_FUNCTION)
    install_branches = _if_branches(install_body)
    virtual_selector = _unique_branch(install_branches, VIRTUAL_CONDITION)
    self_selector = _unique_branch(install_branches, SELF_CONDITION)
    if (
        virtual_selector.direct_return_expression != ""
        or self_selector.direct_return_expression != ""
    ):
        raise CacheConstructionError("GET_ITER installer branch stopped returning")

    installation_report = build_installation_report(cpython_root)
    virtual_site, virtual_provenance = _installation_path(
        installation_report, VIRTUAL_TARGET
    )
    self_site, self_provenance = _installation_path(
        installation_report, SELF_TARGET
    )
    if (
        virtual_site.source_file != "Python/specialize.c"
        or self_site.source_file != "Python/specialize.c"
        or virtual_site.target_candidates != (VIRTUAL_TARGET,)
        or self_site.target_candidates != (SELF_TARGET,)
        or virtual_provenance.branch_facts
        != (BranchFact(VIRTUAL_CONDITION, True),)
        or self_provenance.branch_facts
        != (BranchFact(SELF_CONDITION, True),)
    ):
        raise CacheConstructionError("GET_ITER installation provenance changed")
    if not (
        virtual_selector.source_line
        < virtual_site.source_line
        < self_selector.source_line
        < self_site.source_line
    ):
        raise CacheConstructionError("GET_ITER installer dominance order changed")

    generic_body = _function_body(ceval_tokens, GENERIC_FUNCTION)
    generic_branches = _if_branches(generic_body)
    generic_virtual = _unique_branch(generic_branches, VIRTUAL_CONDITION)
    generic_self = _unique_branch(generic_branches, SELF_CONDITION)
    expected_virtual_body = (
        "* index_or_null = PyStackRef_TagInt ( 0 ) ; return iterable ;"
    )
    if (
        generic_virtual.body != expected_virtual_body
        or generic_virtual.direct_return_expression != "iterable"
        or generic_self.body != "return iterable ;"
        or generic_self.direct_return_expression != "iterable"
    ):
        raise CacheConstructionError("_PyEval_GetIter fast branches changed")
    null_line = _statement_line(
        generic_body, "* index_or_null = PyStackRef_NULL ;"
    )
    function_line = next(
        token.line for token in ceval_tokens
        if token.text == GENERIC_FUNCTION
    )
    if not (
        function_line
        < generic_virtual.source_line
        < null_line
        < generic_self.source_line
    ):
        raise CacheConstructionError("_PyEval_GetIter branch order changed")

    effect_index = SourceEffectIndex.build(
        session.cpython_root,
        lexer,
        ("Python/bytecodes.c", "Python/ceval.c", "Python/specialize.c"),
    )
    helper_region = effect_index.unique(
        CapabilityQuery(
            region_kinds=("function",),
            required_atomic_contracts=(
                "iterator-producer",
                "tagged-index-codec",
                "null-marker-write",
            ),
            minimum_branches=3,
            minimum_returns=4,
            reject_unknown_calls=True,
        ),
        purpose="ordered GET_ITER generic helper",
    )

    def generic_branch_selected(effect: Any, *, virtual: bool) -> bool:
        if not effect.branch_directions:
            return True
        first = effect.branch_directions[0]
        if virtual:
            return first == "true"
        if first != "false":
            return False
        return (
            len(effect.branch_directions) == 1
            or effect.branch_directions[1] == "true"
        )

    bindings: list[SourceEvidenceBinding] = []

    def semantic_bindings(
        target: str,
        *,
        virtual: bool,
    ) -> tuple[str, str, str, tuple[str, ...]]:
        generic_capability = (
            "get-iter-generic:virtual-first"
            if virtual else "get-iter-generic:self-after-virtual"
        )
        generic_binding = effect_index.bind_regions(
            generic_capability,
            (helper_region,),
            selected_effects=tuple(
                (helper_region, effect)
                for effect in helper_region.effects
                if generic_branch_selected(effect, virtual=virtual)
            ),
            reject_unknown_calls=True,
        )
        _action, action_regions, action_edges = effect_index.action_graph(
            target, max_call_depth=2
        )
        action_capability = (
            "get-iter-action:virtual-marker"
            if virtual else "get-iter-action:self-marker"
        )
        action_binding = effect_index.bind_regions(
            action_capability,
            action_regions,
            selected_effects=tuple(
                (region, effect)
                for region in action_regions for effect in region.effects
            ),
            call_edges=action_edges,
            reject_unknown_calls=True,
        )
        routes = effect_index.installation_dataflow_routes(
            target, max_call_depth=3
        )
        if len(routes) != 1:
            raise CacheConstructionError(
                f"GET_ITER installation route for {target} is missing or ambiguous"
            )
        route_capability = (
            "get-iter-install-route:virtual"
            if virtual else "get-iter-install-route:self"
        )
        route_binding = replace(
            routes[0].binding, capability=route_capability
        )
        bindings.extend((generic_binding, action_binding, route_binding))
        contracts = tuple(sorted({
            effect.atomic_contract_id
            for region in (helper_region, *action_regions)
            for effect in region.effects
            if effect.atomic_contract_id is not None
            and generic_branch_selected(effect, virtual=virtual)
        }))
        return (
            generic_capability,
            action_capability,
            route_capability,
            contracts,
        )

    virtual_bindings = semantic_bindings(VIRTUAL_TARGET, virtual=True)
    self_bindings = semantic_bindings(SELF_TARGET, virtual=False)

    return GetIterConstructionReport(
        schema_version=GET_ITER_CONSTRUCTION_SCHEMA_VERSION,
        cpython_version=session.cpython_version,
        commit=session.commit,
        installation_source_file="Python/specialize.c",
        installation_function=INSTALL_FUNCTION,
        virtual_installation=InstallationPath(
            target=VIRTUAL_TARGET,
            source_line=virtual_site.source_line,
            branch_facts=(BranchFact(VIRTUAL_CONDITION, True),),
            generic_binding_capability=virtual_bindings[0],
            action_binding_capability=virtual_bindings[1],
            route_binding_capability=virtual_bindings[2],
            atomic_contract_ids=virtual_bindings[3],
        ),
        self_installation=InstallationPath(
            target=SELF_TARGET,
            source_line=self_site.source_line,
            branch_facts=(
                BranchFact(VIRTUAL_CONDITION, False),
                BranchFact(SELF_CONDITION, True),
            ),
            generic_binding_capability=self_bindings[0],
            action_binding_capability=self_bindings[1],
            route_binding_capability=self_bindings[2],
            atomic_contract_ids=self_bindings[3],
        ),
        generic_helper=GenericHelperEvidence(
            source_file="Python/ceval.c",
            function=GENERIC_FUNCTION,
            function_source_line=function_line,
            virtual_branch=generic_virtual,
            null_assignment_line=null_line,
            self_branch=generic_self,
        ),
        remaining_trusted_contracts=(
            "the runtime object's current type slots correspond to the type "
            "whose source installation path selected the opcode",
        ),
        source_effect_bindings=tuple(bindings),
    )
