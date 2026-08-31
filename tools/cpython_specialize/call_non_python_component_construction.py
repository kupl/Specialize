from __future__ import annotations

"""Whole-source semantic construction evidence for generic non-Python CALL."""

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
from .source_effect_ir import (
    ProofCapabilityQuery,
    SourceEffect,
    SourceEffectError,
    SourceEffectIndex,
    SourceEffectRegion,
    SourceEvidenceBinding,
)


CALL_NON_PYTHON_CONSTRUCTION_SCHEMA_VERSION = 2


@dataclass(frozen=True)
class NonPythonRouteEvidence:
    source_file: str
    function: str
    source_line: int
    branch_facts: tuple[BranchFact, ...]
    binding_capability: str


@dataclass(frozen=True)
class NonPythonActionEvidence:
    target: str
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
    installation_invariant: str
    producer_consumer_protocol: str
    stability_protocol: str
    execution_protocol: str
    action_binding_capability: str
    context_binding_capability: str


@dataclass(frozen=True)
class NonPythonGeneralCallConstructionReport:
    schema_version: int
    cpython_version: str
    commit: str
    action: NonPythonActionEvidence
    routes: tuple[NonPythonRouteEvidence, ...]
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


def _is_non_python_action(
    regions: tuple[SourceEffectRegion, ...],
) -> bool:
    contracts = frozenset(_contracts(regions))
    return (
        "generic-call-boundary" in contracts
        and "periodic-event-boundary" in contracts
        and "frame-entry" not in contracts
        and "inline-cache-read" not in contracts
    )


def build_non_python_general_call_construction_report(
    cpython_root: Path,
) -> NonPythonGeneralCallConstructionReport:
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
        if _is_non_python_action(regions):
            candidates.append((target, action, regions, edges))
    if len(candidates) != 1:
        raise CacheConstructionError(
            "non-Python CALL action is missing or ambiguous: "
            f"{len(candidates)} candidates"
        )
    target, action_region, action_regions, action_edges = candidates[0]
    action_contracts = frozenset(_contracts(action_regions))
    consuming = {
        "stackref-array-conversion",
        "stackref-array-cleanup",
        "stackref-ownership",
    } <= action_contracts
    retained = not consuming
    if retained:
        variant_id = "general-vectorcall"
        execution_protocol = (
            "raw-vectorcall-steal+argument-shift+periodic-exception"
        )
        direct_contract = (
            "generic-vectorcall-steal-agrees-with-generic-call"
        )
        periodic_contract = "periodic-at-end-preserves-call-outcome"
    else:
        variant_id = "general-vectorcall-consuming"
        execution_protocol = (
            "pyobject-vectorcall+stackref-conversion+consuming-cleanup+"
            "periodic-exception"
        )
        direct_contract = (
            "consuming-pyobject-vectorcall-agrees-with-generic-call"
        )
        periodic_contract = "consuming-periodic-check-preserves-call-outcome"

    action_binding = index.query_capability(ProofCapabilityQuery(
        capability="action-effect-profile",
        installed_target=target,
        required_atomic_contracts=(
            "generic-call-boundary", "periodic-event-boundary",
        ),
        forbidden_atomic_contracts=("frame-entry", "inline-cache-read"),
        max_call_depth=3,
        reject_unknown_calls=True,
    ))
    action_binding = replace(
        action_binding,
        capability="call-non-python-action",
    )

    routes = index.installation_dataflow_routes(target, max_call_depth=4)
    if len(routes) != 4:
        raise CacheConstructionError(
            "non-Python CALL fallback route set changed: "
            f"{len(routes)} semantic routes"
        )
    route_rows = []
    route_bindings = []
    for ordinal, route in enumerate(sorted(
        routes,
        key=lambda item: (
            item.binding.source_effect_semantic_hash,
            item.binding.interprocedural_binding_hash,
            item.installer_region.span.source_file,
            item.install_effect.source_line,
        ),
    )):
        capability = f"call-non-python-install-route:{ordinal}"
        binding = replace(route.binding, capability=capability)
        route_bindings.append(binding)
        route_rows.append(NonPythonRouteEvidence(
            source_file=route.installer_region.span.source_file,
            function=route.installer_region.provenance_name,
            source_line=route.install_effect.source_line,
            branch_facts=_branch_facts(route.install_effect),
            binding_capability=capability,
        ))

    context_regions = tuple(dict.fromkeys((
        *(region for route in routes for region in route.regions),
        *action_regions,
        *generic_regions,
    )))
    context_edges = tuple(dict.fromkeys((
        *(edge for route in routes for edge in route.call_edges),
        *action_edges,
        *generic_edges,
    )))
    context_selected = tuple(dict.fromkeys((
        *(
            pair
            for route in routes
            for pair in _all_effects(route.regions)
        ),
        *_all_effects(action_regions),
        *generic_selected,
    )))
    closed_context = _dataflow_closed_effects(
        context_regions, context_selected
    )
    context_binding = index.bind_regions(
        "call-non-python-context",
        context_regions,
        selected_effects=context_selected,
        selected_source_spans=_selected_line_spans(closed_context),
        path_predicates=generic_binding.path_predicates,
        call_edges=context_edges,
        reject_unknown_calls=True,
    )
    rule = extract_from_session(session, target)
    return NonPythonGeneralCallConstructionReport(
        schema_version=CALL_NON_PYTHON_CONSTRUCTION_SCHEMA_VERSION,
        cpython_version=session.cpython_version,
        commit=session.commit,
        action=NonPythonActionEvidence(
            target=target,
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
            atomic_contract_ids=_contracts(action_regions),
            field_kinds=_fields(action_regions),
            installation_invariant=(
                "non-python-callable-fallback-after-specialized-selector-exclusions"
            ),
            producer_consumer_protocol=(
                "no-semantic-cache+direct-installation-route"
            ),
            stability_protocol=(
                "python-function+bound-method-exclusion-guards"
            ),
            execution_protocol=execution_protocol,
            action_binding_capability=action_binding.capability,
            context_binding_capability=context_binding.capability,
        ),
        routes=tuple(route_rows),
        generic_call=generic,
        remaining_trusted_contracts=(direct_contract, periodic_contract),
        source_effect_bindings=(
            generic_binding,
            action_binding,
            *route_bindings,
            context_binding,
        ),
    )
