from __future__ import annotations

"""Whole-source semantic evidence for direct method-descriptor CALLs.

The four variants are selected from action effects and calling-convention
predicates.  Concrete provider names are retained only as provenance.
"""

from dataclasses import asdict, dataclass, replace
from pathlib import Path
from typing import Any, Mapping

from .cache_construction import CacheConstructionError
from .call_builtin_observable_ir import GuardSelectedNativeCallObservableIR
from .call_method_descriptor_observable_ir import (
    extract_method_descriptor_call_observable_ir,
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


CALL_METHOD_DESCRIPTOR_CONSTRUCTION_SCHEMA_VERSION = 2


@dataclass(frozen=True)
class MethodDescriptorRuleEvidence:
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
    observable_ir: GuardSelectedNativeCallObservableIR


@dataclass(frozen=True)
class MethodDescriptorCallConstructionReport:
    schema_version: int
    cpython_version: str
    commit: str
    rules: tuple[MethodDescriptorRuleEvidence, ...]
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


def _predicate_text(
    regions: tuple[SourceEffectRegion, ...], guard_conditions: tuple[str, ...]
) -> str:
    return " ".join((
        *guard_conditions,
        *(
            value
            for region in regions
            for effect in region.effects
            for value in (
                effect.subject,
                effect.value,
                *effect.branch_conditions,
            )
        ),
    ))


def _semantic_kind(
    regions: tuple[SourceEffectRegion, ...], guard_conditions: tuple[str, ...]
) -> tuple[str, str] | None:
    contracts = frozenset(_contracts(regions))
    fields = frozenset(_fields(regions))
    if (
        "periodic-event-boundary" not in contracts
        or "method-descriptor-state" not in fields
        or "builtin-cfunction-state" in fields
    ):
        return None
    boundaries = {
        "descriptor-fast": {
            "method-descriptor-fast-call-boundary",
            "native-fast-call-boundary",
            "native-fast-entrypoint-projection",
            "method-descriptor-indirect-call-boundary",
        },
        "descriptor-fast-keywords": {
            "method-descriptor-fast-keywords-call-boundary",
            "native-fast-keywords-call-boundary",
            "native-fast-keywords-entrypoint-projection",
            "method-descriptor-indirect-call-boundary",
        },
    }
    fast = tuple(
        (kind, sorted(contracts & choices))
        for kind, choices in boundaries.items()
        if contracts & choices
    )
    # An indirect-call contract can occur in either convention, so the
    # projection/boundary carrying the keywords distinction must be present.
    keyword_markers = boundaries["descriptor-fast-keywords"] - {
        "method-descriptor-indirect-call-boundary"
    }
    plain_markers = boundaries["descriptor-fast"] - {
        "method-descriptor-indirect-call-boundary"
    }
    if contracts & keyword_markers:
        marker = sorted(contracts & keyword_markers)[0]
        return "descriptor-fast-keywords", marker
    if contracts & plain_markers:
        marker = sorted(contracts & plain_markers)[0]
        return "descriptor-fast", marker
    if "native-trampoline-call-boundary" not in contracts:
        return None
    predicate_text = _predicate_text(regions, guard_conditions)
    conventions = tuple(
        kind for marker, kind in (
            ("METH_NOARGS", "descriptor-noargs"),
            ("METH_O", "descriptor-one-arg"),
        )
        if marker in predicate_text
    )
    if len(conventions) != 1:
        return None
    return conventions[0], "native-trampoline-call-boundary"


def _profile(kind: str, consuming: bool) -> tuple[str, str, str]:
    suffix = "-consuming" if consuming else ""
    variant_names = {
        "descriptor-fast": "descriptor-fastcall",
        "descriptor-fast-keywords": "descriptor-fastcall-keywords",
        "descriptor-noargs": "descriptor-noargs",
        "descriptor-one-arg": "descriptor-one-arg",
    }
    variants = {
        ("descriptor-fast", False): (
            "exact-method-descriptor+METH_FASTCALL-selector",
            "fastcall-helper+receiver-shift+cleanup+periodic-exception",
        ),
        ("descriptor-fast-keywords", False): (
            "exact-method-descriptor+METH_FASTCALL-or-METH_KEYWORDS-selector",
            "fastcall-keywords-helper+receiver-shift+cleanup+periodic-exception",
        ),
        ("descriptor-noargs", False): (
            "exact-method-descriptor+METH_NOARGS-selector",
            "recursion-guard+noargs-trampoline+cleanup+periodic-exception",
        ),
        ("descriptor-one-arg", False): (
            "exact-method-descriptor+METH_O-selector",
            "recursion-guard+one-arg-trampoline+cleanup+periodic-exception",
        ),
        ("descriptor-fast", True): (
            "exact-method-descriptor+METH_FASTCALL-selector",
            "pyobject-array+direct-fastcall+consuming-cleanup+periodic-exception",
        ),
        ("descriptor-fast-keywords", True): (
            "exact-method-descriptor+METH_FASTCALL-or-METH_KEYWORDS-selector",
            "pyobject-array+direct-fastcall-keywords+consuming-cleanup+periodic-exception",
        ),
        ("descriptor-noargs", True): (
            "exact-method-descriptor+METH_NOARGS-selector",
            "inline-recursion-guard+noargs-trampoline+consuming-cleanup+periodic-exception",
        ),
        ("descriptor-one-arg", True): (
            "exact-method-descriptor+METH_O-selector",
            "inline-recursion-guard+stackref-one-arg-trampoline+consuming-cleanup+periodic-exception",
        ),
    }
    invariant, execution = variants[(kind, consuming)]
    return variant_names[kind] + suffix, invariant, execution


def build_method_descriptor_call_construction_report(
    cpython_root: Path,
    *,
    bytecodes_source: Path | None = None,
    source_overrides: Mapping[str, Path] | None = None,
) -> MethodDescriptorCallConstructionReport:
    overrides = dict(source_overrides or {})
    if bytecodes_source is not None:
        existing = overrides.get("Python/bytecodes.c")
        if existing is not None and existing != bytecodes_source:
            raise ValueError("conflicting method-descriptor bytecode overrides")
        overrides["Python/bytecodes.c"] = bytecodes_source
    selected_bytecodes = overrides.get("Python/bytecodes.c")
    session = (
        analyze_cpython(cpython_root)
        if selected_bytecodes is None
        else analyze_cpython_source_file(cpython_root, selected_bytecodes)
    )
    if not (session.cpython_root / "Python" / "bytecodes.c").is_file():
        raise ExtractionError("missing CALL bytecode source")
    index = SourceEffectIndex.build_all(
        session.cpython_root,
        session.analyzer.lexer,
        source_overrides=overrides,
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
        if instruction is None or getattr(instruction.family, "name", None) != "CALL":
            continue
        try:
            action, regions, edges = index.action_graph(target, max_call_depth=3)
        except SourceEffectError:
            continue
        rule = extract_from_session(session, target)
        guard_conditions = tuple(guard.condition for guard in rule.guards)
        classified = _semantic_kind(regions, guard_conditions)
        if classified is not None:
            candidates.append((target, *classified, action, regions, edges, rule))
    expected = {
        "descriptor-fast", "descriptor-fast-keywords",
        "descriptor-noargs", "descriptor-one-arg",
    }
    if len(candidates) != 4 or {item[1] for item in candidates} != expected:
        raise CacheConstructionError(
            "method-descriptor semantic action set is incomplete or ambiguous: "
            + repr(tuple((item[0], item[1]) for item in candidates))
        )

    rows = []
    bindings = [generic_binding]
    for target, kind, boundary, action, regions, edges, rule in candidates:
        try:
            action_binding = index.query_capability(ProofCapabilityQuery(
                capability="action-effect-profile",
                installed_target=target,
                required_atomic_contracts=("periodic-event-boundary", boundary),
                required_field_kinds=("method-descriptor-state",),
                forbidden_atomic_contracts=("frame-entry",),
                max_call_depth=3,
                reject_unknown_calls=True,
            ))
        except SourceEffectError as error:
            unknown = tuple(sorted({
                effect.subject
                for region in regions
                for effect in region.unknown_calls
            }))
            raise CacheConstructionError(
                f"method-descriptor action binding failed for {target} "
                f"({kind}); unresolved effects: {unknown}"
            ) from error
        action_binding = replace(
            action_binding, capability=f"call-method-descriptor-action:{kind}"
        )
        routes = index.installation_dataflow_routes(target, max_call_depth=4)
        if len(routes) != 1:
            raise CacheConstructionError(
                f"method-descriptor installation route for {target} is "
                + ("missing" if not routes else "ambiguous")
            )
        route = routes[0]
        route_binding = replace(
            route.binding,
            capability=f"call-method-descriptor-install-route:{kind}",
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
            f"call-method-descriptor-context:{kind}",
            context_regions,
            selected_effects=context_selected,
            selected_source_spans=_selected_line_spans(closed_context),
            path_predicates=generic_binding.path_predicates,
            call_edges=tuple(dict.fromkeys((
                *route.call_edges, *edges, *generic_edges,
            ))),
            reject_unknown_calls=True,
        )
        consuming = rule.fast_action.outputs == ("res",)
        variant, invariant, execution = _profile(kind, consuming)
        try:
            observable_ir = extract_method_descriptor_call_observable_ir(
                index=index,
                rule=rule,
                variant_id=variant,
                fast_regions=regions,
                generic_regions=generic_regions,
                generic_selected=generic_selected,
                generic_binding=generic_binding,
            )
        except SourceEffectError as error:
            raise CacheConstructionError(
                f"method-descriptor observable payload for {target} is "
                f"not derivable: {error}"
            ) from error
        rows.append(MethodDescriptorRuleEvidence(
            target=target,
            semantic_kind=kind,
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
            installation_invariant=invariant,
            producer_consumer_protocol=(
                "no-semantic-cache+specialize-method-descriptor-route"
            ),
            stability_protocol=(
                "runtime-exact-descriptor+flags+receiver-revalidation"
            ),
            execution_protocol=execution,
            action_binding_capability=action_binding.capability,
            route_binding_capability=route_binding.capability,
            context_binding_capability=context_binding.capability,
            observable_ir=observable_ir,
        ))
        bindings.extend((action_binding, route_binding, context_binding))
    return MethodDescriptorCallConstructionReport(
        schema_version=CALL_METHOD_DESCRIPTOR_CONSTRUCTION_SCHEMA_VERSION,
        cpython_version=session.cpython_version,
        commit=session.commit,
        rules=tuple(sorted(rows, key=lambda item: item.semantic_kind)),
        generic_call=generic,
        remaining_trusted_contracts=(
            "periodic-check-preserves-method-descriptor-call-outcome",
            "same-native-method-descriptor-call-payload",
            "generic-method-descriptor-validation-observation",
            "generic-recursion-entry-and-restore-observation",
            "generic-function-result-validation-observation",
        ),
        source_effect_bindings=tuple(bindings),
    )
