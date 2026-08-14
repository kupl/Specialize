from __future__ import annotations

"""Typed, name-independent source evidence for exact-container membership."""

from dataclasses import asdict, dataclass
import hashlib
import json
from pathlib import Path
from typing import Any

from .cache_construction import CacheConstructionError
from .extractor import ExtractionError, analyze_cpython, extract_from_session
from .installations import BranchFact
from .predicate_semantics import (
    PREDICATE_SEMANTIC_CATALOG,
    PredicateSemanticBinding,
    rule_predicate_semantic_bindings,
    scan_c_predicate_bindings,
)
from .source_effect_ir import (
    ProtocolSlotResolution,
    SourceCallGraphEdge,
    SourceEffect,
    SourceEffectIndex,
    SourceEffectRegion,
    SourceEvidenceBinding,
)


CONTAINS_OP_CONSTRUCTION_SCHEMA_VERSION = 2


@dataclass(frozen=True)
class ContainsSemanticProfile:
    semantic_kind: str
    provider_contract_id: str
    forbidden_provider_contract_id: str
    variant_id: str
    rocq_kind: str
    allowed_guard_semantics: tuple[str, ...]
    installation_invariant: str
    producer_consumer_protocol: str
    stability_protocol: str
    execution_protocol: str
    remaining_contract_indexes: tuple[int, ...]


CONTAINS_SEMANTIC_PROFILES = (
    ContainsSemanticProfile(
        semantic_kind="dict-direct-membership",
        provider_contract_id="dict-membership",
        forbidden_provider_contract_id="set-membership",
        variant_id="exact-dict-family-direct-membership",
        rocq_kind="ContainsDict",
        allowed_guard_semantics=("exact-dict", "exact-dict-family"),
        installation_invariant="source-certified-native-dict-selector",
        producer_consumer_protocol=(
            "generic-sq-contains+dict-direct-helper-shared-implementation"
        ),
        stability_protocol="runtime-source-certified-native-dict-selector",
        execution_protocol=(
            "boolean-xor-oparg+python-exception+certified-cleanup"
        ),
        remaining_contract_indexes=(0, 2),
    ),
    ContainsSemanticProfile(
        semantic_kind="set-direct-membership",
        provider_contract_id="set-membership",
        forbidden_provider_contract_id="dict-membership",
        variant_id="exact-set-family-direct-membership",
        rocq_kind="ContainsSet",
        allowed_guard_semantics=("exact-set-family",),
        installation_invariant="source-certified-native-set-selector",
        producer_consumer_protocol=(
            "generic-sq-contains+set-direct-helper-shared-implementation"
        ),
        stability_protocol="runtime-source-certified-native-set-selector",
        execution_protocol=(
            "boolean-xor-oparg+python-exception+certified-cleanup"
        ),
        remaining_contract_indexes=(1, 2),
    ),
)


@dataclass(frozen=True)
class ContainsStepEvidence:
    semantic_kind: str
    source_file: str
    op: str
    source_line: int
    region_kind: str
    helper_call: str
    helper_line: int
    error_no_pop: bool
    boolean_xor_oparg: bool
    cleanup_protocol: str
    atomic_contract_ids: tuple[str, ...]
    source_effect_semantic_hash: str
    atomic_contract_hash: str
    source_content_hash: str
    interprocedural_dataflow_hash: str


@dataclass(frozen=True)
class ContainsActionComponentEvidence(ContainsStepEvidence):
    provider_contract_id: str
    variant_id: str
    rocq_kind: str
    guard_semantic_kind: str
    installation_invariant: str
    producer_consumer_protocol: str
    stability_protocol: str
    execution_protocol: str
    remaining_contract_indexes: tuple[int, ...]


@dataclass(frozen=True)
class ProtocolComponentEvidence:
    provider_contract_id: str
    generic_source_file: str
    generic_source_line: int
    table_source_file: str
    table_source_line: int
    provider_source_file: str
    provider_source_line: int
    type_consumer_count: int
    source_effect_semantic_hash: str
    atomic_contract_hash: str
    source_content_hash: str
    interprocedural_dataflow_hash: str


@dataclass(frozen=True)
class ProtocolDispatchEvidence:
    """Compatibility diagnostics; typed components are authoritative."""

    abstract_source_file: str
    sequence_function: str
    sequence_function_line: int
    reads_sequence_slot: bool
    calls_sq_contains: bool
    iterator_fallback: bool
    dict_source_file: str
    dict_public_helper: str
    dict_public_helper_line: int
    dict_slot_helper: str
    dict_direct_and_slot_share_helper: bool
    dict_and_frozendict_share_sequence_table: bool
    set_source_file: str
    set_direct_helper: str
    set_direct_helper_line: int
    set_slot_helper: str
    set_slot_delegates_to_direct_helper: bool
    set_and_frozenset_share_sequence_table: bool


@dataclass(frozen=True)
class InstallationPath:
    target: str
    source_file: str
    function: str
    source_line: int
    resolution: str
    branch_facts: tuple[BranchFact, ...]
    branch_path_hash: str
    action: ContainsActionComponentEvidence
    protocol: ProtocolComponentEvidence
    binding_capability: str


@dataclass(frozen=True)
class ContainsOpConstructionReport:
    schema_version: int
    cpython_version: str
    commit: str
    installation_source_file: str
    bytecode_source_file: str
    installation_function: str
    installation_paths: tuple[InstallationPath, ...]
    generic_step: ContainsStepEvidence
    protocol_components: tuple[ProtocolComponentEvidence, ...]
    protocol_dispatch: ProtocolDispatchEvidence
    remaining_trusted_contracts: tuple[str, ...]
    source_effect_bindings: tuple[SourceEvidenceBinding, ...] = ()

    @property
    def dict_fast_step(self) -> ContainsActionComponentEvidence:
        return _unique_action(self.installation_paths, "ContainsDict")

    @property
    def set_fast_step(self) -> ContainsActionComponentEvidence:
        return _unique_action(self.installation_paths, "ContainsSet")

    def to_dict(self) -> dict[str, Any]:
        result = asdict(self)
        result["dict_fast_step"] = asdict(self.dict_fast_step)
        result["set_fast_step"] = asdict(self.set_fast_step)
        return result


def _unique_action(
    paths: tuple[InstallationPath, ...], rocq_kind: str
) -> ContainsActionComponentEvidence:
    matches = tuple(
        path.action for path in paths if path.action.rocq_kind == rocq_kind
    )
    if len(matches) != 1:
        raise CacheConstructionError(
            f"expected one {rocq_kind} semantic action, got {len(matches)}"
        )
    return matches[0]


def _contract_ids(
    regions: tuple[SourceEffectRegion, ...],
) -> tuple[str, ...]:
    return tuple(sorted({
        effect.atomic_contract_id
        for region in regions
        for effect in region.effects
        if effect.atomic_contract_id is not None
    }))


def _all_effects(
    regions: tuple[SourceEffectRegion, ...],
) -> tuple[tuple[SourceEffectRegion, SourceEffect], ...]:
    return tuple(
        (region, effect)
        for region in regions
        for effect in region.effects
    )


def _require_closed(
    owner: str, regions: tuple[SourceEffectRegion, ...]
) -> None:
    unknown = tuple(
        (region, effect)
        for region in regions
        for effect in region.unknown_calls
    )
    if unknown:
        rendered = ", ".join(
            f"{effect.subject}@{region.span.source_file}:{effect.source_line}"
            for region, effect in unknown[:6]
        )
        raise CacheConstructionError(
            f"{owner} contains unreviewed call(s): {rendered}"
        )


def _semantic_class(
    regions: tuple[SourceEffectRegion, ...], *, purpose: str
) -> SourceEffectRegion:
    groups: dict[tuple[str, str, str], list[SourceEffectRegion]] = {}
    for region in regions:
        groups.setdefault(
            (
                region.semantic_hash,
                region.atomic_contract_hash,
                region.dataflow_hash,
            ),
            [],
        ).append(region)
    if len(groups) != 1:
        raise CacheConstructionError(
            f"{purpose} is {'missing' if not groups else 'ambiguous'}"
        )
    return sorted(
        next(iter(groups.values())),
        key=lambda item: (
            item.span.source_file, item.span.start_line, item.source_hash
        ),
    )[0]


def _predicate_kind(
    bindings: tuple[PredicateSemanticBinding, ...],
) -> str:
    kinds = {
        PREDICATE_SEMANTIC_CATALOG.entry(binding.entry_id).semantic_kind
        for binding in bindings
    }
    if "exact-set-family" in kinds or kinds == {
        "exact-set", "exact-frozenset"
    }:
        return "exact-set-family"
    if kinds == {"exact-dict-family"}:
        return "exact-dict-family"
    if kinds == {"exact-dict"}:
        return "exact-dict"
    if kinds == {"exact-set"}:
        return "exact-set"
    raise CacheConstructionError(
        f"membership predicate semantics are unknown: {sorted(kinds)}"
    )


def _branch_facts(install: SourceEffect) -> tuple[BranchFact, ...]:
    facts = []
    for index, condition in enumerate(install.branch_conditions):
        direction = (
            install.branch_directions[index]
            if index < len(install.branch_directions)
            else "true"
        )
        facts.append(BranchFact(
            condition=condition,
            branch_taken=direction != "false",
            predicate_semantics=scan_c_predicate_bindings(
                condition, source_context="installation"
            ),
        ))
    if not facts:
        raise CacheConstructionError(
            "membership installation has no source predicate path"
        )
    return tuple(facts)


def _successful_predicate_kind(
    facts: tuple[BranchFact, ...],
) -> str:
    bindings = tuple(
        binding
        for fact in facts
        if fact.branch_taken
        for binding in fact.predicate_semantics
    )
    return _predicate_kind(bindings)


def predicate_path_hash(facts: tuple[BranchFact, ...]) -> str:
    payload = [
        {
            "direction": fact.branch_taken,
            "predicates": [
                {
                    "entry_id": binding.entry_id,
                    "semantic_sha256": binding.semantic_sha256,
                    "operands": binding.operands,
                }
                for binding in fact.predicate_semantics
            ],
        }
        for fact in facts
    ]
    return hashlib.sha256(
        json.dumps(
            payload, sort_keys=True, separators=(",", ":")
        ).encode()
    ).hexdigest()


def _generic_component(
    effect_index: SourceEffectIndex,
) -> tuple[
    ContainsStepEvidence,
    SourceEffectRegion,
    SourceEvidenceBinding,
]:
    _, graph, _ = effect_index.action_graph(
        "CONTAINS_OP", max_call_depth=2
    )
    candidates = tuple(
        region
        for region in graph
        if {
            "generic-membership-dispatch",
            "exception-boundary",
            "membership-result-normalization",
        } <= set(_contract_ids((region,)))
        and (
            "stackref-ownership" in _contract_ids((region,))
            or "lifetime-marker" in _contract_ids((region,))
        )
    )
    region = _semantic_class(
        candidates, purpose="generic membership action component"
    )
    _require_closed("generic membership action", (region,))
    binding = effect_index.bind_regions(
        "generic-membership-action",
        (region,),
        selected_effects=_all_effects((region,)),
        reject_unknown_calls=True,
    )
    helper = tuple(
        effect
        for effect in region.effects_of("call")
        if effect.atomic_contract_id == "generic-membership-dispatch"
    )
    if len(helper) != 1:
        raise CacheConstructionError(
            "generic membership helper boundary is ambiguous"
        )
    contracts = _contract_ids((region,))
    return (
        ContainsStepEvidence(
            semantic_kind="generic-protocol-membership",
            source_file=region.span.source_file,
            op=region.provenance_name,
            source_line=region.span.start_line,
            region_kind=region.region_kind,
            helper_call=helper[0].subject,
            helper_line=helper[0].source_line,
            error_no_pop="exception-boundary" in contracts,
            boolean_xor_oparg=(
                "membership-result-normalization" in contracts
            ),
            cleanup_protocol=(
                "consuming-decref-inputs"
                if "stackref-ownership" in contracts
                else "retained-inputs+cleanup-uops"
            ),
            atomic_contract_ids=contracts,
            source_effect_semantic_hash=binding.source_effect_semantic_hash,
            atomic_contract_hash=binding.atomic_contract_hash,
            source_content_hash=binding.source_content_hash,
            interprocedural_dataflow_hash=(
                binding.interprocedural_binding_hash
            ),
        ),
        region,
        binding,
    )


def _action_component(
    effect_index: SourceEffectIndex,
    target: str,
    rule: Any,
) -> tuple[
    ContainsActionComponentEvidence,
    ContainsSemanticProfile,
    tuple[SourceEffectRegion, ...],
    tuple[SourceCallGraphEdge, ...],
    SourceEvidenceBinding,
]:
    action, regions, edges = effect_index.action_graph(
        target, max_call_depth=2
    )
    _require_closed(target, regions)
    contracts = _contract_ids(regions)
    contract_set = frozenset(contracts)
    common = {
        "exception-boundary",
        "guard-control-exit",
        "membership-result-normalization",
    }
    profiles = tuple(
        profile
        for profile in CONTAINS_SEMANTIC_PROFILES
        if common <= contract_set
        and profile.provider_contract_id in contract_set
        and profile.forbidden_provider_contract_id not in contract_set
        and (
            "stackref-ownership" in contract_set
            or "lifetime-marker" in contract_set
        )
    )
    if len(profiles) != 1:
        raise CacheConstructionError(
            f"{target} membership semantic component is "
            f"{'missing' if not profiles else 'ambiguous'}"
        )
    profile = profiles[0]
    action_regions = tuple(
        region
        for region in regions
        if profile.provider_contract_id in _contract_ids((region,))
    )
    action_region = _semantic_class(
        action_regions, purpose=f"{target} direct membership action"
    )
    helper = tuple(
        effect
        for effect in action_region.effects_of("call")
        if effect.atomic_contract_id == profile.provider_contract_id
    )
    if len(helper) != 1:
        raise CacheConstructionError(
            f"{target} direct membership boundary is ambiguous"
        )
    guard_bindings = tuple(
        binding
        for binding in rule_predicate_semantic_bindings(rule)
        if binding.source_context == "guard"
    )
    guard_kind = _predicate_kind(guard_bindings)
    if guard_kind not in profile.allowed_guard_semantics:
        raise CacheConstructionError(
            f"{target} guard disagrees with membership action"
        )
    assertion_bindings = tuple(
        binding
        for binding in rule_predicate_semantic_bindings(rule)
        if binding.source_context == "fast-action-assert"
    )
    if assertion_bindings and _predicate_kind(assertion_bindings) != guard_kind:
        raise CacheConstructionError(
            f"{target} fast-action assertion disagrees with guard"
        )
    binding = effect_index.bind_regions(
        f"membership-action:{profile.semantic_kind}",
        regions,
        selected_effects=_all_effects(regions),
        call_edges=edges,
        reject_unknown_calls=True,
    )
    return (
        ContainsActionComponentEvidence(
            semantic_kind=profile.semantic_kind,
            source_file=action.span.source_file,
            op=action_region.provenance_name,
            source_line=action_region.span.start_line,
            region_kind=action.region_kind,
            helper_call=helper[0].subject,
            helper_line=helper[0].source_line,
            error_no_pop="exception-boundary" in contract_set,
            boolean_xor_oparg=(
                "membership-result-normalization" in contract_set
            ),
            cleanup_protocol=(
                "consuming-decref-inputs"
                if "stackref-ownership" in contract_set
                else "retained-inputs+cleanup-uops"
            ),
            atomic_contract_ids=contracts,
            source_effect_semantic_hash=binding.source_effect_semantic_hash,
            atomic_contract_hash=binding.atomic_contract_hash,
            source_content_hash=binding.source_content_hash,
            interprocedural_dataflow_hash=(
                binding.interprocedural_binding_hash
            ),
            provider_contract_id=profile.provider_contract_id,
            variant_id=profile.variant_id,
            rocq_kind=profile.rocq_kind,
            guard_semantic_kind=guard_kind,
            installation_invariant=profile.installation_invariant,
            producer_consumer_protocol=profile.producer_consumer_protocol,
            stability_protocol=profile.stability_protocol,
            execution_protocol=profile.execution_protocol,
            remaining_contract_indexes=profile.remaining_contract_indexes,
        ),
        profile,
        regions,
        edges,
        binding,
    )


def _protocol_component(
    resolution: ProtocolSlotResolution,
) -> ProtocolComponentEvidence:
    binding = resolution.binding
    return ProtocolComponentEvidence(
        provider_contract_id=resolution.provider_contract_id,
        generic_source_file=(
            resolution.generic_dispatch_region.span.source_file
        ),
        generic_source_line=(
            resolution.generic_dispatch_region.span.start_line
        ),
        table_source_file=resolution.sequence_table_region.span.source_file,
        table_source_line=resolution.sequence_table_region.span.start_line,
        provider_source_file=resolution.slot_provider_region.span.source_file,
        provider_source_line=resolution.slot_provider_region.span.start_line,
        type_consumer_count=len(resolution.type_consumer_regions),
        source_effect_semantic_hash=binding.source_effect_semantic_hash,
        atomic_contract_hash=binding.atomic_contract_hash,
        source_content_hash=binding.source_content_hash,
        interprocedural_dataflow_hash=binding.interprocedural_binding_hash,
    )


def _protocol_diagnostics(
    resolutions: tuple[ProtocolSlotResolution, ...],
) -> ProtocolDispatchEvidence:
    by_contract = {
        resolution.provider_contract_id: resolution
        for resolution in resolutions
    }
    if set(by_contract) != {"dict-membership", "set-membership"}:
        raise CacheConstructionError(
            "membership protocol semantic components are incomplete"
        )
    dictionary = by_contract["dict-membership"]
    sets = by_contract["set-membership"]
    generic = dictionary.generic_dispatch_region
    if generic.semantic_hash != sets.generic_dispatch_region.semantic_hash:
        raise CacheConstructionError(
            "dict/set generic protocol dispatch components disagree"
        )
    return ProtocolDispatchEvidence(
        abstract_source_file=generic.span.source_file,
        sequence_function=generic.provenance_name,
        sequence_function_line=generic.span.start_line,
        reads_sequence_slot=True,
        calls_sq_contains=True,
        iterator_fallback=True,
        dict_source_file=dictionary.slot_provider_region.span.source_file,
        dict_public_helper=dictionary.slot_provider_region.provenance_name,
        dict_public_helper_line=(
            dictionary.slot_provider_region.span.start_line
        ),
        dict_slot_helper=dictionary.slot_provider_region.provenance_name,
        dict_direct_and_slot_share_helper=True,
        dict_and_frozendict_share_sequence_table=(
            len(dictionary.type_consumer_regions) >= 1
        ),
        set_source_file=sets.slot_provider_region.span.source_file,
        set_direct_helper=sets.slot_provider_region.provenance_name,
        set_direct_helper_line=sets.slot_provider_region.span.start_line,
        set_slot_helper=sets.slot_provider_region.provenance_name,
        set_slot_delegates_to_direct_helper=True,
        set_and_frozenset_share_sequence_table=(
            len(sets.type_consumer_regions) >= 2
        ),
    )


def build_contains_op_construction_report(
    cpython_root: Path,
) -> ContainsOpConstructionReport:
    session = analyze_cpython(cpython_root)
    if not (session.cpython_root / "Python" / "bytecodes.c").is_file():
        raise ExtractionError("missing CONTAINS_OP bytecode source")
    effect_index = SourceEffectIndex.build_all(
        session.cpython_root, session.analyzer.lexer
    )
    generic, generic_region, generic_binding = _generic_component(
        effect_index
    )
    targets = tuple(
        target
        for target in session.specialization_names()
        if getattr(
            getattr(session.analysis.instructions.get(target), "family", None),
            "name",
            None,
        ) == "CONTAINS_OP"
    )
    if not targets:
        raise CacheConstructionError(
            "no specialized CONTAINS_OP members were discovered"
        )

    paths = []
    route_bindings = []
    protocol_resolutions: dict[str, ProtocolSlotResolution] = {}
    action_bindings = []
    for target in targets:
        rule = extract_from_session(session, target)
        (
            action,
            profile,
            action_regions,
            action_edges,
            action_binding,
        ) = _action_component(effect_index, target, rule)
        action_bindings.append(action_binding)
        (
            install_region,
            install,
            _installation_regions,
            _installation_edges,
        ) = effect_index.action_installation(
            "CONTAINS_OP", target, max_call_depth=2
        )
        facts = _branch_facts(install)
        install_kind = _successful_predicate_kind(facts)
        if install_kind != action.guard_semantic_kind:
            raise CacheConstructionError(
                f"{target} installer and runtime guard semantics disagree"
            )
        minimum_consumers = (
            2 if install_kind.endswith("-family") else 1
        )
        resolution = effect_index.protocol_slot_resolution(
            profile.provider_contract_id,
            minimum_consumers=minimum_consumers,
        )
        protocol_resolutions[profile.provider_contract_id] = resolution
        protocol = _protocol_component(resolution)
        route_regions = tuple(dict.fromkeys((
            generic_region, install_region, *action_regions,
        )))
        route_selected = (
            *_all_effects((generic_region,)),
            (install_region, install),
            *_all_effects(action_regions),
        )
        capability = (
            f"membership-dispatch-safety:{profile.semantic_kind}"
        )
        route_binding = effect_index.bind_regions(
            capability,
            route_regions,
            selected_effects=route_selected,
            call_edges=action_edges,
            reject_unknown_calls=True,
        )
        route_bindings.append(route_binding)
        paths.append(InstallationPath(
            target=target,
            source_file=install_region.span.source_file,
            function=install_region.provenance_name,
            source_line=install.source_line,
            resolution="source-effect-callgraph-dataflow",
            branch_facts=facts,
            branch_path_hash=predicate_path_hash(facts),
            action=action,
            protocol=protocol,
            binding_capability=capability,
        ))

    if {
        path.action.variant_id for path in paths
    } != {
        profile.variant_id for profile in CONTAINS_SEMANTIC_PROFILES
    } or len(paths) != len(CONTAINS_SEMANTIC_PROFILES):
        raise CacheConstructionError(
            "CONTAINS_OP semantic action components are incomplete or ambiguous"
        )
    resolutions = tuple(
        protocol_resolutions[profile.provider_contract_id]
        for profile in CONTAINS_SEMANTIC_PROFILES
    )
    protocol_components = tuple(
        _protocol_component(resolution) for resolution in resolutions
    )
    install_files = tuple(dict.fromkeys(path.source_file for path in paths))
    install_functions = tuple(dict.fromkeys(path.function for path in paths))
    return ContainsOpConstructionReport(
        schema_version=CONTAINS_OP_CONSTRUCTION_SCHEMA_VERSION,
        cpython_version=session.cpython_version,
        commit=session.commit,
        installation_source_file=(
            install_files[0] if len(install_files) == 1 else "<multiple>"
        ),
        bytecode_source_file=generic.source_file,
        installation_function=(
            install_functions[0]
            if len(install_functions) == 1
            else "<multiple>"
        ),
        installation_paths=tuple(paths),
        generic_step=generic,
        protocol_components=protocol_components,
        protocol_dispatch=_protocol_diagnostics(resolutions),
        remaining_trusted_contracts=(
            "the reviewed exact-container predicates select the source-extracted type objects that consume the certified sequence table",
            "the reviewed dict/set membership helper contracts include their hash, equality, and unhashable-set callback behavior",
            "reference ownership, allocation failure, free-threaded interference, tracing, profiling, Tier 2/JIT, and signals are outside the current profile",
        ),
        source_effect_bindings=tuple((
            generic_binding,
            *(resolution.binding for resolution in resolutions),
            *action_bindings,
            *route_bindings,
        )),
    )
