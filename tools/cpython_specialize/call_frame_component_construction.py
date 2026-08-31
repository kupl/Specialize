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
    GuardSelectedBranchQuery,
    ProofCapabilityQuery,
    SourceCallGraphEdge,
    SourceEffect,
    SourceEffectError,
    SourceEffectIndex,
    SourceEffectRegion,
    SourceEvidenceBinding,
    SourceSpan,
)


CALL_FRAME_CONSTRUCTION_SCHEMA_VERSION = 5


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
    generic_binding_capability: str
    generic_atomic_contracts: tuple[str, ...]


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


def _selected_line_spans(
    selected: tuple[tuple[SourceEffectRegion, SourceEffect], ...],
) -> tuple[SourceSpan, ...]:
    """Content-bind only lines that contribute to one selected path."""

    by_file: dict[str, set[int]] = {}
    for region, effect in selected:
        by_file.setdefault(region.span.source_file, set()).add(
            effect.source_line
        )
    spans: list[SourceSpan] = []
    for source_file, lines in sorted(by_file.items()):
        ordered = sorted(lines)
        if not ordered:
            continue
        start = previous = ordered[0]
        for line in ordered[1:]:
            if line == previous + 1:
                previous = line
                continue
            spans.append(SourceSpan(source_file, start, previous))
            start = previous = line
        spans.append(SourceSpan(source_file, start, previous))
    return tuple(spans)


def _dataflow_closed_effects(
    regions: tuple[SourceEffectRegion, ...],
    selected: tuple[tuple[SourceEffectRegion, SourceEffect], ...],
) -> tuple[tuple[SourceEffectRegion, SourceEffect], ...]:
    """Mirror SourceEffectIndex's proof-slice def-use closure.

    Exact source spans must cover the definitions pulled into a selected
    capability, not only its final store/read/guard atoms.  Keeping this
    helper beside ``_selected_line_spans`` prevents a receipt from claiming
    a narrower C slice than the semantic hash actually uses.
    """

    ordered_regions = tuple(dict.fromkeys(regions))
    indices: dict[SourceEffectRegion, set[int]] = {
        region: set() for region in ordered_regions
    }
    for region, effect in selected:
        indices.setdefault(region, set()).add(next(
            index for index, item in enumerate(region.effects)
            if item is effect
        ))
    changed = True
    while changed:
        changed = False
        for region, selected_indices in indices.items():
            for edge in region.dataflow_edges:
                if (
                    edge.use_order in selected_indices
                    and edge.definition_order >= 0
                    and edge.definition_order not in selected_indices
                ):
                    selected_indices.add(edge.definition_order)
                    changed = True
    return tuple(
        (region, region.effects[index])
        for region in ordered_regions
        for index in sorted(indices.get(region, ()))
    )


def _selected_call_edges(
    edges: tuple[SourceCallGraphEdge, ...],
    selected: tuple[tuple[SourceEffectRegion, SourceEffect], ...],
) -> tuple[SourceCallGraphEdge, ...]:
    sites = {
        (owner.semantic_hash, effect.source_line)
        for owner, effect in selected
        if effect.kind in {"call", "compose"}
    }
    return tuple(
        edge for edge in edges
        if (edge.caller_semantic_hash, edge.source_line) in sites
    )


def _guard_selected_python_frame_generic(
    index: SourceEffectIndex,
    regions: tuple[SourceEffectRegion, ...],
    edges: tuple[SourceCallGraphEdge, ...],
) -> tuple[SourceEvidenceBinding, tuple[tuple[SourceEffectRegion, SourceEffect], ...]]:
    """Select the generic Python-frame branch established by CALL guards.

    The selector is semantic: it finds the unique true branch containing a
    frame allocation and an inlined-frame dispatch.  The generic vectorcall
    fallback after that terminal branch is deliberately excluded.
    """

    required_contracts = {
        "stackref-borrow-projection",
        "exact-type-projection",
        "python-function-state-projection",
        "frame-entry",
        "frame-stack-transition",
        "exception-boundary",
        "checked-frame-dispatch",
    }
    try:
        selected_slice, binding = index.bind_guard_selected_branch(
            "call-generic-selected-python-frame",
            regions,
            GuardSelectedBranchQuery(
                required_descendant_atomic_contracts=(
                    "frame-entry", "checked-frame-dispatch",
                ),
                required_selected_atomic_contracts=tuple(
                    sorted(required_contracts)
                ),
                forbidden_selected_atomic_contracts=(
                    "generic-call-boundary",
                ),
                prefix_policy="pre-branch-and-condition-evaluation",
            ),
            call_edges=edges,
            reject_unknown_calls=True,
            purpose="generic CALL selected Python-frame branch",
        )
    except SourceEffectError as error:
        raise CacheConstructionError(str(error)) from error
    selected_contracts = frozenset(
        selected_slice.selected_atomic_contracts
    )
    condition = selected_slice.condition
    frame_selector_present = (
        "generator-frame-predicate" in selected_contracts
        or (
            "tstate -> interp -> eval_frame" in condition
            and "== NULL" in condition
        )
    )
    if not frame_selector_present:
        raise CacheConstructionError(
            "generic CALL selected branch has an invalid semantic frontier"
        )
    return binding, selected_slice.selected_effects


def _guard_selected_non_python_generic(
    index: SourceEffectIndex,
    regions: tuple[SourceEffectRegion, ...],
    edges: tuple[SourceCallGraphEdge, ...],
) -> tuple[
    SourceEvidenceBinding,
    tuple[tuple[SourceEffectRegion, SourceEffect], ...],
]:
    """Select only the generic CALL fallthrough for non-Python callables.

    ``_DO_CALL`` spells its Python-function case as a terminal true branch:
    ``DISPATCH_INLINED`` transfers control, so the following vectorcall code
    is semantically the false branch even though the C source has no explicit
    ``else``.  The selection is structural: discover the unique true branch
    containing frame entry plus checked dispatch, then retain the common
    prefix and the complementary generic-call boundary.
    """

    try:
        selected, binding = index.bind_guard_selected_branch(
            "call-generic-selected-non-python",
            regions,
            GuardSelectedBranchQuery(
                direction="false",
                required_descendant_atomic_contracts=(
                    "frame-entry", "checked-frame-dispatch",
                ),
                required_selected_atomic_contracts=(
                    "stackref-borrow-projection",
                    "generic-call-boundary",
                    "exception-boundary",
                ),
                forbidden_selected_atomic_contracts=(
                    "frame-entry",
                    "checked-frame-dispatch",
                    "python-function-state-projection",
                ),
                prefix_policy="terminal-complement-fallthrough",
                selected_instruction="CALL",
            ),
            call_edges=edges,
            reject_unknown_calls=True,
            purpose="generic CALL selected non-Python fallthrough",
        )
    except SourceEffectError as error:
        raise CacheConstructionError(str(error)) from error
    return binding, selected.selected_effects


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


def _generic_call_action_candidates(
    session: Any, index: SourceEffectIndex,
) -> tuple[
    tuple[
        SourceEffectRegion,
        tuple[SourceEffectRegion, ...],
        tuple[SourceCallGraphEdge, ...],
    ],
    ...,
]:
    """Return parseable actions in the generic CALL macro sequence."""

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
        candidates.append((action, regions, edges))
    return tuple(candidates)


def _selected_python_frame_generic_call_component(
    session: Any, index: SourceEffectIndex,
) -> tuple[
    GenericCallEvidence,
    tuple[SourceEffectRegion, ...],
    tuple[SourceCallGraphEdge, ...],
    SourceEvidenceBinding,
    tuple[tuple[SourceEffectRegion, SourceEffect], ...],
]:
    """Bind only the generic branch selected by Python-frame CALL guards."""

    candidates = []
    # Do not first require the unselected vectorcall fallback to have a known
    # contract.  The Python-frame guard selects the frame branch, so branch
    # discovery itself is the semantic filter.
    for action, regions, edges in _generic_call_action_candidates(
        session, index
    ):
        try:
            binding, selected = _guard_selected_python_frame_generic(
                index, regions, edges
            )
        except CacheConstructionError:
            continue
        candidates.append((action, regions, edges, binding, selected))
    grouped = {
        (binding.source_effect_semantic_hash, binding.atomic_contract_hash,
         binding.interprocedural_binding_hash)
        for _, _, _, binding, _ in candidates
    }
    if len(grouped) != 1:
        raise CacheConstructionError(
            "generic CALL selected Python-frame component is ambiguous: "
            f"{len(grouped)}"
        )
    signature = next(iter(grouped))
    action, regions, edges, binding, selected = next(
        candidate for candidate in candidates
        if (candidate[3].source_effect_semantic_hash,
            candidate[3].atomic_contract_hash,
            candidate[3].interprocedural_binding_hash) == signature
    )
    selected_edges = _selected_call_edges(
        edges, _dataflow_closed_effects(regions, selected)
    )
    return (
        GenericCallEvidence(
            action.span.source_file,
            action.span.start_line,
            tuple(sorted({
                effect.atomic_contract_id
                for _owner, effect in selected
                if effect.atomic_contract_id is not None
            })),
            binding.capability,
        ),
        regions,
        selected_edges,
        binding,
        selected,
    )


def _selected_non_python_generic_call_component(
    session: Any, index: SourceEffectIndex,
) -> tuple[
    GenericCallEvidence,
    tuple[SourceEffectRegion, ...],
    tuple[SourceCallGraphEdge, ...],
    SourceEvidenceBinding,
    tuple[tuple[SourceEffectRegion, SourceEffect], ...],
]:
    """Bind only the generic vectorcall branch selected by CALL guards."""

    candidates = []
    for action, regions, edges in _generic_call_action_candidates(
        session, index
    ):
        try:
            binding, selected = _guard_selected_non_python_generic(
                index, regions, edges
            )
        except CacheConstructionError:
            continue
        candidates.append((action, regions, edges, binding, selected))
    grouped = {
        (
            binding.source_effect_semantic_hash,
            binding.atomic_contract_hash,
            binding.interprocedural_binding_hash,
        )
        for _, _, _, binding, _ in candidates
    }
    if len(grouped) != 1:
        raise CacheConstructionError(
            "generic CALL selected non-Python component is ambiguous: "
            f"{len(grouped)}"
        )
    signature = next(iter(grouped))
    action, regions, edges, binding, selected = next(
        candidate for candidate in candidates
        if (
            candidate[3].source_effect_semantic_hash,
            candidate[3].atomic_contract_hash,
            candidate[3].interprocedural_binding_hash,
        ) == signature
    )
    selected_edges = _selected_call_edges(
        edges, _dataflow_closed_effects(regions, selected)
    )
    return (
        GenericCallEvidence(
            action.span.source_file,
            action.span.start_line,
            tuple(sorted({
                effect.atomic_contract_id
                for _owner, effect in selected
                if effect.atomic_contract_id is not None
            })),
            binding.capability,
        ),
        regions,
        selected_edges,
        binding,
        selected,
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
    selected = ((region, effect),)
    return index.bind_regions(
        "call-frame-version-invalidation",
        (region,),
        selected_effects=selected,
        selected_source_spans=_selected_line_spans(
            _dataflow_closed_effects((region,), selected)
        ),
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
    (
        generic,
        generic_regions,
        generic_edges,
        generic_binding,
        selected_generic_effects,
    ) = (
        _selected_python_frame_generic_call_component(session, index)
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
        action_rows.append((
            target,
            profile,
            action,
            regions,
            edges,
            binding,
            generic_binding,
            selected_generic_effects,
        ))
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
    for (
        target,
        profile,
        action,
        regions,
        edges,
        action_binding,
        selected_generic,
        selected_generic_effects,
    ) in action_rows:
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
        cache_regions = tuple(dict.fromkeys((*route.regions, *regions)))
        cache_selected = (
            (route.installer_region, write),
            (route.installer_region, route.install_effect),
            read_effects[0],
        )
        cache_binding = index.bind_regions(
            cache_capability,
            cache_regions,
            selected_effects=cache_selected,
            selected_source_spans=_selected_line_spans(
                _dataflow_closed_effects(cache_regions, cache_selected)
            ),
            call_edges=tuple(dict.fromkeys((*route.call_edges, *edges))),
            reject_unknown_calls=True,
        )
        preliminary.append((
            target, profile, action, regions, edges, action_binding,
            selected_generic, selected_generic_effects,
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
        selected_generic, selected_generic_effects,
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
        context_selected_effects = tuple(dict.fromkeys((
            *_all_effects(route.regions),
            *_all_effects(regions),
            *selected_generic_effects,
        )))
        closed_context_effects = _dataflow_closed_effects(
            context_regions, context_selected_effects
        )
        context_binding = index.bind_regions(
            context_capability,
            context_regions,
            selected_effects=context_selected_effects,
            selected_source_spans=_selected_line_spans(
                closed_context_effects
            ),
            path_predicates=selected_generic.path_predicates,
            call_edges=tuple(dict.fromkeys((
                *route.call_edges, *edges, *generic_edges,
            ))),
            reject_unknown_calls=True,
        )
        bindings.extend((
            action_binding,
            route_binding,
            cache_binding,
            context_binding,
            selected_generic,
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
            generic_binding_capability=selected_generic.capability,
            generic_atomic_contracts=tuple(sorted({
                effect.atomic_contract_id
                for _owner, effect in selected_generic_effects
                if effect.atomic_contract_id is not None
            })),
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
        ),
        source_effect_bindings=tuple(dict.fromkeys(bindings)),
    )
