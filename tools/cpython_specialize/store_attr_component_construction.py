from __future__ import annotations

"""Whole-source semantic construction evidence for STORE_ATTR."""

from dataclasses import asdict, dataclass, replace
from pathlib import Path
import re
from typing import Any

from .cache_construction import (
    CacheConstructionError,
    CacheField,
    _cache_layout,
    _execution_cache_reads,
    _significant,
)
from .extractor import ExtractionError, analyze_cpython, extract_from_session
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


STORE_ATTR_CONSTRUCTION_SCHEMA_VERSION = 3


@dataclass(frozen=True)
class StoreAttrSemanticProfile:
    semantic_kind: str
    variant_id: str
    rocq_kind: str
    required_action_contracts: tuple[str, ...]
    forbidden_action_contracts: tuple[str, ...]
    required_installer_contracts: tuple[str, ...]
    installation_invariant: str
    producer_consumer_protocol: str
    stability_protocol: str
    execution_protocol: str
    remaining_contract_indexes: tuple[int, ...]


STORE_ATTR_SEMANTIC_PROFILES = (
    StoreAttrSemanticProfile(
        semantic_kind="object-slot-mutation",
        variant_id="object-slot",
        rocq_kind="ObjectSlot",
        required_action_contracts=(
            "atomic-store", "guard-control-exit", "inline-cache-read",
            "stackref-ownership",
        ),
        forbidden_action_contracts=(
            "dict-entry-array-projection", "dict-invalidation-notification",
            "inline-values-projection", "insertion-order-transition",
        ),
        required_installer_contracts=(
            "atomic-store", "opcode-install", "type-readiness-predicate",
        ),
        installation_invariant=(
            "object-slot-descriptor+type-version+byte-offset"
        ),
        producer_consumer_protocol="attr-version+index-writer-reader-join",
        stability_protocol=(
            "recursive-type-version+descriptor-routing+mutation-layout"
        ),
        execution_protocol="locked-raw-slot-pointer-write",
        remaining_contract_indexes=(0, 1, 4),
    ),
    StoreAttrSemanticProfile(
        semantic_kind="managed-inline-mutation",
        variant_id="managed-inline",
        rocq_kind="ManagedInline",
        required_action_contracts=(
            "atomic-store", "guard-control-exit", "inline-cache-read",
            "inline-values-projection", "insertion-order-transition",
            "managed-dict-projection", "stackref-ownership",
        ),
        forbidden_action_contracts=(
            "dict-entry-array-projection", "dict-invalidation-notification",
        ),
        required_installer_contracts=(
            "atomic-store", "dict-index-lookup", "inline-values-projection",
            "opcode-install",
        ),
        installation_invariant=(
            "absent-descriptor+managed-inline+unmaterialized-dict+offset"
        ),
        producer_consumer_protocol="attr-version+index-writer-reader-join",
        stability_protocol=(
            "recursive-type-version+descriptor-routing+mutation-layout"
        ),
        execution_protocol="locked-inline-value-write+insertion-order",
        remaining_contract_indexes=(0, 2, 4),
    ),
    StoreAttrSemanticProfile(
        semantic_kind="materialized-dict-hint-mutation",
        variant_id="materialized-dict-hint",
        rocq_kind="MaterializedDictHint",
        required_action_contracts=(
            "atomic-store", "dict-entry-array-projection",
            "dict-invalidation-notification", "guard-control-exit",
            "indexed-static-read", "inline-cache-read",
            "managed-dict-projection", "stackref-ownership",
        ),
        forbidden_action_contracts=(
            "inline-values-projection", "insertion-order-transition",
        ),
        required_installer_contracts=(
            "atomic-store", "dict-index-lookup", "dict-layout-predicate",
            "opcode-install",
        ),
        installation_invariant=(
            "absent-descriptor+materialized-exact-dict+name-index-hint"
        ),
        producer_consumer_protocol="attr-version+index-writer-reader-join",
        stability_protocol=(
            "recursive-type-version+descriptor-routing+mutation-layout"
        ),
        execution_protocol=(
            "locked-existing-dict-value-write+modified-notification"
        ),
        remaining_contract_indexes=(0, 3, 4),
    ),
)


@dataclass(frozen=True)
class StoreAttrActionEvidence:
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
class CacheWrite:
    field_kind: str
    field: str
    value: str
    source_line: int


@dataclass(frozen=True)
class CacheBinding:
    field_kind: str
    field: str
    written_value: str
    writer_line: int
    reader_name: str
    reader_line: int
    offset: int
    size: int
    binding_capability: str


@dataclass(frozen=True)
class InstallationPath:
    target: str
    source_file: str
    function: str
    source_line: int
    branch_facts: tuple[BranchFact, ...]
    action: StoreAttrActionEvidence
    cache_writes: tuple[CacheWrite, ...]
    cache_bindings: tuple[CacheBinding, ...]
    route_binding_capability: str
    context_binding_capability: str


@dataclass(frozen=True)
class GenericStoreEvidence:
    source_file: str
    op: str
    source_line: int
    atomic_contract_ids: tuple[str, ...]
    source_effect_semantic_hash: str
    atomic_contract_hash: str
    source_content_hash: str
    interprocedural_dataflow_hash: str
    binding_capability: str


@dataclass(frozen=True)
class StoreAttrConstructionReport:
    schema_version: int
    cpython_version: str
    commit: str
    construction_source_file: str
    execution_source_file: str
    layout_source_file: str
    cache_layout: tuple[CacheField, ...]
    cache_size: int
    installation_paths: tuple[InstallationPath, ...]
    generic_store: GenericStoreEvidence
    remaining_trusted_contracts: tuple[str, ...]
    source_effect_bindings: tuple[SourceEvidenceBinding, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _all_effects(
    regions: tuple[SourceEffectRegion, ...],
) -> tuple[tuple[SourceEffectRegion, SourceEffect], ...]:
    return tuple(
        (region, effect) for region in regions for effect in region.effects
    )


def _contracts(regions: tuple[SourceEffectRegion, ...]) -> tuple[str, ...]:
    return tuple(sorted({
        effect.atomic_contract_id
        for region in regions
        for effect in region.effects
        if effect.atomic_contract_id is not None
    }))


def _fields(regions: tuple[SourceEffectRegion, ...]) -> tuple[str, ...]:
    return tuple(sorted({
        effect.field_kind
        for region in regions
        for effect in region.effects
        if effect.field_kind is not None
    }))


def _profile_for_action(
    regions: tuple[SourceEffectRegion, ...],
) -> StoreAttrSemanticProfile:
    contracts = frozenset(_contracts(regions))
    matches = tuple(
        profile for profile in STORE_ATTR_SEMANTIC_PROFILES
        if frozenset(profile.required_action_contracts) <= contracts
        and not frozenset(profile.forbidden_action_contracts) & contracts
    )
    if len(matches) != 1:
        raise CacheConstructionError(
            "STORE_ATTR action semantic profile is "
            + ("missing" if not matches else "ambiguous")
        )
    return matches[0]


def _action_component(
    index: SourceEffectIndex, target: str,
) -> tuple[
    StoreAttrActionEvidence,
    tuple[SourceEffectRegion, ...],
    tuple[SourceCallGraphEdge, ...],
    SourceEvidenceBinding,
]:
    action, regions, edges = index.action_graph(target, max_call_depth=2)
    profile = _profile_for_action(regions)
    binding = index.query_capability(ProofCapabilityQuery(
        capability="action-effect-profile",
        installed_target=target,
        required_atomic_contracts=profile.required_action_contracts,
        forbidden_atomic_contracts=profile.forbidden_action_contracts,
        required_field_kinds=("cache-index", "cache-version"),
        required_field_kind_counts=(("cache-index", 1), ("cache-version", 2)),
        max_call_depth=2,
        reject_unknown_calls=True,
    ))
    capability = f"store-attr-action-profile:{profile.semantic_kind}"
    binding = replace(binding, capability=capability)
    return (
        StoreAttrActionEvidence(
            semantic_kind=profile.semantic_kind,
            variant_id=profile.variant_id,
            rocq_kind=profile.rocq_kind,
            source_file=action.span.source_file,
            source_line=action.span.start_line,
            atomic_contract_ids=_contracts(regions),
            field_kinds=_fields(regions),
            source_effect_semantic_hash=binding.source_effect_semantic_hash,
            atomic_contract_hash=binding.atomic_contract_hash,
            source_content_hash=binding.source_content_hash,
            interprocedural_dataflow_hash=binding.interprocedural_binding_hash,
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
    instruction = session.analysis.instructions.get("STORE_ATTR")
    if instruction is None:
        raise CacheConstructionError("generic STORE_ATTR action is missing")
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
                    "exception-boundary", "generic-attribute-assignment",
                    "indexed-static-read", "stackref-ownership",
                ),
                max_call_depth=0,
                reject_unknown_calls=True,
            ))
            action, regions, edges = index.action_graph(target, max_call_depth=0)
        except SourceEffectError:
            continue
        candidates.append((action, regions, edges, binding))
    if len(candidates) != 1:
        raise CacheConstructionError(
            f"generic STORE_ATTR semantic component is ambiguous: {len(candidates)}"
        )
    action, regions, edges, binding = candidates[0]
    binding = replace(binding, capability="store-attr-generic-assignment")
    return (
        GenericStoreEvidence(
            source_file=action.span.source_file,
            op=action.provenance_name,
            source_line=action.span.start_line,
            atomic_contract_ids=_contracts(regions),
            source_effect_semantic_hash=binding.source_effect_semantic_hash,
            atomic_contract_hash=binding.atomic_contract_hash,
            source_content_hash=binding.source_content_hash,
            interprocedural_dataflow_hash=binding.interprocedural_binding_hash,
            binding_capability=binding.capability,
        ),
        regions,
        edges,
        binding,
    )


def _field_name(expression: str) -> str:
    members = re.findall(r"(?:->|\.)\s*([A-Za-z_]\w*)", expression)
    if members:
        return members[-1]
    identifiers = re.findall(r"[A-Za-z_]\w*", expression)
    if not identifiers:
        raise CacheConstructionError(
            f"STORE_ATTR cache field has no identity: {expression}"
        )
    return identifiers[-1]


def _installer_writes(
    installer: SourceEffectRegion, install: SourceEffect,
) -> tuple[tuple[CacheWrite, SourceEffect], ...]:
    candidates = []
    for effect in installer.effects:
        if effect.ordinal >= install.ordinal:
            continue
        if effect.kind == "write" and effect.field_kind == "cache-index":
            candidates.append((CacheWrite(
                field_kind="cache-index",
                field=_field_name(effect.subject),
                value=effect.value,
                source_line=effect.source_line,
            ), effect))
        elif (
            effect.kind == "call"
            and effect.atomic_contract_id == "atomic-store"
            and effect.field_kind == "cache-version"
            and len(effect.arguments) >= 2
        ):
            candidates.append((CacheWrite(
                field_kind="cache-version",
                field=_field_name(effect.arguments[0]),
                value=effect.arguments[1],
                source_line=effect.source_line,
            ), effect))
    by_kind: dict[str, list[tuple[CacheWrite, SourceEffect]]] = {}
    for candidate in candidates:
        by_kind.setdefault(candidate[0].field_kind, []).append(candidate)
    if set(by_kind) != {"cache-index", "cache-version"} or any(
        len(items) != 1 for items in by_kind.values()
    ):
        raise CacheConstructionError(
            "STORE_ATTR installer cache writes are missing or ambiguous"
        )
    return tuple(by_kind[kind][0] for kind in ("cache-version", "cache-index"))


def _discover_cache_layout(
    root: Path,
    lexer: Any,
    required_fields: frozenset[str],
    required_size: int,
    required_slots: frozenset[tuple[int, int]],
) -> tuple[str, tuple[CacheField, ...], int]:
    candidates = []
    for path in sorted((root / "Include").rglob("*.h")):
        text = path.read_text(errors="surrogateescape")
        if not all(field in text for field in required_fields):
            continue
        tokens = _significant(lexer.tokenize(text, filename=str(path)), lexer)
        type_names = tuple(
            tokens[index + 1].text
            for index, token in enumerate(tokens[:-2])
            if token.text == "}"
            and re.fullmatch(r"[A-Za-z_]\w*", tokens[index + 1].text)
            and tokens[index + 2].text == ";"
        )
        for type_name in type_names:
            try:
                layout, size = _cache_layout(tokens, type_name)
            except CacheConstructionError:
                continue
            if (
                size == required_size
                and required_fields <= {field.name for field in layout}
                and required_slots <= {(field.offset, field.size) for field in layout}
            ):
                candidates.append((str(path.relative_to(root)), layout, size))
    semantic = {
        (tuple((field.name, field.c_type, field.offset, field.size,
                field.alternative_group) for field in layout), size)
        for _, layout, size in candidates
    }
    if len(semantic) != 1:
        raise CacheConstructionError(
            "STORE_ATTR cache layout is missing or ambiguous: "
            f"{len(semantic)} semantic candidates"
        )
    signature = next(iter(semantic))
    return next(
        candidate for candidate in candidates
        if (tuple((field.name, field.c_type, field.offset, field.size,
                   field.alternative_group) for field in candidate[1]),
            candidate[2]) == signature
    )


def _branch_facts(effect: SourceEffect) -> tuple[BranchFact, ...]:
    return tuple(
        BranchFact(condition, effect.branch_directions[index] != "false")
        for index, condition in enumerate(effect.branch_conditions)
        if index < len(effect.branch_directions)
    )


def build_store_attr_construction_report(
    cpython_root: Path,
) -> StoreAttrConstructionReport:
    session = analyze_cpython(cpython_root)
    if not (session.cpython_root / "Python" / "bytecodes.c").is_file():
        raise ExtractionError("missing STORE_ATTR bytecode source")
    index = SourceEffectIndex.build_all(session.cpython_root, session.analyzer.lexer)
    targets = tuple(
        target for target in session.specialization_names()
        if target in session.analysis.instructions
        and getattr(session.analysis.instructions[target].family, "name", None)
        == "STORE_ATTR"
    )
    generic, generic_regions, generic_edges, generic_binding = (
        _generic_component(session, index)
    )
    action_rows = tuple(
        (target, *_action_component(index, target)) for target in targets
    )
    if (
        {row[1].semantic_kind for row in action_rows}
        != {profile.semantic_kind for profile in STORE_ATTR_SEMANTIC_PROFILES}
        or len(action_rows) != len(STORE_ATTR_SEMANTIC_PROFILES)
    ):
        raise CacheConstructionError(
            "STORE_ATTR semantic action set is incomplete or ambiguous"
        )

    preliminary = []
    all_fields = set()
    all_slots = set()
    for target, action, action_regions, action_edges, action_binding in action_rows:
        routes = index.installation_dataflow_routes(target, max_call_depth=4)
        if len(routes) != 1:
            raise CacheConstructionError(
                f"STORE_ATTR installation route for {target} is "
                + ("missing" if not routes else "ambiguous")
            )
        route = routes[0]
        profile = next(
            profile for profile in STORE_ATTR_SEMANTIC_PROFILES
            if profile.semantic_kind == action.semantic_kind
        )
        route_contracts = frozenset(_contracts(route.regions))
        if not frozenset(profile.required_installer_contracts) <= route_contracts:
            raise CacheConstructionError(
                f"STORE_ATTR installer capability changed for {target}"
            )
        writes = _installer_writes(route.installer_region, route.install_effect)
        rule = extract_from_session(session, target)
        reads = _execution_cache_reads(rule)
        if len(reads) != 2:
            raise CacheConstructionError(
                f"STORE_ATTR cache reads changed for {target}"
            )
        all_fields.update(write.field for write, _ in writes)
        all_slots.update((read.offset, read.size) for read in reads)
        preliminary.append((
            target, action, action_regions, action_edges, action_binding,
            route, writes, reads,
        ))

    required_size = max(offset + size for offset, size in all_slots)
    layout_file, layout, cache_size = _discover_cache_layout(
        session.cpython_root,
        session.analyzer.lexer,
        frozenset(all_fields),
        required_size,
        frozenset(all_slots),
    )

    paths = []
    source_bindings = [generic_binding]
    for (
        target, action, action_regions, action_edges, action_binding,
        route, writes, reads,
    ) in preliminary:
        bindings = []
        agreement_bindings = []
        action_reads = tuple(
            (region, effect)
            for region in action_regions
            for effect in region.effects
            if effect.atomic_contract_id == "inline-cache-read"
            and effect.field_kind in {"cache-index", "cache-version"}
        )
        for read in reads:
            fields = tuple(
                field for field in layout
                if (field.offset, field.size) == (read.offset, read.size)
            )
            if len(fields) != 1:
                raise CacheConstructionError(
                    f"STORE_ATTR layout join changed for {target}:{read.name}"
                )
            field = fields[0]
            write_matches = tuple(
                pair for pair in writes if pair[0].field == field.name
            )
            read_matches = tuple(
                pair for pair in action_reads
                if pair[1].source_line == read.source_line
                and pair[1].arguments == (str(read.size),)
            )
            if len(write_matches) != 1 or len(read_matches) != 1:
                raise CacheConstructionError(
                    f"STORE_ATTR producer/consumer join changed for {target}:{read.name}"
                )
            write, write_effect = write_matches[0]
            read_region, read_effect = read_matches[0]
            capability = (
                f"store-attr-cache-agreement:{action.semantic_kind}:"
                f"{write.field_kind}"
            )
            regions = tuple(dict.fromkeys((*route.regions, read_region)))
            agreement = index.bind_regions(
                capability,
                regions,
                selected_effects=(
                    (route.installer_region, write_effect),
                    (route.installer_region, route.install_effect),
                    (read_region, read_effect),
                ),
                call_edges=route.call_edges,
                reject_unknown_calls=True,
            )
            agreement_bindings.append(agreement)
            bindings.append(CacheBinding(
                field_kind=write.field_kind,
                field=field.name,
                written_value=write.value,
                writer_line=write.source_line,
                reader_name=read.name,
                reader_line=read.source_line,
                offset=read.offset,
                size=read.size,
                binding_capability=capability,
            ))

        route_capability = f"store-attr-install-route:{action.semantic_kind}"
        route_binding = replace(route.binding, capability=route_capability)
        context_capability = f"store-attr-context:{action.semantic_kind}"
        context_regions = tuple(dict.fromkeys((
            *route.regions, *action_regions, *generic_regions,
        )))
        context_binding = index.bind_regions(
            context_capability,
            context_regions,
            selected_effects=_all_effects(context_regions),
            call_edges=tuple(dict.fromkeys((
                *route.call_edges, *action_edges, *generic_edges,
            ))),
            reject_unknown_calls=True,
        )
        source_bindings.extend((
            action_binding, route_binding, *agreement_bindings, context_binding,
        ))
        paths.append(InstallationPath(
            target=target,
            source_file=route.installer_region.span.source_file,
            function=route.installer_region.provenance_name,
            source_line=route.install_effect.source_line,
            branch_facts=_branch_facts(route.install_effect),
            action=action,
            cache_writes=tuple(write for write, _ in writes),
            cache_bindings=tuple(bindings),
            route_binding_capability=route_capability,
            context_binding_capability=context_capability,
        ))

    construction_files = tuple(dict.fromkeys(path.source_file for path in paths))
    return StoreAttrConstructionReport(
        schema_version=STORE_ATTR_CONSTRUCTION_SCHEMA_VERSION,
        cpython_version=session.cpython_version,
        commit=session.commit,
        construction_source_file=(
            construction_files[0] if len(construction_files) == 1 else "<multiple>"
        ),
        execution_source_file=generic.source_file,
        layout_source_file=layout_file,
        cache_layout=layout,
        cache_size=cache_size,
        installation_paths=tuple(paths),
        generic_store=generic,
        remaining_trusted_contracts=(
            "descriptor-store-classification+type-version-invalidation",
            "object-slot-offset+raw-pointer-write",
            "managed-inline-layout+insertion-order",
            "managed-dict-routing+hint-name-index-stability",
            "reference-counting+free-threaded-lock-effects",
        ),
        source_effect_bindings=tuple(dict.fromkeys(source_bindings)),
    )
