from __future__ import annotations

"""Semantic construction evidence for exact builtin-class one-arg CALLs."""

from dataclasses import asdict, dataclass, replace
from pathlib import Path
from typing import Any

from .cache_construction import CacheConstructionError
from .call_frame_component_construction import (
    GenericCallEvidence,
    _all_effects,
    _contracts,
    _dataflow_closed_effects,
    _fields,
    _selected_line_spans,
    _selected_non_python_generic_call_component,
)
from .extractor import ExtractionError, analyze_cpython, extract_from_session
from .installations import BranchFact
from .ir import RuntimeEffect
from .call_one_arg_observable_ir import (
    OneArgBuiltinObservableIR,
    extract_one_arg_builtin_observable_ir,
)
from .source_effect_ir import (
    ProofCapabilityQuery,
    SourceEffect,
    SourceEffectError,
    SourceEffectIndex,
    SourceEvidenceBinding,
)


CALL_ONE_ARG_CONSTRUCTION_SCHEMA_VERSION = 3

_OPERATIONS = {
    "exact-type-projection": (
        "builtin-class-type-one", "type-selector", "signal-quiescent-profile",
    ),
    "string-conversion-boundary": (
        "builtin-class-str-one", "str-selector", "periodic-exception",
    ),
    "tuple-conversion-boundary": (
        "builtin-class-tuple-one", "tuple-selector", "periodic-exception",
    ),
}


@dataclass(frozen=True)
class OneArgBuiltinRuleEvidence:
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
    observable_ir: OneArgBuiltinObservableIR


@dataclass(frozen=True)
class OneArgBuiltinClassCallConstructionReport:
    schema_version: int
    cpython_version: str
    commit: str
    rules: tuple[OneArgBuiltinRuleEvidence, ...]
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


def build_one_arg_builtin_class_call_construction_report(
    cpython_root: Path,
) -> OneArgBuiltinClassCallConstructionReport:
    session = analyze_cpython(cpython_root)
    if not (session.cpython_root / "Python" / "bytecodes.c").is_file():
        raise ExtractionError("missing CALL bytecode source")
    index = SourceEffectIndex.build_all(session.cpython_root, session.analyzer.lexer)
    (
        generic,
        generic_regions,
        generic_edges,
        generic_binding,
        generic_selected,
    ) = (
        _selected_non_python_generic_call_component(session, index)
    )
    generic_instruction = session.analysis.instructions.get("CALL")
    if generic_instruction is None:
        raise CacheConstructionError("generic CALL macro is missing")
    generic_macro_parts = tuple(
        getattr(part, "name", "flush")
        for part in generic_instruction.parts
    )
    candidates = []
    for target in session.specialization_names():
        instruction = session.analysis.instructions.get(target)
        if instruction is None or getattr(instruction.family, "name", None) != "CALL":
            continue
        try:
            action, regions, edges = index.action_graph(target, max_call_depth=3)
        except SourceEffectError:
            continue
        contracts = frozenset(_contracts(regions))
        operations = tuple(contract for contract in _OPERATIONS if contract in contracts)
        if len(operations) != 1:
            continue
        if operations[0] == "exact-type-projection" and contracts & {
            "frame-entry",
            "generic-call-boundary",
            "inline-cache-read",
            "periodic-event-boundary",
        }:
            continue
        candidates.append((target, operations[0], action, regions, edges))
    if len(candidates) != 3 or {item[1] for item in candidates} != set(_OPERATIONS):
        raise CacheConstructionError(
            "one-arg builtin semantic action set is incomplete or ambiguous: "
            + repr(tuple((item[0], item[1]) for item in candidates))
        )

    rows = []
    bindings = [generic_binding]
    for target, operation, action, regions, edges in candidates:
        variant, selector, final_protocol = _OPERATIONS[operation]
        required = (operation,)
        if operation != "exact-type-projection":
            required += ("periodic-event-boundary",)
        forbidden = ["frame-entry", "generic-call-boundary"]
        if operation == "exact-type-projection":
            forbidden.extend(("inline-cache-read", "periodic-event-boundary"))
        action_binding = index.query_capability(ProofCapabilityQuery(
            capability="action-effect-profile",
            installed_target=target,
            required_atomic_contracts=required,
            forbidden_atomic_contracts=tuple(forbidden),
            max_call_depth=3,
            reject_unknown_calls=True,
        ))
        action_binding = replace(
            action_binding, capability=f"call-one-arg-action:{variant}"
        )
        routes = index.installation_dataflow_routes(target, max_call_depth=4)
        if len(routes) != 1:
            raise CacheConstructionError(
                f"one-arg builtin installation route for {target} is "
                + ("missing" if not routes else "ambiguous")
            )
        route = routes[0]
        route_binding = replace(
            route.binding, capability=f"call-one-arg-install-route:{variant}"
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
            f"call-one-arg-context:{variant}",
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
        observable_ir = extract_one_arg_builtin_observable_ir(
            root=session.cpython_root,
            index=index,
            rule=rule,
            variant_id=variant,
            semantic_kind=operation,
            installation_branch_facts=_branch_facts(route.install_effect),
            fast_regions=regions,
            generic_selected=generic_selected,
            generic_binding=generic_binding,
            generic_macro_parts=generic_macro_parts,
        )
        rows.append(OneArgBuiltinRuleEvidence(
            target=target,
            semantic_kind=operation,
            variant_id=variant,
            source_file=rule.source.file,
            source_line=rule.source.line,
            opcode=rule.opcode,
            family=rule.family,
            deopt_target=rule.deopt.target,
            macro_parts=tuple(getattr(part, "name", "flush") for part in rule.parts),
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
                "immutable-exact-builtin-class+nargs-one+oparg-one+" + selector
            ),
            producer_consumer_protocol=(
                "no-semantic-cache+specialize-class-call-route"
            ),
            stability_protocol=(
                "runtime-null-self+exact-builtin-identity-revalidation"
            ),
            execution_protocol="one-arg-direct-helper+" + final_protocol,
            action_binding_capability=action_binding.capability,
            route_binding_capability=route_binding.capability,
            context_binding_capability=context_binding.capability,
            observable_ir=observable_ir,
        ))
        bindings.extend((action_binding, route_binding, context_binding))
    return OneArgBuiltinClassCallConstructionReport(
        schema_version=CALL_ONE_ARG_CONSTRUCTION_SCHEMA_VERSION,
        cpython_version=session.cpython_version,
        commit=session.commit,
        rules=tuple(sorted(rows, key=lambda item: item.semantic_kind)),
        generic_call=generic,
        remaining_trusted_contracts=(
            "exact-builtin-one-arg-operation-agrees-with-generic-vectorcall",
        ),
        source_effect_bindings=tuple(bindings),
    )
