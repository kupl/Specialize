from __future__ import annotations

from dataclasses import asdict, dataclass, replace
from pathlib import Path

from .cache_construction import CacheConstructionError
from .extractor import analyze_cpython, extract_from_session
from .final_rules_construction import RuleEvidence
from .source_effect_ir import (
    ProofCapabilityQuery,
    SourceEffectError,
    SourceEffectIndex,
    SourceEvidenceBinding,
)
from .call_frame_component_construction import _all_effects, _contracts, _fields


CALL_ALLOC_INIT_CONSTRUCTION_SCHEMA_VERSION = 2
TARGET = "CALL_ALLOC_AND_ENTER_INIT"


@dataclass(frozen=True)
class CallAllocInitConstructionReport:
    schema_version: int
    cpython_version: str
    commit: str
    protocol: str
    call_alloc_init: RuleEvidence
    call_installation_source_file: str
    call_installation_function: str
    call_installation_line: int
    call_installer_fragments: tuple[str, ...]
    type_cache_fragments: tuple[str, ...]
    init_cleanup_fragments: tuple[str, ...]
    remaining_trusted_contracts: tuple[str, ...]
    variant_id: str = ""
    action_atomic_contracts: tuple[str, ...] = ()
    action_field_kinds: tuple[str, ...] = ()
    action_binding_capability: str = ""
    route_binding_capability: str = ""
    frame_binding_capability: str = ""
    cache_binding_capability: str = ""
    cleanup_binding_capability: str = ""
    context_binding_capability: str = ""
    source_effect_bindings: tuple[SourceEvidenceBinding, ...] = ()

    def to_dict(self):
        return asdict(self)


def build_call_alloc_init_construction_report(
    cpython_root: Path,
) -> CallAllocInitConstructionReport:
    """Discover cached allocation/init frame entry from whole-source effects."""

    session = analyze_cpython(cpython_root)
    index = SourceEffectIndex.build_all(session.cpython_root, session.analyzer.lexer)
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
        fields = frozenset(_fields(regions))
        if {
            "frame-entry", "object-allocation-boundary", "atomic-load",
        } <= contracts and {
            "cache-version", "type-init-cache", "recursion-counter",
        } <= fields:
            candidates.append((target, action, regions, edges))
    if len(candidates) != 1:
        raise CacheConstructionError(
            "alloc-init semantic action is missing or ambiguous: "
            + repr(tuple(item[0] for item in candidates))
        )
    target, action, action_regions, action_edges = candidates[0]
    call = extract_from_session(session, target)
    has_recursion_guard = any(
        effect.field_kind == "recursion-counter"
        and effect.atomic_contract_id == "guard-control-exit"
        for region in action_regions for effect in region.effects
    )
    protocol = (
        "retained-split-guards" if has_recursion_guard
        else "consuming-inline-guards"
    )
    variant_id = (
        "cached-init-frame-entry" if has_recursion_guard
        else "cached-init-frame-entry-consuming"
    )
    action_binding = index.query_capability(ProofCapabilityQuery(
        capability="action-effect-profile",
        installed_target=target,
        required_atomic_contracts=(
            "frame-entry", "object-allocation-boundary", "atomic-load",
        ),
        required_field_kinds=(
            "cache-version", "type-init-cache", "recursion-counter",
        ),
        forbidden_atomic_contracts=("generic-call-boundary",),
        max_call_depth=3,
        reject_unknown_calls=True,
    ))
    action_binding = replace(
        action_binding, capability="call-alloc-init-action"
    )
    frame_binding = index.query_capability(ProofCapabilityQuery(
        capability="frame-entry-safety",
        installed_target=target,
        max_call_depth=3,
        reject_unknown_calls=True,
    ))
    frame_binding = replace(
        frame_binding, capability="call-alloc-init-frame-entry-safety"
    )
    routes = index.installation_dataflow_routes(target, max_call_depth=4)
    if len(routes) != 1:
        raise CacheConstructionError(
            "alloc-init installation route is missing or ambiguous"
        )
    route = routes[0]
    route_binding = replace(
        route.binding, capability="call-alloc-init-install-route"
    )

    route_writes = tuple(
        (region, effect)
        for region in route.regions for effect in region.effects
        if (
            effect.kind == "write"
            or effect.atomic_contract_id == "atomic-store"
        )
        and effect.field_kind in {"cache-version", "type-init-cache"}
    )
    type_init_writers = tuple(
        (region, effect)
        for region in index.regions for effect in region.effects
        if effect.field_kind == "type-init-cache"
        and (
            effect.atomic_contract_id == "atomic-store"
            or (
                effect.kind == "write"
                and "_spec_cache" in effect.subject
                and "init" in effect.subject
            )
        )
    )
    writer_classes = {region.semantic_hash for region, _ in type_init_writers}
    if len(writer_classes) != 1:
        raise CacheConstructionError(
            "type-init cache producer is missing or ambiguous"
        )
    writer_hash = next(iter(writer_classes))
    connected_writer_regions = tuple(dict.fromkeys(
        region for region, _ in type_init_writers
        if region.semantic_hash == writer_hash
    ))
    route_hashes = {region.semantic_hash for region in route.regions}
    producer_edges = tuple(
        edge for edge in index.call_graph_edges
        if edge.caller_semantic_hash in route_hashes
        and edge.callee_semantic_hash == writer_hash
    )
    if not producer_edges:
        raise CacheConstructionError(
            "type-init cache producer is not reachable from the install route: "
            f"route={tuple(region.provenance_name for region in route.regions)!r}; "
            f"writers={tuple(region.provenance_name for region in connected_writer_regions)!r}; "
            f"calls={tuple((region.provenance_name, effect.subject) for region in route.regions for effect in region.effects if effect.kind in {'call', 'compose'})!r}"
        )
    producer_writes = tuple(dict.fromkeys((
        *route_writes,
        *(item for item in type_init_writers if item[0] in connected_writer_regions),
    )))
    consumer_reads = tuple(
        (region, effect)
        for region in action_regions for effect in region.effects
        if (
            effect.kind == "read"
            or effect.atomic_contract_id == "atomic-load"
        )
        and effect.field_kind in {"cache-version", "type-init-cache"}
    )
    if (
        {effect.field_kind for _, effect in producer_writes}
        != {"cache-version", "type-init-cache"}
        or {effect.field_kind for _, effect in consumer_reads}
        != {"cache-version", "type-init-cache"}
    ):
        raise CacheConstructionError(
            "alloc-init cache producer/consumer evidence is incomplete: "
            f"writes={tuple((effect.field_kind, effect.subject, effect.value) for _, effect in producer_writes)!r}; "
            f"reads={tuple((effect.field_kind, effect.subject) for _, effect in consumer_reads)!r}"
        )
    cache_regions = tuple(dict.fromkeys((
        *route.regions, *connected_writer_regions, *action_regions,
    )))
    cache_binding = index.bind_regions(
        "call-alloc-init-cache-producer-consumer",
        cache_regions,
        selected_effects=(
            *producer_writes, *consumer_reads,
            (route.installer_region, route.install_effect),
        ),
        call_edges=tuple(dict.fromkeys((
            *route.call_edges, *producer_edges, *action_edges,
        ))),
        reject_unknown_calls=True,
    )

    cleanup_action, cleanup_regions, cleanup_edges = index.action_graph(
        "EXIT_INIT_CHECK", max_call_depth=2
    )
    cleanup_contracts = frozenset(_contracts(cleanup_regions))
    if not {"exception-boundary", "exact-type-projection"} <= cleanup_contracts:
        raise CacheConstructionError("alloc-init cleanup action is incomplete")
    cleanup_binding = index.bind_regions(
        "call-alloc-init-cleanup",
        cleanup_regions,
        selected_effects=_all_effects(cleanup_regions),
        call_edges=cleanup_edges,
        reject_unknown_calls=True,
    )
    context_regions = tuple(dict.fromkeys((
        *route.regions, *connected_writer_regions,
        *action_regions, *cleanup_regions,
    )))
    context_binding = index.bind_regions(
        "call-alloc-init-context",
        context_regions,
        selected_effects=_all_effects(context_regions),
        call_edges=tuple(dict.fromkeys((
            *route.call_edges, *producer_edges, *action_edges, *cleanup_edges,
        ))),
        reject_unknown_calls=True,
    )
    call_evidence = RuleEvidence(
        target=call.name,
        source_file=call.source.file,
        source_line=call.source.line,
        opcode=call.opcode,
        family=call.family,
        deopt_target=call.deopt.target,
        macro_parts=tuple(getattr(part, "name", "flush") for part in call.parts),
        guards=tuple(guard.condition for guard in call.guards),
        effects=tuple(
            f"{effect.uop}:{effect.primitive}:{effect.classification}"
            for effect in call.runtime_effects
        ),
        trusted_contract=call.fast_action.trusted_contract,
    )
    return CallAllocInitConstructionReport(
        schema_version=CALL_ALLOC_INIT_CONSTRUCTION_SCHEMA_VERSION,
        cpython_version=session.cpython_version,
        commit=session.commit,
        protocol=protocol,
        call_alloc_init=call_evidence,
        call_installation_source_file=route.installer_region.span.source_file,
        call_installation_function=route.installer_region.provenance_name,
        call_installation_line=route.install_effect.source_line,
        call_installer_fragments=(),
        type_cache_fragments=(),
        init_cleanup_fragments=(),
        remaining_trusted_contracts=(
            "the cached Python __init__, GenericAlloc, frame execution, and EXIT_INIT_CHECK shim have the same completion as generic type_call",
            "allocation failure, reference counting, free-threaded mode, monitoring, signals, and Tier 2/JIT are outside the selected profile",
        ),
        variant_id=variant_id,
        action_atomic_contracts=_contracts(action_regions),
        action_field_kinds=_fields(action_regions),
        action_binding_capability=action_binding.capability,
        route_binding_capability=route_binding.capability,
        frame_binding_capability=frame_binding.capability,
        cache_binding_capability=cache_binding.capability,
        cleanup_binding_capability=cleanup_binding.capability,
        context_binding_capability=context_binding.capability,
        source_effect_bindings=(
            action_binding, route_binding, frame_binding, cache_binding,
            cleanup_binding, context_binding,
        ),
    )
