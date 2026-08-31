from __future__ import annotations

"""Name-independent source evidence for SEND specialization.

Opcode spellings are extraction join keys only.  C providers are selected by
whole-source effect capabilities and every selected action is bound as a full,
fail-closed SourceEffectIR slice.
"""

from dataclasses import asdict, dataclass, replace
from pathlib import Path
from typing import Any, Iterable

from .cache_construction import CacheConstructionError
from .extractor import (
    ExtractionError,
    analyze_cpython,
    analyze_cpython_source_file,
)
from .installations import BranchFact
from .source_effect_ir import (
    CapabilityQuery,
    GuardSelectedBranchQuery,
    ProofCapabilityQuery,
    SourceCallGraphEdge,
    SourceEffect,
    SourceEffectError,
    SourceEffectIndex,
    SourceEffectRegion,
    SourceEvidenceBinding,
)


SEND_CONSTRUCTION_SCHEMA_VERSION = 3


@dataclass(frozen=True)
class SendSemanticProfile:
    semantic_kind: str
    variant_id: str
    rocq_kind: str
    required_atomic_contracts: tuple[str, ...]
    forbidden_atomic_contracts: tuple[str, ...]
    required_field_kinds: tuple[str, ...]
    installation_invariant: str
    producer_consumer_protocol: str
    stability_protocol: str
    execution_protocol: str
    remaining_contract_index: int


SEND_SEMANTIC_PROFILES = (
    SendSemanticProfile(
        semantic_kind="generator-frame-entry",
        variant_id="generator-frame-entry",
        rocq_kind="SendGen",
        required_atomic_contracts=(
            "frame-stack-transition", "stackref-heap-safe",
        ),
        forbidden_atomic_contracts=(
            "async-generator-send-boundary", "iterator-boundary",
            "tagged-index-codec",
        ),
        required_field_kinds=(
            "recursion-counter",
            "exception-link-state",
            "return-offset",
            "current-frame",
            "frame-previous-link",
        ),
        installation_invariant="exact-generator-or-coroutine-first-selector",
        producer_consumer_protocol=(
            "generic-send-generator-first+inlined-frame-dispatch"
        ),
        stability_protocol=(
            "runtime-no-pep523+recursion-budget+"
            "exact-generator-or-coroutine+execution-claim"
        ),
        execution_protocol=(
            "generator-frame-push+exception-state-link+return-offset+recursion-accounting"
        ),
        remaining_contract_index=2,
    ),
    SendSemanticProfile(
        semantic_kind="virtual-indexed-send",
        variant_id="virtual-indexed-send",
        rocq_kind="SendVirtual",
        required_atomic_contracts=(
            "control-transfer", "exception-boundary", "iterator-boundary",
            "iterator-none-predicate", "tagged-index-codec",
        ),
        forbidden_atomic_contracts=(
            "async-generator-send-boundary", "frame-stack-transition",
        ),
        required_field_kinds=("iterator-state",),
        installation_invariant=(
            "generator-selector-false+iteritem-slot-present"
        ),
        producer_consumer_protocol=(
            "tagged-get-iter-marker+generic-virtual-before-pyiter-send"
        ),
        stability_protocol=(
            "runtime-none-value+non-null-tagged-index+type-slot-stability"
        ),
        execution_protocol=(
            "iteritem-index-step+tagged-index-update+return-or-oparg-transfer"
        ),
        remaining_contract_index=3,
    ),
    SendSemanticProfile(
        semantic_kind="async-generator-asend",
        variant_id="async-generator-asend",
        rocq_kind="SendAsyncGen",
        required_atomic_contracts=(
            "async-generator-send-boundary", "control-transfer",
            "exception-boundary",
        ),
        forbidden_atomic_contracts=(
            "frame-stack-transition", "iterator-boundary",
            "tagged-index-codec",
        ),
        required_field_kinds=(),
        installation_invariant=(
            "generator-selector-false+iteritem-slot-absent+exact-async-asend"
        ),
        producer_consumer_protocol=(
            "await-null-marker+generic-pyiter-send-fallback"
        ),
        stability_protocol=(
            "runtime-exact-async-asend+null-marker-protocol+type-stability"
        ),
        execution_protocol=(
            "async-send-helper+marker-forward+return-or-oparg-transfer"
        ),
        remaining_contract_index=4,
    ),
)


@dataclass(frozen=True)
class SendActionComponentEvidence:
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
    remaining_contract_index: int


@dataclass(frozen=True)
class InstallationPath:
    target: str
    source_line: int
    branch_facts: tuple[BranchFact, ...]
    source_file: str
    function: str
    action: SendActionComponentEvidence
    binding_capability: str
    generic_binding_capability: str
    generic_atomic_contract_ids: tuple[str, ...]


@dataclass(frozen=True)
class GenericSendEvidence:
    source_file: str
    op: str
    op_source_line: int
    generator_condition: str
    generator_condition_line: int
    dispatches_inlined_frame: bool
    virtual_condition: str
    virtual_condition_line: int
    virtual_helper_call: str
    distinguishes_virtual_error_from_return: bool
    iter_send_call: str
    iter_send_is_virtual_else: bool
    distinguishes_send_error_from_return: bool
    atomic_contract_ids: tuple[str, ...]
    field_kinds: tuple[str, ...]
    binding_capability: str


@dataclass(frozen=True)
class MarkerOriginEvidence:
    get_iter_function: str
    get_iter_tagged_zero_line: int
    await_codegen_function: str
    await_case_line: int
    await_null_push_line: int
    await_sequence: str
    marker_kind: str
    retained_null_marker: bool
    atomic_contract_ids: tuple[str, ...]
    binding_capabilities: tuple[str, ...]


@dataclass(frozen=True)
class SendConstructionReport:
    schema_version: int
    cpython_version: str
    commit: str
    installation_source_file: str
    installation_function: str
    installation_paths: tuple[InstallationPath, ...]
    generic_send: GenericSendEvidence
    marker_origin: MarkerOriginEvidence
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
    contracts: tuple[str, ...], fields: tuple[str, ...]
) -> SendSemanticProfile:
    contract_set = frozenset(contracts)
    field_set = frozenset(fields)
    matches = tuple(
        profile
        for profile in SEND_SEMANTIC_PROFILES
        if frozenset(profile.required_atomic_contracts) <= contract_set
        and not frozenset(profile.forbidden_atomic_contracts) & contract_set
        and frozenset(profile.required_field_kinds) <= field_set
    )
    if len(matches) != 1:
        raise CacheConstructionError(
            "SEND action semantic profile is "
            + ("missing" if not matches else "ambiguous")
        )
    return matches[0]


def _action_component(
    index: SourceEffectIndex, target: str
) -> tuple[
    SendActionComponentEvidence,
    tuple[SourceEffectRegion, ...],
    tuple[SourceCallGraphEdge, ...],
    SourceEvidenceBinding,
]:
    action, regions, edges = index.action_graph(target, max_call_depth=2)
    contracts = _contract_ids(regions)
    fields = _field_kinds(regions)
    profile = _profile(contracts, fields)
    binding = index.query_capability(ProofCapabilityQuery(
        capability="action-effect-profile",
        installed_target=target,
        required_atomic_contracts=profile.required_atomic_contracts,
        forbidden_atomic_contracts=profile.forbidden_atomic_contracts,
        required_field_kinds=profile.required_field_kinds,
        max_call_depth=2,
        reject_unknown_calls=True,
    ))
    capability = f"send-action-effect-profile:{profile.semantic_kind}"
    binding = replace(binding, capability=capability)
    component = SendActionComponentEvidence(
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
        interprocedural_dataflow_hash=binding.interprocedural_binding_hash,
        installation_invariant=profile.installation_invariant,
        producer_consumer_protocol=profile.producer_consumer_protocol,
        stability_protocol=profile.stability_protocol,
        execution_protocol=profile.execution_protocol,
        remaining_contract_index=profile.remaining_contract_index,
    )
    return component, regions, edges, binding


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


def _generic_component(
    session: Any, index: SourceEffectIndex
) -> tuple[
    GenericSendEvidence,
    tuple[SourceEffectRegion, ...],
    tuple[SourceCallGraphEdge, ...],
    SourceEvidenceBinding,
]:
    instruction = session.analysis.instructions.get("SEND")
    if instruction is None:
        raise CacheConstructionError("generic SEND action is missing")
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
                    "frame-stack-transition", "iterator-none-predicate",
                    "control-transfer", "exception-boundary",
                ),
                required_field_kinds=("iterator-state",),
                minimum_branches=5,
                max_call_depth=0,
                reject_unknown_calls=True,
            ))
            action, regions, edges = index.action_graph(
                target, max_call_depth=0
            )
        except (CacheConstructionError, SourceEffectError):
            continue
        candidates.append((action, regions, edges, binding))
    if len(candidates) != 1:
        raise CacheConstructionError(
            f"generic SEND semantic component is ambiguous: {len(candidates)}"
        )
    action, regions, edges, binding = candidates[0]
    capability = "send-generic-dispatch-profile"
    binding = replace(binding, capability=capability)
    contracts = _contract_ids(regions)
    fields = _field_kinds(regions)
    branches = tuple(action.effects_of("branch"))
    return (
        GenericSendEvidence(
            source_file=action.span.source_file,
            op=action.provenance_name,
            op_source_line=action.span.start_line,
            generator_condition=(branches[0].value if branches else ""),
            generator_condition_line=(
                branches[0].source_line if branches else action.span.start_line
            ),
            dispatches_inlined_frame=bool(
                {"frame-entry", "checked-frame-dispatch"} & set(contracts)
            ),
            virtual_condition=(branches[1].value if len(branches) > 1 else ""),
            virtual_condition_line=(
                branches[1].source_line
                if len(branches) > 1 else action.span.start_line
            ),
            virtual_helper_call="iterator-boundary",
            distinguishes_virtual_error_from_return=(
                "exception-boundary" in contracts
                and "control-transfer" in contracts
            ),
            iter_send_call="iterator-boundary",
            iter_send_is_virtual_else=True,
            distinguishes_send_error_from_return=(
                "exception-boundary" in contracts
                and "control-transfer" in contracts
            ),
            atomic_contract_ids=contracts,
            field_kinds=fields,
            binding_capability=capability,
        ),
        regions,
        edges,
        binding,
    )


def _guard_selected_generator_branch(
    index: SourceEffectIndex,
    regions: tuple[SourceEffectRegion, ...],
) -> tuple[SourceEvidenceBinding, tuple[str, ...]]:
    """Bind only the generic true branch that performs frame dispatch.

    The selector is semantic: a top-level branch must uniquely contain the
    checked frame-dispatch and generator-frame effects on its true edge.  No
    SEND_GEN opcode spelling or fixed source line participates in selection.
    The exact content receipt is accepted only when the chosen prefix and
    branch body form one contiguous source slice, so unrelated later SEND
    cases cannot enter the evidence hash.
    """

    capability = "send-generic-selected-branch:generator-frame-entry"
    try:
        selected, binding = index.bind_guard_selected_branch(
            capability,
            regions,
            GuardSelectedBranchQuery(
                required_descendant_atomic_contracts=(
                    "checked-frame-dispatch",
                    "frame-stack-transition",
                ),
                required_selected_atomic_contracts=(
                    "exact-type-projection",
                    "generator-frame-predicate",
                    "stackref-heap-safe",
                    "checked-frame-dispatch",
                    "frame-stack-transition",
                ),
                forbidden_selected_atomic_contracts=(
                    "async-generator-send-boundary",
                    "iterator-boundary",
                ),
                prefix_policy="unconditioned-to-first-descendant",
                require_contiguous_span=True,
            ),
            reject_unknown_calls=True,
            purpose="generic SEND checked-frame branch",
        )
    except SourceEffectError as error:
        raise CacheConstructionError(str(error)) from error
    return binding, selected.selected_atomic_contracts


def _guard_selected_generator_component(
    session: Any,
    index: SourceEffectIndex,
) -> tuple[
    GenericSendEvidence,
    tuple[SourceEffectRegion, ...],
    tuple[SourceCallGraphEdge, ...],
    SourceEvidenceBinding,
]:
    """Discover only the generic branch needed by generator SEND.

    This intentionally does not require the virtual or ordinary iterator
    branches of the enclosing generic opcode to have reviewed semantics.
    Their effects remain parsed provenance, but they are outside both the
    selected binding and its semantic/content hashes.
    """

    instruction = session.analysis.instructions.get("SEND")
    if instruction is None:
        raise CacheConstructionError("generic SEND action is missing")
    candidates = []
    for part in instruction.parts:
        target = getattr(part, "name", None)
        if target is None:
            continue
        try:
            action, regions, edges = index.action_graph(
                target, max_call_depth=0
            )
            binding, contracts = _guard_selected_generator_branch(
                index, regions
            )
        except Exception:
            continue
        selected_effects = []
        for semantic_hash, ordinal, kind in binding.selected_effects:
            owners = tuple(
                region
                for region in regions
                if region.semantic_hash == semantic_hash
                and ordinal < len(region.effects)
                and region.effects[ordinal].kind == kind
            )
            if len(owners) != 1:
                selected_effects = []
                break
            selected_effects.append(owners[0].effects[ordinal])
        if len(selected_effects) != len(binding.selected_effects):
            continue
        branches = tuple(
            effect
            for effect in selected_effects
            if effect.kind == "branch" and not effect.branch_conditions
        )
        if len(branches) != 1:
            continue
        candidates.append((
            action,
            regions,
            edges,
            binding,
            contracts,
            tuple(selected_effects),
            branches[0],
        ))
    if len(candidates) != 1:
        raise CacheConstructionError(
            "guard-selected generator SEND component is ambiguous: "
            f"{len(candidates)}"
        )
    (
        action,
        regions,
        edges,
        binding,
        contracts,
        selected_effects,
        branch,
    ) = candidates[0]
    fields = tuple(sorted({
        effect.field_kind
        for effect in selected_effects
        if effect.field_kind is not None
    }))
    return (
        GenericSendEvidence(
            source_file=action.span.source_file,
            op=action.provenance_name,
            op_source_line=action.span.start_line,
            generator_condition=branch.value,
            generator_condition_line=branch.source_line,
            dispatches_inlined_frame=True,
            virtual_condition="",
            virtual_condition_line=0,
            virtual_helper_call="",
            distinguishes_virtual_error_from_return=False,
            iter_send_call="",
            iter_send_is_virtual_else=False,
            distinguishes_send_error_from_return=False,
            atomic_contract_ids=contracts,
            field_kinds=fields,
            binding_capability=binding.capability,
        ),
        regions,
        edges,
        binding,
    )


def _await_marker(
    index: SourceEffectIndex,
) -> tuple[MarkerOriginEvidence, tuple[SourceEvidenceBinding, ...]]:
    prefix = (
        "await-expression-case", "await-value-compilation",
        "bytecode-emit-get-awaitable",
    )
    suffix = ("bytecode-emit-none-marker", "bytecode-emit-yield-from")
    alternatives = (
        (True, (*prefix, "bytecode-emit-null-marker", *suffix), ()),
        (False, (*prefix, *suffix), ("bytecode-emit-null-marker",)),
    )
    matches = []
    for retained, ordered, forbidden in alternatives:
        try:
            binding = index.query_capability(ProofCapabilityQuery(
                capability="ordered-atomic-sequence",
                required_atomic_contracts=ordered,
                forbidden_atomic_contracts=forbidden,
                ordered_atomic_contracts=ordered,
                reject_unknown_calls=True,
            ))
        except Exception:
            continue
        matches.append((retained, ordered, binding))
    if len(matches) != 1:
        raise CacheConstructionError(
            f"await marker producer is ambiguous: {len(matches)}"
        )
    retained, ordered, binding = matches[0]
    binding = replace(binding, capability="send-await-marker-production")
    span = binding.source_spans[0]
    marker = MarkerOriginEvidence(
        get_iter_function="",
        get_iter_tagged_zero_line=0,
        await_codegen_function=(
            f"{span.source_file}:{span.start_line}-{span.end_line}"
        ),
        await_case_line=span.start_line,
        await_null_push_line=span.start_line if retained else 0,
        await_sequence="+".join(ordered),
        marker_kind=(
            "retained-null-await-marker"
            if retained else "consuming-none-await-marker"
        ),
        retained_null_marker=retained,
        atomic_contract_ids=ordered,
        binding_capabilities=(binding.capability,),
    )
    return marker, (binding,)


def _iterator_marker(
    index: SourceEffectIndex,
) -> tuple[SourceEffectRegion, SourceEvidenceBinding]:
    region = index.unique(CapabilityQuery(
        region_kinds=("function",),
        required_atomic_contracts=(
            "iterator-producer", "stackref-ownership", "tagged-index-codec",
        ),
        minimum_branches=2,
        minimum_returns=2,
        reject_unknown_calls=True,
    ), purpose="SEND tagged iterator marker producer")
    binding = index.bind_regions(
        "send-iterator-marker-production",
        (region,),
        selected_effects=_all_effects((region,)),
        reject_unknown_calls=True,
    )
    return region, binding


def build_send_construction_report(
    cpython_root: Path,
    *,
    bytecodes_source: Path | None = None,
    selected_targets: Iterable[str] | None = None,
) -> SendConstructionReport:
    session = (
        analyze_cpython(cpython_root)
        if bytecodes_source is None
        else analyze_cpython_source_file(cpython_root, bytecodes_source)
    )
    addressed_bytecodes = (
        session.cpython_root / "Python" / "bytecodes.c"
        if bytecodes_source is None
        else bytecodes_source.resolve()
    )
    if not addressed_bytecodes.is_file():
        raise ExtractionError("missing SEND bytecode source")
    index = SourceEffectIndex.build_all(
        session.cpython_root,
        session.analyzer.lexer,
        source_overrides=(
            {"Python/bytecodes.c": addressed_bytecodes}
            if bytecodes_source is not None
            else None
        ),
    )
    discovered_targets = tuple(
        target
        for target in session.specialization_names()
        if target in session.analysis.instructions
        and getattr(
            session.analysis.instructions[target].family, "name", None
        ) == "SEND"
    )
    requested_targets = (
        None
        if selected_targets is None
        else tuple(dict.fromkeys(selected_targets))
    )
    if requested_targets is not None and not requested_targets:
        raise CacheConstructionError(
            "selected SEND construction target set is empty"
        )
    requested_set = (
        frozenset(requested_targets)
        if requested_targets is not None
        else None
    )
    targets = tuple(
        target
        for target in discovered_targets
        if requested_set is None or target in requested_set
    )
    if not targets:
        raise CacheConstructionError("no specialized SEND members discovered")
    if (
        requested_targets is not None
        and set(targets) != set(requested_targets)
    ):
        missing = sorted(set(requested_targets) - set(targets))
        raise CacheConstructionError(
            "selected SEND member(s) are not discovered: "
            + ", ".join(missing)
        )
    await_marker, marker_bindings = _await_marker(index)
    paths = []
    selected_kinds = set()
    iterator_marker_region = None
    iterator_marker_binding = None
    action_rows = []
    for target in targets:
        action_rows.append((target, *_action_component(index, target)))
        selected_kinds.add(action_rows[-1][1].semantic_kind)
    if (
        requested_targets is not None
        and selected_kinds == {"generator-frame-entry"}
    ):
        generic, generic_regions, generic_edges, generic_binding = (
            _guard_selected_generator_component(session, index)
        )
    else:
        generic, generic_regions, generic_edges, generic_binding = (
            _generic_component(session, index)
        )
    bindings = [generic_binding, *marker_bindings]
    if "virtual-indexed-send" in selected_kinds:
        iterator_marker_region, iterator_marker_binding = _iterator_marker(index)
        bindings.append(iterator_marker_binding)
        await_marker = replace(
            await_marker,
            get_iter_function=iterator_marker_region.provenance_name,
            get_iter_tagged_zero_line=iterator_marker_region.span.start_line,
            marker_kind=(
                await_marker.marker_kind + "+tagged-iterator-marker"
            ),
            atomic_contract_ids=tuple(dict.fromkeys((
                *await_marker.atomic_contract_ids,
                *_contract_ids((iterator_marker_region,)),
            ))),
            binding_capabilities=tuple(dict.fromkeys((
                *await_marker.binding_capabilities,
                iterator_marker_binding.capability,
            ))),
        )

    for target, action, action_regions, action_edges, action_binding in action_rows:
        install_region = index.installing(target)
        installs = tuple(
            effect for effect in install_region.effects_of("install")
            if effect.value == target
        )
        if len(installs) != 1:
            raise CacheConstructionError(
                f"expected one SEND install effect for {target}"
            )
        facts = _branch_facts(installs[0])
        if not facts:
            raise CacheConstructionError(
                f"SEND install route has no selector evidence for {target}"
            )
        capability = f"send-install-context:{action.semantic_kind}"
        binding = index.bind_regions(
            capability,
            (install_region,),
            selected_effects=_all_effects((install_region,)),
            reject_unknown_calls=True,
        )
        if action.semantic_kind == "generator-frame-entry":
            selected_generic, generic_contracts = (
                _guard_selected_generator_branch(index, generic_regions)
            )
        else:
            selected_generic = generic_binding
            generic_contracts = generic.atomic_contract_ids
        bindings.extend((action_binding, binding, selected_generic))
        paths.append(InstallationPath(
            target=target,
            source_line=installs[0].source_line,
            branch_facts=facts,
            source_file=install_region.span.source_file,
            function=install_region.provenance_name,
            action=action,
            binding_capability=capability,
            generic_binding_capability=selected_generic.capability,
            generic_atomic_contract_ids=generic_contracts,
        ))

    install_files = tuple(dict.fromkeys(path.source_file for path in paths))
    install_functions = tuple(dict.fromkeys(path.function for path in paths))
    return SendConstructionReport(
        schema_version=SEND_CONSTRUCTION_SCHEMA_VERSION,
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
        generic_send=generic,
        marker_origin=await_marker,
        remaining_trusted_contracts=(
            "reachable SEND stacks preserve the selected iterator/await marker protocol",
            "runtime type slots still correspond to the type selected by the specialization installer",
            "generator frame push and resumption has the modeled yield/return/error behavior",
            "the virtual iterator boundary has the modeled indexed behavior",
            "the async-generator send boundary has the modeled outcomes",
        ),
        source_effect_bindings=tuple(dict.fromkeys(bindings)),
    )
