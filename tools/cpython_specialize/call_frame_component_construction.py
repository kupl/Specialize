from __future__ import annotations

"""Whole-source semantic construction evidence for Python-frame CALLs.

Provider functions are discovered from opcode-install dataflow and action
effects.  Their concrete names are retained only in source provenance.
"""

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
    SourceCallGraphEdge,
    SourceEffect,
    SourceEffectError,
    SourceEffectIndex,
    SourceEffectRegion,
    SourceEvidenceBinding,
)


CALL_FRAME_CONSTRUCTION_SCHEMA_VERSION = 2


@dataclass(frozen=True)
class CallFrameProfile:
    semantic_kind: str
    variant_id: str
    requires_exception_boundary: bool
    requires_bound_expansion: bool
    installation_invariant: str
    execution_protocol: str
    frame_contract_index: int


CALL_FRAME_PROFILES = (
    CallFrameProfile(
        "direct-exact-frame", "direct-exact", False, False,
        "exact-python-function+exact-arity+unbound-selector",
        "unchecked-exact-argument-frame-transfer", 1,
    ),
    CallFrameProfile(
        "bound-exact-frame", "bound-exact", False, True,
        "exact-bound-method+exact-python-function+exact-arity-selector",
        "bound-method-expansion+unchecked-exact-argument-frame-transfer", 1,
    ),
    CallFrameProfile(
        "direct-general-frame", "direct-general", True, False,
        "exact-python-function+general-arity+unbound-selector",
        "general-argument-binding+python-exception+frame-transfer", 2,
    ),
    CallFrameProfile(
        "bound-general-frame", "bound-general", True, True,
        "exact-bound-method+exact-python-function+general-arity-selector",
        "bound-method-expansion+general-binding+python-exception+frame-transfer", 2,
    ),
)


@dataclass(frozen=True)
class CallFrameRuleEvidence:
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
    action_atomic_contracts: tuple[str, ...]
    action_field_kinds: tuple[str, ...]
    installer_source_file: str
    installer_function: str
    installer_line: int
    installation_branch_facts: tuple[BranchFact, ...]
    cache_field: str
    cache_value: str
    cache_writer_line: int
    cache_reader_line: int
    cache_offset: int
    cache_size: int
    installation_invariant: str
    execution_protocol: str
    frame_contract_index: int
    action_binding_capability: str
    route_binding_capability: str
    cache_binding_capability: str
    context_binding_capability: str


@dataclass(frozen=True)
class GenericCallEvidence:
    source_file: str
    source_line: int
    atomic_contract_ids: tuple[str, ...]
    binding_capability: str


@dataclass(frozen=True)
class PythonFrameCallConstructionReport:
    schema_version: int
    cpython_version: str
    commit: str
    layout_source_file: str
    cache_layout: tuple[CacheField, ...]
    cache_size: int
    rules: tuple[CallFrameRuleEvidence, ...]
    generic_call: GenericCallEvidence
    invalidation_binding_capability: str
    remaining_trusted_contracts: tuple[str, ...]
    source_effect_bindings: tuple[SourceEvidenceBinding, ...]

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


def _profile(regions: tuple[SourceEffectRegion, ...]) -> CallFrameProfile:
    contracts = frozenset(_contracts(regions))
    fields = frozenset(_fields(regions))
    required = {
        "frame-entry", "guard-control-exit", "inline-cache-read",
    }
    if not required <= contracts or not {
        "cache-version", "recursion-counter",
    } <= fields or "atomic-load" in contracts:
        raise CacheConstructionError("CALL frame action capability is incomplete")
    has_exception = "exception-boundary" in contracts
    has_bound_expansion = "stackref-ownership" in contracts
    matches = tuple(
        profile for profile in CALL_FRAME_PROFILES
        if profile.requires_exception_boundary == has_exception
        and profile.requires_bound_expansion == has_bound_expansion
    )
    if len(matches) != 1:
        raise CacheConstructionError("CALL frame semantic profile is ambiguous")
    profile = matches[0]
    if not profile.requires_exception_boundary:
        frame_entries = tuple(
            effect
            for region in regions
            for effect in region.effects
            if effect.atomic_contract_id == "frame-entry"
        )
        if (
            len(frame_entries) != 1
            or len(frame_entries[0].semantic_arguments) < 3
            or "+" not in frame_entries[0].semantic_arguments[2]
        ):
            raise CacheConstructionError(
                "exact CALL frame-entry arity no longer combines explicit "
                "arguments with the optional receiver"
            )
    return profile


def _branch_facts(effect: SourceEffect) -> tuple[BranchFact, ...]:
    return tuple(
        BranchFact(condition, effect.branch_directions[index] != "false")
        for index, condition in enumerate(effect.branch_conditions)
        if index < len(effect.branch_directions)
    )


def _field_name(expression: str) -> str:
    members = re.findall(r"(?:->|\.)\s*([A-Za-z_]\w*)", expression)
    if members:
        return members[-1]
    identifiers = re.findall(r"[A-Za-z_]\w*", expression)
    if not identifiers:
        raise CacheConstructionError(f"CALL cache field has no identity: {expression}")
    return identifiers[-1]


def _discover_cache_layout(
    root: Path,
    lexer: Any,
    field_name: str,
    offset: int,
    size: int,
) -> tuple[str, tuple[CacheField, ...], int]:
    candidates = []
    for path in sorted((root / "Include").rglob("*.h")):
        text = path.read_text(errors="surrogateescape")
        if field_name not in text:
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
                layout, total = _cache_layout(tokens, type_name)
            except CacheConstructionError:
                continue
            matches = tuple(
                field for field in layout
                if field.name == field_name
                and (field.offset, field.size) == (offset, size)
            )
            if len(matches) == 1 and total == offset + size:
                candidates.append((str(path.relative_to(root)), layout, total))
    semantic = {
        (tuple((field.name, field.c_type, field.offset, field.size,
                field.alternative_group) for field in layout), total)
        for _, layout, total in candidates
    }
    if len(semantic) != 1:
        raise CacheConstructionError(
            "CALL cache layout is missing or ambiguous: "
            f"{len(semantic)} semantic candidates"
        )
    signature = next(iter(semantic))
    return next(
        candidate for candidate in candidates
        if (tuple((field.name, field.c_type, field.offset, field.size,
                   field.alternative_group) for field in candidate[1]),
            candidate[2]) == signature
    )


def _generic_call_component(
    session: Any, index: SourceEffectIndex,
) -> tuple[
    GenericCallEvidence,
    tuple[SourceEffectRegion, ...],
    tuple[SourceCallGraphEdge, ...],
    SourceEvidenceBinding,
]:
    instruction = session.analysis.instructions.get("CALL")
    if instruction is None:
        raise CacheConstructionError("generic CALL action is missing")
    candidates = []
    for part in instruction.parts:
        target = getattr(part, "name", None)
        if target is None:
            continue
        try:
            action, regions, edges = index.action_graph(target, max_call_depth=0)
        except SourceEffectError:
            continue
        if "generic-call-boundary" not in _contracts(regions):
            continue
        binding = index.bind_regions(
            "call-generic-vectorcall",
            regions,
            selected_effects=_all_effects(regions),
            call_edges=edges,
            reject_unknown_calls=True,
        )
        candidates.append((action, regions, edges, binding))
    grouped = {
        (binding.source_effect_semantic_hash, binding.atomic_contract_hash,
         binding.interprocedural_binding_hash)
        for _, _, _, binding in candidates
    }
    if len(grouped) != 1:
        raise CacheConstructionError(
            f"generic CALL semantic component is ambiguous: {len(grouped)}"
        )
    signature = next(iter(grouped))
    action, regions, edges, binding = next(
        candidate for candidate in candidates
        if (candidate[3].source_effect_semantic_hash,
            candidate[3].atomic_contract_hash,
            candidate[3].interprocedural_binding_hash) == signature
    )
    return (
        GenericCallEvidence(
            action.span.source_file,
            action.span.start_line,
            _contracts(regions),
            binding.capability,
        ),
        regions,
        edges,
        binding,
    )


def _version_invalidation_component(
    index: SourceEffectIndex,
) -> SourceEvidenceBinding:
    candidates = tuple(
        (region, effect)
        for region in index.regions
        for effect in region.effects
        if effect.atomic_contract_id == "version-invalidation-write"
    )
    grouped: dict[str, list[tuple[SourceEffectRegion, SourceEffect]]] = {}
    for candidate in candidates:
        grouped.setdefault(candidate[0].semantic_hash, []).append(candidate)
    if len(grouped) != 1:
        raise CacheConstructionError(
            "CALL function-version invalidation is missing or ambiguous: "
            f"{len(grouped)} semantic candidates"
        )
    equivalents = next(iter(grouped.values()))
    region, effect = sorted(
        equivalents,
        key=lambda item: (
            item[0].span.source_file,
            item[0].span.start_line,
            item[1].source_line,
        ),
    )[0]
    return index.bind_regions(
        "call-frame-version-invalidation",
        (region,),
        selected_effects=((region, effect),),
        reject_unknown_calls=True,
    )


def build_python_frame_call_construction_report(
    cpython_root: Path,
    *,
    bytecodes_source: Path | None = None,
    specialize_source: Path | None = None,
    function_source: Path | None = None,
    layout_source: Path | None = None,
) -> PythonFrameCallConstructionReport:
    session = (
        analyze_cpython(cpython_root)
        if bytecodes_source is None
        else analyze_cpython_source_file(cpython_root, bytecodes_source)
    )
    if not (session.cpython_root / "Python" / "bytecodes.c").is_file():
        raise ExtractionError("missing CALL bytecode source")
    overrides = {
        relative: source
        for relative, source in (
            ("Python/bytecodes.c", bytecodes_source),
            ("Python/specialize.c", specialize_source),
            ("Objects/funcobject.c", function_source),
            ("Include/internal/pycore_code.h", layout_source),
        )
        if source is not None
    }
    index = SourceEffectIndex.build_all(
        session.cpython_root,
        session.analyzer.lexer,
        source_overrides=overrides,
    )
    generic, generic_regions, generic_edges, generic_binding = (
        _generic_call_component(session, index)
    )
    invalidation_binding = _version_invalidation_component(index)

    action_rows = []
    for target in session.specialization_names():
        instruction = session.analysis.instructions.get(target)
        if (
            instruction is None
            or getattr(instruction.family, "name", None) != "CALL"
        ):
            continue
        try:
            action, regions, edges = index.action_graph(target, max_call_depth=3)
            profile = _profile(regions)
        except (SourceEffectError, CacheConstructionError):
            continue
        try:
            binding = index.query_capability(ProofCapabilityQuery(
                capability="action-effect-profile",
                installed_target=target,
                required_atomic_contracts=(
                    "frame-entry", "guard-control-exit", "inline-cache-read",
                ),
                required_field_kinds=("cache-version", "recursion-counter"),
                max_call_depth=3,
                reject_unknown_calls=True,
            ))
        except SourceEffectError as error:
            raise CacheConstructionError(
                f"CALL frame action binding failed for {target}: {error}"
            ) from error
        binding = replace(
            binding,
            capability=f"call-frame-action:{profile.semantic_kind}",
        )
        action_rows.append((target, profile, action, regions, edges, binding))
    if (
        len(action_rows) != len(CALL_FRAME_PROFILES)
        or {row[1].semantic_kind for row in action_rows}
        != {profile.semantic_kind for profile in CALL_FRAME_PROFILES}
    ):
        raise CacheConstructionError(
            "CALL frame semantic action set is incomplete or ambiguous"
        )

    preliminary = []
    cache_signatures = set()
    for target, profile, action, regions, edges, action_binding in action_rows:
        routes = index.installation_dataflow_routes(target, max_call_depth=4)
        if len(routes) != 1:
            raise CacheConstructionError(
                f"CALL frame installation route for {target} is "
                + ("missing" if not routes else "ambiguous")
            )
        route = routes[0]
        if not any(
            "+" in condition
            for condition in route.install_effect.branch_conditions
        ):
            raise CacheConstructionError(
                "CALL frame installer arity no longer accounts for the "
                "optional bound receiver"
            )
        writes = tuple(
            effect for effect in route.installer_region.effects
            if effect.ordinal < route.install_effect.ordinal
            and effect.kind == "call"
            and effect.atomic_contract_id == "atomic-store"
            and effect.field_kind == "cache-version"
            and len(effect.arguments) >= 2
        )
        rule = extract_from_session(session, target)
        reads = _execution_cache_reads(rule)
        if len(writes) != 1 or len(reads) != 1:
            raise CacheConstructionError(
                f"CALL frame cache producer/consumer changed for {target}"
            )
        write, read = writes[0], reads[0]
        if re.search(r"[+*/]", write.arguments[1]):
            raise CacheConstructionError(
                "CALL frame cache writer no longer stores the selected "
                "function version unchanged"
            )
        field = _field_name(write.arguments[0])
        if field != read.name:
            raise CacheConstructionError(
                f"CALL frame cache field join changed for {target}"
            )
        cache_signatures.add((field, read.offset, read.size))
        read_effects = tuple(
            (region, effect)
            for region in regions
            for effect in region.effects
            if effect.atomic_contract_id == "inline-cache-read"
            and effect.field_kind == "cache-version"
            and effect.source_line == read.source_line
        )
        if len(read_effects) != 1:
            raise CacheConstructionError(
                f"CALL frame cache read SourceEffect join changed for {target}"
            )
        cache_capability = f"call-frame-cache-agreement:{profile.semantic_kind}"
        cache_binding = index.bind_regions(
            cache_capability,
            tuple(dict.fromkeys((*route.regions, *regions))),
            selected_effects=(
                (route.installer_region, write),
                (route.installer_region, route.install_effect),
                read_effects[0],
            ),
            call_edges=tuple(dict.fromkeys((*route.call_edges, *edges))),
            reject_unknown_calls=True,
        )
        preliminary.append((
            target, profile, action, regions, edges, action_binding,
            route, write, read, rule, cache_binding,
        ))
    if len(cache_signatures) != 1:
        raise CacheConstructionError("CALL frame cache signatures disagree")
    field_name, offset, field_size = next(iter(cache_signatures))
    layout_file, layout, total_size = _discover_cache_layout(
        session.cpython_root,
        session.analyzer.lexer,
        field_name,
        offset,
        field_size,
    )

    rules = []
    bindings = [generic_binding, invalidation_binding]
    for (
        target, profile, action, regions, edges, action_binding,
        route, write, read, rule, cache_binding,
    ) in preliminary:
        implicit_stack_boundary = (
            rule.fast_action.inputs == ()
            and rule.fast_action.outputs == ()
        )
        route_binding = replace(
            route.binding,
            capability=f"call-frame-install-route:{profile.semantic_kind}",
        )
        context_capability = f"call-frame-context:{profile.semantic_kind}"
        context_regions = tuple(dict.fromkeys((
            *route.regions, *regions, *generic_regions,
        )))
        context_binding = index.bind_regions(
            context_capability,
            context_regions,
            selected_effects=_all_effects(context_regions),
            call_edges=tuple(dict.fromkeys((
                *route.call_edges, *edges, *generic_edges,
            ))),
            reject_unknown_calls=True,
        )
        bindings.extend((
            action_binding, route_binding, cache_binding, context_binding,
        ))
        rules.append(CallFrameRuleEvidence(
            target=target,
            semantic_kind=profile.semantic_kind,
            variant_id=(
                f"{profile.variant_id}-implicit-stack"
                if implicit_stack_boundary
                else profile.variant_id
            ),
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
            action_atomic_contracts=_contracts(regions),
            action_field_kinds=_fields(regions),
            installer_source_file=route.installer_region.span.source_file,
            installer_function=route.installer_region.provenance_name,
            installer_line=route.install_effect.source_line,
            installation_branch_facts=_branch_facts(route.install_effect),
            cache_field=field_name,
            cache_value=write.arguments[1],
            cache_writer_line=write.source_line,
            cache_reader_line=read.source_line,
            cache_offset=read.offset,
            cache_size=read.size,
            installation_invariant=profile.installation_invariant,
            execution_protocol=(
                f"{profile.execution_protocol}+implicit-macro-stack-boundary"
                if implicit_stack_boundary
                else profile.execution_protocol
            ),
            frame_contract_index=profile.frame_contract_index,
            action_binding_capability=action_binding.capability,
            route_binding_capability=route_binding.capability,
            cache_binding_capability=cache_binding.capability,
            context_binding_capability=context_binding.capability,
        ))
    return PythonFrameCallConstructionReport(
        schema_version=CALL_FRAME_CONSTRUCTION_SCHEMA_VERSION,
        cpython_version=session.cpython_version,
        commit=session.commit,
        layout_source_file=layout_file,
        cache_layout=layout,
        cache_size=total_size,
        rules=tuple(sorted(rules, key=lambda item: item.semantic_kind)),
        generic_call=generic,
        invalidation_binding_capability=invalidation_binding.capability,
        remaining_trusted_contracts=(
            "function-version-preserves-python-call-critical-state",
            "exact-frame-argument-transfer-agrees-with-generic-call",
            "general-frame-binding-and-exception-agree-with-generic-call",
            "generic-vectorcall-and-monitoring-boundary-agreement",
        ),
        source_effect_bindings=tuple(dict.fromkeys(bindings)),
    )
