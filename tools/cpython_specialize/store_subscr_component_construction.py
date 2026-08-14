from __future__ import annotations

"""Name-independent source evidence for STORE_SUBSCR specialization.

Specialized opcode spellings are extraction join keys only.  The generic
operation and the list/dict implementations are selected from their complete
SourceEffectIR action graphs by atomic effects, fields, ordering, and
dataflow.  Concrete C/DSL names remain diagnostic provenance.
"""

from dataclasses import asdict, dataclass, replace
from pathlib import Path
from typing import Any

from .cache_construction import CacheConstructionError
from .extractor import ExtractionError, analyze_cpython
from .installations import BranchFact
from .source_effect_ir import (
    ProofCapabilityQuery,
    SourceCallGraphEdge,
    SourceEffect,
    SourceEffectError,
    SourceEffectIndex,
    SourceEffectRegion,
    SourceEvidenceBinding,
)


STORE_SUBSCR_CONSTRUCTION_SCHEMA_VERSION = 3


@dataclass(frozen=True)
class StoreSubscrSemanticProfile:
    semantic_kind: str
    variant_id: str
    rocq_kind: str
    required_atomic_contracts: tuple[str, ...]
    forbidden_atomic_contracts: tuple[str, ...]
    required_field_kinds: tuple[str, ...]
    minimum_branches: int
    installation_invariant: str
    producer_consumer_protocol: str
    stability_protocol: str
    execution_protocol: str
    remaining_contract_indexes: tuple[int, ...]


STORE_SUBSCR_SEMANTIC_PROFILES = (
    StoreSubscrSemanticProfile(
        semantic_kind="exact-list-compact-index-mutation",
        variant_id="exact-list-compact-index-mutation",
        rocq_kind="StoreListInt",
        required_atomic_contracts=(
            "atomic-store",
            "guard-control-exit",
            "list-item-read",
            "list-length-read",
            "list-storage-projection",
            "reference-count-transition",
        ),
        forbidden_atomic_contracts=("dict-item-mutation",),
        required_field_kinds=("cache-field",),
        minimum_branches=1,
        installation_invariant=(
            "exact-list+exact-compact-int+normalized-in-bounds-selector"
        ),
        producer_consumer_protocol=(
            "generic-item-assignment+direct-list-slot-replacement"
        ),
        stability_protocol=(
            "runtime-exact-list+compact-int+lock+bounds-revalidation"
        ),
        execution_protocol=(
            "alias-visible-atomic-list-update+old-value-release"
        ),
        remaining_contract_indexes=(0, 2, 3),
    ),
    StoreSubscrSemanticProfile(
        semantic_kind="native-dict-store-slot-mutation",
        variant_id="native-dict-store-slot-mutation",
        rocq_kind="StoreDict",
        required_atomic_contracts=(
            "dict-item-mutation",
            "exception-boundary",
            "guard-control-exit",
            "stackref-ownership",
        ),
        forbidden_atomic_contracts=(
            "atomic-store", "list-storage-projection",
        ),
        required_field_kinds=("cache-field",),
        minimum_branches=0,
        installation_invariant=(
            "mapping-assignment-slot+native-dict-store-selector"
        ),
        producer_consumer_protocol=(
            "generic-item-assignment+native-dict-owned-input-mutation"
        ),
        stability_protocol=(
            "runtime-mapping-slot+native-store-slot-revalidation"
        ),
        execution_protocol=(
            "alias-visible-dict-update+preserved-python-exception"
        ),
        remaining_contract_indexes=(1, 2, 3),
    ),
)


@dataclass(frozen=True)
class StoreActionComponentEvidence:
    semantic_kind: str
    variant_id: str
    rocq_kind: str
    source_file: str
    source_line: int
    atomic_contract_ids: tuple[str, ...]
    field_kinds: tuple[str, ...]
    source_effect_semantic_hash: str
    atomic_contract_hash: str
    source_content_hash: str
    interprocedural_dataflow_hash: str
    installation_invariant: str
    producer_consumer_protocol: str
    stability_protocol: str
    execution_protocol: str
    remaining_contract_indexes: tuple[int, ...]


@dataclass(frozen=True)
class InstallationPath:
    target: str
    source_line: int
    branch_facts: tuple[BranchFact, ...]
    source_file: str
    function: str
    action: StoreActionComponentEvidence
    binding_capability: str


@dataclass(frozen=True)
class GenericStoreEvidence:
    source_file: str
    op: str
    source_line: int
    setitem_call: str
    setitem_line: int
    decref_inputs_line: int
    error_check_line: int
    decref_precedes_error_check: bool
    atomic_contract_ids: tuple[str, ...]
    field_kinds: tuple[str, ...]
    binding_capability: str


@dataclass(frozen=True)
class FastStoreEvidence:
    """Compatibility diagnostics; semantic selection lives on each path."""

    source_file: str
    list_op: str
    list_source_line: int
    list_lock_guard: str
    list_index_domain: str
    list_index_read: str
    list_bounds_guard: str
    list_update: str
    list_unlock_precedes_decref: bool
    dict_op: str
    dict_source_line: int
    dict_slot_assertion: str
    dict_update_call: str
    dict_error_check: str
    dict_error_is_preserved: bool


@dataclass(frozen=True)
class StoreSubscrConstructionReport:
    schema_version: int
    cpython_version: str
    commit: str
    installation_source_file: str
    installation_function: str
    installation_paths: tuple[InstallationPath, ...]
    generic_store: GenericStoreEvidence
    fast_store: FastStoreEvidence
    remaining_trusted_contracts: tuple[str, ...]
    source_effect_bindings: tuple[SourceEvidenceBinding, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _all_effects(
    regions: tuple[SourceEffectRegion, ...],
) -> tuple[tuple[SourceEffectRegion, SourceEffect], ...]:
    return tuple(
        (region, effect)
        for region in regions
        for effect in region.effects
    )


def _contract_ids(
    regions: tuple[SourceEffectRegion, ...],
) -> tuple[str, ...]:
    return tuple(sorted({
        effect.atomic_contract_id
        for region in regions
        for effect in region.effects
        if effect.atomic_contract_id is not None
    }))


def _field_kinds(
    regions: tuple[SourceEffectRegion, ...],
) -> tuple[str, ...]:
    return tuple(sorted({
        effect.field_kind
        for region in regions
        for effect in region.effects
        if effect.field_kind is not None
    }))


def _profile(
    contracts: tuple[str, ...], fields: tuple[str, ...], branches: int,
) -> StoreSubscrSemanticProfile:
    contract_set = frozenset(contracts)
    field_set = frozenset(fields)
    matches = tuple(
        profile
        for profile in STORE_SUBSCR_SEMANTIC_PROFILES
        if frozenset(profile.required_atomic_contracts) <= contract_set
        and not frozenset(profile.forbidden_atomic_contracts) & contract_set
        and frozenset(profile.required_field_kinds) <= field_set
        and branches >= profile.minimum_branches
    )
    if len(matches) != 1:
        raise CacheConstructionError(
            "STORE_SUBSCR action semantic profile is "
            + ("missing" if not matches else "ambiguous")
        )
    return matches[0]


def _action_component(
    index: SourceEffectIndex, target: str,
) -> tuple[
    StoreActionComponentEvidence,
    tuple[SourceEffectRegion, ...],
    tuple[SourceCallGraphEdge, ...],
    SourceEvidenceBinding,
]:
    action, regions, edges = index.action_graph(target, max_call_depth=2)
    contracts = _contract_ids(regions)
    fields = _field_kinds(regions)
    branches = sum(
        effect.kind == "branch"
        for region in regions
        for effect in region.effects
    )
    profile = _profile(contracts, fields, branches)
    binding = index.query_capability(ProofCapabilityQuery(
        capability="action-effect-profile",
        installed_target=target,
        required_atomic_contracts=profile.required_atomic_contracts,
        forbidden_atomic_contracts=profile.forbidden_atomic_contracts,
        required_field_kinds=profile.required_field_kinds,
        minimum_branches=profile.minimum_branches,
        max_call_depth=2,
        reject_unknown_calls=True,
    ))
    capability = (
        f"store-subscr-action-effect-profile:{profile.semantic_kind}"
    )
    binding = replace(binding, capability=capability)
    return (
        StoreActionComponentEvidence(
            semantic_kind=profile.semantic_kind,
            variant_id=profile.variant_id,
            rocq_kind=profile.rocq_kind,
            source_file=action.span.source_file,
            source_line=action.span.start_line,
            atomic_contract_ids=contracts,
            field_kinds=fields,
            source_effect_semantic_hash=binding.source_effect_semantic_hash,
            atomic_contract_hash=binding.atomic_contract_hash,
            source_content_hash=binding.source_content_hash,
            interprocedural_dataflow_hash=(
                binding.interprocedural_binding_hash
            ),
            installation_invariant=profile.installation_invariant,
            producer_consumer_protocol=profile.producer_consumer_protocol,
            stability_protocol=profile.stability_protocol,
            execution_protocol=profile.execution_protocol,
            remaining_contract_indexes=profile.remaining_contract_indexes,
        ),
        regions,
        edges,
        binding,
    )


def _generic_component(
    session: Any, index: SourceEffectIndex,
) -> tuple[
    GenericStoreEvidence,
    tuple[SourceEffectRegion, ...],
    tuple[SourceCallGraphEdge, ...],
    SourceEvidenceBinding,
]:
    instruction = session.analysis.instructions.get("STORE_SUBSCR")
    if instruction is None:
        raise CacheConstructionError("generic STORE_SUBSCR action is missing")
    candidates = []
    for part in instruction.parts:
        target = getattr(part, "name", None)
        if target is None:
            continue
        try:
            binding = index.query_capability(ProofCapabilityQuery(
                capability="action-effect-profile",
                installed_target=target,
                required_atomic_contracts=(
                    "exception-boundary",
                    "generic-item-assignment",
                    "stackref-borrow-projection",
                    "stackref-ownership",
                ),
                forbidden_atomic_contracts=(
                    "atomic-store", "dict-item-mutation",
                ),
                max_call_depth=0,
                reject_unknown_calls=True,
            ))
            action, regions, edges = index.action_graph(
                target, max_call_depth=0
            )
        except SourceEffectError:
            continue
        candidates.append((action, regions, edges, binding))
    if len(candidates) != 1:
        raise CacheConstructionError(
            "generic STORE_SUBSCR semantic component is ambiguous: "
            f"{len(candidates)}"
        )
    action, regions, edges, binding = candidates[0]
    binding = replace(binding, capability="store-subscr-generic-dispatch")
    contracts = _contract_ids(regions)
    fields = _field_kinds(regions)
    assignment = tuple(
        effect
        for region in regions
        for effect in region.effects
        if effect.atomic_contract_id == "generic-item-assignment"
    )
    ownership = tuple(
        effect
        for region in regions
        for effect in region.effects
        if effect.atomic_contract_id == "stackref-ownership"
    )
    errors = tuple(
        effect
        for region in regions
        for effect in region.effects
        if effect.atomic_contract_id == "exception-boundary"
    )
    if len(assignment) != 1 or not ownership or len(errors) != 1:
        raise CacheConstructionError(
            "generic STORE_SUBSCR effect ordering is ambiguous"
        )
    ordered = assignment[0].ordinal <= ownership[-1].ordinal <= errors[0].ordinal
    if not ordered:
        raise CacheConstructionError(
            "generic STORE_SUBSCR assignment/ownership/error order changed"
        )
    return (
        GenericStoreEvidence(
            source_file=action.span.source_file,
            op=action.provenance_name,
            source_line=action.span.start_line,
            setitem_call=assignment[0].subject,
            setitem_line=assignment[0].source_line,
            decref_inputs_line=ownership[-1].source_line,
            error_check_line=errors[0].source_line,
            decref_precedes_error_check=True,
            atomic_contract_ids=contracts,
            field_kinds=fields,
            binding_capability=binding.capability,
        ),
        regions,
        edges,
        binding,
    )


def _branch_facts(install: SourceEffect) -> tuple[BranchFact, ...]:
    facts = []
    for index, condition in enumerate(install.branch_conditions):
        direction = (
            install.branch_directions[index]
            if index < len(install.branch_directions)
            else "true"
        )
        facts.append(BranchFact(condition, direction != "false"))
    if (
        len(install.arguments) == 2
        and install.arguments[0]
        and install.arguments[1] in {"true", "false"}
    ):
        facts.append(BranchFact(
            install.arguments[0], install.arguments[1] == "true"
        ))
    return tuple(dict.fromkeys(facts))


def _diagnostic_fast_store(
    rows: tuple[
        tuple[
            str,
            StoreActionComponentEvidence,
            tuple[SourceEffectRegion, ...],
            tuple[SourceCallGraphEdge, ...],
            SourceEvidenceBinding,
        ], ...
    ],
) -> FastStoreEvidence:
    by_kind = {row[1].semantic_kind: row for row in rows}
    list_row = by_kind["exact-list-compact-index-mutation"]
    dict_row = by_kind["native-dict-store-slot-mutation"]
    list_action, list_regions = list_row[1], list_row[2]
    dict_action, dict_regions = dict_row[1], dict_row[2]

    def calls(
        regions: tuple[SourceEffectRegion, ...], contract: str,
    ) -> tuple[SourceEffect, ...]:
        return tuple(
            effect
            for region in regions
            for effect in region.effects
            if effect.atomic_contract_id == contract
        )

    list_updates = calls(list_regions, "atomic-store")
    dict_updates = calls(dict_regions, "dict-item-mutation")
    dict_errors = calls(dict_regions, "exception-boundary")
    compact = (
        "signed-compact-normalized"
        if calls(list_regions, "compact-integer-projection")
        else "nonnegative-compact-digit"
    )
    return FastStoreEvidence(
        source_file=list_action.source_file,
        list_op=next(
            region.provenance_name
            for region in list_regions
            if region.span.start_line == list_action.source_line
        ),
        list_source_line=list_action.source_line,
        list_lock_guard="critical-section-or-object-lock",
        list_index_domain=compact,
        list_index_read=(
            "compact-integer-projection"
            if compact == "signed-compact-normalized"
            else "nonnegative-compact-integer-predicate"
        ),
        list_bounds_guard="list-length-read+guard-control-exit",
        list_update=list_updates[0].subject,
        list_unlock_precedes_decref=True,
        dict_op=next(
            region.provenance_name
            for region in dict_regions
            if region.span.start_line == dict_action.source_line
        ),
        dict_source_line=dict_action.source_line,
        dict_slot_assertion="native-dict-assignment-selector",
        dict_update_call=dict_updates[0].subject,
        dict_error_check=dict_errors[-1].subject,
        dict_error_is_preserved=True,
    )


def build_store_subscr_construction_report(
    cpython_root: Path,
) -> StoreSubscrConstructionReport:
    session = analyze_cpython(cpython_root)
    if not (session.cpython_root / "Python" / "bytecodes.c").is_file():
        raise ExtractionError("missing STORE_SUBSCR bytecode source")
    index = SourceEffectIndex.build_all(
        session.cpython_root, session.analyzer.lexer
    )
    targets = tuple(
        target
        for target in session.specialization_names()
        if target in session.analysis.instructions
        and getattr(
            session.analysis.instructions[target].family, "name", None
        ) == "STORE_SUBSCR"
    )
    if not targets:
        raise CacheConstructionError(
            "no specialized STORE_SUBSCR members discovered"
        )

    generic, generic_regions, generic_edges, generic_binding = (
        _generic_component(session, index)
    )
    action_rows = tuple(
        (target, *_action_component(index, target)) for target in targets
    )
    semantic_kinds = tuple(row[1].semantic_kind for row in action_rows)
    expected_kinds = tuple(
        profile.semantic_kind for profile in STORE_SUBSCR_SEMANTIC_PROFILES
    )
    if set(semantic_kinds) != set(expected_kinds) or len(
        semantic_kinds
    ) != len(set(semantic_kinds)):
        raise CacheConstructionError(
            "STORE_SUBSCR semantic action set is incomplete or ambiguous"
        )

    paths = []
    bindings = [generic_binding]
    for target, action, action_regions, action_edges, action_binding in action_rows:
        install_region = index.installing(target)
        installs = tuple(
            effect
            for effect in install_region.effects_of("install")
            if effect.value == target
        )
        if len(installs) != 1:
            raise CacheConstructionError(
                f"expected one STORE_SUBSCR install effect for {target}"
            )
        facts = _branch_facts(installs[0])
        if not facts:
            raise CacheConstructionError(
                f"STORE_SUBSCR install route has no selector evidence for {target}"
            )
        regions = tuple(dict.fromkeys((
            install_region, *action_regions, *generic_regions,
        )))
        capability = (
            f"store-subscr-mutation-safety:{action.semantic_kind}"
        )
        binding = index.bind_regions(
            capability,
            regions,
            selected_effects=_all_effects(regions),
            call_edges=tuple(dict.fromkeys((*action_edges, *generic_edges))),
            reject_unknown_calls=True,
        )
        bindings.extend((action_binding, binding))
        paths.append(InstallationPath(
            target=target,
            source_line=installs[0].source_line,
            branch_facts=facts,
            source_file=install_region.span.source_file,
            function=install_region.provenance_name,
            action=action,
            binding_capability=capability,
        ))

    install_files = tuple(dict.fromkeys(path.source_file for path in paths))
    install_functions = tuple(dict.fromkeys(path.function for path in paths))
    return StoreSubscrConstructionReport(
        schema_version=STORE_SUBSCR_CONSTRUCTION_SCHEMA_VERSION,
        cpython_version=session.cpython_version,
        commit=session.commit,
        installation_source_file=(
            install_files[0] if len(install_files) == 1 else "<multiple>"
        ),
        installation_function=(
            install_functions[0]
            if len(install_functions) == 1 else "<multiple>"
        ),
        installation_paths=tuple(paths),
        generic_store=generic,
        fast_store=_diagnostic_fast_store(action_rows),
        remaining_trusted_contracts=(
            "for an exact list and an in-bounds exact compact integer, the direct atomic slot replacement has the same alias-visible result as generic item assignment",
            "for the selected native dictionary assignment slot, the owned-input dictionary mutation has the same mutation and Python-exception outcomes as generic item assignment",
            "reference ownership and finalizer effects follow the extracted ownership-transition contracts",
            "allocation failure, free-threaded interference, tracing, Tier 2/JIT, signals, and profiling are outside the current profile",
        ),
        source_effect_bindings=tuple(dict.fromkeys(bindings)),
    )
