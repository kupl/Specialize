from __future__ import annotations

"""Name-independent, fail-closed source evidence for CPython C code.

``SourceEffectIndex`` is intentionally an effect/dataflow index rather than a
general C semantics engine.  Concrete identifiers and source locations are
kept as provenance, while semantic identity is computed from alpha-normalized
branches, calls, field accesses, writes, returns, ordering and def-use edges.

Unknown operations are never dropped.  They remain explicit effects without
an atomic-contract identity, so a proof-capability query can reject them.  A
source name may be used to resolve an edge *after* a structural root has been
selected; it is never a root-selection key.
"""

from dataclasses import asdict, dataclass, replace
import hashlib
import json
from pathlib import Path
import re
from typing import Any, Iterable, Mapping, Sequence

from .cache_construction import _matching, _render, _significant, _split_arguments


SOURCE_EFFECT_IR_SCHEMA_VERSION = 2


_SOURCE_EFFECT_INDEX_CACHE: dict[
    tuple[str, str, str, str], "SourceEffectIndex"
] = {}


class SourceEffectError(RuntimeError):
    pass


@dataclass(frozen=True)
class SourceSpan:
    source_file: str
    start_line: int
    end_line: int


@dataclass(frozen=True)
class AtomicContract:
    contract_id: str
    effect_kind: str
    observable: bool
    reviewed_meaning: str

    @property
    def semantic_hash(self) -> str:
        return _hash_json(asdict(self))


@dataclass(frozen=True)
class SourceEffect:
    # Raw fields are concrete provenance and retain compatibility with the
    # construction providers.  The semantic_* fields are the proof identity.
    kind: str
    ordinal: int
    source_line: int
    subject: str
    value: str = ""
    arguments: tuple[str, ...] = ()
    branch_conditions: tuple[str, ...] = ()
    branch_directions: tuple[str, ...] = ()
    semantic_subject: str = ""
    semantic_value: str = ""
    semantic_arguments: tuple[str, ...] = ()
    semantic_branch_conditions: tuple[str, ...] = ()
    definitions: tuple[str, ...] = ()
    uses: tuple[str, ...] = ()
    field_kind: str | None = None
    atomic_contract_id: str | None = None
    atomic_contract_sha256: str | None = None


@dataclass(frozen=True)
class SourceOrderEdge:
    before_order: int
    after_order: int


@dataclass(frozen=True)
class SourceDataflowEdge:
    definition_order: int
    use_order: int
    value: str
    relation: str = "def-use"


@dataclass(frozen=True)
class SourceCallGraphEdge:
    caller_semantic_hash: str
    callee_semantic_hash: str
    call_order: int
    argument_bindings: tuple[str, ...]
    source_file: str
    source_line: int

    @property
    def semantic_dict(self) -> dict[str, Any]:
        return {
            "caller": self.caller_semantic_hash,
            "callee": self.callee_semantic_hash,
            "call_order": self.call_order,
            "arguments": self.argument_bindings,
        }


@dataclass(frozen=True)
class SourceEffectRegion:
    """One C function or bytecode-DSL body.

    ``provenance_name`` and ``span`` are diagnostics only.  ``semantic_hash``
    excludes them and excludes concrete local/function spellings.
    """

    region_kind: str
    provenance_name: str
    span: SourceSpan
    parameters: tuple[str, ...]
    effects: tuple[SourceEffect, ...]
    order_edges: tuple[SourceOrderEdge, ...]
    dataflow_edges: tuple[SourceDataflowEdge, ...]
    semantic_hash: str
    source_hash: str
    atomic_contract_hash: str
    dataflow_hash: str

    def effects_of(self, kind: str) -> tuple[SourceEffect, ...]:
        return tuple(effect for effect in self.effects if effect.kind == kind)

    @property
    def installed_targets(self) -> tuple[str, ...]:
        return tuple(
            effect.value
            for effect in self.effects
            if effect.kind == "install" and effect.value
        )

    @property
    def unknown_calls(self) -> tuple[SourceEffect, ...]:
        return tuple(
            effect
            for effect in self.effects
            if effect.kind in {"call", "compose"}
            and effect.atomic_contract_id is None
            and effect.semantic_subject != "source-local-call"
        )


@dataclass(frozen=True)
class CapabilityQuery:
    """A structural conjunction over one region.

    The legacy raw-name fields remain for provider migration only.  New proof
    capabilities should use atomic-contract/field/order requirements.
    """

    region_kinds: tuple[str, ...] = ()
    required_effect_kinds: tuple[str, ...] = ()
    installed_targets: tuple[str, ...] = ()
    required_calls: tuple[str, ...] = ()
    required_reads: tuple[str, ...] = ()
    required_writes: tuple[str, ...] = ()
    minimum_branches: int = 0
    maximum_branches: int | None = None
    minimum_returns: int = 0
    required_atomic_contracts: tuple[str, ...] = ()
    required_field_kinds: tuple[str, ...] = ()
    ordered_effect_kinds: tuple[str, ...] = ()
    reject_unknown_calls: bool = False


@dataclass(frozen=True)
class ProofCapabilityQuery:
    capability: str
    installed_target: str | None = None
    field_kind: str | None = None
    provider_contract_id: str | None = None
    required_atomic_contracts: tuple[str, ...] = ()
    required_atomic_contract_counts: tuple[tuple[str, int], ...] = ()
    forbidden_atomic_contracts: tuple[str, ...] = ()
    required_field_kinds: tuple[str, ...] = ()
    required_field_kind_counts: tuple[tuple[str, int], ...] = ()
    ordered_atomic_contracts: tuple[str, ...] = ()
    minimum_branches: int = 0
    minimum_consumers: int = 1
    max_call_depth: int = 2
    reject_unknown_calls: bool = True


@dataclass(frozen=True)
class SourceEvidenceBinding:
    capability: str
    region_semantic_hashes: tuple[str, ...]
    source_spans: tuple[SourceSpan, ...]
    selected_effects: tuple[tuple[str, int, str], ...]
    source_effect_semantic_hash: str
    atomic_contract_hash: str
    source_content_hash: str
    interprocedural_binding_hash: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class SourceInstallationRoute:
    target: str
    installer_region: SourceEffectRegion
    install_effect: SourceEffect
    regions: tuple[SourceEffectRegion, ...]
    call_edges: tuple[SourceCallGraphEdge, ...]
    binding: SourceEvidenceBinding


@dataclass(frozen=True)
class ProtocolSlotResolution:
    """One semantic protocol-slot binding, with names retained as provenance."""

    provider_contract_id: str
    generic_dispatch_region: SourceEffectRegion
    sequence_table_region: SourceEffectRegion
    slot_provider_region: SourceEffectRegion
    type_consumer_regions: tuple[SourceEffectRegion, ...]
    binding: SourceEvidenceBinding


@dataclass(frozen=True)
class SourceEffectIndex:
    schema_version: int
    cpython_root: str
    regions: tuple[SourceEffectRegion, ...]
    call_graph_edges: tuple[SourceCallGraphEdge, ...]
    index_hash: str
    source_index_hash: str

    @classmethod
    def build(
        cls,
        cpython_root: Path,
        lexer: Any,
        source_files: Iterable[str] | None = None,
        *,
        reviewed_helper_contracts: Mapping[str, AtomicContract] | None = None,
        source_overrides: Mapping[str, Path] | None = None,
        known_local_names: Iterable[str] = (),
    ) -> "SourceEffectIndex":
        root = cpython_root.resolve()
        overrides = {
            relative: path.resolve()
            for relative, path in (source_overrides or {}).items()
        }
        relative_files = (
            tuple(source_files)
            if source_files is not None
            else _discover_cpython_sources(root)
        )
        token_files: list[tuple[str, list[Any]]] = []
        local_aggregate_layouts: dict[
            str, dict[str, tuple[str, ...]]
        ] = {}
        layout_candidates: dict[str, set[tuple[str, ...]]] = {}
        alias_candidates: dict[str, set[str]] = {}
        for relative in sorted(set(relative_files)):
            path = overrides.get(relative, root / relative)
            if not path.is_file():
                raise SourceEffectError(f"source evidence file not found: {relative}")
            text = path.read_text(errors="surrogateescape")
            tokens = _tokenize_source(text, path, lexer)
            token_files.append((relative, tokens))
            layouts, aliases = _aggregate_declarations_from_tokens(tokens)
            local_aggregate_layouts[relative] = layouts
            for name, fields in layouts.items():
                layout_candidates.setdefault(name, set()).add(fields)
            for alias, target in aliases.items():
                alias_candidates.setdefault(alias, set()).add(target)

        # Struct definitions and their public typedef aliases commonly live in
        # different headers (for example ``struct _typeobject`` and
        # ``PyTypeObject``).  Resolve that graph only after every source file
        # has been tokenized; no declaration name is used as a semantic root.
        # A struct tag can be file-local and reused with a different layout.
        # Share only names that have one semantic layout across the source
        # tree; conflicting spellings remain local and are never guessed.
        aggregate_layouts = {
            name: next(iter(candidates))
            for name, candidates in layout_candidates.items()
            if len(candidates) == 1
        }
        pending = {
            alias: next(iter(targets))
            for alias, targets in alias_candidates.items()
            if len(targets) == 1
        }
        while pending:
            progress = False
            for alias, target in tuple(pending.items()):
                fields = aggregate_layouts.get(target)
                if fields is None:
                    continue
                candidates = layout_candidates.get(alias, set())
                if not candidates or candidates == {fields}:
                    aggregate_layouts[alias] = fields
                del pending[alias]
                progress = True
            if not progress:
                break

        raw_regions: list[SourceEffectRegion] = []
        for relative, tokens in token_files:
            effective_layouts = dict(aggregate_layouts)
            effective_layouts.update(local_aggregate_layouts[relative])
            code_regions = _regions_from_tokens(relative, tokens)
            function_spans = tuple(
                region.span
                for region in code_regions
                if region.region_kind == "function"
            )
            initializer_regions = tuple(
                region
                for region in _initializer_regions_from_tokens(
                    relative, tokens, effective_layouts
                )
                if not any(
                    span.start_line <= region.span.start_line
                    and region.span.end_line <= span.end_line
                    for span in function_spans
                )
            )
            discovered = (*code_regions, *initializer_regions)
            dsl_spans = tuple(
                region.span
                for region in discovered
                if region.region_kind in _DSL_WORDS
            )
            raw_regions.extend(
                region
                for region in discovered
                if not (
                    region.region_kind == "function"
                    and any(
                        region.span.start_line < span.start_line
                        and span.end_line < region.span.end_line
                        for span in dsl_spans
                    )
                )
            )

        # Resolve opcode selector values through bounded local call chains
        # before alpha-normalization.  This turns a route such as
        # ``root(..., TARGET) -> wrapper(..., selector) -> install(selector)``
        # into an explicit install effect without naming any provider root.
        raw_regions = list(_propagate_interprocedural_installs(tuple(raw_regions)))

        local_names = frozenset((
            *(region.provenance_name for region in raw_regions),
            *known_local_names,
        ))
        contracts = dict(reviewed_helper_contracts or {})
        regions = tuple(
            _canonicalize_region(region, local_names, contracts)
            for region in raw_regions
        )
        call_edges = _build_call_graph_edges(regions)
        semantic_payload = {
            "schema": SOURCE_EFFECT_IR_SCHEMA_VERSION,
            "regions": sorted(region.semantic_hash for region in regions),
            "call_graph": sorted(
                (edge.semantic_dict for edge in call_edges),
                key=lambda item: _hash_json(item),
            ),
        }
        source_payload = [
            {
                "semantic_hash": region.semantic_hash,
                "source_hash": region.source_hash,
                "span": asdict(region.span),
            }
            for region in regions
        ]
        return cls(
            schema_version=SOURCE_EFFECT_IR_SCHEMA_VERSION,
            cpython_root=str(root),
            regions=regions,
            call_graph_edges=call_edges,
            index_hash=_hash_json(semantic_payload),
            source_index_hash=_hash_json(source_payload),
        )

    @classmethod
    def build_all(
        cls,
        cpython_root: Path,
        lexer: Any,
        *,
        reviewed_helper_contracts: Mapping[str, AtomicContract] | None = None,
        source_overrides: Mapping[str, Path] | None = None,
    ) -> "SourceEffectIndex":
        root = cpython_root.resolve()
        relative_files = _discover_cpython_sources(root)
        overrides = {
            relative: path.resolve()
            for relative, path in (source_overrides or {}).items()
        }
        unknown_overrides = set(overrides).difference(relative_files)
        if unknown_overrides:
            raise SourceEffectError(
                "source override is outside the discovered source index: "
                + ", ".join(sorted(unknown_overrides))
            )
        if overrides:
            # Mutation and held-out evaluations commonly replace one source
            # file at a time.  Reuse the reviewed whole-tree index, rebuild
            # every region from each changed file, and then reconstruct the
            # global call graph and identities.  No region from an overridden
            # file survives this splice.
            baseline = cls.build_all(
                root,
                lexer,
                reviewed_helper_contracts=reviewed_helper_contracts,
            )
            replacement = cls.build(
                root,
                lexer,
                tuple(sorted(overrides)),
                reviewed_helper_contracts=reviewed_helper_contracts,
                source_overrides=overrides,
                known_local_names=(
                    region.provenance_name for region in baseline.regions
                ),
            )
            regions = tuple(sorted(
                (
                    *(
                        region
                        for region in baseline.regions
                        if region.span.source_file not in overrides
                    ),
                    *replacement.regions,
                ),
                key=lambda region: (
                    region.span.source_file,
                    region.span.start_line,
                    region.span.end_line,
                    region.semantic_hash,
                ),
            ))
            call_edges = _build_call_graph_edges(regions)
            semantic_payload = {
                "schema": SOURCE_EFFECT_IR_SCHEMA_VERSION,
                "regions": sorted(region.semantic_hash for region in regions),
                "call_graph": sorted(
                    (edge.semantic_dict for edge in call_edges),
                    key=lambda item: _hash_json(item),
                ),
            }
            source_payload = [
                {
                    "semantic_hash": region.semantic_hash,
                    "source_hash": region.source_hash,
                    "span": asdict(region.span),
                }
                for region in regions
            ]
            return cls(
                schema_version=SOURCE_EFFECT_IR_SCHEMA_VERSION,
                cpython_root=str(root),
                regions=regions,
                call_graph_edges=call_edges,
                index_hash=_hash_json(semantic_payload),
                source_index_hash=_hash_json(source_payload),
            )
        source_fingerprint = _source_files_fingerprint(
            root, relative_files, source_overrides=overrides
        )
        contract_fingerprint = _hash_json({
            name: asdict(contract)
            for name, contract in sorted(
                (reviewed_helper_contracts or {}).items()
            )
        })
        lexer_identity = str(getattr(lexer, "__file__", type(lexer)))
        cache_key = (
            str(root), source_fingerprint, contract_fingerprint, lexer_identity
        )
        cached = _SOURCE_EFFECT_INDEX_CACHE.get(cache_key)
        if cached is not None:
            return cached
        result = cls.build(
            root,
            lexer,
            relative_files,
            reviewed_helper_contracts=reviewed_helper_contracts,
            source_overrides=overrides,
        )
        if len(_SOURCE_EFFECT_INDEX_CACHE) >= 4:
            _SOURCE_EFFECT_INDEX_CACHE.pop(next(iter(_SOURCE_EFFECT_INDEX_CACHE)))
        _SOURCE_EFFECT_INDEX_CACHE[cache_key] = result
        return result

    def matching(self, query: CapabilityQuery) -> tuple[SourceEffectRegion, ...]:
        return tuple(region for region in self.regions if _matches(region, query))

    def optional_unique(
        self, query: CapabilityQuery, *, purpose: str
    ) -> SourceEffectRegion | None:
        """Return no candidate or one semantic class, never an arbitrary first."""

        if not self.matching(query):
            return None
        return self.unique(query, purpose=purpose)

    def unique(self, query: CapabilityQuery, *, purpose: str) -> SourceEffectRegion:
        matches = self.matching(query)
        grouped = _group_semantically_equivalent(matches)
        if len(grouped) != 1:
            provenance = ", ".join(
                f"{item.span.source_file}:{item.span.start_line}"
                for item in matches[:8]
            )
            qualifier = " semantic classes" if matches else ""
            raise SourceEffectError(
                f"expected one source-effect region for {purpose}, got "
                f"{len(grouped)}{qualifier} from {len(matches)} candidate(s)"
                + (f": {provenance}" if provenance else "")
            )
        # Equivalent duplicate bodies are deliberately represented as one
        # semantic candidate; select a deterministic provenance representative.
        return sorted(
            next(iter(grouped.values())),
            key=lambda item: (
                item.span.source_file,
                item.span.start_line,
                item.source_hash,
            ),
        )[0]

    def installing(self, target: str) -> SourceEffectRegion:
        return self.unique(
            CapabilityQuery(installed_targets=(target,)),
            purpose=f"installation of {target}",
        )

    def installation_dataflow_routes(
        self, target: str, *, max_call_depth: int = 4
    ) -> tuple[SourceInstallationRoute, ...]:
        """Find target-specific caller paths into an opcode-install sink.

        Concrete target spellings are join keys.  Provider functions are
        discovered by following the selector parameter backwards over the
        normalized call graph until an argument produces that target.
        Distinct semantic routes are retained; callers must reject ambiguity.
        """

        regions_by_hash: dict[str, list[SourceEffectRegion]] = {}
        for region in self.regions:
            regions_by_hash.setdefault(region.semantic_hash, []).append(region)

        def representative(semantic_hash: str) -> SourceEffectRegion | None:
            candidates = regions_by_hash.get(semantic_hash, ())
            if not candidates:
                return None
            return sorted(
                candidates,
                key=lambda item: (
                    item.span.source_file,
                    item.span.start_line,
                    item.source_hash,
                ),
            )[0]

        incoming: dict[str, list[SourceCallGraphEdge]] = {}
        for edge in self.call_graph_edges:
            incoming.setdefault(edge.callee_semantic_hash, []).append(edge)

        route_payloads: list[
            tuple[
                SourceEffectRegion,
                SourceEffect,
                tuple[SourceEffectRegion, ...],
                tuple[SourceCallGraphEdge, ...],
            ]
        ] = []
        for installer in self.regions:
            for install in installer.effects_of("install"):
                if install.value != target:
                    continue
                if any(target in argument for argument in install.semantic_arguments):
                    route_payloads.append((installer, install, (installer,), ()))
                    continue
                selector_requirements: list[tuple[int, str]] = []
                for argument_index, argument in enumerate(
                    install.semantic_arguments
                ):
                    match = re.fullmatch(r"v(\d+)", argument)
                    if match is None:
                        continue
                    # An intra-function conditional selector is represented
                    # as ``(selector, direction)`` by
                    # ``_indirect_install_effects``.  Follow the selector to
                    # a caller that supplies the required truth value.  A
                    # propagated opcode parameter has no direction operand;
                    # in that case follow it until the concrete target is
                    # supplied.  This distinction lets the same dataflow
                    # query handle both
                    #
                    #   sink(instr, TARGET)
                    #
                    # and
                    #
                    #   opcode = flag ? TARGET_A : TARGET_B;
                    #   specialize(instr, opcode);
                    #
                    # without naming either wrapper function.
                    expected = target
                    if argument_index + 1 < len(install.semantic_arguments):
                        direction = install.semantic_arguments[argument_index + 1]
                        if direction in {"true", "false"}:
                            expected = direction
                    selector_requirements.append((int(match.group(1)), expected))
                if not selector_requirements:
                    # The target was derived wholly inside this region (for
                    # example from a non-parameter cache or switch selector).
                    # Its branch/dataflow evidence is already part of the
                    # region binding, so no caller root is required.
                    route_payloads.append((installer, install, (installer,), ()))
                    continue
                for selector_index, expected_value in selector_requirements:
                    stack = [(
                        installer.semantic_hash,
                        selector_index,
                        (installer,),
                        (),
                        frozenset({(installer.semantic_hash, selector_index)}),
                    )]
                    while stack:
                        (
                            callee_hash,
                            parameter_index,
                            suffix_regions,
                            suffix_edges,
                            visited,
                        ) = stack.pop()
                        if len(suffix_edges) >= max_call_depth:
                            continue
                        for edge in incoming.get(callee_hash, ()):
                            if parameter_index >= len(edge.argument_bindings):
                                continue
                            argument = edge.argument_bindings[parameter_index]
                            caller = representative(edge.caller_semantic_hash)
                            if caller is None:
                                continue
                            regions = (caller, *suffix_regions)
                            edges = (edge, *suffix_edges)
                            normalized_argument = argument.strip().strip("()")
                            reached = (
                                target in _IDENTIFIER_RE.findall(argument)
                                if expected_value == target
                                else normalized_argument == expected_value
                            )
                            if reached:
                                route_payloads.append(
                                    (installer, install, regions, edges)
                                )
                                continue
                            match = re.fullmatch(r"v(\d+)", argument)
                            if match is None:
                                continue
                            caller_parameter = int(match.group(1))
                            state = (caller.semantic_hash, caller_parameter)
                            if state in visited:
                                continue
                            stack.append((
                                caller.semantic_hash,
                                caller_parameter,
                                regions,
                                edges,
                                visited | {state},
                            ))

        semantic_classes: dict[
            tuple[str, str, str], SourceInstallationRoute
        ] = {}
        for installer, install, regions, edges in route_payloads:
            selected = tuple(
                (region, effect)
                for region in regions
                for effect in region.effects
            )
            binding = self.bind_regions(
                "installation-dataflow-route",
                regions,
                selected_effects=selected,
                call_edges=edges,
                reject_unknown_calls=True,
            )
            route = SourceInstallationRoute(
                target=target,
                installer_region=installer,
                install_effect=install,
                regions=regions,
                call_edges=edges,
                binding=binding,
            )
            semantic_classes.setdefault((
                binding.source_effect_semantic_hash,
                binding.atomic_contract_hash,
                binding.interprocedural_binding_hash,
            ), route)
        return tuple(semantic_classes.values())

    def action_graph(
        self, target: str, *, max_call_depth: int = 2
    ) -> tuple[
        SourceEffectRegion,
        tuple[SourceEffectRegion, ...],
        tuple[SourceCallGraphEdge, ...],
    ]:
        """Resolve one extracted DSL target and its bounded composition graph.

        ``target`` is the opcode/uop join key emitted by cases-generator
        extraction.  It is not a C provider function name.  Duplicate DSL
        definitions are accepted only when their normalized semantic graphs
        are equivalent; non-equivalent definitions fail closed.
        """

        candidates = tuple(
            region
            for region in self.regions
            if region.region_kind in _DSL_WORDS
            and region.provenance_name == target
        )
        grouped = _group_semantically_equivalent(candidates)
        if len(grouped) != 1:
            raise SourceEffectError(
                f"expected one semantic DSL action for {target}, got "
                f"{len(grouped)} class(es) from {len(candidates)} candidate(s)"
            )
        action = sorted(
            next(iter(grouped.values())),
            key=lambda item: (
                item.span.source_file,
                item.span.start_line,
                item.source_hash,
            ),
        )[0]
        depth = max_call_depth if action.region_kind == "macro" else 0
        regions, edges = self.interprocedural_closure(action, depth=depth)
        return action, regions, edges

    def action_installation(
        self,
        generic_target: str,
        installed_target: str,
        *,
        max_call_depth: int = 2,
    ) -> tuple[
        SourceEffectRegion,
        SourceEffect,
        tuple[SourceEffectRegion, ...],
        tuple[SourceCallGraphEdge, ...],
    ]:
        """Find one install effect inside a generic action's call graph.

        The generic/installed target spellings are extraction join keys, not
        provider function names.  Moving the install into one source-local
        wrapper therefore preserves discovery, while two reachable installs
        fail closed instead of choosing the first one.
        """

        _, regions, edges = self.action_graph(
            generic_target, max_call_depth=max_call_depth
        )
        matches = tuple(
            (region, effect)
            for region in regions
            for effect in region.effects_of("install")
            if effect.value == installed_target
        )
        if len(matches) != 1:
            provenance = ", ".join(
                f"{region.span.source_file}:{effect.source_line}"
                for region, effect in matches[:8]
            )
            raise SourceEffectError(
                f"expected one interprocedural install of {installed_target} "
                f"from generic action {generic_target}, got {len(matches)}"
                + (f": {provenance}" if provenance else "")
            )
        region, effect = matches[0]
        return region, effect, regions, edges

    def _protocol_slot_candidates(
        self,
        provider_contract_id: str | None,
        *,
        minimum_consumers: int,
    ) -> tuple[
        tuple[
            SourceEffectRegion,
            SourceEffectRegion,
            SourceEffectRegion,
            tuple[SourceEffectRegion, ...],
            tuple[SourceEffectRegion, ...],
            tuple[tuple[SourceEffectRegion, SourceEffect], ...],
            tuple[SourceCallGraphEdge, ...],
        ],
        ...,
    ]:
        """Discover generic-dispatch -> table -> provider binding graphs.

        Region names are used only after a structural ``bind`` effect has
        selected an edge.  Roots are selected by reviewed atomic contracts and
        normalized field kinds.
        """

        if minimum_consumers < 1:
            raise SourceEffectError("protocol slot requires at least one consumer")

        generic_candidates: list[
            tuple[
                SourceEffectRegion,
                tuple[tuple[SourceEffectRegion, SourceEffect], ...],
            ]
        ] = []
        for region in self.regions:
            contracts = {
                effect.atomic_contract_id
                for effect in region.effects
                if effect.atomic_contract_id
            }
            required = {
                "generic-membership-dispatch",
                "membership-slot-dispatch",
                "iterator-membership-fallback",
            }
            if not required.issubset(contracts):
                continue
            selected = tuple(
                (region, effect)
                for effect in region.effects
                if effect.atomic_contract_id in required
                or effect.field_kind
                in {"membership-slot", "sequence-protocol-table"}
            )
            if not any(
                effect.kind == "branch"
                and effect.field_kind == "membership-slot"
                for _, effect in selected
            ):
                continue
            generic_candidates.append((region, selected))

        def resolve_binding(
            owner: SourceEffectRegion, effect: SourceEffect
        ) -> SourceEffectRegion | None:
            target = _local_edge_target(effect)
            if target is None:
                return None
            candidates = tuple(
                region
                for region in self.regions
                if region.provenance_name == target
            )
            resolved = _resolve_local_callee(owner, candidates)
            if not resolved:
                return None
            if len(resolved) != 1:
                raise SourceEffectError(
                    "ambiguous static protocol binding at "
                    f"{owner.span.source_file}:{effect.source_line}"
                )
            return resolved[0]

        def binding_edge(
            owner: SourceEffectRegion,
            effect: SourceEffect,
            target: SourceEffectRegion,
        ) -> SourceCallGraphEdge:
            return SourceCallGraphEdge(
                caller_semantic_hash=owner.semantic_hash,
                callee_semantic_hash=target.semantic_hash,
                call_order=next(
                    index
                    for index, candidate in enumerate(owner.effects)
                    if candidate is effect
                ),
                argument_bindings=effect.semantic_arguments,
                source_file=owner.span.source_file,
                source_line=effect.source_line,
            )

        result = []
        for table in self.regions:
            if table.region_kind != "initializer":
                continue
            slot_bindings = tuple(
                effect
                for effect in table.effects_of("bind")
                if effect.field_kind == "membership-slot"
                and effect.atomic_contract_id == "aggregate-slot-binding"
            )
            for slot_binding in slot_bindings:
                provider = resolve_binding(table, slot_binding)
                if provider is None:
                    continue
                provider_effects = tuple(
                    effect
                    for effect in provider.effects_of("provides")
                    if provider_contract_id is None
                    or effect.atomic_contract_id == provider_contract_id
                )
                if len(provider_effects) != 1:
                    continue
                actual_contract = provider_effects[0].atomic_contract_id
                if actual_contract is None:
                    continue

                consumers: list[
                    tuple[SourceEffectRegion, SourceEffect]
                ] = []
                for consumer in self.regions:
                    if consumer.region_kind != "initializer":
                        continue
                    for effect in consumer.effects_of("bind"):
                        if effect.field_kind != "sequence-protocol-table":
                            continue
                        target = resolve_binding(consumer, effect)
                        if target is table:
                            consumers.append((consumer, effect))
                if len(consumers) < minimum_consumers:
                    continue

                for generic, generic_selected in generic_candidates:
                    regions = tuple(dict.fromkeys((
                        generic,
                        table,
                        provider,
                        *(owner for owner, _ in consumers),
                    )))
                    selected = (
                        *generic_selected,
                        (table, slot_binding),
                        (provider, provider_effects[0]),
                        *consumers,
                    )
                    edges = (
                        binding_edge(table, slot_binding, provider),
                        *(
                            binding_edge(owner, effect, table)
                            for owner, effect in consumers
                        ),
                    )
                    result.append((
                        generic,
                        table,
                        provider,
                        tuple(owner for owner, _ in consumers),
                        regions,
                        selected,
                        edges,
                    ))
        return tuple(result)

    def protocol_slot_resolution(
        self,
        provider_contract_id: str,
        *,
        minimum_consumers: int = 1,
    ) -> ProtocolSlotResolution:
        """Return one semantic slot-provider graph, never an arbitrary match."""

        candidates = self._protocol_slot_candidates(
            provider_contract_id,
            minimum_consumers=minimum_consumers,
        )
        bound = tuple(
            (
                candidate,
                self.bind_regions(
                    "protocol-slot-provider-agreement",
                    candidate[4],
                    selected_effects=candidate[5],
                    call_edges=candidate[6],
                    reject_unknown_calls=True,
                ),
            )
            for candidate in candidates
        )
        grouped: dict[
            tuple[str, str, str],
            list[tuple[tuple[Any, ...], SourceEvidenceBinding]],
        ] = {}
        for candidate, binding in bound:
            grouped.setdefault(
                (
                    binding.source_effect_semantic_hash,
                    binding.atomic_contract_hash,
                    binding.interprocedural_binding_hash,
                ),
                [],
            ).append((candidate, binding))
        if len(grouped) != 1:
            raise SourceEffectError(
                "expected one semantic protocol-slot provider for "
                f"{provider_contract_id}, got {len(grouped)} class(es) "
                f"from {len(candidates)} candidate(s)"
            )
        equivalents = next(iter(grouped.values()))
        candidate, representative = equivalents[0]
        merged = replace(
            representative,
            source_spans=tuple(sorted(
                {
                    span
                    for _, item in equivalents
                    for span in item.source_spans
                },
                key=lambda span: (
                    span.source_file, span.start_line, span.end_line
                ),
            )),
            source_content_hash=_hash_json(sorted(
                item.source_content_hash for _, item in equivalents
            )),
        )
        return ProtocolSlotResolution(
            provider_contract_id=provider_contract_id,
            generic_dispatch_region=candidate[0],
            sequence_table_region=candidate[1],
            slot_provider_region=candidate[2],
            type_consumer_regions=candidate[3],
            binding=merged,
        )

    def bind_installed_targets(
        self,
        capability: str,
        targets: Iterable[str],
        *,
        max_call_depth: int = 1,
    ) -> tuple[SourceEvidenceBinding, ...]:
        """Bind every installation route to its DSL action graph.

        The opcode target is a join key supplied by extraction, not a C root
        function name.  All installation routes are obligations.  Multiple
        action definitions are accepted only when their semantic graphs are
        equivalent; otherwise selection fails closed.
        """

        bindings: list[SourceEvidenceBinding] = []
        for target in dict.fromkeys(targets):
            installations = tuple(
                (region, effect)
                for region in self.regions
                for effect in region.effects_of("install")
                if effect.value == target
            )
            if not installations:
                raise SourceEffectError(
                    f"no source-effect installation route for {target}"
                )
            action_candidates = tuple(
                region
                for region in self.regions
                if region.region_kind in _DSL_WORDS
                and region.provenance_name == target
            )
            action_classes = _group_semantically_equivalent(action_candidates)
            if len(action_classes) != 1:
                raise SourceEffectError(
                    f"expected one semantic DSL action for {target}, got "
                    f"{len(action_classes)} class(es) from "
                    f"{len(action_candidates)} candidate(s)"
                )
            action = sorted(
                next(iter(action_classes.values())),
                key=lambda item: (
                    item.span.source_file,
                    item.span.start_line,
                    item.source_hash,
                ),
            )[0]
            action_regions, action_edges = self.interprocedural_closure(
                action,
                # A macro is a composition and needs one hop to reach its
                # component bodies.  An op/inst body is already the action.
                depth=max_call_depth if action.region_kind == "macro" else 0,
            )
            for installation_region, _ in installations:
                install_regions, install_edges = self.interprocedural_closure(
                    installation_region, depth=max_call_depth
                )
                regions = tuple(dict.fromkeys((*install_regions, *action_regions)))
                edges = tuple(dict.fromkeys((*install_edges, *action_edges)))
                selected = tuple(
                    (region, effect)
                    for region in regions
                    for effect in region.effects
                )
                bindings.append(self.bind_regions(
                    f"{capability}:{target}",
                    regions,
                    selected_effects=selected,
                    call_edges=edges,
                    # A whole-action binding is proof evidence, so an unknown
                    # call cannot merely remain visible in a hash: it must be
                    # covered by a reviewed atomic contract or the candidate
                    # fails closed.
                    reject_unknown_calls=True,
                ))

        grouped: dict[tuple[str, str, str], list[SourceEvidenceBinding]] = {}
        for binding in bindings:
            grouped.setdefault((
                binding.source_effect_semantic_hash,
                binding.atomic_contract_hash,
                binding.interprocedural_binding_hash,
            ), []).append(binding)
        result: list[SourceEvidenceBinding] = []
        for equivalents in grouped.values():
            representative = equivalents[0]
            result.append(replace(
                representative,
                source_spans=tuple(sorted(
                    {span for item in equivalents for span in item.source_spans},
                    key=lambda span: (
                        span.source_file, span.start_line, span.end_line
                    ),
                )),
                source_content_hash=_hash_json(sorted(
                    item.source_content_hash for item in equivalents
                )),
            ))
        return tuple(sorted(
            result,
            key=lambda item: (
                item.capability,
                item.source_effect_semantic_hash,
                item.interprocedural_binding_hash,
            ),
        ))

    def callees(
        self, region: SourceEffectRegion, *, depth: int = 1
    ) -> tuple[SourceEffectRegion, ...]:
        regions, _ = self.interprocedural_closure(region, depth=depth)
        return regions[1:]

    def callers(self, region: SourceEffectRegion) -> tuple[SourceEffectRegion, ...]:
        """Resolve reverse source-local edges after a structural callee choice."""

        candidates: list[SourceEffectRegion] = []
        for owner in self.regions:
            for effect in owner.effects:
                target = _local_edge_target(effect)
                if target is None:
                    continue
                if target != region.provenance_name:
                    continue
                same_name = tuple(
                    item
                    for item in self.regions
                    if item.provenance_name == target
                )
                resolved = _resolve_local_callee(owner, same_name)
                if len(resolved) != 1:
                    raise SourceEffectError(
                        "ambiguous reverse source-local call edge at "
                        f"{owner.span.source_file}:{effect.source_line}"
                    )
                if resolved[0] is region:
                    candidates.append(owner)
        return tuple(dict.fromkeys(candidates))

    def interprocedural_closure(
        self, region: SourceEffectRegion, *, depth: int = 1
    ) -> tuple[tuple[SourceEffectRegion, ...], tuple[SourceCallGraphEdge, ...]]:
        if depth < 0:
            raise SourceEffectError("interprocedural depth must be non-negative")
        by_name: dict[str, list[SourceEffectRegion]] = {}
        for candidate in self.regions:
            by_name.setdefault(candidate.provenance_name, []).append(candidate)

        result = [region]
        edges: list[SourceCallGraphEdge] = []
        seen = {region}
        frontier = [region]
        for _ in range(depth):
            following: list[SourceEffectRegion] = []
            for owner in frontier:
                for order, effect in enumerate(owner.effects):
                    target = _local_edge_target(effect)
                    if target is None or target not in by_name:
                        continue
                    matches = _resolve_local_callee(owner, by_name[target])
                    if len(matches) != 1:
                        raise SourceEffectError(
                            "ambiguous source-local callee at "
                            f"{owner.span.source_file}:{effect.source_line}"
                        )
                    callee = matches[0]
                    edge = SourceCallGraphEdge(
                        caller_semantic_hash=owner.semantic_hash,
                        callee_semantic_hash=callee.semantic_hash,
                        call_order=order,
                        argument_bindings=effect.semantic_arguments,
                        source_file=owner.span.source_file,
                        source_line=effect.source_line,
                    )
                    edges.append(edge)
                    if callee not in seen:
                        seen.add(callee)
                        result.append(callee)
                        following.append(callee)
            frontier = following
        return tuple(result), tuple(edges)

    def query_capability(
        self, query: ProofCapabilityQuery
    ) -> SourceEvidenceBinding:
        if query.capability == "protocol-slot-provider-agreement":
            if query.provider_contract_id is None:
                raise SourceEffectError(
                    "protocol-slot-provider-agreement requires "
                    "provider_contract_id"
                )
            return self.protocol_slot_resolution(
                query.provider_contract_id,
                minimum_consumers=query.minimum_consumers,
            ).binding
        candidates = self._capability_candidates(query)
        if not candidates:
            raise SourceEffectError(
                f"no source-effect binding satisfies {query.capability}"
            )
        accepted: list[SourceEvidenceBinding] = []
        for regions, selected, edges in candidates:
            try:
                accepted.append(self.bind_regions(
                    query.capability,
                    regions,
                    selected_effects=selected,
                    call_edges=edges,
                    reject_unknown_calls=query.reject_unknown_calls,
                ))
            except SourceEffectError:
                # An unreviewed effect invalidates this candidate, not an
                # unrelated fully resolved candidate elsewhere in the tree.
                continue
        bindings = tuple(accepted)
        if not bindings:
            raise SourceEffectError(
                f"no fully resolved source-effect binding satisfies "
                f"{query.capability}"
            )
        grouped: dict[tuple[str, str, str], list[SourceEvidenceBinding]] = {}
        for binding in bindings:
            grouped.setdefault(
                (
                    binding.source_effect_semantic_hash,
                    binding.atomic_contract_hash,
                    binding.interprocedural_binding_hash,
                ),
                [],
            ).append(binding)
        if len(grouped) != 1:
            raise SourceEffectError(
                f"ambiguous source-effect capability {query.capability}: "
                f"{len(grouped)} non-equivalent bindings"
            )
        equivalents = next(iter(grouped.values()))
        representative = equivalents[0]
        spans = tuple(
            sorted(
                {span for item in equivalents for span in item.source_spans},
                key=lambda span: (
                    span.source_file,
                    span.start_line,
                    span.end_line,
                ),
            )
        )
        return replace(
            representative,
            source_spans=spans,
            source_content_hash=_hash_json(
                sorted(item.source_content_hash for item in equivalents)
            ),
        )

    def bind_regions(
        self,
        capability: str,
        regions: Sequence[SourceEffectRegion],
        *,
        selected_effects: Sequence[tuple[SourceEffectRegion, SourceEffect]],
        call_edges: Sequence[SourceCallGraphEdge] = (),
        reject_unknown_calls: bool = True,
    ) -> SourceEvidenceBinding:
        ordered_regions = tuple(
            sorted(
                dict.fromkeys(regions),
                key=lambda item: (
                    item.semantic_hash,
                    item.span.source_file,
                    item.span.start_line,
                ),
            )
        )
        selected_indices: dict[SourceEffectRegion, set[int]] = {
            region: set() for region in ordered_regions
        }
        for region, effect in selected_effects:
            selected_indices.setdefault(region, set()).add(
                next(i for i, item in enumerate(region.effects) if item is effect)
            )
        # Pull in exactly the definitions that feed the capability slice.  A
        # dead local statement is excluded, while a producer-value mutation
        # becomes part of both the semantic and binding hashes.
        changed = True
        while changed:
            changed = False
            for region, indexes in selected_indices.items():
                for edge in region.dataflow_edges:
                    if (
                        edge.use_order in indexes
                        and edge.definition_order >= 0
                        and edge.definition_order not in indexes
                    ):
                        indexes.add(edge.definition_order)
                        changed = True
        selected = tuple(
            (region, region.effects[index])
            for region in ordered_regions
            for index in sorted(selected_indices.get(region, ()))
        )
        if reject_unknown_calls:
            unknown = tuple(
                effect
                for _, effect in selected
                if effect.kind in {"call", "compose"}
                and effect.atomic_contract_id is None
                and effect.semantic_subject != "source-local-call"
            )
            if unknown:
                raise SourceEffectError(
                    "capability slice contains unreviewed call(s): "
                    + ", ".join(effect.subject for effect in unknown[:6])
                )
        slice_payloads = {
            region: tuple(
                _semantic_effect(region.effects[index])
                for index in sorted(selected_indices.get(region, ()))
            )
            for region in ordered_regions
        }
        region_aliases = {
            region: f"r{index}"
            for index, region in enumerate(
                sorted(
                    ordered_regions,
                    key=lambda item: (
                        _hash_json(slice_payloads[item]),
                        item.dataflow_hash,
                        item.span.source_file,
                        item.span.start_line,
                    ),
                )
            )
        }
        semantic_effects = tuple(
            (
                region_aliases[region],
                rank,
                _semantic_effect(region.effects[index]),
            )
            for region in sorted(ordered_regions, key=region_aliases.__getitem__)
            for rank, index in enumerate(sorted(selected_indices.get(region, ())))
        )
        contracts = tuple(
            sorted(
                {
                    (effect.atomic_contract_id, effect.atomic_contract_sha256)
                    for _, effect in selected
                    if effect.atomic_contract_id and effect.atomic_contract_sha256
                }
            )
        )
        normalized_dataflow: list[tuple[str, int, int, str, str]] = []
        normalized_order: list[tuple[str, int, int]] = []
        index_ranks: dict[SourceEffectRegion, dict[int, int]] = {}
        for region in ordered_regions:
            indexes = sorted(selected_indices.get(region, ()))
            ranks = {index: rank for rank, index in enumerate(indexes)}
            index_ranks[region] = ranks
            for edge in region.dataflow_edges:
                if edge.use_order not in ranks:
                    continue
                if edge.definition_order >= 0 and edge.definition_order not in ranks:
                    continue
                normalized_dataflow.append((
                    region_aliases[region],
                    -1 if edge.definition_order < 0 else ranks[edge.definition_order],
                    ranks[edge.use_order],
                    edge.value,
                    edge.relation,
                ))
            for before, after in zip(indexes, indexes[1:]):
                normalized_order.append((
                    region_aliases[region], ranks[before], ranks[after]
                ))
        aliases_by_hash: dict[str, list[str]] = {}
        for region, alias in region_aliases.items():
            aliases_by_hash.setdefault(region.semantic_hash, []).append(alias)
        normalized_calls = tuple(
            (
                tuple(sorted(aliases_by_hash.get(edge.caller_semantic_hash, ()))),
                tuple(sorted(aliases_by_hash.get(edge.callee_semantic_hash, ()))),
                edge.argument_bindings,
            )
            for edge in call_edges
        )
        binding_payload = {
            "region_slices": sorted(
                (region_aliases[region], slice_payloads[region])
                for region in ordered_regions
            ),
            "dataflow": sorted(normalized_dataflow),
            "order": sorted(normalized_order),
            "calls": sorted(normalized_calls),
            "selected": semantic_effects,
        }
        return SourceEvidenceBinding(
            capability=capability,
            region_semantic_hashes=tuple(
                region.semantic_hash for region in ordered_regions
            ),
            source_spans=tuple(region.span for region in ordered_regions),
            selected_effects=tuple(
                (
                    region.semantic_hash,
                    next(i for i, item in enumerate(region.effects) if item is effect),
                    effect.kind,
                )
                for region, effect in selected
            ),
            source_effect_semantic_hash=_hash_json(
                {"capability": capability, "effects": semantic_effects}
            ),
            atomic_contract_hash=_hash_json(contracts),
            source_content_hash=_hash_json(
                sorted(region.source_hash for region in ordered_regions)
            ),
            interprocedural_binding_hash=_hash_json(binding_payload),
        )

    def _capability_candidates(
        self, query: ProofCapabilityQuery
    ) -> tuple[
        tuple[
            tuple[SourceEffectRegion, ...],
            tuple[tuple[SourceEffectRegion, SourceEffect], ...],
            tuple[SourceCallGraphEdge, ...],
        ],
        ...,
    ]:
        capability = query.capability
        result: list[
            tuple[
                tuple[SourceEffectRegion, ...],
                tuple[tuple[SourceEffectRegion, SourceEffect], ...],
                tuple[SourceCallGraphEdge, ...],
            ]
        ] = []

        if capability == "installer-establishes-cache-invariant":
            for region in self.regions:
                installs = tuple(
                    effect
                    for effect in region.effects_of("install")
                    if query.installed_target is None
                    or effect.value == query.installed_target
                )
                for install in installs:
                    closure, edges = self.interprocedural_closure(
                        region, depth=query.max_call_depth
                    )
                    preceding_local_calls = tuple(
                        effect
                        for effect in region.effects_of("call")
                        if effect.ordinal < install.ordinal
                        and effect.semantic_subject == "source-local-call"
                    )
                    eligible_regions = (
                        closure if preceding_local_calls else (region,)
                    )
                    writes = tuple(
                        (owner, effect)
                        for owner in eligible_regions
                        for effect in owner.effects_of("write")
                        if effect.field_kind is not None
                        and (owner is not region or effect.ordinal < install.ordinal)
                    )
                    branches = tuple(
                        (owner, effect)
                        for owner in eligible_regions
                        for effect in owner.effects_of("branch")
                    )
                    observable = tuple(
                        effect
                        for owner in eligible_regions
                        for effect in owner.effects
                        if effect.atomic_contract_id
                        and _contract_is_observable(effect.atomic_contract_id)
                    )
                    if writes and branches and not observable:
                        selected = (
                            *branches,
                            *writes,
                            *((region, effect) for effect in preceding_local_calls),
                            (region, install),
                        )
                        result.append((eligible_regions, selected, edges))

        elif capability == "cache-producer-consumer-agreement":
            writers = tuple(
                (region, effect)
                for region in self.regions
                for effect in region.effects_of("write")
                if effect.field_kind
                and effect.field_kind.startswith("cache-")
                and (query.field_kind is None or effect.field_kind == query.field_kind)
            )
            readers = tuple(
                (region, effect)
                for region in self.regions
                for effect in region.effects_of("read")
                if effect.field_kind
                and effect.field_kind.startswith("cache-")
                and (query.field_kind is None or effect.field_kind == query.field_kind)
            )
            for writer_region, write in writers:
                if (
                    write.field_kind == "cache-version"
                    and _field_kind(write.semantic_value) != "cache-version"
                ):
                    # A version cache must be produced from a version-valued
                    # source; merely writing an arbitrary value to a field
                    # named ``version`` is not agreement evidence.
                    continue
                following_installs = tuple(
                    effect
                    for effect in writer_region.effects_of("install")
                    if write.ordinal < effect.ordinal
                    and (
                        query.installed_target is None
                        or effect.value == query.installed_target
                    )
                )
                if not following_installs:
                    continue
                for reader_region, read in readers:
                    if _field_identity(write.subject) != _field_identity(read.subject):
                        continue
                    if writer_region is reader_region and read.ordinal <= write.ordinal:
                        continue
                    consumers = tuple(
                        effect
                        for effect in reader_region.effects
                        if effect.kind in {"branch", "call", "return"}
                        and effect.field_kind == read.field_kind
                    )
                    if read.field_kind == "cache-version":
                        consumers = tuple(
                            effect
                            for effect in consumers
                            if effect.semantic_value.lower().count("version") >= 2
                        )
                    if read.field_kind == "cache-version" and not consumers:
                        continue
                    selected = (
                        (writer_region, write),
                        (writer_region, following_installs[0]),
                        (reader_region, read),
                        *((reader_region, effect) for effect in consumers[:1]),
                    )
                    result.append(
                        (
                            tuple(dict.fromkeys((writer_region, reader_region))),
                            selected,
                            (),
                        )
                    )

        elif capability == "cache-stability-or-invalidation":
            for region in self.regions:
                writes = tuple(
                    effect
                    for effect in region.effects_of("write")
                    if effect.field_kind == "cache-version"
                )
                if writes and (
                    region.effects_of("branch") or region.effects_of("call")
                ):
                    selected_effects = tuple(
                        (region, effect)
                        for effect in region.effects
                        if effect in writes
                        or effect.kind in {"branch", "return"}
                        or (
                            effect.kind == "call"
                            and effect.atomic_contract_id is not None
                        )
                    )
                    result.append(((region,), selected_effects, ()))

        elif capability in {
            "recursion-counter-transition",
            "frame-entry-safety",
            "iterator-dispatch-safety",
        }:
            closures: list[tuple[
                tuple[SourceEffectRegion, ...],
                tuple[SourceCallGraphEdge, ...],
            ]] = []
            if query.installed_target is not None:
                try:
                    _, regions, edges = self.action_graph(
                        query.installed_target,
                        max_call_depth=query.max_call_depth,
                    )
                    closures.append((regions, edges))
                except SourceEffectError:
                    pass
            else:
                roots = self._capability_roots(
                    capability, max_call_depth=query.max_call_depth
                )
                for root in roots:
                    try:
                        closures.append(self.interprocedural_closure(
                            root, depth=query.max_call_depth
                        ))
                    except SourceEffectError:
                        # A non-unique source-local edge disqualifies this
                        # root.  Unrelated resolved providers remain eligible.
                        continue
            for regions, edges in closures:
                effects = tuple(
                    (region, effect)
                    for region in regions
                    for effect in region.effects
                )
                if capability == "recursion-counter-transition":
                    decrements = tuple(
                        item
                        for item in effects
                        if item[1].kind == "write"
                        and item[1].field_kind == "recursion-counter"
                        and any(
                            marker in item[1].value
                            for marker in ("--", "-= 1", "= -")
                        )
                    )
                    checks = tuple(
                        item
                        for item in effects
                        if item[1].field_kind == "recursion-counter"
                        and (
                            item[1].kind == "branch"
                            or item[1].atomic_contract_id
                            == "guard-control-exit"
                        )
                    )
                    boundaries = tuple(
                        item
                        for item in effects
                        if item[1].atomic_contract_id
                        in {
                            "exception-boundary",
                            "recursion-check",
                            "guard-control-exit",
                        }
                        or item[1].kind == "return"
                    )
                    if decrements and checks and boundaries:
                        selected = (*decrements, *checks, *boundaries)
                    else:
                        continue
                elif capability == "frame-entry-safety":
                    frame_entries = tuple(
                        item
                        for item in effects
                        if item[1].atomic_contract_id == "frame-entry"
                    )
                    counter = tuple(
                        item
                        for item in effects
                        if item[1].field_kind == "recursion-counter"
                    )
                    if frame_entries and counter:
                        selected = (*counter, *frame_entries)
                    else:
                        continue
                else:
                    iterator = tuple(
                        item
                        for item in effects
                        if item[1].field_kind in {"iterator-state", "frame-state"}
                        or item[1].atomic_contract_id == "iterator-boundary"
                    )
                    branches = tuple(
                        item for item in effects if item[1].kind == "branch"
                    )
                    call_boundaries = tuple(
                        item
                        for item in effects
                        if item[1].kind in {"call", "compose"}
                    )
                    if iterator and branches:
                        selected = (*branches, *iterator, *call_boundaries)
                    else:
                        continue
                result.append((regions, tuple(dict.fromkeys(selected)), edges))
        elif capability == "action-effect-profile":
            if query.installed_target is None:
                raise SourceEffectError(
                    "action-effect-profile requires an installed target join key"
                )
            try:
                _, regions, edges = self.action_graph(
                    query.installed_target,
                    max_call_depth=query.max_call_depth,
                )
            except SourceEffectError:
                return ()
            effects = tuple(
                (region, effect)
                for region in regions
                for effect in region.effects
            )
            contracts = {
                effect.atomic_contract_id
                for _, effect in effects
                if effect.atomic_contract_id is not None
            }
            fields = {
                effect.field_kind
                for _, effect in effects
                if effect.field_kind is not None
            }
            branches = sum(
                effect.kind == "branch" for _, effect in effects
            )
            contract_counts = {
                contract_id: sum(
                    effect.atomic_contract_id == contract_id
                    for _, effect in effects
                )
                for contract_id, _ in query.required_atomic_contract_counts
            }
            field_counts = {
                field_kind: sum(
                    effect.field_kind == field_kind
                    and effect.kind == "read"
                    for _, effect in effects
                )
                for field_kind, _ in query.required_field_kind_counts
            }
            if (
                set(query.required_atomic_contracts) <= contracts
                and all(
                    contract_counts.get(contract_id, 0) == count
                    for contract_id, count
                    in query.required_atomic_contract_counts
                )
                and not set(query.forbidden_atomic_contracts) & contracts
                and set(query.required_field_kinds) <= fields
                and all(
                    field_counts.get(field_kind, 0) == count
                    for field_kind, count
                    in query.required_field_kind_counts
                )
                and branches >= query.minimum_branches
            ):
                # The whole action closure is evidence.  This intentionally
                # makes every call/read/write an obligation; an unreviewed
                # helper cannot disappear merely because a provider selected
                # a smaller convenient slice.
                result.append((regions, effects, edges))
        elif capability == "ordered-atomic-sequence":
            required = tuple(query.required_atomic_contracts)
            ordered = tuple(query.ordered_atomic_contracts or required)
            for region in self.regions:
                contracts = {
                    effect.atomic_contract_id
                    for effect in region.effects
                    if effect.atomic_contract_id is not None
                }
                if (
                    not set(required) <= contracts
                    or set(query.forbidden_atomic_contracts) & contracts
                ):
                    continue
                selected: list[tuple[SourceEffectRegion, SourceEffect]] = []
                cursor = -1
                for contract_id in ordered:
                    matches = tuple(
                        effect
                        for effect in region.effects
                        if effect.ordinal > cursor
                        and effect.atomic_contract_id == contract_id
                    )
                    if not matches:
                        break
                    effect = matches[0]
                    cursor = effect.ordinal
                    selected.append((region, effect))
                else:
                    result.append(((region,), tuple(selected), ()))
        else:
            raise SourceEffectError(f"unknown proof capability: {capability}")

        return tuple(result)

    def _capability_roots(
        self, capability: str, *, max_call_depth: int
    ) -> tuple[SourceEffectRegion, ...]:
        """Preselect roots by semantic effects and reverse call reachability.

        Whole-source capability discovery must not expand every C function as
        a possible root.  Start from regions that contain a required atomic
        effect, then include their bounded callers.  Names remain provenance;
        reachability is computed over normalized region hashes.
        """

        def is_seed(region: SourceEffectRegion) -> bool:
            if capability == "recursion-counter-transition":
                return any(
                    effect.field_kind == "recursion-counter"
                    or effect.atomic_contract_id == "recursion-check"
                    for effect in region.effects
                )
            if capability == "frame-entry-safety":
                return any(
                    effect.field_kind == "recursion-counter"
                    or effect.atomic_contract_id == "frame-entry"
                    for effect in region.effects
                )
            return any(
                effect.field_kind in {"iterator-state", "frame-state"}
                or effect.atomic_contract_id == "iterator-boundary"
                for effect in region.effects
            )

        reachable = {
            region.semantic_hash for region in self.regions if is_seed(region)
        }
        frontier = set(reachable)
        reverse: dict[str, set[str]] = {}
        for edge in self.call_graph_edges:
            reverse.setdefault(edge.callee_semantic_hash, set()).add(
                edge.caller_semantic_hash
            )
        for _ in range(max_call_depth):
            following = {
                caller
                for callee in frontier
                for caller in reverse.get(callee, ())
                if caller not in reachable
            }
            if not following:
                break
            reachable.update(following)
            frontier = following
        return tuple(
            region for region in self.regions
            if region.semantic_hash in reachable
        )


_CONTROL_WORDS = frozenset(
    {"if", "for", "while", "switch", "return", "sizeof", "alignof"}
)
_DSL_WORDS = frozenset({"op", "inst", "macro"})
_IDENTIFIER_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")

# Reviewed atomic opcode-write primitives.  These names identify the primitive
# effect catalog, never a construction-provider root.
_OPCODE_INSTALL_PRIMITIVES = frozenset({
    "specialize", "_Py_SET_OPCODE", "choose_opcode",
})


def _hash_json(value: Any) -> str:
    encoded = json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=True
    ).encode()
    return hashlib.sha256(encoded).hexdigest()


def _source_files_fingerprint(
    root: Path,
    relative_files: Iterable[str],
    *,
    source_overrides: Mapping[str, Path] | None = None,
) -> str:
    overrides = source_overrides or {}
    digest = hashlib.sha256()
    for relative in sorted(set(relative_files)):
        encoded = relative.encode("utf-8", "surrogateescape")
        content = overrides.get(relative, root / relative).read_bytes()
        digest.update(len(encoded).to_bytes(8, "big"))
        digest.update(encoded)
        digest.update(len(content).to_bytes(8, "big"))
        digest.update(content)
    return digest.hexdigest()


def _discover_cpython_sources(root: Path) -> tuple[str, ...]:
    roots = ("Include", "Objects", "Python", "Modules")
    files: list[str] = []
    for directory in roots:
        base = root / directory
        if not base.is_dir():
            continue
        files.extend(
            str(path.relative_to(root))
            for suffix in ("*.c", "*.h")
            for path in base.rglob(suffix)
            if "clinic" not in path.parts
        )
    return tuple(sorted(set(files)))


def _split_top_level(
    tokens: Sequence[Any], separator: str
) -> tuple[tuple[Any, ...], ...]:
    parts: list[tuple[Any, ...]] = []
    start = 0
    depths = {"(": 0, "[": 0, "{": 0}
    closes = {")": "(", "]": "[", "}": "{"}
    for index, token in enumerate(tokens):
        text = token.text
        if text in depths:
            depths[text] += 1
        elif text in closes:
            depths[closes[text]] -= 1
        elif text == separator and all(depth == 0 for depth in depths.values()):
            parts.append(tuple(tokens[start:index]))
            start = index + 1
    parts.append(tuple(tokens[start:]))
    return tuple(part for part in parts if part)


def _aggregate_fields(tokens: Sequence[Any]) -> tuple[str, ...]:
    """Recover field order, including comma-separated C declarators."""

    fields: list[str] = []
    for declaration in _split_top_level(tokens, ";"):
        for declarator in _split_top_level(declaration, ","):
            identifiers = tuple(
                item.text for item in declarator if _is_identifier(item.text)
            )
            if identifiers:
                fields.append(identifiers[-1])
    return tuple(fields)


def _aggregate_declarations_from_tokens(
    tokens: list[Any],
) -> tuple[dict[str, tuple[str, ...]], dict[str, str]]:
    """Extract named/typedef aggregate layouts and cross-header aliases."""

    layouts: dict[str, tuple[str, ...]] = {}
    aliases: dict[str, str] = {}
    for struct_index, token in enumerate(tokens):
        if token.text != "struct":
            continue
        is_typedef = (
            struct_index > 0 and tokens[struct_index - 1].text == "typedef"
        )
        cursor = struct_index + 1
        tag = ""
        if cursor < len(tokens) and _is_identifier(tokens[cursor].text):
            tag = tokens[cursor].text
            cursor += 1

        if cursor >= len(tokens) or tokens[cursor].text != "{":
            # ``typedef struct tag Alias;`` may be in a different header from
            # ``struct tag { ... };``.  Preserve the declaration edge and
            # resolve it after scanning the complete source tree.
            if is_typedef and tag:
                statement_end = _statement_end(tokens, cursor)
                declared = tuple(
                    item.text
                    for item in tokens[cursor:statement_end]
                    if _is_identifier(item.text)
                )
                if declared:
                    aliases[declared[-1]] = tag
            continue

        try:
            body_close = _matching(tokens, cursor, "{", "}")
        except Exception:
            continue
        fields = _aggregate_fields(tokens[cursor + 1 : body_close])
        if not fields:
            continue
        if tag:
            layouts[tag] = fields
        if is_typedef:
            statement_end = _statement_end(tokens, body_close + 1)
            declared = tuple(
                item.text
                for item in tokens[body_close + 1 : statement_end]
                if _is_identifier(item.text)
            )
            if declared:
                layouts[declared[-1]] = fields
    return layouts, aliases


def _aggregate_layouts_from_tokens(
    tokens: list[Any],
) -> dict[str, tuple[str, ...]]:
    """Backward-compatible view of directly declared aggregate layouts."""

    layouts, _aliases = _aggregate_declarations_from_tokens(tokens)
    return layouts


def _initializer_binding_target(tokens: Sequence[Any]) -> str:
    identifiers = tuple(
        token.text for token in tokens if _is_identifier(token.text)
    )
    return identifiers[-1] if identifiers else ""


def _initializer_regions_from_tokens(
    source_file: str,
    tokens: list[Any],
    aggregate_layouts: Mapping[str, tuple[str, ...]],
) -> tuple[SourceEffectRegion, ...]:
    """Represent global C aggregate initializer bindings as SourceEffectIR."""

    regions = []
    for index in range(len(tokens) - 4):
        type_name = tokens[index].text
        variable = tokens[index + 1].text
        if (
            not _is_identifier(type_name)
            or not _is_identifier(variable)
            or tokens[index + 2].text != "="
            or tokens[index + 3].text != "{"
        ):
            continue
        try:
            body_close = _matching(tokens, index + 3, "{", "}")
        except Exception:
            continue
        entries = _split_top_level(tokens[index + 4 : body_close], ",")
        layout = aggregate_layouts.get(type_name, ())
        effects = []
        positional_index = 0
        for entry in entries:
            if not entry:
                continue
            field = ""
            value = entry
            if (
                len(entry) >= 4
                and entry[0].text == "."
                and _is_identifier(entry[1].text)
                and entry[2].text == "="
            ):
                field = entry[1].text
                value = entry[3:]
            else:
                if positional_index < len(layout):
                    field = layout[positional_index]
                else:
                    field = f"slot-{positional_index}"
                positional_index += 1
            rendered = _render(value)
            target = _initializer_binding_target(value)
            if not rendered or rendered in {"0", "NULL"} or not target:
                continue
            effects.append(SourceEffect(
                kind="bind",
                ordinal=len(effects),
                source_line=value[0].line,
                subject=field,
                value=target,
                arguments=(type_name,),
            ))
        if not effects:
            continue
        source_payload = {
            "file": source_file,
            "kind": "initializer",
            "name": variable,
            "type": type_name,
            "body": _render(tokens[index + 4 : body_close]),
            "start": tokens[index].line,
            "end": tokens[body_close].line,
        }
        regions.append(SourceEffectRegion(
            region_kind="initializer",
            provenance_name=variable,
            span=SourceSpan(
                source_file, tokens[index].line, tokens[body_close].line
            ),
            parameters=(),
            effects=tuple(effects),
            order_edges=(),
            dataflow_edges=(),
            semantic_hash="",
            source_hash=_hash_json(source_payload),
            atomic_contract_hash="",
            dataflow_hash="",
        ))
    return tuple(regions)


def _regions_from_tokens(
    source_file: str, tokens: list[Any]
) -> tuple[SourceEffectRegion, ...]:
    regions: list[SourceEffectRegion] = []
    consumed_opens: set[int] = set()
    for index, token in enumerate(tokens[:-1]):
        if tokens[index + 1].text != "(":
            continue
        name = token.text
        if name in _CONTROL_WORDS:
            continue
        try:
            signature_close = _matching(tokens, index + 1, "(", ")")
        except Exception:
            continue
        signature_arguments = _split_arguments(tokens[index + 2 : signature_close])
        body_open = signature_close + 1
        if name in _DSL_WORDS:
            while body_open < len(tokens) and tokens[body_open].text == "(":
                body_open = _matching(tokens, body_open, "(", ")") + 1
        if (
            name == "macro"
            and signature_arguments
            and body_open < len(tokens)
            and tokens[body_open].text == "="
        ):
            body_close = _statement_end(tokens, body_open + 1)
            body = tokens[body_open + 1 : body_close]
            provenance_name = _render(signature_arguments[0])
            end_line = tokens[min(body_close, len(tokens) - 1)].line
            source_payload = {
                "file": source_file,
                "kind": name,
                "name": provenance_name,
                "body": _render(body),
                "start": token.line,
                "end": end_line,
            }
            regions.append(
                SourceEffectRegion(
                    region_kind=name,
                    provenance_name=provenance_name,
                    span=SourceSpan(source_file, token.line, end_line),
                    parameters=(),
                    effects=_macro_composition_effects(body),
                    order_edges=(),
                    dataflow_edges=(),
                    semantic_hash="",
                    source_hash=_hash_json(source_payload),
                    atomic_contract_hash="",
                    dataflow_hash="",
                )
            )
            continue
        if body_open >= len(tokens) or tokens[body_open].text != "{":
            continue
        if body_open in consumed_opens:
            continue
        try:
            body_close = _matching(tokens, body_open, "{", "}")
        except Exception:
            continue
        consumed_opens.add(body_open)
        if name in _DSL_WORDS:
            if not signature_arguments:
                continue
            provenance_name = _render(signature_arguments[0])
            region_kind = name
            parameters: tuple[str, ...] = ()
        else:
            provenance_name = name
            region_kind = "function"
            parameters = tuple(
                _parameter_name(argument) for argument in signature_arguments
            )
        body = tokens[body_open + 1 : body_close]
        signature_effects = (
            _dsl_signature_effects(signature_arguments)
            if region_kind in _DSL_WORDS
            else ()
        )
        effects = (*signature_effects, *_effects_from_body(body))
        source_payload = {
            "file": source_file,
            "kind": region_kind,
            "name": provenance_name,
            "body": _render(body),
            "start": token.line,
            "end": tokens[body_close].line,
        }
        # Canonical hashes are filled in after all source-local callees are known.
        regions.append(
            SourceEffectRegion(
                region_kind=region_kind,
                provenance_name=provenance_name,
                span=SourceSpan(source_file, token.line, tokens[body_close].line),
                parameters=parameters,
                effects=effects,
                order_edges=(),
                dataflow_edges=(),
                semantic_hash="",
                source_hash=_hash_json(source_payload),
                atomic_contract_hash="",
                dataflow_hash="",
            )
        )
    return tuple(regions)


def _dsl_signature_effects(
    signature_arguments: list[list[Any]],
) -> tuple[SourceEffect, ...]:
    """Extract cases-generator ``field/width`` inputs as cache reads."""

    if len(signature_arguments) < 2:
        return ()
    stack = list(signature_arguments[1])
    if stack and stack[0].text == "(" and stack[-1].text == ")":
        stack = stack[1:-1]
    separator = next(
        (index for index, token in enumerate(stack) if token.text == "--"),
        None,
    )
    if separator is None:
        separator = next(
            (
                index
                for index in range(len(stack) - 1)
                if stack[index].text == stack[index + 1].text == "-"
            ),
            None,
        )
    inputs = stack if separator is None else stack[:separator]
    effects = []
    for component in _split_top_level(inputs, ","):
        slash = next(
            (index for index, token in enumerate(component) if token.text == "/"),
            None,
        )
        if slash is None or slash == 0 or slash + 1 >= len(component):
            continue
        names = tuple(
            token.text for token in component[:slash]
            if _is_identifier(token.text)
        )
        width = component[slash + 1].text
        if not names or not width.isdigit():
            continue
        field = names[-1]
        effects.append(SourceEffect(
            kind="read",
            ordinal=-len(inputs) + len(effects),
            source_line=component[0].line,
            subject=f"cache -> {field}",
            value=f"dsl-cache-width:{width}",
            arguments=(width,),
        ))
    return tuple(effects)


def _macro_composition_effects(tokens: list[Any]) -> tuple[SourceEffect, ...]:
    """Represent a cases-generator macro as an ordered composition graph."""

    components: list[list[Any]] = []
    start = 0
    depths = {"(": 0, "[": 0, "{": 0}
    closes = {")": "(", "]": "[", "}": "{"}
    for index, token in enumerate(tokens):
        if token.text in depths:
            depths[token.text] += 1
        elif token.text in closes:
            depths[closes[token.text]] -= 1
        elif token.text == "+" and all(depth == 0 for depth in depths.values()):
            components.append(tokens[start:index])
            start = index + 1
    components.append(tokens[start:])
    effects: list[SourceEffect] = []
    for ordinal, component in enumerate(components):
        if not component:
            continue
        rendered = _render(component)
        if (
            len(component) == 3
            and _is_identifier(component[0].text)
            and component[1].text == "/"
            and component[2].text.isdigit()
        ):
            # ``unused/N`` is cases-generator cache-layout metadata, not a
            # call to a missing uop.  Keep it in ordering and semantic hashes
            # as an explicit instruction-stream consumption effect.
            kind = "cache-skip"
            subject = "inline-cache-units"
            value = component[2].text
        else:
            kind = "compose"
            subject = component[0].text if len(component) == 1 else rendered
            value = rendered
        effects.append(
            SourceEffect(
                kind=kind,
                ordinal=ordinal,
                source_line=component[0].line,
                subject=subject,
                value=value,
            )
        )
    return tuple(effects)


def _parameter_name(tokens: tuple[Any, ...]) -> str:
    identifiers = [token.text for token in tokens if _is_identifier(token.text)]
    return identifiers[-1] if identifiers else ""


def _tokenize_source(text: str, path: Path, lexer: Any) -> list[Any]:
    """Tokenize a C translation unit, masking literals only as a fallback.

    The cases-generator lexer is deliberately small and some valid CPython C
    string literals (notably backslash-continued docstrings) contain bytes it
    treats as standalone invalid tokens.  Literal contents cannot contribute
    branch/call/read/write evidence, so retry with comments and literal bodies
    replaced by spaces while preserving every newline and therefore source
    spans.  Syntax errors outside those lexically inert regions still fail
    closed.
    """

    try:
        return _significant(lexer.tokenize(text, filename=str(path)), lexer)
    except SyntaxError:
        masked = _mask_c_comments_and_literals(text)
        return _significant(lexer.tokenize(masked, filename=str(path)), lexer)


def _mask_c_comments_and_literals(text: str) -> str:
    result = list(text)
    state = "code"
    quote = ""
    index = 0
    while index < len(text):
        current = text[index]
        following = text[index + 1] if index + 1 < len(text) else ""
        if state == "code":
            if current == "/" and following == "/":
                result[index] = result[index + 1] = " "
                state = "line-comment"
                index += 2
                continue
            if current == "/" and following == "*":
                result[index] = result[index + 1] = " "
                state = "block-comment"
                index += 2
                continue
            # CPython's Emscripten macros embed JavaScript template literals
            # in otherwise valid C translation units.  Their contents are as
            # lexically inert to C evidence as ordinary string literals.
            if current in {'"', "'", "`"}:
                result[index] = " "
                state = "literal"
                quote = current
            index += 1
            continue
        if state == "line-comment":
            if current == "\n":
                state = "code"
            else:
                result[index] = " "
            index += 1
            continue
        if state == "block-comment":
            if current == "*" and following == "/":
                result[index] = result[index + 1] = " "
                state = "code"
                index += 2
                continue
            if current != "\n":
                result[index] = " "
            index += 1
            continue
        # literal
        if current == "\\" and following:
            result[index] = " "
            if following != "\n":
                result[index + 1] = " "
            index += 2
            continue
        if current == quote:
            result[index] = " "
            state = "code"
            quote = ""
        elif current != "\n":
            result[index] = " "
        index += 1
    return "".join(result)


def _is_identifier(text: str) -> bool:
    return bool(text) and (text[0].isalpha() or text[0] == "_") and all(
        character.isalnum() or character == "_" for character in text
    )


def _statement_interval(tokens: list[Any], start: int) -> tuple[int, int]:
    if start >= len(tokens):
        return start, start
    if tokens[start].text == "{":
        return start, _matching(tokens, start, "{", "}")
    if (
        tokens[start].text == "if"
        and start + 1 < len(tokens)
        and tokens[start + 1].text == "("
    ):
        close = _matching(tokens, start + 1, "(", ")")
        _, consequent_end = _statement_interval(tokens, close + 1)
        after = consequent_end + 1
        if after < len(tokens) and tokens[after].text == "else":
            _, alternate_end = _statement_interval(tokens, after + 1)
            return start, alternate_end
        return start, consequent_end
    end = _statement_end(tokens, start)
    return start, min(end, len(tokens) - 1)


def _statement_terminates(
    tokens: list[Any], start: int, end: int
) -> bool:
    """Whether a statement's final top-level action cannot fall through."""

    if start < 0 or start >= len(tokens) or end < start:
        return False
    inner_start = start + 1 if tokens[start].text == "{" else start
    inner_end = end if tokens[start].text == "{" else end + 1
    depth = 0
    terminal_end = -1
    for index in range(inner_start, inner_end):
        text = tokens[index].text
        if text in {"(", "[", "{"}:
            depth += 1
            continue
        if text in {")", "]", "}"}:
            depth = max(0, depth - 1)
            continue
        if depth == 0 and text in {"return", "goto"}:
            terminal_end = _statement_end(tokens, index + 1)
    if terminal_end < 0:
        return False
    return all(
        token.text in {";", "}"}
        for token in tokens[terminal_end + 1 : inner_end]
    )


def _enclosing_block_end(tokens: list[Any], index: int) -> int:
    candidates = []
    for cursor, token in enumerate(tokens):
        if token.text != "{" or cursor >= index:
            continue
        try:
            close = _matching(tokens, cursor, "{", "}")
        except Exception:
            continue
        if index < close:
            candidates.append((close - cursor, close))
    return min(candidates)[1] if candidates else len(tokens) - 1


def _branch_intervals(
    tokens: list[Any],
) -> tuple[tuple[int, int, str, str, int], ...]:
    intervals: list[tuple[int, int, str, str, int]] = []
    for index, token in enumerate(tokens[:-1]):
        if token.text not in {"if", "while", "for"} or tokens[index + 1].text != "(":
            continue
        try:
            close = _matching(tokens, index + 1, "(", ")")
            start, end = _statement_interval(tokens, close + 1)
        except Exception:
            continue
        condition = _render(tokens[index + 2 : close])
        intervals.append((start, end, condition, "true", index))
        if token.text == "if":
            after = end + 1
            if after < len(tokens) and tokens[after].text == "else":
                try:
                    false_start, false_end = _statement_interval(tokens, after + 1)
                except Exception:
                    continue
                intervals.append(
                    (false_start, false_end, condition, "false", index)
                )
            elif _statement_terminates(tokens, start, end):
                # Statements after a terminating true branch are
                # control-dependent on this predicate being false.
                block_end = _enclosing_block_end(tokens, index)
                if after < block_end:
                    intervals.append(
                        (after, block_end - 1, condition, "false", index)
                    )
    return tuple(intervals)


def _contexts_at(
    ordinal: int,
    intervals: tuple[tuple[int, int, str, str, int], ...],
) -> tuple[tuple[str, str], ...]:
    return tuple(
        (condition, direction)
        for start, end, condition, direction, _ in intervals
        if start <= ordinal <= end
    )


def _effects_from_body(tokens: list[Any]) -> tuple[SourceEffect, ...]:
    effects: list[SourceEffect] = []
    intervals = _branch_intervals(tokens)

    for index, token in enumerate(tokens[:-1]):
        contexts = _contexts_at(index, intervals)
        conditions = tuple(condition for condition, _ in contexts)
        directions = tuple(direction for _, direction in contexts)
        if token.text in {"if", "while", "for", "switch"} and tokens[index + 1].text == "(":
            try:
                close = _matching(tokens, index + 1, "(", ")")
            except Exception:
                continue
            effects.append(
                SourceEffect(
                    kind="branch",
                    ordinal=index,
                    source_line=token.line,
                    subject=token.text,
                    value=_render(tokens[index + 2 : close]),
                    branch_conditions=conditions,
                    branch_directions=directions,
                )
            )
            continue
        if token.text == "return":
            end = _statement_end(tokens, index + 1)
            effects.append(
                SourceEffect(
                    kind="return",
                    ordinal=index,
                    source_line=token.line,
                    subject=_render(tokens[index + 1 : end]),
                    branch_conditions=conditions,
                    branch_directions=directions,
                )
            )
            continue
        if token.text == "case" and index + 2 < len(tokens):
            colon = next(
                (
                    cursor
                    for cursor in range(index + 1, len(tokens))
                    if tokens[cursor].text == ":"
                ),
                None,
            )
            if colon is not None:
                effects.append(
                    SourceEffect(
                        kind="case",
                        ordinal=index,
                        source_line=token.line,
                        subject=_render(tokens[index + 1 : colon]),
                        branch_conditions=conditions,
                        branch_directions=directions,
                    )
                )
        if _is_identifier(token.text) and tokens[index + 1].text == "(":
            if token.text in _CONTROL_WORDS:
                continue
            try:
                close = _matching(tokens, index + 1, "(", ")")
            except Exception:
                continue
            arguments = tuple(
                _render(argument)
                for argument in _split_arguments(tokens[index + 2 : close])
            )
            effects.append(
                SourceEffect(
                    kind="call",
                    ordinal=index,
                    source_line=token.line,
                    subject=token.text,
                    arguments=arguments,
                    branch_conditions=conditions,
                    branch_directions=directions,
                )
            )
            # C permits immediate invocation of a function pointer returned
            # by a cast/projection helper: ``CAST(entry)(args...)``.  The
            # inner helper is a pure representation operation, while the
            # outer parentheses are the observable indirect call.  Preserve
            # both effects rather than silently treating the whole expression
            # as a cast.
            if close + 1 < len(tokens) and tokens[close + 1].text == "(":
                try:
                    invoke_close = _matching(tokens, close + 1, "(", ")")
                except Exception:
                    invoke_close = -1
                if invoke_close >= 0:
                    invoke_arguments = tuple(
                        _render(argument)
                        for argument in _split_arguments(
                            tokens[close + 2 : invoke_close]
                        )
                    )
                    effects.append(SourceEffect(
                        kind="call",
                        ordinal=close + 1,
                        source_line=tokens[close + 1].line,
                        subject=f"{token.text}()",
                        arguments=invoke_arguments,
                        branch_conditions=conditions,
                        branch_directions=directions,
                    ))
            has_instruction_pointer = any(
                any(marker in argument for marker in ("instr", "opcode", "code"))
                for argument in arguments
            )
            if (
                has_instruction_pointer
                and token.text in _OPCODE_INSTALL_PRIMITIVES
            ):
                for target, selector, direction in _opcode_argument_variants(arguments):
                    effects.append(
                        SourceEffect(
                            kind="install",
                            ordinal=index,
                            source_line=token.line,
                            subject=token.text,
                            value=target,
                            arguments=arguments,
                            branch_conditions=(
                                conditions if not selector
                                else (*conditions, selector)
                            ),
                            branch_directions=(
                                directions if not direction
                                else (*directions, direction)
                            ),
                        )
                    )

        if token.text in {"->", "."} and index and index + 2 < len(tokens):
            field = tokens[index + 1].text
            call_open = (
                index + 2
                if tokens[index + 2].text == "("
                else index + 3
                if index + 3 < len(tokens)
                and tokens[index + 2].text == ")"
                and tokens[index + 3].text == "("
                else None
            )
            if _is_identifier(field) and call_open is not None:
                try:
                    close = _matching(tokens, call_open, "(", ")")
                except Exception:
                    close = None
                if close is not None:
                    effects.append(SourceEffect(
                        kind="call",
                        ordinal=index,
                        source_line=token.line,
                        subject=(
                            f"{tokens[index - 1].text} {token.text} {field}"
                        ),
                        arguments=tuple(
                            _render(argument)
                            for argument in _split_arguments(
                                tokens[call_open + 1 : close]
                            )
                        ),
                        branch_conditions=conditions,
                        branch_directions=directions,
                    ))

        if token.text in {"=", "+=", "-=", "|=", "&=", "++", "--"}:
            lhs = _assignment_lhs(tokens, index)
            if not lhs:
                continue
            rhs = ""
            if token.text not in {"++", "--"}:
                end = _statement_end(tokens, index + 1)
                rhs = _render(tokens[index + 1 : end])
            effects.append(
                SourceEffect(
                    kind="write",
                    ordinal=index,
                    source_line=token.line,
                    subject=lhs,
                    value=f"{token.text} {rhs}".strip(),
                    branch_conditions=conditions,
                    branch_directions=directions,
                )
            )
            if token.text == "=" and any(
                marker in lhs for marker in ("op . code", "op -> code")
            ):
                rhs_tokens = tokens[index + 1 : _statement_end(tokens, index + 1)]
                question = next(
                    (
                        offset
                        for offset, item in enumerate(rhs_tokens)
                        if item.text == "?"
                    ),
                    None,
                )
                colon = next(
                    (
                        offset
                        for offset, item in enumerate(rhs_tokens)
                        if item.text == ":"
                    ),
                    None,
                )
                selector = (
                    _render(rhs_tokens[:question])
                    if question is not None
                    and colon is not None
                    and question < colon
                    else ""
                )
                for offset, item in enumerate(rhs_tokens):
                    if not _looks_like_opcode(item.text):
                        continue
                    direction = ""
                    if selector:
                        direction = "true" if question < offset < colon else "false"
                    effects.append(
                        SourceEffect(
                            kind="install",
                            ordinal=index,
                            source_line=token.line,
                            subject=lhs,
                            value=item.text,
                            arguments=(selector, direction) if selector else (),
                            branch_conditions=conditions,
                            branch_directions=directions,
                        )
                    )

        if token.text in {"->", "."} and index and index + 1 < len(tokens):
            subject = f"{tokens[index - 1].text} {token.text} {tokens[index + 1].text}"
            effects.append(
                SourceEffect(
                    kind="read",
                    ordinal=index,
                    source_line=token.line,
                    subject=subject,
                    branch_conditions=conditions,
                    branch_directions=directions,
                )
            )

    effects.extend(_indirect_install_effects(tuple(effects)))
    effects.sort(key=lambda effect: (effect.ordinal, effect.kind, effect.subject))
    return tuple(effects)


def _statement_end(tokens: list[Any], start: int) -> int:
    depths = {"(": 0, "[": 0, "{": 0}
    closes = {")": "(", "]": "[", "}": "{"}
    for cursor in range(start, len(tokens)):
        text = tokens[cursor].text
        if text in depths:
            depths[text] += 1
        elif text in closes:
            depths[closes[text]] -= 1
        elif text == ";" and all(depth == 0 for depth in depths.values()):
            return cursor
    return len(tokens)


def _assignment_lhs(tokens: list[Any], index: int) -> str:
    start = index - 1
    while start >= 0 and tokens[start].text not in {";", "{", "}", ","}:
        start -= 1
    candidate = tokens[start + 1 : index]
    if candidate and all(token.text not in {"->", ".", "["} for token in candidate):
        identifiers = [token for token in candidate if _is_identifier(token.text)]
        if identifiers:
            return identifiers[-1].text
    return _render(candidate)


def _looks_like_opcode(argument: str) -> bool:
    compact = argument.replace(" ", "")
    return (
        compact == argument
        and any(character == "_" for character in compact)
        and compact.upper() == compact
        and all(character.isalnum() or character == "_" for character in compact)
    )


def _opcode_argument_variants(
    arguments: tuple[str, ...],
) -> tuple[tuple[str, str, str], ...]:
    direct = tuple(
        argument for argument in arguments if _looks_like_opcode(argument)
    )
    if len(direct) == 1:
        return ((direct[0], "", ""),)
    variants: list[tuple[str, str, str]] = []
    for argument in arguments:
        if "?" not in argument or ":" not in argument:
            continue
        selector, _, alternatives = argument.partition("?")
        when_true, _, when_false = alternatives.partition(":")
        true_targets = tuple(
            item
            for item in _IDENTIFIER_RE.findall(when_true)
            if _looks_like_opcode(item)
        )
        false_targets = tuple(
            item
            for item in _IDENTIFIER_RE.findall(when_false)
            if _looks_like_opcode(item)
        )
        if len(true_targets) == len(false_targets) == 1:
            normalized_selector = selector.strip().lstrip("(").strip()
            variants.extend((
                (true_targets[0], normalized_selector, "true"),
                (false_targets[0], normalized_selector, "false"),
            ))
    return tuple(variants)


def _atomic_opcode_install_effects(
    effects: tuple[SourceEffect, ...],
    reviewed_contracts: Mapping[str, AtomicContract],
) -> tuple[SourceEffect, ...]:
    """Lift a reviewed atomic opcode-field store into an install effect.

    Some CPython versions install a specialized opcode through a dedicated
    opcode helper, while others use a general atomic-store primitive directly
    on the instruction's opcode field.  The helper spelling is deliberately
    irrelevant here: the reviewed atomic contract, destination field kind,
    and uniquely recoverable opcode operand together establish the effect.
    Ambiguous or indirect operands produce no installation evidence.
    """

    existing = {
        (effect.ordinal, effect.value)
        for effect in effects
        if effect.kind == "install"
    }
    inferred: list[SourceEffect] = []
    for effect in effects:
        if effect.kind != "call":
            continue
        contract = _atomic_contract_for_call(
            effect.subject, reviewed_contracts
        )
        if contract is None or contract.contract_id != "atomic-store":
            continue
        if _field_kind(" ".join(effect.arguments)) != "opcode-field":
            continue
        variants = _opcode_argument_variants(effect.arguments)
        if len(variants) != 1:
            continue
        target, selector, direction = variants[0]
        key = (effect.ordinal, target)
        if key in existing:
            continue
        existing.add(key)
        inferred.append(SourceEffect(
            kind="install",
            ordinal=effect.ordinal,
            source_line=effect.source_line,
            subject=effect.subject,
            value=target,
            arguments=(selector, direction) if selector else (),
            branch_conditions=effect.branch_conditions,
            branch_directions=effect.branch_directions,
        ))
    return tuple(sorted(
        (*effects, *inferred),
        key=lambda effect: (
            effect.ordinal, effect.kind, effect.subject, effect.value
        ),
    ))


def _canonicalize_region(
    region: SourceEffectRegion,
    local_function_names: frozenset[str],
    reviewed_contracts: Mapping[str, AtomicContract],
) -> SourceEffectRegion:
    provider_contract = (
        _atomic_contract_for_call(region.provenance_name, reviewed_contracts)
        if region.region_kind == "function"
        else None
    )
    region_effects = _atomic_opcode_install_effects(
        region.effects, reviewed_contracts
    )
    if provider_contract is not None:
        region_effects = (
            SourceEffect(
                kind="provides",
                ordinal=-1,
                source_line=region.span.start_line,
                subject=region.provenance_name,
                value=provider_contract.contract_id,
            ),
            *region_effects,
        )
    local_names: list[str] = [name for name in region.parameters if name]
    for effect in region_effects:
        if effect.kind != "write":
            continue
        compact = effect.subject.strip()
        if _is_identifier(compact) and compact not in local_names:
            local_names.append(compact)
    local_map = {name: f"v{index}" for index, name in enumerate(local_names)}
    local_callee_map: dict[str, str] = {}
    canonical: list[SourceEffect] = []
    for effect in region_effects:
        is_install_call = effect.kind == "call" and any(
            candidate.kind == "install"
            and candidate.ordinal == effect.ordinal
            and candidate.subject == effect.subject
            for candidate in region_effects
        )
        contract = (
            provider_contract
            if effect.kind == "provides"
            else AtomicContract(
                "opcode-install",
                "opcode-write",
                False,
                "reviewed opcode installation write",
            )
            if is_install_call
            else _atomic_contract_for_call(effect.subject, reviewed_contracts)
            if effect.kind == "call"
            else _atomic_contract_for_noncall(effect)
        )
        if contract is not None:
            semantic_subject = f"contract:{contract.contract_id}"
        elif effect.kind in {"call", "compose"}:
            normalized_callee = _normalize_expression(effect.subject, local_map)
            if normalized_callee in local_map.values():
                # A local definition shadows any same-spelled global helper.
                # This ordering is essential when indexing the entire CPython
                # tree: an unrelated function named ``func`` must not turn a
                # def-use-certified function-pointer call into a direct edge.
                semantic_subject = f"indirect-call:{normalized_callee}"
            elif effect.subject in local_function_names:
                local_callee_map.setdefault(
                    effect.subject, f"fn{len(local_callee_map)}"
                )
                semantic_subject = "source-local-call"
            else:
                semantic_subject = "unknown-call"
        else:
            semantic_subject = _normalize_expression(effect.subject, local_map)
        semantic_value = (
            "source-local-binding"
            if (
                effect.kind == "bind"
                and effect.value in local_function_names
            )
            or (
                effect.kind in {"call", "compose"}
                and effect.subject in local_function_names
            )
            else _normalize_expression(effect.value, local_map)
        )
        semantic_arguments = tuple(
            _normalize_expression(argument, local_map)
            for argument in effect.arguments
        )
        semantic_conditions = tuple(
            _normalize_expression(condition, local_map)
            for condition in effect.branch_conditions
        )
        field_kind = _field_kind(
            " ".join(
                (
                    effect.subject,
                    # Raw arguments preserve aggregate-member spellings when
                    # a parameter happens to share the same identifier (for
                    # example parameter ``init`` and field ``.init``).  Local
                    # alpha-renaming must not rename field identities.
                    *effect.arguments,
                    semantic_subject,
                    semantic_value,
                    *semantic_arguments,
                )
            )
        )
        canonical.append(
            replace(
                effect,
                semantic_subject=semantic_subject,
                semantic_value=semantic_value,
                semantic_arguments=semantic_arguments,
                semantic_branch_conditions=semantic_conditions,
                field_kind=field_kind,
                atomic_contract_id=(
                    None if contract is None else contract.contract_id
                ),
                atomic_contract_sha256=(
                    None if contract is None else contract.semantic_hash
                ),
            )
        )

    effects, dataflow = _attach_dataflow(tuple(canonical), local_map)
    effects = _infer_dataflow_atomic_contracts(effects, dataflow)
    order_edges = tuple(
        SourceOrderEdge(index, index + 1)
        for index in range(max(0, len(effects) - 1))
    )
    semantic_payload = {
        "kind": region.region_kind,
        "effects": [
            {"order": order, **_semantic_effect(effect)}
            for order, effect in enumerate(effects)
        ],
        "dataflow": [asdict(edge) for edge in dataflow],
        "order": [asdict(edge) for edge in order_edges],
    }
    contracts = sorted(
        {
            (effect.atomic_contract_id, effect.atomic_contract_sha256)
            for effect in effects
            if effect.atomic_contract_id and effect.atomic_contract_sha256
        }
    )
    return replace(
        region,
        effects=effects,
        order_edges=order_edges,
        dataflow_edges=dataflow,
        semantic_hash=_hash_json(semantic_payload),
        atomic_contract_hash=_hash_json(contracts),
        dataflow_hash=_hash_json([asdict(edge) for edge in dataflow]),
    )


def _normalize_expression(value: str, local_map: Mapping[str, str]) -> str:
    if not value:
        return ""
    return _IDENTIFIER_RE.sub(
        lambda match: local_map.get(match.group(0), match.group(0)), value
    )


def _atomic_contract_for_call(
    name: str, reviewed: Mapping[str, AtomicContract]
) -> AtomicContract | None:
    if name in reviewed:
        return reviewed[name]
    if "->" in name or "." in name:
        identifiers = _IDENTIFIER_RE.findall(name)
        if identifiers:
            terminal = identifiers[-1]
            if terminal in reviewed:
                return reviewed[terminal]
            name = terminal
    if name == "PyStackRef_AsPyObjectBorrow":
        return AtomicContract(
            "stackref-borrow-projection",
            "pure-projection",
            False,
            "reviewed projection from a live stack reference to its borrowed object",
        )
    if name in {
        "_PyType_CAST",
        "_PyFunction_CAST",
        "_PyCFunctionObject_CAST",
        "_PyList_CAST",
        "_PyTuple_CAST",
        "_PyTuple_ITEMS",
        "_Py_CAST",
    }:
        return AtomicContract(
            "checked-representation-projection",
            "pure-projection",
            False,
            "reviewed representation cast/projection under an explicit runtime invariant",
        )
    if name in {
        "_PyCFunctionFast_CAST",
        "_PyCFunctionFastWithKeywords_CAST",
    }:
        return AtomicContract(
            (
                "native-fast-keywords-entrypoint-projection"
                if "WithKeywords" in name
                else "native-fast-entrypoint-projection"
            ),
            "pure-projection",
            False,
            "reviewed projection of a validated native fastcall entrypoint",
        )
    if name == "_PyCFunctionFast_CAST()":
        return AtomicContract(
            "native-fast-call-boundary",
            "native-call",
            True,
            "reviewed invocation through a METH_FASTCALL entrypoint",
        )
    if name == "_PyCFunctionFastWithKeywords_CAST()":
        return AtomicContract(
            "native-fast-keywords-call-boundary",
            "native-call",
            True,
            "reviewed invocation through a METH_FASTCALL|METH_KEYWORDS entrypoint",
        )
    if name in {
        "_Py_BuiltinCallFast_StackRef",
        "_Py_BuiltinCallFastWithKeywords_StackRef",
    }:
        return AtomicContract(
            (
                "builtin-fast-keywords-call-boundary"
                if "Keywords" in name
                else "builtin-fast-call-boundary"
            ),
            "native-call",
            True,
            "reviewed exact-builtin fastcall boundary",
        )
    if name in {
        "_PyCallMethodDescriptorFast_StackRef",
        "_PyCallMethodDescriptorFastWithKeywords_StackRef",
    }:
        return AtomicContract(
            (
                "method-descriptor-fast-keywords-call-boundary"
                if "Keywords" in name
                else "method-descriptor-fast-call-boundary"
            ),
            "native-call",
            True,
            "reviewed exact-method-descriptor fastcall boundary",
        )
    if name == "_PyCFunction_TrampolineCall":
        return AtomicContract(
            "native-trampoline-call-boundary",
            "native-call",
            True,
            "reviewed recursion-guarded native trampoline call boundary",
        )
    if name == "_Py_OPCODE":
        return AtomicContract(
            "opcode-read",
            "instruction-read",
            False,
            "reviewed projection of the opcode field from an instruction word",
        )
    if name == "Py_TYPE":
        return AtomicContract(
            "exact-type-projection",
            "pure-projection",
            False,
            "reviewed projection of an object's exact runtime type",
        )
    if name == "PyObject_Str":
        return AtomicContract(
            "string-conversion-boundary",
            "python-call",
            True,
            "reviewed Python string-conversion call and exception boundary",
        )
    if name == "PySequence_Tuple":
        return AtomicContract(
            "tuple-conversion-boundary",
            "python-call",
            True,
            "reviewed Python tuple-conversion call and exception boundary",
        )
    if name == "_Py_Check_ArgsIterable":
        return AtomicContract(
            "argument-iterable-check",
            "python-call",
            True,
            "reviewed extended-call iterable validation and TypeError boundary",
        )
    if name == "PyObject_Length":
        return AtomicContract(
            "length-query-boundary",
            "python-call",
            True,
            "reviewed Python length protocol call and exception boundary",
        )
    if name == "PyLong_FromSsize_t":
        return AtomicContract(
            "ssize-int-boxing-boundary",
            "allocation",
            True,
            "reviewed boxing of a Py_ssize_t result with allocation failure",
        )
    if name == "_Py_CallBuiltinClass_StackRef":
        return AtomicContract(
            "builtin-class-call-boundary",
            "python-call",
            True,
            "reviewed exact builtin-class vectorcall boundary",
        )
    if name == "tp_vectorcall":
        return AtomicContract(
            "type-vectorcall-boundary",
            "python-call",
            True,
            "reviewed invocation through a validated type vectorcall slot",
        )
    if name == "PyObject_IsInstance":
        return AtomicContract(
            "isinstance-call-boundary",
            "python-call",
            True,
            "reviewed Python instance-check protocol and exception boundary",
        )
    if name == "_PyList_AppendTakeRef":
        return AtomicContract(
            "list-append-mutation-boundary",
            "heap-mutation",
            True,
            "reviewed list append ownership transfer and mutation boundary",
        )
    if name == "PyType_GenericAlloc":
        return AtomicContract(
            "object-allocation-boundary",
            "allocation",
            True,
            "reviewed generic type allocation and failure boundary",
        )
    if name == "_PyFrame_PushTrampolineUnchecked":
        return AtomicContract(
            "frame-entry",
            "frame-entry",
            True,
            "reviewed trampoline-frame allocation and entry boundary",
        )
    if name == "_PyThreadState_HasStackSpace":
        return AtomicContract(
            "stack-space-predicate",
            "predicate",
            False,
            "reviewed native stack-space availability predicate",
        )
    if name == "_PyEval_FrameClearAndPop":
        return AtomicContract(
            "frame-cleanup-boundary",
            "frame-cleanup",
            True,
            "reviewed frame clear-and-pop failure cleanup boundary",
        )
    if name == "_PyFrame_GetBytecode":
        return AtomicContract(
            "frame-bytecode-projection",
            "pure-projection",
            False,
            "reviewed projection of a frame's current bytecode array",
        )
    if name == "STACKREFS_TO_PYOBJECTS":
        return AtomicContract(
            "stackref-array-conversion",
            "allocation-and-projection",
            True,
            "reviewed stack-reference array conversion with allocation failure boundary",
        )
    if name == "STACKREFS_TO_PYOBJECTS_CLEANUP":
        return AtomicContract(
            "stackref-array-cleanup",
            "allocation-cleanup",
            False,
            "reviewed cleanup paired with stack-reference array conversion",
        )
    if name == "CONVERSION_FAILED":
        return AtomicContract(
            "stackref-conversion-failure-predicate",
            "predicate",
            False,
            "reviewed failure predicate for stack-reference array conversion",
        )
    if name == "write_u32":
        return AtomicContract(
            "atomic-store",
            "atomic-write",
            False,
            "reviewed 32-bit inline-cache write primitive",
        )
    if name == "_PyType_IsReady":
        return AtomicContract(
            "type-readiness-predicate",
            "predicate",
            False,
            "reviewed type-readiness predicate",
        )
    if name in {"_PyDictKeys_StringLookupSplit", "_PyDict_LookupIndex"}:
        return AtomicContract(
            "dict-index-lookup",
            "pure-lookup",
            False,
            "reviewed dictionary key-to-index lookup",
        )
    if name == "_PyObject_InlineValues":
        return AtomicContract(
            "inline-values-projection",
            "pure-projection",
            False,
            "reviewed managed-object inline-values projection",
        )
    if name == "_PyObject_GetManagedDict":
        return AtomicContract(
            "managed-dict-projection",
            "pure-projection",
            False,
            "reviewed managed-object dictionary projection",
        )
    if name == "_PyDictValues_AddToInsertionOrder":
        return AtomicContract(
            "insertion-order-transition",
            "container-mutation",
            True,
            "reviewed managed inline-values insertion-order transition",
        )
    if name == "_PyDict_HasSplitTable":
        return AtomicContract(
            "dict-layout-predicate",
            "predicate",
            False,
            "reviewed dictionary split-table layout predicate",
        )
    if name == "_PyDict_EnsureSharedOnRead":
        return AtomicContract(
            "dict-sharing-transition",
            "concurrency-state",
            False,
            "reviewed free-threaded dictionary sharing transition",
        )
    if name == "_PyDict_NotifyEvent":
        return AtomicContract(
            "dict-invalidation-notification",
            "observable-mutation",
            True,
            "reviewed dictionary watcher notification boundary",
        )
    if name == "PyObject_SetAttr":
        return AtomicContract(
            "generic-attribute-assignment",
            "protocol-dispatch",
            True,
            "reviewed generic attribute-assignment boundary",
        )
    if name == "PyStackRef_AsPyObjectSteal":
        return AtomicContract(
            "stackref-ownership",
            "ownership-transition",
            False,
            "reviewed transfer from a live stack reference to an owned object",
        )
    if name == "PyStackRef_MakeHeapSafe":
        return AtomicContract(
            "stackref-heap-safe",
            "ownership-transition",
            False,
            "reviewed conversion of a live stack reference to heap-safe ownership",
        )
    if name == "PyStackRef_TYPE":
        return AtomicContract(
            "stackref-type-projection",
            "pure-projection",
            False,
            "reviewed projection from a live stack reference to its exact runtime type",
        )
    if name in {"PyStackRef_Wrap", "PyStackRef_Unwrap"}:
        return AtomicContract(
            "stackref-representation-codec",
            "pure-conversion",
            False,
            "reviewed stack-reference representation conversion",
        )
    if name in {"EXIT_IF", "DEOPT_IF"}:
        return AtomicContract(
            "guard-control-exit",
            "control",
            False,
            "reviewed guard exit or deoptimization transfer",
        )
    if name in {"DEAD", "INPUTS_DEAD"}:
        return AtomicContract(
            "lifetime-marker",
            "internal-check",
            False,
            "reviewed cases-generator dead-value marker",
        )
    if name in {
        "LOAD_IP", "LOAD_SP", "SYNC_SP", "SAVE_STACK", "RELOAD_STACK",
        "_PyFrame_SetStackPointer", "_PyFrame_StackPush",
        "_PyFrame_GetStackPointer",
    }:
        return AtomicContract(
            "frame-stack-transition",
            "frame-state",
            False,
            "reviewed interpreter frame instruction/stack state transition",
        )
    if name in {
        "DTRACE_FUNCTION_ENTRY", "LLTRACE_RESUME_FRAME", "RECORD_VALUE",
    }:
        return AtomicContract(
            "monitoring-boundary",
            "monitoring",
            True,
            "reviewed observable tracing or instrumentation boundary",
        )
    if name in {"IS_PEP523_HOOKED", "gen_try_set_executing"}:
        return AtomicContract(
            "generator-frame-predicate",
            "predicate",
            False,
            "reviewed generator/frame execution-state predicate",
        )
    if name == "PyStackRef_IsNull":
        return AtomicContract(
            "iterator-marker-predicate",
            "predicate",
            False,
            "reviewed null iterator-marker predicate",
        )
    if name == "PyStackRef_IsNone":
        return AtomicContract(
            "iterator-none-predicate",
            "predicate",
            False,
            "reviewed exact-None iterator value predicate",
        )
    if name in {"PyStackRef_IsError", "PyStackRef_IsValid"}:
        return AtomicContract(
            "iterator-result-predicate",
            "predicate",
            False,
            "reviewed tagged iterator result/error predicate",
        )
    if name in {"_PyForIter_VirtualIteratorNext", "_PyIter_Send"}:
        return AtomicContract(
            "iterator-boundary",
            "iterator-transition",
            True,
            "reviewed iterator send/virtual-next transition",
        )
    if name == "_PyEval_GetIter":
        return AtomicContract(
            "iterator-producer",
            "iterator-transition",
            True,
            "reviewed generic iterator construction boundary",
        )
    if name == "DISPATCH_INLINED":
        return AtomicContract(
            "checked-frame-dispatch",
            "frame-transition",
            True,
            "reviewed transfer into the interpreter start-frame path, including its recursion check",
        )
    if name == "PyObject_CallMethodOneArg":
        return AtomicContract(
            "observable-call",
            "python-call",
            True,
            "reviewed Python-visible one-argument method call boundary",
        )
    if name == "_PyGen_FetchStopIterationValue":
        return AtomicContract(
            "exception-boundary",
            "exception",
            True,
            "reviewed StopIteration value extraction and error boundary",
        )
    if name == "_Py_ID":
        return AtomicContract(
            "identifier-projection",
            "pure-projection",
            False,
            "reviewed static interned-identifier projection",
        )
    if name in {"_PyLong_CompactValue", "_PyLong_IsNonNegativeCompact"}:
        return AtomicContract(
            (
                "compact-integer-projection"
                if name == "_PyLong_CompactValue"
                else "nonnegative-compact-integer-predicate"
            ),
            "pure-projection" if name == "_PyLong_CompactValue" else "predicate",
            False,
            "reviewed compact-integer value or range operation",
        )
    if name == "_PyList_ITEMS":
        return AtomicContract(
            "list-storage-projection",
            "pure-projection",
            False,
            "reviewed exact-list storage projection",
        )
    if name == "_PyDict_SetItem_Take2":
        return AtomicContract(
            "dict-item-mutation",
            "container-mutation",
            True,
            "reviewed dictionary mutation with owned key/value inputs",
        )
    if name == "PyObject_SetItem":
        return AtomicContract(
            "generic-item-assignment",
            "protocol-dispatch",
            True,
            "reviewed generic item-assignment dispatch and Python-exception boundary",
        )
    if name in {"GLOBALS", "BUILTINS"}:
        return AtomicContract(
            "namespace-projection",
            "pure-projection",
            False,
            "reviewed interpreter namespace dictionary projection",
        )
    if name in {"DK_IS_UNICODE", "DK_UNICODE_ENTRIES", "DK_SIZE"}:
        return AtomicContract(
            {
                "DK_IS_UNICODE": "dict-unicode-layout-predicate",
                "DK_UNICODE_ENTRIES": "dict-entry-array-projection",
                "DK_SIZE": "dict-capacity-projection",
            }[name],
            "pure-projection",
            False,
            "reviewed exact-dictionary key-layout operation",
        )
    if name == "_Py_TryIncrefCompareStackRef":
        return AtomicContract(
            "stable-dict-entry-read",
            "ownership-transition",
            False,
            "reviewed stable dictionary entry read with owned stack-reference result",
        )
    if name == "_PyDict_LookupIndexAndValue":
        return AtomicContract(
            "dict-index-lookup",
            "container-read",
            False,
            "reviewed exact-dictionary name-to-index and value lookup",
        )
    if name == "_PyDict_GetKeysVersionForCurrentState":
        return AtomicContract(
            "dict-keys-version-producer",
            "version-read",
            False,
            "reviewed watched dictionary keys-version production",
        )
    if name == "PyDict_Watch":
        return AtomicContract(
            "dict-invalidation-registration",
            "invalidation-registration",
            False,
            "reviewed dictionary mutation watcher registration",
        )
    if name == "PyMutex_IsLocked":
        return AtomicContract(
            "lock-state-predicate",
            "predicate",
            False,
            "reviewed interpreter lock-state predicate",
        )
    if name == "_PyEval_LoadGlobalStackRef":
        return AtomicContract(
            "generic-global-lookup",
            "protocol-dispatch",
            True,
            "reviewed ordered globals-then-builtins lookup and NameError boundary",
        )
    if name == "_PySuper_Lookup":
        return AtomicContract(
            "super-lookup-boundary",
            "descriptor-dispatch",
            True,
            "reviewed super MRO lookup, descriptor dispatch, and exception boundary",
        )
    if name in {
        "PyObject_Call",
        "PyObject_Vectorcall",
        "_Py_VectorCall_StackRefSteal",
        "_Py_VectorCallInstrumentation_StackRefSteal",
    }:
        return AtomicContract(
            "generic-call-boundary",
            "python-call",
            True,
            "reviewed generic object/vector call and Python-exception boundary",
        )
    if name in {"PyFunction_GET_CODE", "PyFunction_GET_GLOBALS"}:
        return AtomicContract(
            "python-function-state-projection",
            "pure-projection",
            False,
            "reviewed projection from an exact Python function",
        )
    if name == "PyObject_GetAttr":
        return AtomicContract(
            "generic-attribute-lookup",
            "descriptor-dispatch",
            True,
            "reviewed generic attribute lookup and descriptor/exception boundary",
        )
    if name == "GETITEM":
        return AtomicContract(
            "indexed-static-read",
            "pure-read",
            False,
            "reviewed indexed read from an interpreter-owned static table",
        )
    if name == "Py_CLEAR":
        return AtomicContract(
            "reference-count-transition",
            "ownership-transition",
            True,
            "reviewed clear-and-decref ownership transition",
        )
    if name == "_PyUnicode_EqualToASCIIString":
        return AtomicContract(
            "compiler-name-predicate",
            "predicate",
            False,
            "reviewed compiler identifier-to-ASCII predicate",
        )
    if name == "_PyST_GetScope":
        return AtomicContract(
            "compiler-scope-read",
            "pure-read",
            False,
            "reviewed symbol-table scope lookup",
        )
    if name == "asdl_seq_LEN":
        return AtomicContract(
            "ast-sequence-length",
            "pure-read",
            False,
            "reviewed AST sequence length projection",
        )
    if name == "asdl_seq_GET":
        return AtomicContract(
            "ast-sequence-item",
            "pure-read",
            False,
            "reviewed AST sequence item projection",
        )
    if name in {"SYMTABLE_ENTRY", "SYMTABLE", "METADATA"}:
        return AtomicContract(
            "compiler-metadata-projection",
            "pure-projection",
            False,
            "reviewed compiler metadata projection",
        )
    if name == "_PyCompile_GetRefType":
        return AtomicContract(
            "compiler-reference-kind",
            "pure-read",
            False,
            "reviewed compiler closure-reference classification",
        )
    if name in {"RETURN_IF_ERROR", "RETURN_IF_ERROR_IN_SCOPE"}:
        return AtomicContract(
            "compiler-error-propagation",
            "exception-boundary",
            False,
            "reviewed compiler error propagation boundary",
        )
    if name == "ADDOP_NAME":
        return AtomicContract(
            "bytecode-name-emission",
            "compiler-emission",
            False,
            "reviewed name-bearing bytecode emission",
        )
    if name in {"ADDOP", "ADDOP_I"}:
        return AtomicContract(
            "bytecode-emission",
            "compiler-emission",
            False,
            "reviewed bytecode emission",
        )
    if name in {"VISIT", "VISIT_SEQ"}:
        return AtomicContract(
            "compiler-recursive-visit",
            "compiler-traversal",
            False,
            "reviewed recursive AST compilation",
        )
    if name == "LOC":
        return AtomicContract(
            "source-location-projection",
            "pure-projection",
            False,
            "reviewed AST source-location projection",
        )
    if name == "_PyCompile_MaybeMangle":
        return AtomicContract(
            "compiler-name-mangling",
            "compiler-operation",
            False,
            "reviewed compiler identifier mangling",
        )
    if name == "_PyCompile_DictAddObj":
        return AtomicContract(
            "compiler-name-index",
            "compiler-operation",
            False,
            "reviewed compiler name-table insertion and index production",
        )
    if name == "_PyAsyncGenASend_Send":
        return AtomicContract(
            "async-generator-send-boundary",
            "iterator-transition",
            True,
            "reviewed async-generator asend transition and exception boundary",
        )
    if name == "PyStackRef_CLOSE_SPECIALIZED":
        return AtomicContract(
            "reference-count-transition",
            "ownership-transition",
            True,
            "reviewed specialized stack-reference close and finalizer boundary",
        )
    if name == "PySequence_Contains":
        return AtomicContract(
            "generic-membership-dispatch",
            "protocol-dispatch",
            True,
            "reviewed sequence membership dispatch and iterator fallback boundary",
        )
    if name in {"PyDict_Contains", "dict_contains"}:
        return AtomicContract(
            "dict-membership",
            "membership-operation",
            True,
            "reviewed dictionary-family membership helper contract",
        )
    if name in {"_PySet_Contains", "set_contains"}:
        return AtomicContract(
            "set-membership",
            "membership-operation",
            True,
            "reviewed set-family membership helper contract",
        )
    if name == "_PySequence_IterSearch":
        return AtomicContract(
            "iterator-membership-fallback",
            "protocol-dispatch",
            True,
            "reviewed iterator-based membership fallback boundary",
        )
    if name == "_Py_CheckSlotResult":
        return AtomicContract(
            "slot-result-validation",
            "exception-boundary",
            True,
            "reviewed slot return-value validation and SystemError boundary",
        )
    if name == "Py_SAFE_DOWNCAST":
        return AtomicContract(
            "integer-narrowing-projection",
            "pure-conversion",
            False,
            "reviewed range-preserving integer narrowing conversion",
        )
    if name == "PyList_GET_SIZE":
        return AtomicContract(
            "list-length-read",
            "pure-read",
            False,
            "reviewed exact-list length read",
        )
    if name in {"PyList_GET_ITEM", "_PyList_GetItemRefNoLock"}:
        return AtomicContract(
            "list-item-read",
            "container-read",
            False,
            "reviewed exact-list indexed item read",
        )
    if name == "PyTuple_GET_SIZE":
        return AtomicContract(
            "tuple-length-read",
            "pure-read",
            False,
            "reviewed exact-tuple length read, independent of the tuple's role",
        )
    if name == "PyTuple_GET_ITEM":
        return AtomicContract(
            "tuple-item-read",
            "container-read",
            False,
            "reviewed exact-tuple indexed item read",
        )
    if name == "PyLong_FromLong":
        return AtomicContract(
            "integer-boxing-allocation",
            "allocation",
            True,
            "reviewed integer boxing allocation and exception boundary",
        )
    if name in {
        "Py_DECREF", "Py_XDECREF", "Py_INCREF", "Py_XINCREF",
        "Py_NewRef", "Py_XNewRef",
    }:
        return AtomicContract(
            "reference-count-transition",
            "ownership-transition",
            True,
            "reviewed Python ownership transition, including finalizer boundary",
        )
    if name.startswith(("FT_ATOMIC_LOAD", "_Py_atomic_load", "Py_atomic_load")):
        return AtomicContract(
            "atomic-load", "read", False, "reviewed atomic load effect"
        )
    if name.startswith(("FT_ATOMIC_STORE", "_Py_atomic_store", "Py_atomic_store")):
        return AtomicContract(
            "atomic-store", "write", False, "reviewed atomic store effect"
        )
    if name in {
        "check_periodics", "check_periodics_at_end", "_Py_HandlePending",
    }:
        return AtomicContract(
            "periodic-event-boundary",
            "runtime-event-boundary",
            True,
            "reviewed pending-event handling boundary with Python-visible outcomes",
        )
    if name in {
        "_Py_CHECK_EMSCRIPTEN_SIGNALS_PERIODICALLY",
        "QSBR_QUIESCENT_STATE",
    }:
        return AtomicContract(
            "periodic-runtime-maintenance",
            "runtime-maintenance",
            name == "_Py_CHECK_EMSCRIPTEN_SIGNALS_PERIODICALLY",
            "reviewed periodic signal or quiescent-state maintenance boundary",
        )
    if name in {
        "backoff_counter_triggers", "IS_JIT_TRACING",
    }:
        return AtomicContract(
            "tier2-entry-predicate",
            "predicate",
            False,
            "reviewed tier-2 eligibility predicate",
        )
    if name in {
        "restart_backoff_counter", "initial_jump_backoff_counter",
        "ADVANCE_ADAPTIVE_COUNTER",
    }:
        return AtomicContract(
            "adaptive-counter-transition",
            "counter-transition",
            False,
            "reviewed adaptive backoff counter transition",
        )
    if name in {"_PyJit_TryInitializeTracing", "_PyOptimizer_Optimize"}:
        return AtomicContract(
            "tier2-entry-boundary",
            "tier2-boundary",
            True,
            "reviewed tier-2 construction boundary governed by the JitOracle contract",
        )
    if name in {"ENTER_TRACING", "GOTO_TIER_TWO"}:
        return AtomicContract(
            "tier2-entry-transfer",
            "control",
            False,
            "reviewed transfer from tier-1 execution to a tier-2 continuation",
        )
    if name in {
        "_PyFrame_GetCode", "_PyFrame_GetBytecode",
        "_PyEval_GetExecutableCode",
    }:
        return AtomicContract(
            "frame-code-projection",
            "pure-projection",
            False,
            "reviewed frame-to-code or executable-bytecode projection",
        )
    if name == "_Py_Instrument":
        return AtomicContract(
            "instrumentation-boundary",
            "instrumentation",
            True,
            "reviewed bytecode instrumentation boundary with Python-visible failure",
        )
    if (
        name in {"ERROR_IF", "ERROR_NO_POP"}
        or name.startswith(("PyErr_", "_PyErr_"))
    ):
        return AtomicContract(
            "exception-boundary",
            "exception",
            True,
            "reviewed observable Python exception-state boundary",
        )
    if name.startswith("_PyEval_Monitor"):
        return AtomicContract(
            "monitoring-boundary",
            "monitoring",
            True,
            "reviewed observable monitoring callback boundary",
        )
    if name in {
        "JUMPBY", "DISPATCH", "DISPATCH_SAME_OPARG", "SKIP_OVER",
        "JUMP_TO_LABEL",
    }:
        return AtomicContract(
            "control-transfer",
            "control",
            False,
            "reviewed interpreter control-transfer primitive",
        )
    if name == "INSTR_OFFSET":
        return AtomicContract(
            "instruction-offset-projection",
            "pure-projection",
            False,
            "reviewed projection of the current instruction offset",
        )
    if name == "INSTRUCTION_STATS":
        return AtomicContract(
            "instruction-statistic",
            "diagnostic-counter",
            False,
            "reviewed non-observable interpreter instruction statistic",
        )
    if name == "assert":
        return AtomicContract(
            "assertion",
            "internal-check",
            False,
            "reviewed non-semantic debug assertion",
        )
    if name == "PyObject_GetIter":
        return AtomicContract(
            "iterator-producer",
            "iterator-construction",
            True,
            "reviewed generic iterator construction boundary",
        )
    if name == "PyStackRef_IsTaggedInt":
        return AtomicContract(
            "tagged-index-predicate",
            "predicate",
            False,
            "reviewed tagged iterator-index predicate",
        )
    if name in {
        "PyStackRef_TagInt", "PyStackRef_UntagInt",
        "PyStackRef_IncrementTaggedIntNoOverflow",
    }:
        return AtomicContract(
            "tagged-index-codec",
            "pure-conversion",
            False,
            "reviewed tagged iterator-index encoding/decoding",
        )
    if name in {"_tp_iteritem", "tp_iternext"}:
        return AtomicContract(
            "iterator-boundary",
            "iterator-transition",
            True,
            "reviewed indirect iterator slot dispatch boundary",
        )
    if name in {
        "PyStackRef_CLOSE", "PyStackRef_XCLOSE",
        "PyStackRef_FromPyObjectSteal", "PyStackRef_DUP",
        "PyStackRef_FromPyObjectNew", "DECREF_INPUTS",
    }:
        return AtomicContract(
            "stackref-ownership",
            "ownership-transition",
            name in {"PyStackRef_CLOSE", "PyStackRef_XCLOSE"},
            "reviewed stack-reference ownership transition",
        )
    if name in {
        "_PyObject_IsUniquelyReferenced",
        "_Py_IsOwnedByCurrentThread",
        "_PyObject_GC_IS_SHARED",
        "_PyInterpreterState_IsSpecializationEnabled",
    }:
        return AtomicContract(
            "runtime-state-predicate",
            "predicate",
            False,
            "reviewed ownership/thread/GC-state predicate",
        )
    if name == "_PyInterpreterState_GET":
        return AtomicContract(
            "interpreter-state-projection",
            "pure-projection",
            False,
            "reviewed projection of the current interpreter state",
        )
    if name in {
        "SPECIALIZATION_FAIL",
        "STAT_INC",
        "CALL_STAT_INC",
        "EVAL_CALL_STAT_INC_IF_FUNCTION",
    }:
        return AtomicContract(
            "specialization-statistic",
            "diagnostic-counter",
            False,
            "reviewed non-observable specialization statistic",
        )
    if name in {
        "_Py_CheckRecursiveCall",
        "_Py_EnterRecursiveCallTstate",
        "_Py_EnterRecursivePy",
        "_Py_ReachedRecursionLimit",
        "_Py_MakeRecCheck",
    }:
        return AtomicContract(
            "recursion-check",
            "counter-boundary",
            True,
            "reviewed recursion counter/error boundary",
        )
    if name in {
        "_PyEval_FramePushAndInit",
        "_PyEvalFramePushAndInit",
        "_PyEvalFramePushAndInit_Ex",
        "_PyEval_EvalFramePushAndInit",
        "_PyFrame_PushUnchecked",
    }:
        return AtomicContract(
            "frame-entry", "frame-entry", True, "reviewed frame-entry boundary"
        )
    if name in {"PyIter_Next", "PyIter_NextItem", "_PyGen_Send"}:
        return AtomicContract(
            "iterator-boundary",
            "iterator-transition",
            True,
            "reviewed iterator dispatch boundary",
        )
    if "CRITICAL_SECTION" in name:
        return AtomicContract(
            "critical-section",
            "lock-boundary",
            False,
            "reviewed critical-section entry/exit effect",
        )
    if name in {"BEGIN_TYPE_LOCK", "END_TYPE_LOCK"}:
        return AtomicContract(
            "type-lock-boundary",
            "lock-boundary",
            False,
            "reviewed type-cache lock entry/exit effect",
        )
    if (
        name.endswith("Check")
        or name.endswith("CheckExact")
        or "_CheckExact" in name
        or name in {"Py_IS_TYPE", "Py_TYPE", "LOCK_OBJECT", "UNLOCK_OBJECT"}
    ):
        return AtomicContract(
            "predicate-or-lock",
            "predicate",
            False,
            "reviewed predicate/lock primitive",
        )
    return None


def _atomic_contract_for_noncall(effect: SourceEffect) -> AtomicContract | None:
    if (
        effect.kind == "write"
        and _field_kind(effect.subject + " " + effect.value) == "cache-version"
        and "CLEARED" in effect.value.upper()
    ):
        return AtomicContract(
            "version-invalidation-write",
            "version-invalidation",
            False,
            "reviewed transition of a versioned object to its cleared sentinel",
        )
    if effect.kind == "compose" and effect.subject == "flush":
        return AtomicContract(
            "frame-stack-transition",
            "frame-state",
            False,
            "reviewed cases-generator stack flush boundary",
        )
    if effect.kind == "read" and effect.value.startswith("dsl-cache-width:"):
        return AtomicContract(
            "inline-cache-read",
            "instruction-layout",
            False,
            "reviewed cases-generator cache operand consumption",
        )
    if (
        effect.kind == "write"
        and "PyStackRef_NULL" in effect.value
    ):
        return AtomicContract(
            "null-marker-write",
            "stack-marker",
            False,
            "reviewed null stack-reference marker production",
        )
    if effect.kind == "bind":
        return AtomicContract(
            "aggregate-slot-binding",
            "static-binding",
            False,
            "reviewed static aggregate field-to-provider binding",
        )
    if effect.kind == "install":
        return AtomicContract(
            "opcode-install",
            "opcode-write",
            False,
            "reviewed opcode installation write",
        )
    if effect.kind == "cache-skip":
        return AtomicContract(
            "inline-cache-layout",
            "instruction-layout",
            False,
            "reviewed cases-generator inline-cache consumption effect",
        )
    if effect.kind == "case" and "Await_kind" in (
        effect.subject + " " + effect.value
    ):
        return AtomicContract(
            "await-expression-case",
            "compiler-control",
            False,
            "reviewed compiler dispatch case for an await expression",
        )
    return None


def _contract_is_observable(contract_id: str) -> bool:
    return contract_id in {
        "exception-boundary",
        "recursion-check",
        "frame-entry",
        "checked-frame-dispatch",
        "iterator-boundary",
        "observable-call",
        "integer-boxing-allocation",
        "monitoring-boundary",
        "periodic-event-boundary",
        "periodic-runtime-maintenance",
        "tier2-entry-boundary",
        "instrumentation-boundary",
        "generic-membership-dispatch",
        "dict-membership",
        "set-membership",
        "iterator-membership-fallback",
        "membership-slot-dispatch",
        "slot-result-validation",
        "stackref-array-conversion",
        "native-fast-call-boundary",
        "native-fast-keywords-call-boundary",
        "builtin-fast-call-boundary",
        "builtin-fast-keywords-call-boundary",
        "method-descriptor-fast-call-boundary",
        "method-descriptor-fast-keywords-call-boundary",
        "native-trampoline-call-boundary",
        "method-descriptor-indirect-call-boundary",
        "builtin-indirect-call-boundary",
    }


def _field_kind(value: str) -> str | None:
    lowered = value.lower()
    compact = lowered.replace(" ", "")
    members = tuple(
        member.lower()
        for member in re.findall(
            r"(?:->|\.)([A-Za-z_][A-Za-z0-9_]*)", compact
        )
    )
    if "eval_breaker" in compact:
        return "interpreter-event-state"
    if "instrumentation_version" in compact:
        return "instrumentation-version"
    if "tlbc_index" in compact:
        return "thread-bytecode-index"
    if "sq_contains" in compact:
        return "membership-slot"
    if "tp_as_sequence" in compact:
        return "sequence-protocol-table"
    if "tp_vectorcall" in compact:
        return "type-vectorcall-state"
    if any(marker in compact for marker in (
        "pymethod_get_function", "pymethod_get_self", "im_func", "im_self",
    )):
        return "bound-method-state"
    if "_spec_cache" in compact and (
        "->init" in compact or ".init" in compact
    ):
        return "type-init-cache"
    if any(marker in compact for marker in (
        # ``PyCFunctionObject`` owns a ``PyMethodDef *m_ml``.  The terminal
        # field is still named ``ml_meth``, but this path denotes builtin
        # callable state rather than a method-descriptor operand.  Classify
        # the structural ownership path before the shared terminal field.
        "m_ml", "pycfunctionobject",
        "pycfunction_get_function", "pycfunction_get_flags",
        "pycfunction_get_self",
    )):
        return "builtin-cfunction-state"
    if any(marker in compact for marker in ("ml_meth", "d_method", "d_common")):
        return "method-descriptor-state"
    if any(marker in compact for marker in ("recursion_remaining", "remaining_recursion")):
        return "recursion-counter"
    if "frame_state" in compact or "gi_frame_state" in compact:
        return "frame-state"
    if any(marker in compact for marker in ("it_index", "iterator", "tp_iternext")):
        return "iterator-state"
    # Match version-valued identifiers, not an arbitrary substring.  In
    # particular, ``tuple-conversion-boundary`` is not cache state merely
    # because ``conversion`` contains the letters ``version``.
    # Keep lexical boundaries here.  The canonical effect description joins
    # subject, value, and arguments with spaces; removing those spaces can
    # merge ``type_version`` with a following ``dsl-cache-width`` marker and
    # hide the version-valued cache operand.
    identifiers = tuple(_IDENTIFIER_RE.findall(lowered))
    if any(
        identifier == "version"
        or identifier.endswith("_version")
        or identifier.startswith("version_")
        for identifier in identifiers
    ) or any(marker in compact for marker in ("tp_version_tag", "func_version")):
        return "cache-version"
    if members and members[-1] in {"index", "hint", "offset"}:
        return "cache-index"
    if members and members[-1] == "counter":
        return "cache-counter"
    if any(marker in compact for marker in (
        "cache->index", "cache.index", "cache->hint", "cache.hint",
        "cache->offset", "cache.offset",
    )):
        return "cache-index"
    if "counter" in compact and "cache" in compact:
        return "cache-counter"
    if "cache" in compact:
        return "cache-field"
    if any(marker in compact for marker in ("op.code", "op->code", "opcode")):
        return "opcode-field"
    return None


def _field_identity(value: str) -> str:
    compact = value.replace(" ", "")
    members = re.findall(r"(?:->|\.)([A-Za-z_][A-Za-z0-9_]*)", compact)
    if members:
        return members[-1]
    identifiers = _IDENTIFIER_RE.findall(compact)
    return identifiers[-1] if identifiers else compact


def _effect_identifier_uses(effect: SourceEffect) -> tuple[str, ...]:
    expressions: list[str] = []
    if effect.kind == "write":
        expressions.append(effect.semantic_value)
        if any(marker in effect.semantic_subject for marker in ("->", ".", "[")):
            expressions.append(effect.semantic_subject)
    elif effect.kind == "call":
        expressions.extend(effect.semantic_arguments)
        if effect.semantic_subject.startswith("indirect-call:"):
            expressions.append(
                effect.semantic_subject.removeprefix("indirect-call:")
            )
    elif effect.kind == "return":
        expressions.append(effect.semantic_subject)
    else:
        expressions.extend((effect.semantic_subject, effect.semantic_value))
    expressions.extend(effect.semantic_branch_conditions)
    identifiers = tuple(
        identifier
        for expression in expressions
        for identifier in _IDENTIFIER_RE.findall(expression)
        if identifier.startswith("v") and identifier[1:].isdigit()
    )
    field_uses: tuple[str, ...] = ()
    if effect.kind != "write":
        field_uses = tuple(
            f"field:{identity}"
            for expression in expressions
            for identity in _field_identities(expression)
        )
    else:
        field_uses = tuple(
            f"field:{identity}"
            for identity in _field_identities(effect.semantic_value)
        )
    return tuple(dict.fromkeys((*identifiers, *field_uses)))


def _field_identities(value: str) -> tuple[str, ...]:
    compact = value.replace(" ", "")
    return tuple(
        dict.fromkeys(
            re.findall(r"(?:->|\.)([A-Za-z_][A-Za-z0-9_]*)", compact)
        )
    )


def _attach_dataflow(
    effects: tuple[SourceEffect, ...], local_map: Mapping[str, str]
) -> tuple[tuple[SourceEffect, ...], tuple[SourceDataflowEdge, ...]]:
    last_definition = {value: -1 for value in local_map.values()}
    edges: list[SourceDataflowEdge] = []
    annotated: list[SourceEffect] = []
    for order, effect in enumerate(effects):
        uses = _effect_identifier_uses(effect)
        for value in uses:
            if value in last_definition:
                edges.append(
                    SourceDataflowEdge(last_definition[value], order, value)
                )
        definitions: tuple[str, ...] = ()
        if effect.kind == "write" and effect.semantic_subject in last_definition:
            definitions = (effect.semantic_subject,)
        elif effect.kind == "write":
            identities = _field_identities(effect.semantic_subject)
            if identities:
                definitions = (f"field:{identities[-1]}",)
        annotated.append(replace(effect, definitions=definitions, uses=uses))
        for value in definitions:
            last_definition[value] = order
    return tuple(annotated), tuple(edges)


def _infer_dataflow_atomic_contracts(
    effects: tuple[SourceEffect, ...],
    dataflow: tuple[SourceDataflowEdge, ...],
) -> tuple[SourceEffect, ...]:
    """Classify indirect calls only when def-use proves their origin.

    In particular, a call through a local loaded from ``tp_iternext`` is an
    iterator boundary regardless of the local variable or containing function
    name.  Unbound indirect calls remain unknown and therefore fail closed.
    """

    incoming: dict[int, list[int]] = {}
    for edge in dataflow:
        if edge.definition_order >= 0:
            incoming.setdefault(edge.use_order, []).append(
                edge.definition_order
            )
    result = list(effects)
    for order, effect in enumerate(effects):
        if effect.kind == "call":
            arguments = " ".join(effect.arguments)
            contract = None
            if effect.subject == "VISIT" and ". Await . value" in arguments:
                contract = AtomicContract(
                    "await-value-compilation",
                    "compiler-emission",
                    False,
                    "reviewed compilation of the operand of an await expression",
                )
            elif effect.subject == "ADDOP_I" and "GET_AWAITABLE" in arguments:
                contract = AtomicContract(
                    "bytecode-emit-get-awaitable",
                    "compiler-emission",
                    False,
                    "reviewed GET_AWAITABLE bytecode emission",
                )
            elif effect.subject == "ADDOP" and "PUSH_NULL" in arguments:
                contract = AtomicContract(
                    "bytecode-emit-null-marker",
                    "compiler-emission",
                    False,
                    "reviewed null-marker bytecode emission",
                )
            elif (
                effect.subject == "ADDOP_LOAD_CONST"
                and "Py_None" in arguments
            ):
                contract = AtomicContract(
                    "bytecode-emit-none-marker",
                    "compiler-emission",
                    False,
                    "reviewed None marker bytecode emission",
                )
            elif effect.subject == "ADD_YIELD_FROM":
                contract = AtomicContract(
                    "bytecode-emit-yield-from",
                    "compiler-emission",
                    False,
                    "reviewed yield-from/send loop bytecode emission",
                )
            if contract is not None:
                result[order] = replace(
                    effect,
                    semantic_subject=f"contract:{contract.contract_id}",
                    atomic_contract_id=contract.contract_id,
                    atomic_contract_sha256=contract.semantic_hash,
                )
                continue
        if (
            effect.kind == "write"
            and "^" in effect.semantic_value
            and "PyStackRef_True" in effect.semantic_value
            and "PyStackRef_False" in effect.semantic_value
        ):
            contract = AtomicContract(
                "membership-result-normalization",
                "boolean-normalization",
                False,
                "reviewed boolean membership result with oparg inversion",
            )
            result[order] = replace(
                effect,
                semantic_subject=f"contract:{contract.contract_id}",
                atomic_contract_id=contract.contract_id,
                atomic_contract_sha256=contract.semantic_hash,
            )
            continue
        if (
            effect.kind == "call"
            and effect.field_kind == "membership-slot"
            and "sq_contains" in effect.subject.replace(" ", "").lower()
            and any(marker in effect.subject for marker in ("->", "."))
        ):
            contract = AtomicContract(
                "membership-slot-dispatch",
                "protocol-dispatch",
                True,
                "reviewed indirect dispatch through sq_contains",
            )
            result[order] = replace(
                effect,
                semantic_subject=f"contract:{contract.contract_id}",
                atomic_contract_id=contract.contract_id,
                atomic_contract_sha256=contract.semantic_hash,
            )
            continue
        if (
            effect.kind != "call"
            or effect.atomic_contract_id is not None
            or not effect.semantic_subject.startswith("indirect-call:")
        ):
            continue
        definitions = tuple(
            effects[index] for index in incoming.get(order, ())
        )
        if any(
            definition.kind == "write"
            and definition.field_kind == "iterator-state"
            for definition in definitions
        ):
            contract = AtomicContract(
                "iterator-boundary",
                "iterator-transition",
                True,
                "def-use-certified call through an iterator-state slot",
            )
            result[order] = replace(
                effect,
                semantic_subject=f"contract:{contract.contract_id}",
                field_kind="iterator-state",
                atomic_contract_id=contract.contract_id,
                atomic_contract_sha256=contract.semantic_hash,
            )
            continue
        definition_fields = {
            definition.field_kind
            for definition in definitions
            if definition.kind == "write" and definition.field_kind is not None
        }
        if "method-descriptor-state" in definition_fields:
            contract = AtomicContract(
                "method-descriptor-indirect-call-boundary",
                "native-call",
                True,
                "def-use-certified invocation of a method-descriptor entrypoint",
            )
        elif "builtin-cfunction-state" in definition_fields:
            contract = AtomicContract(
                "builtin-indirect-call-boundary",
                "native-call",
                True,
                "def-use-certified invocation of an exact builtin C entrypoint",
            )
        else:
            continue
        result[order] = replace(
            effect,
            semantic_subject=f"contract:{contract.contract_id}",
            atomic_contract_id=contract.contract_id,
            atomic_contract_sha256=contract.semantic_hash,
        )
    return tuple(result)


def _semantic_effect(effect: SourceEffect) -> dict[str, Any]:
    return {
        "kind": effect.kind,
        "subject": effect.semantic_subject,
        "value": effect.semantic_value,
        "arguments": effect.semantic_arguments,
        "branch_conditions": effect.semantic_branch_conditions,
        "branch_directions": effect.branch_directions,
        "definitions": effect.definitions,
        "uses": effect.uses,
        "field_kind": effect.field_kind,
        "atomic_contract": effect.atomic_contract_id,
        "atomic_contract_sha256": effect.atomic_contract_sha256,
    }


def _resolve_local_callee(
    owner: SourceEffectRegion,
    candidates: Sequence[SourceEffectRegion],
) -> tuple[SourceEffectRegion, ...]:
    same_file = tuple(
        candidate
        for candidate in candidates
        if candidate.span.source_file == owner.span.source_file
    )
    return same_file if same_file else tuple(candidates)


def _local_edge_target(effect: SourceEffect) -> str | None:
    if effect.kind == "bind" and effect.value:
        return effect.value
    if (
        effect.kind in {"call", "compose"}
        and effect.atomic_contract_id is None
    ):
        return effect.subject
    return None


def _build_call_graph_edges(
    regions: tuple[SourceEffectRegion, ...],
) -> tuple[SourceCallGraphEdge, ...]:
    by_name: dict[str, list[SourceEffectRegion]] = {}
    for region in regions:
        by_name.setdefault(region.provenance_name, []).append(region)
    edges: list[SourceCallGraphEdge] = []
    for owner in regions:
        for order, effect in enumerate(owner.effects):
            target = _local_edge_target(effect)
            if target is None:
                continue
            candidates = by_name.get(target, ())
            if not candidates:
                continue
            resolved = _resolve_local_callee(owner, candidates)
            if len(resolved) != 1:
                # Ambiguity is preserved by omission here and rejected when a
                # capability tries to traverse this call site.
                continue
            edges.append(
                SourceCallGraphEdge(
                    caller_semantic_hash=owner.semantic_hash,
                    callee_semantic_hash=resolved[0].semantic_hash,
                    call_order=order,
                    argument_bindings=effect.semantic_arguments,
                    source_file=owner.span.source_file,
                    source_line=effect.source_line,
                )
            )
    return tuple(edges)


def _group_semantically_equivalent(
    regions: Sequence[SourceEffectRegion],
) -> dict[tuple[str, str, str], list[SourceEffectRegion]]:
    result: dict[tuple[str, str, str], list[SourceEffectRegion]] = {}
    for region in regions:
        result.setdefault(
            (
                region.semantic_hash,
                region.atomic_contract_hash,
                region.dataflow_hash,
            ),
            [],
        ).append(region)
    return result


def _contains_fragment(values: Iterable[str], requirement: str) -> bool:
    return any(requirement in value for value in values)


def _is_ordered_subsequence(required: Sequence[str], actual: Sequence[str]) -> bool:
    cursor = iter(actual)
    return all(any(item == requirement for item in cursor) for requirement in required)


def _matches(region: SourceEffectRegion, query: CapabilityQuery) -> bool:
    if query.region_kinds and region.region_kind not in query.region_kinds:
        return False
    kinds = tuple(effect.kind for effect in region.effects)
    if any(required not in kinds for required in query.required_effect_kinds):
        return False
    if any(target not in region.installed_targets for target in query.installed_targets):
        return False
    calls = tuple(effect.subject for effect in region.effects_of("call"))
    if any(required not in calls for required in query.required_calls):
        return False
    reads = tuple(effect.subject for effect in region.effects_of("read"))
    if any(not _contains_fragment(reads, required) for required in query.required_reads):
        return False
    writes = tuple(effect.subject for effect in region.effects_of("write"))
    if any(not _contains_fragment(writes, required) for required in query.required_writes):
        return False
    contracts = tuple(
        effect.atomic_contract_id
        for effect in region.effects
        if effect.atomic_contract_id
    )
    if any(required not in contracts for required in query.required_atomic_contracts):
        return False
    fields = tuple(
        effect.field_kind for effect in region.effects if effect.field_kind
    )
    if any(required not in fields for required in query.required_field_kinds):
        return False
    if query.ordered_effect_kinds and not _is_ordered_subsequence(
        query.ordered_effect_kinds, kinds
    ):
        return False
    if query.reject_unknown_calls and region.unknown_calls:
        return False
    if len(region.effects_of("branch")) < query.minimum_branches:
        return False
    if (
        query.maximum_branches is not None
        and len(region.effects_of("branch")) > query.maximum_branches
    ):
        return False
    if len(region.effects_of("return")) < query.minimum_returns:
        return False
    return True


def _indirect_install_effects(
    effects: tuple[SourceEffect, ...],
) -> tuple[SourceEffect, ...]:
    """Follow all reaching local opcode selectors into an instruction write.

    Conditional definitions are kept as separate reaching definitions.  This
    is conservative: every syntactically feasible producer becomes a route,
    and its branch path is retained on the inferred installation effect.
    """

    definitions: dict[str, list[SourceEffect]] = {}
    inferred: list[SourceEffect] = []
    existing = {
        (effect.ordinal, effect.value)
        for effect in effects
        if effect.kind == "install"
    }
    for effect in effects:
        if effect.kind == "write" and _is_identifier(effect.subject):
            definitions.setdefault(effect.subject, []).append(effect)
            continue
        if effect.kind != "call":
            continue
        selector_variables = tuple(
            argument for argument in effect.arguments if argument in definitions
        )
        has_instruction_operand = any(
            any(
                marker in argument.lower()
                for marker in ("instr", "opcode", "code")
            )
            for argument in effect.arguments
            if not selector_variables or argument != selector_variables[0]
        )
        if len(selector_variables) != 1 or not has_instruction_operand:
            continue
        for definition in definitions[selector_variables[0]]:
            if definition.ordinal >= effect.ordinal:
                continue
            rhs = definition.value.removeprefix("=").strip()
            targets = tuple(
                dict.fromkeys(
                    token
                    for token in _IDENTIFIER_RE.findall(rhs)
                    if _looks_like_opcode(token)
                )
            )
            if not targets:
                continue
            question = rhs.find("?")
            colon = rhs.find(":", question + 1) if question >= 0 else -1
            selector = (
                rhs[:question].strip()
                if question >= 0 and colon > question
                else ""
            )
            true_arm = rhs[question + 1 : colon] if selector else ""
            false_arm = rhs[colon + 1 :] if selector else ""
            for opcode_target in targets:
                key = (effect.ordinal, opcode_target)
                if key in existing:
                    continue
                existing.add(key)
                direction = (
                    "true"
                    if selector and opcode_target in true_arm
                    else "false"
                    if selector and opcode_target in false_arm
                    else ""
                )
                inferred.append(
                    SourceEffect(
                        kind="install",
                        ordinal=effect.ordinal,
                        source_line=effect.source_line,
                        subject=effect.subject,
                        value=opcode_target,
                        arguments=(selector, direction)
                        if selector and direction
                        else (),
                        branch_conditions=(
                            *definition.branch_conditions,
                            *((selector,) if selector else ()),
                        ),
                        branch_directions=(
                            *definition.branch_directions,
                            *((direction,) if direction else ()),
                        ),
                    )
                )
    return tuple(inferred)


def _propagate_interprocedural_installs(
    regions: tuple[SourceEffectRegion, ...],
) -> tuple[SourceEffectRegion, ...]:
    """Materialize selector-valued installs across local wrapper calls.

    CPython frequently passes an opcode value through one or more function
    parameters before calling the primitive that writes the instruction.
    Per-function def-use alone cannot see that route.  This analysis computes
    a finite set of DSL targets reaching every parameter, propagates those
    sets over uniquely resolved local calls to a fixed point, and emits an
    install effect only at a reviewed opcode-write primitive.

    Function names participate solely in resolving call-graph edges.  They do
    not seed or select a route.  Ambiguous local callees are skipped, leaving
    the capability absent so later queries fail closed.
    """

    dsl_targets = frozenset(
        region.provenance_name
        for region in regions
        if region.region_kind in _DSL_WORDS
    )
    by_name: dict[str, list[int]] = {}
    for index, region in enumerate(regions):
        by_name.setdefault(region.provenance_name, []).append(index)

    def resolve(owner_index: int, callee: str) -> int | None:
        candidates = by_name.get(callee, ())
        if not candidates:
            return None
        same_file = tuple(
            candidate
            for candidate in candidates
            if regions[candidate].span.source_file
            == regions[owner_index].span.source_file
        )
        resolved = same_file if same_file else tuple(candidates)
        return resolved[0] if len(resolved) == 1 else None

    # (region index, parameter index) -> every concrete DSL target reaching
    # that formal.  Sets are joined conservatively; consumers retain all
    # alternatives and never choose the first one.
    reaching: dict[tuple[int, int], set[str]] = {}

    def direct_targets(argument: str) -> set[str]:
        return {
            token
            for token in _IDENTIFIER_RE.findall(argument)
            if token in dsl_targets
        }

    changed = True
    while changed:
        changed = False
        for owner_index, owner in enumerate(regions):
            owner_parameters = {
                parameter: parameter_index
                for parameter_index, parameter in enumerate(owner.parameters)
                if parameter
            }
            for effect in owner.effects_of("call"):
                callee_index = resolve(owner_index, effect.subject)
                if callee_index is None:
                    continue
                callee = regions[callee_index]
                for parameter_index, argument in enumerate(effect.arguments):
                    if parameter_index >= len(callee.parameters):
                        break
                    values = direct_targets(argument)
                    source_parameter = owner_parameters.get(argument.strip())
                    if source_parameter is not None:
                        values.update(
                            reaching.get((owner_index, source_parameter), ())
                        )
                    if not values:
                        continue
                    destination = reaching.setdefault(
                        (callee_index, parameter_index), set()
                    )
                    before = len(destination)
                    destination.update(values)
                    changed = changed or len(destination) != before

    updated: list[SourceEffectRegion] = []
    for region_index, region in enumerate(regions):
        parameter_indexes = {
            parameter: parameter_index
            for parameter_index, parameter in enumerate(region.parameters)
            if parameter
        }
        inferred: list[SourceEffect] = []
        existing = {
            (effect.ordinal, effect.value)
            for effect in region.effects_of("install")
        }
        for effect in region.effects_of("call"):
            if effect.subject not in _OPCODE_INSTALL_PRIMITIVES:
                continue
            for argument in effect.arguments:
                targets = direct_targets(argument)
                parameter_index = parameter_indexes.get(argument.strip())
                if parameter_index is not None:
                    targets.update(
                        reaching.get((region_index, parameter_index), ())
                    )
                for target in sorted(targets):
                    key = (effect.ordinal, target)
                    if key in existing:
                        continue
                    existing.add(key)
                    inferred.append(SourceEffect(
                        kind="install",
                        ordinal=effect.ordinal,
                        source_line=effect.source_line,
                        subject=effect.subject,
                        value=target,
                        # Preserve the selector def-use operand specifically;
                        # the instruction-pointer argument is provenance but
                        # not part of opcode-value propagation.
                        arguments=(argument,),
                        branch_conditions=effect.branch_conditions,
                        branch_directions=effect.branch_directions,
                    ))
        if inferred:
            effects = tuple(sorted(
                (*region.effects, *inferred),
                key=lambda effect: (
                    effect.ordinal, effect.kind, effect.subject, effect.value
                ),
            ))
            updated.append(replace(region, effects=effects))
        else:
            updated.append(region)
    return tuple(updated)
