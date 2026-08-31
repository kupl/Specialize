from __future__ import annotations

"""Whole-source construction evidence for exact builtin C-function calls."""

from dataclasses import asdict, dataclass, replace
from pathlib import Path
from typing import Any

from .cache_construction import CacheConstructionError
from .call_builtin_observable_ir import (
    BuiltinCallObservableIR,
    extract_builtin_call_observable_ir,
)
from .call_frame_component_construction import (
    GenericCallEvidence,
    _all_effects,
    _contracts,
    _dataflow_closed_effects,
    _fields,
    _selected_line_spans,
    _selected_non_python_generic_call_component,
)
from .extractor import (
    ExtractionError,
    analyze_cpython,
    analyze_cpython_source_file,
    extract_from_session,
)
from .installations import BranchFact
from .ir import RuntimeEffect
from .source_effect_ir import (
    ProofCapabilityQuery,
    SourceEffect,
    SourceEffectError,
    SourceEffectIndex,
    SourceEffectRegion,
    SourceEvidenceBinding,
)


CALL_BUILTIN_CONSTRUCTION_SCHEMA_VERSION = 2


@dataclass(frozen=True)
class BuiltinFastRuleEvidence:
    target: str
    semantic_kind: str
    variant_id: str
    source_file: str
    source_line: int
    opcode: int
    family: str
    deopt_target: str
    macro_parts: tuple[str, ...]
    guard_conditions: tuple[str, ...]
    guard_offset_expressions: tuple[tuple[str, ...], ...]
    runtime_effects: tuple[RuntimeEffect, ...]
    fast_inputs: tuple[str, ...]
    fast_outputs: tuple[str, ...]
    trusted_contract: str
    atomic_contract_ids: tuple[str, ...]
    field_kinds: tuple[str, ...]
    installer_source_file: str
    installer_function: str
    installer_line: int
    installation_branch_facts: tuple[BranchFact, ...]
    installation_invariant: str
    producer_consumer_protocol: str
    stability_protocol: str
    execution_protocol: str
    action_binding_capability: str
    route_binding_capability: str
    context_binding_capability: str
    observable_ir: BuiltinCallObservableIR


@dataclass(frozen=True)
class BuiltinFastCallConstructionReport:
    schema_version: int
    cpython_version: str
    commit: str
    rules: tuple[BuiltinFastRuleEvidence, ...]
    generic_call: GenericCallEvidence
    remaining_trusted_contracts: tuple[str, ...]
    source_effect_bindings: tuple[SourceEvidenceBinding, ...]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _branch_facts(effect: SourceEffect) -> tuple[BranchFact, ...]:
    return tuple(
        BranchFact(condition, effect.branch_directions[index] != "false")
        for index, condition in enumerate(effect.branch_conditions)
        if index < len(effect.branch_directions)
    )


def _semantic_kind(
    regions: tuple[SourceEffectRegion, ...],
) -> str | None:
    contracts = frozenset(_contracts(regions))
    fields = frozenset(_fields(regions))
    if (
        "periodic-event-boundary" not in contracts
        or "builtin-cfunction-state" not in fields
        or "method-descriptor-state" in fields
    ):
        return None
    fast = bool(contracts & {
        "builtin-fast-call-boundary",
        "native-fast-call-boundary",
        "native-fast-entrypoint-projection",
    })
    keywords = bool(contracts & {
        "builtin-fast-keywords-call-boundary",
        "native-fast-keywords-call-boundary",
        "native-fast-keywords-entrypoint-projection",
    })
    meth_o = "native-trampoline-call-boundary" in contracts
    if sum((fast, keywords, meth_o)) != 1:
        return None
    if meth_o:
        return "builtin-o"
    return "builtin-fast-keywords" if keywords else "builtin-fast"


def build_builtin_fast_call_construction_report(
    cpython_root: Path,
    *,
    bytecodes_source: Path | None = None,
) -> BuiltinFastCallConstructionReport:
    session = (
        analyze_cpython(cpython_root)
        if bytecodes_source is None
        else analyze_cpython_source_file(cpython_root, bytecodes_source)
    )
    if not (session.cpython_root / "Python" / "bytecodes.c").is_file():
        raise ExtractionError("missing CALL bytecode source")
    index = SourceEffectIndex.build_all(
        session.cpython_root,
        session.analyzer.lexer,
        source_overrides=(
            {}
            if bytecodes_source is None
            else {"Python/bytecodes.c": bytecodes_source}
        ),
    )
    (
        generic,
        generic_regions,
        generic_edges,
        generic_binding,
        generic_selected,
    ) = (
        _selected_non_python_generic_call_component(session, index)
    )
    candidates = []
    for target in session.specialization_names():
        instruction = session.analysis.instructions.get(target)
        if (
            instruction is None
            or getattr(instruction.family, "name", None) != "CALL"
        ):
            continue
        try:
            action, regions, edges = index.action_graph(target, max_call_depth=3)
        except SourceEffectError:
            continue
        kind = _semantic_kind(regions)
        if kind is not None:
            candidates.append((target, kind, action, regions, edges))
    if (
        len(candidates) != 3
        or {item[1] for item in candidates}
        != {"builtin-fast", "builtin-fast-keywords", "builtin-o"}
    ):
        raise CacheConstructionError(
            "builtin C-function semantic action set is incomplete or "
            "ambiguous: "
            + repr(tuple((item[0], item[1]) for item in candidates))
        )

    rows = []
    bindings = [generic_binding]
    for target, kind, action, regions, edges in candidates:
        action_binding = index.query_capability(ProofCapabilityQuery(
            capability="action-effect-profile",
            installed_target=target,
            required_atomic_contracts=(
                "periodic-event-boundary",
                *(
                    ("native-trampoline-call-boundary",)
                    if kind == "builtin-o"
                    else ()
                ),
            ),
            required_field_kinds=("builtin-cfunction-state",),
            forbidden_atomic_contracts=(
                *( 
                    ()
                    if kind == "builtin-o"
                    else ("native-trampoline-call-boundary",)
                ),
                "frame-entry",
            ),
            max_call_depth=3,
            reject_unknown_calls=True,
        ))
        action_binding = replace(
            action_binding,
            capability=f"call-builtin-action:{kind}",
        )
        routes = index.installation_dataflow_routes(target, max_call_depth=4)
        if len(routes) != 1:
            raise CacheConstructionError(
                f"builtin FASTCALL installation route for {target} is "
                + ("missing" if not routes else "ambiguous")
            )
        route = routes[0]
        route_binding = replace(
            route.binding,
            capability=f"call-builtin-install-route:{kind}",
        )
        context_regions = tuple(dict.fromkeys((
            *route.regions, *regions, *generic_regions,
        )))
        context_selected = tuple(dict.fromkeys((
            *_all_effects(route.regions),
            *_all_effects(regions),
            *generic_selected,
        )))
        closed_context = _dataflow_closed_effects(
            context_regions, context_selected
        )
        context_binding = index.bind_regions(
            f"call-builtin-context:{kind}",
            context_regions,
            selected_effects=context_selected,
            selected_source_spans=_selected_line_spans(closed_context),
            path_predicates=generic_binding.path_predicates,
            call_edges=tuple(dict.fromkeys((
                *route.call_edges, *edges, *generic_edges,
            ))),
            reject_unknown_calls=True,
        )
        rule = extract_from_session(session, target)
        consuming = "stackref-array-conversion" in _contracts(regions)
        variant_id = (
            "builtin-o"
            if kind == "builtin-o"
            else (
                "builtin-fastcall-keywords"
                if kind.endswith("keywords")
                else "builtin-fastcall"
            ) + ("-consuming" if consuming else "")
        )
        try:
            observable_ir = extract_builtin_call_observable_ir(
                index=index,
                rule=rule,
                variant_id=variant_id,
                fast_regions=regions,
                generic_regions=generic_regions,
                generic_selected=generic_selected,
                generic_binding=generic_binding,
            )
        except SourceEffectError as exc:
            raise CacheConstructionError(
                f"builtin C-function observable payload for {target} is "
                f"not derivable: {exc}"
            ) from exc
        execution_protocol = (
            "METH_O-trampoline+recursion-leave+periodic-exception"
            if kind == "builtin-o"
            else (
                "optional-self-shift+pyobject-array-conversion+"
                "direct-cfunction+consuming-cleanup+periodic-exception"
                if consuming
                else (
                    "optional-self-shift+fastcall-keywords-helper+cleanup+"
                    "periodic-exception"
                    if kind.endswith("keywords")
                    else "optional-self-shift+fastcall-helper+cleanup+"
                    "periodic-exception"
                )
            )
        )
        rows.append(BuiltinFastRuleEvidence(
            target=target,
            semantic_kind=kind,
            variant_id=variant_id,
            source_file=rule.source.file,
            source_line=rule.source.line,
            opcode=rule.opcode,
            family=rule.family,
            deopt_target=rule.deopt.target,
            macro_parts=tuple(
                getattr(part, "name", "flush") for part in rule.parts
            ),
            guard_conditions=tuple(guard.condition for guard in rule.guards),
            guard_offset_expressions=tuple(
                guard.stack_offset_expressions for guard in rule.guards
            ),
            runtime_effects=rule.runtime_effects,
            fast_inputs=rule.fast_action.inputs,
            fast_outputs=rule.fast_action.outputs,
            trusted_contract=rule.fast_action.trusted_contract,
            atomic_contract_ids=_contracts(regions),
            field_kinds=_fields(regions),
            installer_source_file=route.installer_region.span.source_file,
            installer_function=route.installer_region.provenance_name,
            installer_line=route.install_effect.source_line,
            installation_branch_facts=_branch_facts(route.install_effect),
            installation_invariant=(
                "nonnull-cfunction+nargs-one+METH_O+negative-len-selector"
                if kind == "builtin-o"
                else (
                    "exact-cfunction+METH_FASTCALL-or-METH_KEYWORDS-selector"
                    if kind.endswith("keywords")
                    else "exact-cfunction+METH_FASTCALL-selector"
                )
            ),
            producer_consumer_protocol=(
                "no-semantic-cache+specialize-c-call-route"
            ),
            stability_protocol=(
                "runtime-exact-cfunction+flags-revalidation+arity+"
                "recursion-revalidation"
                if kind == "builtin-o"
                else "runtime-exact-cfunction+flags-revalidation"
            ),
            execution_protocol=execution_protocol,
            action_binding_capability=action_binding.capability,
            route_binding_capability=route_binding.capability,
            context_binding_capability=context_binding.capability,
            observable_ir=observable_ir,
        ))
        bindings.extend((action_binding, route_binding, context_binding))
    return BuiltinFastCallConstructionReport(
        schema_version=CALL_BUILTIN_CONSTRUCTION_SCHEMA_VERSION,
        cpython_version=session.cpython_version,
        commit=session.commit,
        rules=tuple(sorted(rows, key=lambda item: item.semantic_kind)),
        generic_call=generic,
        remaining_trusted_contracts=(
            "periodic-check-preserves-call-outcome",
            "same-native-cfunction-call-payload",
            "generic-recursion-entry-and-restore-observation",
            "generic-function-result-validation-observation",
        ),
        source_effect_bindings=tuple(bindings),
    )
