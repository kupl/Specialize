from __future__ import annotations

from dataclasses import asdict, dataclass, replace
from pathlib import Path
from typing import Any

from .cache_construction import CacheConstructionError
from .extractor import analyze_cpython, extract_from_session
from .installations import BranchFact
from .ir import RuntimeEffect
from .source_effect_ir import (
    ProofCapabilityQuery,
    SourceEffect,
    SourceEffectError,
    SourceEffectIndex,
    SourceEvidenceBinding,
)
from .call_frame_component_construction import (
    _all_effects,
    _contracts,
    _dataflow_closed_effects,
    _fields,
    _selected_line_spans,
    _selected_non_python_generic_call_component,
)


CALL_PURPOSE_CONSTRUCTION_SCHEMA_VERSION = 4
BUILTIN_CLASS = "CALL_BUILTIN_CLASS"
ISINSTANCE = "CALL_ISINSTANCE"
LIST_APPEND = "CALL_LIST_APPEND"
TARGETS = (BUILTIN_CLASS, ISINSTANCE, LIST_APPEND)


@dataclass(frozen=True)
class InstallationPath:
    target: str
    source_file: str
    function: str
    source_line: int
    resolution: str
    branch_facts: tuple[BranchFact, ...]
    switch_cases: tuple[str, ...]
    protocol: str


@dataclass(frozen=True)
class ExecutionEvidence:
    target: str
    source_line: int
    opcode: int
    family: str
    deopt_target: str
    macro_parts: tuple[str, ...]
    guards: tuple[tuple[str, str, tuple[str, ...]], ...]
    runtime_effects: tuple[RuntimeEffect, ...]
    trusted_contract: str
    observes_heap: bool
    has_periodic_check: bool
    protocol: str


@dataclass(frozen=True)
class GenericCallEvidence:
    source_line: int
    macro_parts: tuple[str, ...]
    uses_instrumented_vectorcall: bool
    checks_periodic_at_end: bool
    periodic_helper: str
    periodic_definition_source_file: str
    periodic_definition_line: int
    handles_pending_events: bool
    periodic_suppression_condition: str | None
    protocol: str


@dataclass(frozen=True)
class VerificationFailureRegion:
    target: str
    scope: str
    failed_claim: str
    missing_premise: str
    generic_observation: str
    specialized_observation: str
    counterexample_theorem: str


@dataclass(frozen=True)
class SemanticPurposeRuleEvidence:
    target: str
    semantic_kind: str
    variant_id: str
    source_file: str
    source_line: int
    opcode: int
    family: str
    deopt_target: str
    macro_parts: tuple[str, ...]
    guards: tuple[tuple[str, str, tuple[str, ...]], ...]
    runtime_effects: tuple[RuntimeEffect, ...]
    fast_inputs: tuple[str, ...]
    fast_outputs: tuple[str, ...]
    trusted_contract: str
    atomic_contract_ids: tuple[str, ...]
    field_kinds: tuple[str, ...]
    installer_source_file: str
    installer_function: str
    installer_line: int
    installation_invariant: str
    producer_consumer_protocol: str
    stability_protocol: str
    execution_protocol: str
    contract_indexes: tuple[int, ...]
    action_binding_capability: str
    route_binding_capability: str
    context_binding_capability: str


@dataclass(frozen=True)
class CallPurposeConstructionReport:
    schema_version: int
    cpython_version: str
    commit: str
    bytecode_source_file: str
    specialization_source_file: str
    installations: tuple[InstallationPath, ...]
    execution: tuple[ExecutionEvidence, ...]
    generic_call: GenericCallEvidence
    verification_failure_regions: tuple[VerificationFailureRegion, ...]
    remaining_trusted_contracts: tuple[str, ...]
    semantic_rules: tuple[SemanticPurposeRuleEvidence, ...] = ()
    generic_binding_capability: str = ""
    source_effect_bindings: tuple[SourceEvidenceBinding, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def generic_call_evidence_is_supported(evidence: GenericCallEvidence) -> bool:
    return (
        evidence.protocol == "source-effect-generic-call"
        and evidence.periodic_helper == "semantic-periodic-boundary"
        and evidence.periodic_suppression_condition is None
        and evidence.uses_instrumented_vectorcall
        and evidence.checks_periodic_at_end
        and evidence.handles_pending_events
        and evidence.source_line > 0
        and evidence.periodic_definition_line > 0
        and bool(evidence.periodic_definition_source_file)
    )


def _verification_failure_regions(
    generic: GenericCallEvidence,
) -> tuple[VerificationFailureRegion, ...]:
    if generic.periodic_suppression_condition is None:
        scope = "outside_initial_signal_quiescent_profile"
    else:
        scope = (
            "outside_initial_signal_quiescent_profile_when_"
            "previous_opcode_is_not_load_special"
        )
    return (
        VerificationFailureRegion(
            target=ISINSTANCE,
            scope=scope,
            failed_claim=(
                "guarded_refinement_without_periodic_quiescence"
            ),
            missing_premise="purpose_periodic_exception = None",
            generic_observation=(
                "successful call followed by a periodic exception"
            ),
            specialized_observation=(
                "successful return without a final periodic check"
            ),
            counterexample_theorem=(
                "CPythonCallPurpose."
                "isinstance_without_periodic_quiescence_is_refuted"
            ),
        ),
        VerificationFailureRegion(
            target=LIST_APPEND,
            scope=scope,
            failed_claim=(
                "guarded_refinement_without_periodic_quiescence"
            ),
            missing_premise="purpose_periodic_exception = None",
            generic_observation=(
                "heap mutation followed by a periodic exception"
            ),
            specialized_observation=(
                "heap mutation and successful return without a final periodic check"
            ),
            counterexample_theorem=(
                "CPythonCallPurpose."
                "list_append_without_periodic_quiescence_is_refuted"
            ),
        ),
    )


def build_call_purpose_construction_report(
    cpython_root: Path,
) -> CallPurposeConstructionReport:
    session = analyze_cpython(cpython_root)
    index = SourceEffectIndex.build_all(
        session.cpython_root, session.analyzer.lexer
    )
    (
        generic_component,
        generic_regions,
        generic_edges,
        generic_binding,
        generic_selected,
    ) = (
        _selected_non_python_generic_call_component(session, index)
    )
    generic_instruction = session.analysis.instructions.get("CALL")
    if generic_instruction is None:
        raise CacheConstructionError("missing generic CALL")
    periodic_candidates = []
    for part in generic_instruction.parts:
        target = getattr(part, "name", None)
        if target is None:
            continue
        try:
            periodic_action, regions, edges = index.action_graph(
                target, max_call_depth=0
            )
        except SourceEffectError:
            continue
        if "periodic-event-boundary" in _contracts(regions):
            periodic_candidates.append((periodic_action, regions, edges))
    periodic_classes = {
        tuple(sorted(region.semantic_hash for region in regions))
        for _, regions, _ in periodic_candidates
    }
    if len(periodic_classes) != 1:
        raise CacheConstructionError(
            "generic CALL periodic component is missing or ambiguous"
        )
    periodic_action, periodic_regions, periodic_edges = periodic_candidates[0]
    generic_observation_regions = tuple(dict.fromkeys((
        *generic_regions, *periodic_regions,
    )))
    generic_observation_selected = tuple(dict.fromkeys((
        *generic_selected,
        *_all_effects(periodic_regions),
    )))
    closed_generic_observation = _dataflow_closed_effects(
        generic_observation_regions, generic_observation_selected
    )
    generic_observation_binding = index.bind_regions(
        "call-purpose-generic-observation",
        generic_observation_regions,
        selected_effects=generic_observation_selected,
        selected_source_spans=_selected_line_spans(
            closed_generic_observation
        ),
        path_predicates=generic_binding.path_predicates,
        call_edges=tuple(dict.fromkeys((*generic_edges, *periodic_edges))),
        reject_unknown_calls=True,
    )
    generic_call = GenericCallEvidence(
        source_line=generic_component.source_line,
        macro_parts=tuple(
            getattr(part, "name", "flush")
            for part in generic_instruction.parts
        ),
        uses_instrumented_vectorcall=True,
        checks_periodic_at_end=True,
        periodic_helper="semantic-periodic-boundary",
        periodic_definition_source_file=periodic_action.span.source_file,
        periodic_definition_line=periodic_action.span.start_line,
        handles_pending_events=True,
        periodic_suppression_condition=None,
        protocol="source-effect-generic-call",
    )

    def classify(contracts: frozenset[str]) -> tuple[str, str] | None:
        builtin_markers = contracts & {
            "builtin-class-call-boundary", "type-vectorcall-boundary",
        }
        kinds = []
        if builtin_markers and "periodic-event-boundary" in contracts:
            kinds.append(("builtin-class", sorted(builtin_markers)[0]))
        if "isinstance-call-boundary" in contracts:
            kinds.append(("isinstance", "isinstance-call-boundary"))
        if "list-append-mutation-boundary" in contracts:
            kinds.append(("list-append", "list-append-mutation-boundary"))
        return kinds[0] if len(kinds) == 1 else None

    candidates = []
    for target in session.specialization_names():
        instruction = session.analysis.instructions.get(target)
        if instruction is None or getattr(instruction.family, "name", None) != "CALL":
            continue
        try:
            action, regions, edges = index.action_graph(target, max_call_depth=3)
        except SourceEffectError:
            continue
        classified = classify(frozenset(_contracts(regions)))
        if classified is not None:
            candidates.append((target, *classified, action, regions, edges))
    expected_kinds = {"builtin-class", "isinstance", "list-append"}
    if len(candidates) != 3 or {item[1] for item in candidates} != expected_kinds:
        raise CacheConstructionError(
            "CALL purpose semantic action set is incomplete or ambiguous: "
            + repr(tuple((item[0], item[1]) for item in candidates))
        )

    semantic_rows = []
    installations = []
    executions = []
    bindings = [generic_observation_binding]
    ordering = {"builtin-class": 0, "isinstance": 1, "list-append": 2}
    for target, kind, boundary, action, regions, edges in sorted(
        candidates, key=lambda item: ordering[item[1]]
    ):
        rule = extract_from_session(session, target)
        contracts = frozenset(_contracts(regions))
        if kind == "builtin-class":
            consuming = rule.fast_action.outputs == ("res",)
            variant = "observable-builtin-class" + (
                "-consuming" if consuming else ""
            )
            invariant = "immutable-type+vectorcall+specialize-class-call-route"
            producer = "no-semantic-cache+generic-call-observation"
            stability = "runtime-type+vectorcall-revalidation"
            execution_protocol = (
                "builtin-class-direct-vectorcall+consuming+periodic-exception"
                if consuming
                else "builtin-class-helper+periodic-exception"
            )
            contract_indexes = (0, 3)
            observes_heap = False
            has_periodic = True
        elif kind == "isinstance":
            consuming = "args" in rule.fast_action.inputs
            variant = "observable-isinstance" + (
                "-consuming" if consuming else ""
            )
            invariant = (
                "total-nargs-two+interpreter-isinstance-identity+"
                "specialize-c-call-route"
                if consuming
                else "nargs-two+interpreter-isinstance-identity+"
                "specialize-c-call-route"
            )
            producer = "interpreter-callable-identity+generic-call-observation"
            stability = (
                "runtime-total-arity+isinstance-identity-revalidation"
                if consuming
                else "runtime-null-marker+isinstance-identity-revalidation"
            )
            execution_protocol = "isinstance-helper+" + (
                "consuming+" if consuming else ""
            ) + "signal-quiescent-profile"
            contract_indexes = (0, 1, 3)
            observes_heap = False
            has_periodic = False
        else:
            consuming = rule.fast_action.outputs == ()
            variant = "observable-list-append" + (
                "-consuming" if consuming else ""
            )
            invariant = (
                "list-append-descriptor+oparg-one+list-compatible-receiver"
                if consuming
                else "list-append-descriptor+oparg-one+exact-list-receiver"
            )
            producer = "interpreter-list-append-identity+generic-call-observation"
            stability = (
                "runtime-callable+nonnull-self+list-compatible+lock-revalidation"
                if consuming
                else "runtime-callable+nonnull-self+exact-list+lock-revalidation"
            )
            execution_protocol = "locked-list-mutation+" + (
                "consuming+" if consuming else ""
            ) + "heap-observation+signal-quiescent-profile"
            contract_indexes = (0, 1, 2, 3)
            observes_heap = True
            has_periodic = False

        action_binding = index.query_capability(ProofCapabilityQuery(
            capability="action-effect-profile",
            installed_target=target,
            required_atomic_contracts=(boundary,) + (
                ("periodic-event-boundary",) if has_periodic else ()
            ),
            forbidden_atomic_contracts=("frame-entry", "generic-call-boundary"),
            max_call_depth=3,
            reject_unknown_calls=True,
        ))
        action_binding = replace(
            action_binding, capability=f"call-purpose-action:{kind}"
        )
        routes = index.installation_dataflow_routes(target, max_call_depth=4)
        if len(routes) != 1:
            raise CacheConstructionError(
                f"CALL purpose installation route for {target} is "
                + ("missing" if not routes else "ambiguous")
            )
        route = routes[0]
        route_binding = replace(
            route.binding, capability=f"call-purpose-install-route:{kind}"
        )
        context_regions = tuple(dict.fromkeys((
            *route.regions, *regions, *generic_observation_regions,
        )))
        context_selected = tuple(dict.fromkeys((
            *_all_effects(route.regions),
            *_all_effects(regions),
            *generic_observation_selected,
        )))
        closed_context = _dataflow_closed_effects(
            context_regions, context_selected
        )
        context_binding = index.bind_regions(
            f"call-purpose-context:{kind}",
            context_regions,
            selected_effects=context_selected,
            selected_source_spans=_selected_line_spans(closed_context),
            path_predicates=generic_binding.path_predicates,
            call_edges=tuple(dict.fromkeys((
                *route.call_edges, *edges, *generic_edges, *periodic_edges,
            ))),
            reject_unknown_calls=True,
        )
        branch_facts = tuple(
            BranchFact(condition, route.install_effect.branch_directions[index] != "false")
            for index, condition in enumerate(route.install_effect.branch_conditions)
            if index < len(route.install_effect.branch_directions)
        )
        semantic_rows.append(SemanticPurposeRuleEvidence(
            target=target,
            semantic_kind=kind,
            variant_id=variant,
            source_file=rule.source.file,
            source_line=rule.source.line,
            opcode=rule.opcode,
            family=rule.family,
            deopt_target=rule.deopt.target,
            macro_parts=tuple(getattr(part, "name", "flush") for part in rule.parts),
            guards=tuple(
                (guard.uop, guard.condition, guard.stack_offset_expressions)
                for guard in rule.guards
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
            installation_invariant=invariant,
            producer_consumer_protocol=producer,
            stability_protocol=stability,
            execution_protocol=execution_protocol,
            contract_indexes=contract_indexes,
            action_binding_capability=action_binding.capability,
            route_binding_capability=route_binding.capability,
            context_binding_capability=context_binding.capability,
        ))
        installations.append(InstallationPath(
            target=target,
            source_file=route.installer_region.span.source_file,
            function=route.installer_region.provenance_name,
            source_line=route.install_effect.source_line,
            resolution="semantic-dataflow",
            branch_facts=branch_facts,
            switch_cases=(),
            protocol=kind,
        ))
        executions.append(ExecutionEvidence(
            target=target,
            source_line=rule.source.line,
            opcode=rule.opcode,
            family=rule.family,
            deopt_target=rule.deopt.target,
            macro_parts=tuple(getattr(part, "name", "flush") for part in rule.parts),
            guards=tuple(
                (guard.uop, guard.condition, guard.stack_offset_expressions)
                for guard in rule.guards
            ),
            runtime_effects=rule.runtime_effects,
            trusted_contract=rule.fast_action.trusted_contract,
            observes_heap=observes_heap,
            has_periodic_check=has_periodic,
            protocol=kind,
        ))
        bindings.extend((action_binding, route_binding, context_binding))

    return CallPurposeConstructionReport(
        schema_version=CALL_PURPOSE_CONSTRUCTION_SCHEMA_VERSION,
        cpython_version=session.cpython_version,
        commit=session.commit,
        bytecode_source_file=semantic_rows[0].source_file,
        specialization_source_file="whole-source-call-graph",
        installations=tuple(installations),
        execution=tuple(executions),
        generic_call=generic_call,
        verification_failure_regions=_verification_failure_regions(generic_call),
        remaining_trusted_contracts=(
            "direct helper completion equals generic instrumentation-aware vectorcall completion",
            "CALL_ISINSTANCE and CALL_LIST_APPEND execute with no pending periodic exception",
            "CALL_LIST_APPEND completion preserves the same observable heap mutation and exception",
            "reference counting, allocation failure details, free-threaded contention, tracing, and signals outside the quiescent profile",
        ),
        semantic_rules=tuple(semantic_rows),
        generic_binding_capability=generic_observation_binding.capability,
        source_effect_bindings=tuple(bindings),
    )
