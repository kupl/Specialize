from __future__ import annotations

"""Whole-source semantic construction evidence for LOAD_GLOBAL."""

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


LOAD_GLOBAL_CONSTRUCTION_SCHEMA_VERSION = 3


@dataclass(frozen=True)
class LoadGlobalSemanticProfile:
    semantic_kind: str
    variant_id: str
    namespace_projection_count: int
    cache_version_read_count: int
    installation_invariant: str
    producer_consumer_protocol: str


LOAD_GLOBAL_SEMANTIC_PROFILES = (
    LoadGlobalSemanticProfile(
        semantic_kind="globals-hit",
        variant_id="globals-hit",
        namespace_projection_count=1,
        cache_version_read_count=1,
        installation_invariant="exact-globals+name-present",
        producer_consumer_protocol="globals-version+index",
    ),
    LoadGlobalSemanticProfile(
        semantic_kind="builtins-fallback",
        variant_id="builtins-fallback",
        namespace_projection_count=2,
        cache_version_read_count=2,
        installation_invariant=(
            "exact-globals-absent+exact-builtins+name-present"
        ),
        producer_consumer_protocol=(
            "globals-version+builtins-version+index"
        ),
    ),
)


@dataclass(frozen=True)
class LoadGlobalActionComponentEvidence:
    semantic_kind: str
    variant_id: str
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


@dataclass(frozen=True)
class InstallationPath:
    target: str
    source_line: int
    branch_facts: tuple[BranchFact, ...]
    required_checks: tuple[str, ...]
    source_file: str
    function: str
    action: LoadGlobalActionComponentEvidence
    binding_capability: str


@dataclass(frozen=True)
class CacheWrite:
    target: str
    field: str
    value: str
    source_line: int


@dataclass(frozen=True)
class CacheBinding:
    target: str
    field: str
    written_value: str
    writer_line: int
    reader_uop: str
    reader_name: str
    offset: int
    size: int


@dataclass(frozen=True)
class GenericLoadEvidence:
    source_file: str
    op: str
    source_line: int
    helper_call: str
    helper_line: int
    error_check: str
    error_line: int
    atomic_contract_ids: tuple[str, ...]
    binding_capability: str


@dataclass(frozen=True)
class LoadGlobalConstructionReport:
    schema_version: int
    cpython_version: str
    commit: str
    construction_source_file: str
    layout_source_file: str
    bytecode_source_file: str
    construction_function: str
    wrapper_function: str
    wrapper_uses_two_object_critical_section: bool
    cache_layout: tuple[CacheField, ...]
    cache_size: int
    installation_paths: tuple[InstallationPath, ...]
    cache_writes: tuple[CacheWrite, ...]
    cache_bindings: tuple[CacheBinding, ...]
    generic_load: GenericLoadEvidence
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
    regions: tuple[SourceEffectRegion, ...],
) -> LoadGlobalSemanticProfile:
    namespace_count = sum(
        effect.atomic_contract_id == "namespace-projection"
        for region in regions
        for effect in region.effects
    )
    version_read_count = sum(
        effect.kind == "read"
        and effect.atomic_contract_id == "inline-cache-read"
        and effect.field_kind == "cache-version"
        for region in regions
        for effect in region.effects
    )
    matches = tuple(
        profile
        for profile in LOAD_GLOBAL_SEMANTIC_PROFILES
        if profile.namespace_projection_count == namespace_count
        and profile.cache_version_read_count == version_read_count
    )
    if len(matches) != 1:
        raise CacheConstructionError(
            "LOAD_GLOBAL action semantic profile is "
            + ("missing" if not matches else "ambiguous")
        )
    return matches[0]


def _action_component(
    index: SourceEffectIndex, target: str,
) -> tuple[
    LoadGlobalActionComponentEvidence,
    tuple[SourceEffectRegion, ...],
    tuple[SourceCallGraphEdge, ...],
    SourceEvidenceBinding,
]:
    action, regions, edges = index.action_graph(target, max_call_depth=2)
    profile = _profile(regions)
    binding = index.query_capability(ProofCapabilityQuery(
        capability="action-effect-profile",
        installed_target=target,
        required_atomic_contracts=(
            "atomic-load",
            "dict-entry-array-projection",
            "guard-control-exit",
            "namespace-projection",
            "stable-dict-entry-read",
            "stackref-ownership",
        ),
        required_atomic_contract_counts=((
            "namespace-projection", profile.namespace_projection_count,
        ),),
        required_field_kinds=("cache-field", "cache-version"),
        max_call_depth=2,
        reject_unknown_calls=True,
    ))
    capability = f"load-global-action-profile:{profile.semantic_kind}"
    binding = replace(binding, capability=capability)
    return (
        LoadGlobalActionComponentEvidence(
            semantic_kind=profile.semantic_kind,
            variant_id=profile.variant_id,
            source_file=action.span.source_file,
            source_line=action.span.start_line,
            atomic_contract_ids=_contract_ids(regions),
            field_kinds=_field_kinds(regions),
            source_effect_semantic_hash=binding.source_effect_semantic_hash,
            atomic_contract_hash=binding.atomic_contract_hash,
            source_content_hash=binding.source_content_hash,
            interprocedural_dataflow_hash=(
                binding.interprocedural_binding_hash
            ),
            installation_invariant=profile.installation_invariant,
            producer_consumer_protocol=profile.producer_consumer_protocol,
        ),
        regions,
        edges,
        binding,
    )


def _generic_component(
    session: Any, index: SourceEffectIndex,
) -> tuple[
    GenericLoadEvidence,
    tuple[SourceEffectRegion, ...],
    tuple[SourceCallGraphEdge, ...],
    SourceEvidenceBinding,
]:
    instruction = session.analysis.instructions.get("LOAD_GLOBAL")
    if instruction is None:
        raise CacheConstructionError("generic LOAD_GLOBAL action is missing")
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
                    "exception-boundary", "generic-global-lookup",
                    "namespace-projection",
                ),
                required_atomic_contract_counts=((
                    "namespace-projection", 2,
                ),),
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
            "generic LOAD_GLOBAL semantic component is ambiguous: "
            f"{len(candidates)}"
        )
    action, regions, edges, binding = candidates[0]
    binding = replace(binding, capability="load-global-generic-lookup")
    helper = next(
        effect
        for region in regions
        for effect in region.effects
        if effect.atomic_contract_id == "generic-global-lookup"
    )
    error = next(
        effect
        for region in regions
        for effect in region.effects
        if effect.atomic_contract_id == "exception-boundary"
    )
    if helper.ordinal >= error.ordinal:
        raise CacheConstructionError(
            "generic LOAD_GLOBAL lookup/error order changed"
        )
    return (
        GenericLoadEvidence(
            source_file=action.span.source_file,
            op=action.provenance_name,
            source_line=action.span.start_line,
            helper_call=helper.subject,
            helper_line=helper.source_line,
            error_check=error.subject,
            error_line=error.source_line,
            atomic_contract_ids=_contract_ids(regions),
            binding_capability=binding.capability,
        ),
        regions,
        edges,
        binding,
    )


def _field_name(subject: str) -> str:
    identifiers = re.findall(r"[A-Za-z_]\w*", subject)
    if not identifiers:
        raise CacheConstructionError(
            f"cache write has no structural field identity: {subject}"
        )
    return identifiers[-1]


def _path_effects(
    region: SourceEffectRegion, install: SourceEffect,
) -> tuple[SourceEffect, ...]:
    direction = install.branch_directions
    return tuple(
        effect
        for effect in region.effects
        if effect.ordinal <= install.ordinal
        and len(effect.branch_directions) <= len(direction)
        and direction[:len(effect.branch_directions)]
        == effect.branch_directions
    )


def _cache_writes(
    target: str, path_effects: tuple[SourceEffect, ...],
) -> tuple[CacheWrite, ...]:
    writes = tuple(
        effect
        for effect in path_effects
        if effect.kind == "write"
        and effect.field_kind in {"cache-index", "cache-version"}
        and "->" in effect.subject
    )
    if not writes:
        raise CacheConstructionError(
            f"LOAD_GLOBAL installation has no cache writes for {target}"
        )
    names = tuple(_field_name(effect.subject) for effect in writes)
    if len(names) != len(set(names)):
        raise CacheConstructionError(
            f"LOAD_GLOBAL cache writes are ambiguous for {target}"
        )
    return tuple(
        CacheWrite(
            target=target,
            field=_field_name(effect.subject),
            value=effect.value,
            source_line=effect.source_line,
        )
        for effect in writes
    )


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
        tokens = _significant(
            lexer.tokenize(text, filename=str(path)), lexer
        )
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
            names = {field.name for field in layout}
            slots = {(field.offset, field.size) for field in layout}
            if (
                size == required_size
                and required_fields <= names
                and required_slots <= slots
            ):
                candidates.append((
                    str(path.relative_to(root)), layout, size,
                ))
    semantic = {
        (
            tuple(
                (field.name, field.c_type, field.offset, field.size,
                 field.alternative_group)
                for field in layout
            ),
            size,
        )
        for _, layout, size in candidates
    }
    if len(semantic) != 1:
        raise CacheConstructionError(
            "LOAD_GLOBAL cache layout is missing or ambiguous: "
            f"{len(semantic)} semantic candidates"
        )
    chosen = next(
        item
        for item in candidates
        if (
            tuple(
                (field.name, field.c_type, field.offset, field.size,
                 field.alternative_group)
                for field in item[1]
            ),
            item[2],
        ) in semantic
    )
    return chosen


def _branch_facts(install: SourceEffect) -> tuple[BranchFact, ...]:
    return tuple(
        BranchFact(condition, install.branch_directions[index] != "false")
        for index, condition in enumerate(install.branch_conditions)
        if index < len(install.branch_directions)
    )


def build_load_global_construction_report(
    cpython_root: Path,
) -> LoadGlobalConstructionReport:
    session = analyze_cpython(cpython_root)
    if not (session.cpython_root / "Python" / "bytecodes.c").is_file():
        raise ExtractionError("missing LOAD_GLOBAL bytecode source")
    index = SourceEffectIndex.build_all(
        session.cpython_root, session.analyzer.lexer
    )
    targets = tuple(
        target
        for target in session.specialization_names()
        if target in session.analysis.instructions
        and getattr(
            session.analysis.instructions[target].family, "name", None
        ) == "LOAD_GLOBAL"
    )
    if not targets:
        raise CacheConstructionError(
            "no specialized LOAD_GLOBAL members discovered"
        )

    generic, generic_regions, generic_edges, generic_binding = (
        _generic_component(session, index)
    )
    action_rows = tuple(
        (target, *_action_component(index, target)) for target in targets
    )
    if {
        row[1].semantic_kind for row in action_rows
    } != {
        profile.semantic_kind for profile in LOAD_GLOBAL_SEMANTIC_PROFILES
    } or len(action_rows) != len(LOAD_GLOBAL_SEMANTIC_PROFILES):
        raise CacheConstructionError(
            "LOAD_GLOBAL semantic action set is incomplete or ambiguous"
        )

    installers = {index.installing(target) for target in targets}
    if len(installers) != 1:
        raise CacheConstructionError(
            "LOAD_GLOBAL specialized targets have different installers"
        )
    installer = next(iter(installers))
    wrappers = tuple(
        region
        for region in index.callers(installer)
        if sum(
            effect.atomic_contract_id == "critical-section"
            for effect in region.effects_of("call")
        ) == 2
    )
    if len(wrappers) != 1:
        raise CacheConstructionError(
            "LOAD_GLOBAL synchronized wrapper is missing or ambiguous"
        )
    wrapper = wrappers[0]
    critical = tuple(
        effect for effect in wrapper.effects_of("call")
        if effect.atomic_contract_id == "critical-section"
    )
    local = tuple(
        effect for effect in wrapper.effects_of("call")
        if effect.semantic_subject == "source-local-call"
    )
    between = tuple(
        effect for effect in local
        if critical[0].ordinal < effect.ordinal < critical[1].ordinal
    )
    if len(between) != 1:
        raise CacheConstructionError(
            "LOAD_GLOBAL wrapper critical-section ordering changed"
        )

    paths = []
    all_writes = []
    bindings = [generic_binding]
    path_rows = []
    for target, action, action_regions, action_edges, action_binding in action_rows:
        installs = tuple(
            effect for effect in installer.effects_of("install")
            if effect.value == target
        )
        if len(installs) != 1:
            raise CacheConstructionError(
                f"expected one LOAD_GLOBAL install effect for {target}"
            )
        install = installs[0]
        selected_installer_effects = _path_effects(installer, install)
        writes = _cache_writes(target, selected_installer_effects)
        all_writes.extend(writes)
        path_rows.append((
            target, action, action_regions, action_edges, action_binding,
            install, selected_installer_effects, writes,
        ))

    execution_reads = {
        target: tuple(
            read for read in _execution_cache_reads(
                extract_from_session(session, target)
            ) if read.name != "unused"
        )
        for target in targets
    }
    cache_size = max(
        read.offset + read.size
        for reads in execution_reads.values()
        for read in reads
    )
    required_fields = frozenset(write.field for write in all_writes)
    required_slots = frozenset(
        (read.offset, read.size)
        for reads in execution_reads.values()
        for read in reads
    )
    layout_file, layout, layout_size = _discover_cache_layout(
        session.cpython_root,
        session.analyzer.lexer,
        required_fields,
        cache_size,
        required_slots,
    )
    layout_by_slot = {
        (field.offset, field.size): field for field in layout
    }
    cache_bindings = []
    for (
        target, action, action_regions, action_edges, action_binding,
        install, selected_installer_effects, writes,
    ) in path_rows:
        writes_by_field = {write.field: write for write in writes}
        target_bindings = []
        for read in execution_reads[target]:
            field = layout_by_slot.get((read.offset, read.size))
            if field is None or field.name not in writes_by_field:
                raise CacheConstructionError(
                    f"LOAD_GLOBAL cache producer/consumer mismatch for {target}"
                )
            write = writes_by_field[field.name]
            target_bindings.append(CacheBinding(
                target=target,
                field=field.name,
                written_value=write.value,
                writer_line=write.source_line,
                reader_uop=read.uop,
                reader_name=read.name,
                offset=read.offset,
                size=read.size,
            ))
        if {item.field for item in target_bindings} != set(writes_by_field):
            raise CacheConstructionError(
                f"LOAD_GLOBAL has an unconsumed cache write for {target}"
            )
        cache_bindings.extend(target_bindings)
        regions = tuple(dict.fromkeys((
            installer, wrapper, *action_regions, *generic_regions,
        )))
        capability = f"load-global-cache-safety:{action.semantic_kind}"
        selected = (
            *((installer, effect) for effect in selected_installer_effects),
            *_all_effects((wrapper, *action_regions, *generic_regions)),
        )
        binding = index.bind_regions(
            capability,
            regions,
            selected_effects=selected,
            call_edges=tuple(dict.fromkeys((
                *action_edges, *generic_edges,
            ))),
            reject_unknown_calls=True,
        )
        bindings.extend((action_binding, binding))
        paths.append(InstallationPath(
            target=target,
            source_line=install.source_line,
            branch_facts=_branch_facts(install),
            required_checks=install.branch_conditions,
            source_file=installer.span.source_file,
            function=installer.provenance_name,
            action=action,
            binding_capability=capability,
        ))

    return LoadGlobalConstructionReport(
        schema_version=LOAD_GLOBAL_CONSTRUCTION_SCHEMA_VERSION,
        cpython_version=session.cpython_version,
        commit=session.commit,
        construction_source_file=installer.span.source_file,
        layout_source_file=layout_file,
        bytecode_source_file=generic.source_file,
        construction_function=installer.provenance_name,
        wrapper_function=wrapper.provenance_name,
        wrapper_uses_two_object_critical_section=True,
        cache_layout=layout,
        cache_size=layout_size,
        installation_paths=tuple(paths),
        cache_writes=tuple(all_writes),
        cache_bindings=tuple(cache_bindings),
        generic_load=generic,
        remaining_trusted_contracts=(
            "a nonzero watched dictionary keys version changes whenever name-to-index routing or globals absence changes",
            "the cached index selected at installation continues to denote the bytecode name while the corresponding keys version matches",
            "the generic global-lookup boundary implements ordered globals-then-builtins lookup with the modeled NameError outcome",
            "lazy-import resolution, reference ownership, allocation failure, free-threaded retry, tracing, profiling, Tier 2/JIT, and signals are outside the current profile",
        ),
        source_effect_bindings=tuple(dict.fromkeys(bindings)),
    )
