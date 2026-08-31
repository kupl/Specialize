from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from .cache_construction import CacheConstructionError
from .extractor import (
    ExtractionError,
    analyze_cpython,
    analyze_cpython_source_file,
)
from .installations import BranchFact, build_installation_report
from .source_effect_ir import (
    CapabilityQuery,
    SourceCallGraphEdge,
    SourceEffectIndex,
    SourceEffectRegion,
    SourceEvidenceBinding,
)


FOR_ITER_CONSTRUCTION_SCHEMA_VERSION = 2


@dataclass(frozen=True)
class ForIterSemanticProfile:
    semantic_kind: str
    variant_id: str
    rocq_kind: str
    required_atomic_contracts: tuple[str, ...]
    forbidden_atomic_contracts: tuple[str, ...]
    required_field_kinds: tuple[str, ...]
    tagged_installation_invariant: str
    tagged_producer_consumer_protocol: str
    tagged_stability_protocol: str
    execution_protocol: str
    remaining_contract_indexes: tuple[int, ...]


FOR_ITER_SEMANTIC_PROFILES = (
    ForIterSemanticProfile(
        semantic_kind="list-iterator-step",
        variant_id="tagged-list-direct-step",
        rocq_kind="IterList",
        required_atomic_contracts=(
            "control-transfer", "guard-control-exit",
            "list-item-read", "list-length-read",
        ),
        forbidden_atomic_contracts=(
            "integer-boxing-allocation", "iterator-boundary",
            "tuple-item-read", "tuple-length-read",
        ),
        required_field_kinds=(),
        tagged_installation_invariant=(
            "tagged-marker+iteritem-slot+exact-list-selector"
        ),
        tagged_producer_consumer_protocol=(
            "get-iter-tagged-marker+generic-virtual-next"
        ),
        tagged_stability_protocol="runtime-exact-list+tagged-index+gil-or-retry",
        execution_protocol="direct-list-item+index-update+exhaustion-transfer",
        remaining_contract_indexes=(0, 1),
    ),
    ForIterSemanticProfile(
        semantic_kind="tuple-iterator-step",
        variant_id="tagged-tuple-direct-step",
        rocq_kind="IterTuple",
        required_atomic_contracts=(
            "control-transfer", "guard-control-exit",
            "tuple-item-read", "tuple-length-read",
        ),
        forbidden_atomic_contracts=(
            "integer-boxing-allocation", "iterator-boundary",
            "list-item-read", "list-length-read",
        ),
        required_field_kinds=(),
        tagged_installation_invariant=(
            "tagged-marker+iteritem-slot+list-selector-false+exact-tuple-selector"
        ),
        tagged_producer_consumer_protocol=(
            "get-iter-tagged-marker+generic-virtual-next"
        ),
        tagged_stability_protocol="runtime-exact-tuple+tagged-index",
        execution_protocol="direct-tuple-item+index-update+exhaustion-transfer",
        remaining_contract_indexes=(0, 1),
    ),
    ForIterSemanticProfile(
        semantic_kind="range-iterator-step",
        variant_id="null-range-direct-step",
        rocq_kind="IterRange",
        required_atomic_contracts=(
            "control-transfer", "guard-control-exit",
            "integer-boxing-allocation",
        ),
        forbidden_atomic_contracts=(
            "iterator-boundary", "list-item-read", "tuple-item-read",
        ),
        required_field_kinds=(),
        tagged_installation_invariant="null-marker+exact-range-selector",
        tagged_producer_consumer_protocol=(
            "get-iter-null-marker+generic-tp-iternext"
        ),
        tagged_stability_protocol=(
            "runtime-exact-range+unique-reference-when-free-threaded"
        ),
        execution_protocol=(
            "direct-range-state-update+boxing+exhaustion-transfer"
        ),
        remaining_contract_indexes=(0, 2, 4),
    ),
    ForIterSemanticProfile(
        semantic_kind="generator-frame-step",
        variant_id="null-generator-frame-step",
        rocq_kind="IterGen",
        required_atomic_contracts=(
            "frame-stack-transition", "guard-control-exit",
        ),
        forbidden_atomic_contracts=(
            "integer-boxing-allocation", "iterator-boundary",
            "list-item-read", "tuple-item-read",
        ),
        required_field_kinds=("recursion-counter",),
        tagged_installation_invariant=(
            "null-marker+range-selector-false+exact-generator-selector+short-oparg"
        ),
        tagged_producer_consumer_protocol=(
            "get-iter-null-marker+generic-generator-tp-iternext"
        ),
        tagged_stability_protocol=(
            "runtime-no-pep523+exact-generator+execution-claim"
        ),
        execution_protocol=(
            "generator-frame-push+exception-link+return-offset+recursion-accounting"
        ),
        remaining_contract_indexes=(0, 3),
    ),
    ForIterSemanticProfile(
        semantic_kind="virtual-iteritem-step",
        variant_id="tagged-virtual-iteritem-step",
        rocq_kind="IterVirtual",
        required_atomic_contracts=(
            "control-transfer", "exception-boundary", "guard-control-exit",
            "iterator-boundary", "tagged-index-codec",
        ),
        forbidden_atomic_contracts=(
            "integer-boxing-allocation", "list-item-read", "tuple-item-read",
        ),
        required_field_kinds=("iterator-state",),
        tagged_installation_invariant=(
            "non-null-tagged-marker-fallback-selector"
        ),
        tagged_producer_consumer_protocol=(
            "get-iter-tagged-marker+generic-virtual-next"
        ),
        tagged_stability_protocol=(
            "runtime-non-null-marker+iteritem-slot-stability"
        ),
        execution_protocol=(
            "virtual-iteritem+index-update+error-or-exhaustion-transfer"
        ),
        remaining_contract_indexes=(0,),
    ),
)


@dataclass(frozen=True)
class ForIterActionComponentEvidence:
    semantic_kind: str
    variant_id: str
    rocq_kind: str
    action_region_kind: str
    source_file: str
    source_line: int
    source_effect_semantic_hash: str
    atomic_contract_hash: str
    source_content_hash: str
    interprocedural_dataflow_hash: str
    atomic_contract_ids: tuple[str, ...]
    field_kinds: tuple[str, ...]
    installation_invariant: str
    producer_consumer_protocol: str
    stability_protocol: str
    execution_protocol: str
    remaining_contract_indexes: tuple[int, ...]


@dataclass(frozen=True)
class InstallationPath:
    target: str
    source_file: str
    function: str
    source_line: int
    branch_facts: tuple[BranchFact, ...]
    action: ForIterActionComponentEvidence
    binding_capability: str


@dataclass(frozen=True)
class GenericNextEvidence:
    source_file: str
    function: str
    function_source_line: int
    selector_source_line: int
    protocol_kind: str
    outcome_protocol: str
    atomic_contract_ids: tuple[str, ...]


@dataclass(frozen=True)
class MarkerOriginEvidence:
    source_file: str
    function: str
    source_line: int
    marker_kind: str
    atomic_contract_ids: tuple[str, ...]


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
    source_effect_bindings: tuple[SourceEvidenceBinding, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _installation_sites(
    cpython_root: Path,
    targets: tuple[str, ...],
    *,
    bytecodes_source: Path | None = None,
) -> tuple[tuple[str, str, int, tuple[BranchFact, ...]], ...]:
    report = build_installation_report(
        cpython_root, bytecodes_source=bytecodes_source
    )
    result = []
    for target in targets:
        matches = []
        for site in report.sites:
            if target not in site.target_candidates:
                continue
            for provenance in site.target_provenance:
                if provenance.target == target:
                    matches.append((site, provenance))
        if len(matches) != 1:
            raise CacheConstructionError(
                f"expected one {target} installation site, got {len(matches)}"
            )
        site, provenance = matches[0]
        if site.target_candidates != (target,) or not provenance.branch_facts:
            raise CacheConstructionError(
                f"{target} FOR_ITER selector path is ambiguous"
            )
        result.append((
            site.source_file,
            site.function,
            site.source_line,
            provenance.branch_facts,
        ))
    return tuple(result)


def _contract_ids(regions: tuple[SourceEffectRegion, ...]) -> tuple[str, ...]:
    return tuple(sorted({
        effect.atomic_contract_id
        for region in regions
        for effect in region.effects
        if effect.atomic_contract_id is not None
    }))


def _field_kinds(regions: tuple[SourceEffectRegion, ...]) -> tuple[str, ...]:
    return tuple(sorted({
        effect.field_kind
        for region in regions
        for effect in region.effects
        if effect.field_kind is not None
    }))


def _action_component(
    effect_index: SourceEffectIndex,
    target: str,
    protocol_kind: str,
) -> tuple[
    ForIterActionComponentEvidence,
    tuple[SourceEffectRegion, ...],
    tuple[SourceCallGraphEdge, ...],
]:
    action, regions, edges = effect_index.action_graph(target, max_call_depth=2)
    unknown = tuple(
        effect.subject
        for region in regions
        for effect in region.unknown_calls
    )
    if unknown:
        raise CacheConstructionError(
            f"{target} action graph contains unreviewed call(s): "
            + ", ".join(unknown[:6])
        )
    contracts = _contract_ids(regions)
    fields = _field_kinds(regions)
    contract_set = frozenset(contracts)
    field_set = frozenset(fields)
    matches = tuple(
        profile
        for profile in FOR_ITER_SEMANTIC_PROFILES
        if frozenset(profile.required_atomic_contracts) <= contract_set
        and not frozenset(profile.forbidden_atomic_contracts) & contract_set
        and frozenset(profile.required_field_kinds) <= field_set
    )
    if len(matches) != 1:
        raise CacheConstructionError(
            f"{target} FOR_ITER action semantic profile is "
            f"{'missing' if not matches else 'ambiguous'}"
        )
    profile = matches[0]
    if protocol_kind == "tagged-index-dispatch":
        invariant = profile.tagged_installation_invariant
        producer_consumer = profile.tagged_producer_consumer_protocol
        stability = profile.tagged_stability_protocol
    elif protocol_kind == "iterator-object-dispatch":
        if profile.semantic_kind == "virtual-iteritem-step":
            raise CacheConstructionError(
                "virtual iteritem action requires the tagged-index protocol"
            )
        logical_kind = profile.semantic_kind.removesuffix("-iterator-step").removesuffix("-frame-step")
        invariant = f"iterator-object+exact-{logical_kind}-iterator-selector"
        producer_consumer = "iterator-object-state+generic-tp-iternext"
        stability = f"runtime-exact-{logical_kind}-iterator-object"
    else:
        raise CacheConstructionError(
            f"unknown FOR_ITER protocol kind: {protocol_kind}"
        )
    return (
        ForIterActionComponentEvidence(
            semantic_kind=profile.semantic_kind,
            variant_id=profile.variant_id,
            rocq_kind=profile.rocq_kind,
            action_region_kind=action.region_kind,
            source_file=action.span.source_file,
            source_line=action.span.start_line,
            source_effect_semantic_hash=action.semantic_hash,
            atomic_contract_hash=action.atomic_contract_hash,
            source_content_hash=action.source_hash,
            interprocedural_dataflow_hash=action.dataflow_hash,
            atomic_contract_ids=contracts,
            field_kinds=fields,
            installation_invariant=invariant,
            producer_consumer_protocol=producer_consumer,
            stability_protocol=stability,
            execution_protocol=profile.execution_protocol,
            remaining_contract_indexes=profile.remaining_contract_indexes,
        ),
        regions,
        edges,
    )


def _all_effects(
    regions: tuple[SourceEffectRegion, ...],
) -> tuple[tuple[SourceEffectRegion, Any], ...]:
    return tuple(
        (region, effect)
        for region in regions
        for effect in region.effects
    )


def build_for_iter_construction_report(
    cpython_root: Path,
    *,
    bytecodes_source: Path | None = None,
) -> ForIterConstructionReport:
    session = (
        analyze_cpython(cpython_root)
        if bytecodes_source is None
        else analyze_cpython_source_file(cpython_root, bytecodes_source)
    )
    for relative in ("Python/bytecodes.c", "Python/specialize.c"):
        source_path = (
            bytecodes_source.resolve()
            if relative == "Python/bytecodes.c"
            and bytecodes_source is not None
            else session.cpython_root / relative
        )
        if not source_path.is_file():
            raise ExtractionError(f"missing FOR_ITER source: {relative}")

    effect_index = SourceEffectIndex.build_all(
        session.cpython_root,
        session.analyzer.lexer,
        source_overrides=(
            {"Python/bytecodes.c": bytecodes_source}
            if bytecodes_source is not None
            else None
        ),
    )
    tagged_query = CapabilityQuery(
        region_kinds=("function",),
        required_atomic_contracts=(
            "exception-boundary", "iterator-boundary",
            "tagged-index-codec", "tagged-index-predicate",
        ),
        required_field_kinds=("iterator-state",),
        minimum_branches=2,
        reject_unknown_calls=True,
    )
    direct_query = CapabilityQuery(
        region_kinds=("op",),
        required_atomic_contracts=(
            "control-transfer", "exception-boundary", "iterator-boundary",
        ),
        required_field_kinds=("iterator-state",),
        minimum_branches=2,
        reject_unknown_calls=True,
    )
    tagged_region = effect_index.optional_unique(
        tagged_query, purpose="tagged-index generic FOR_ITER protocol"
    )
    # The status-returning iterator-object protocol is the fallback only when
    # no tagged generic protocol exists.  Otherwise unrelated specialized
    # virtual actions can satisfy the same atomic subset but are not generic
    # protocol roots.
    direct_region = None
    if tagged_region is None:
        # An unrelated action (for example SEND) can have the same local
        # iterator-call/exception/control-transfer shape as the generic
        # action.  Scope the capability to the action graph of the extracted
        # generic opcode instead of choosing between globally similar op
        # bodies by provenance name.
        _, generic_regions, _ = effect_index.action_graph(
            "FOR_ITER", max_call_depth=2
        )
        direct_matches = set(effect_index.matching(direct_query))
        direct_candidates = tuple(
            region for region in generic_regions if region in direct_matches
        )
        if len(direct_candidates) != 1:
            raise SourceEffectError(
                "expected one iterator-object generic FOR_ITER protocol "
                "inside the generic action graph, got "
                f"{len(direct_candidates)} candidate(s)"
            )
        direct_region = direct_candidates[0]
    if tagged_region is None and direct_region is None:
        raise CacheConstructionError("generic FOR_ITER protocol is missing")

    protocol_kind = (
        "tagged-index-dispatch"
        if tagged_region is not None
        else "iterator-object-dispatch"
    )
    protocol_regions = tuple(
        region for region in (tagged_region, direct_region) if region is not None
    )
    protocol_contracts = _contract_ids(protocol_regions)
    helper_region = tagged_region or direct_region
    assert helper_region is not None
    selector_contract = (
        "tagged-index-predicate"
        if tagged_region is not None
        else "iterator-boundary"
    )
    selector_line = next(
        effect.source_line
        for effect in helper_region.effects
        if effect.atomic_contract_id == selector_contract
    )

    if tagged_region is not None:
        marker_region = effect_index.unique(
            CapabilityQuery(
                region_kinds=("function",),
                required_atomic_contracts=(
                    "iterator-producer", "stackref-ownership",
                    "tagged-index-codec",
                ),
                minimum_branches=2,
                minimum_returns=2,
                reject_unknown_calls=True,
            ),
            purpose="tagged-zero iterator marker producer",
        )
        marker_kind = "tagged-zero-or-null-marker"
        outcome_protocol = "exception-match-clear-or-item"
    else:
        marker_region = effect_index.unique(
            CapabilityQuery(
                region_kinds=("inst",),
                required_atomic_contracts=(
                    "iterator-producer", "stackref-ownership",
                ),
                maximum_branches=0,
                reject_unknown_calls=True,
            ),
            purpose="iterator-object producer",
        )
        marker_kind = "iterator-object-state"
        outcome_protocol = "status-distinguishes-error-item-exhaustion"

    targets = tuple(
        target
        for target in session.specialization_names()
        if target in session.analysis.instructions
        and session.analysis.instructions[target].family is not None
        and session.analysis.instructions[target].family.name == "FOR_ITER"
    )
    if not targets:
        raise CacheConstructionError(
            "no specialized FOR_ITER family members were discovered"
        )
    sites = _installation_sites(
        cpython_root, targets, bytecodes_source=bytecodes_source
    )
    paths = []
    bindings = []
    for target, (source_file, function, source_line, branch_facts) in zip(
        targets, sites, strict=True
    ):
        action, action_regions, action_edges = _action_component(
            effect_index, target, protocol_kind
        )
        install_region = effect_index.installing(target)
        evidence_regions = tuple(dict.fromkeys((
            *protocol_regions,
            marker_region,
            install_region,
            *action_regions,
        )))
        capability = f"iterator-dispatch-safety:{action.semantic_kind}"
        binding = effect_index.bind_regions(
            capability,
            evidence_regions,
            selected_effects=_all_effects(evidence_regions),
            call_edges=action_edges,
            reject_unknown_calls=True,
        )
        bindings.append(binding)
        paths.append(InstallationPath(
            target=target,
            source_file=source_file,
            function=function,
            source_line=source_line,
            branch_facts=branch_facts,
            action=action,
            binding_capability=capability,
        ))

    source_files = tuple(dict.fromkeys(path.source_file for path in paths))
    functions = tuple(dict.fromkeys(path.function for path in paths))
    return ForIterConstructionReport(
        schema_version=FOR_ITER_CONSTRUCTION_SCHEMA_VERSION,
        cpython_version=session.cpython_version,
        commit=session.commit,
        installation_source_file=(
            source_files[0] if len(source_files) == 1 else "<multiple>"
        ),
        installation_function=(
            functions[0] if len(functions) == 1 else "<multiple>"
        ),
        installation_paths=tuple(paths),
        generic_next=GenericNextEvidence(
            source_file=helper_region.span.source_file,
            function=helper_region.provenance_name,
            function_source_line=helper_region.span.start_line,
            selector_source_line=selector_line,
            protocol_kind=protocol_kind,
            outcome_protocol=outcome_protocol,
            atomic_contract_ids=protocol_contracts,
        ),
        marker_origin=MarkerOriginEvidence(
            source_file=marker_region.span.source_file,
            function=marker_region.provenance_name,
            source_line=marker_region.span.start_line,
            marker_kind=marker_kind,
            atomic_contract_ids=_contract_ids((marker_region,)),
        ),
        remaining_trusted_contracts=(
            (
                "the FOR_ITER input state originates from the selected iterator producer and current type slots preserve that protocol"
            ),
            "exact list and tuple direct item access agrees with the generic iterator transition",
            "the range direct state update agrees with range tp_iternext",
            "the generator frame-push path agrees with generator tp_iternext through resumption",
            "integer boxing allocation succeeds in the selected verification profile",
        ),
        source_effect_bindings=tuple(bindings),
    )
