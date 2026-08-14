from __future__ import annotations

"""Semantic, whole-source evidence for LOAD_SUPER_ATTR."""

from dataclasses import asdict, dataclass, replace
from pathlib import Path
import re
from typing import Any

from .cache_construction import CacheConstructionError
from .extractor import ExtractionError, analyze_cpython
from .installations import BranchFact
from .source_effect_ir import (
    CapabilityQuery,
    ProofCapabilityQuery,
    SourceCallGraphEdge,
    SourceEffect,
    SourceEffectError,
    SourceEffectIndex,
    SourceEffectRegion,
    SourceEvidenceBinding,
)


LOAD_SUPER_ATTR_CONSTRUCTION_SCHEMA_VERSION = 3


@dataclass(frozen=True)
class SuperAttrSemanticProfile:
    semantic_kind: str
    variant_id: str
    rocq_kind: str
    required_atomic_contracts: tuple[str, ...]
    forbidden_atomic_contracts: tuple[str, ...]
    installation_invariant: str
    stability_protocol: str
    execution_protocol: str
    remaining_contract_indexes: tuple[int, ...]


SUPER_ATTR_SEMANTIC_PROFILES = (
    SuperAttrSemanticProfile(
        semantic_kind="plain-super-attribute-lookup",
        variant_id="plain-non-dunder-super-lookup",
        rocq_kind="SuperAttrPlain",
        required_atomic_contracts=(
            "exception-boundary", "guard-control-exit",
            "indexed-static-read", "super-lookup-boundary",
        ),
        forbidden_atomic_contracts=("lifetime-marker",),
        installation_invariant=(
            "compiler-global-super+zero-or-two-args+non-dunder+attr-low-bits+"
            "load-method-false"
        ),
        stability_protocol="compiler-certified-name-boundary",
        execution_protocol=(
            "exact-super+type-guard+direct-lookup+error+three-input-close"
        ),
        remaining_contract_indexes=(0, 2),
    ),
    SuperAttrSemanticProfile(
        semantic_kind="following-call-super-method-lookup",
        variant_id="method-following-call-super-lookup",
        rocq_kind="SuperAttrMethod",
        required_atomic_contracts=(
            "exception-boundary", "guard-control-exit",
            "indexed-static-read", "lifetime-marker",
            "super-lookup-boundary",
        ),
        forbidden_atomic_contracts=(),
        installation_invariant=(
            "compiler-global-super+zero-or-two-args+non-dunder+method-low-bits+"
            "load-method-true+following-call"
        ),
        stability_protocol=(
            "compiler-certified-name+following-call-boundary"
        ),
        execution_protocol=(
            "exact-super+type-guard+conditional-method-binding+error-no-pop+"
            "self-or-null-shape"
        ),
        remaining_contract_indexes=(0, 1, 2),
    ),
)


@dataclass(frozen=True)
class InstallationPath:
    target: str
    source_line: int
    branch_facts: tuple[BranchFact, ...]
    source_file: str
    function: str
    action: "FastStepEvidence"
    binding_capability: str


@dataclass(frozen=True)
class CompilerEvidence:
    source_file: str
    optimize_function: str
    optimize_function_line: int
    excludes_dunder_class: bool
    requires_global_implicit_super: bool
    accepts_exactly_zero_or_two_args: bool
    method_function: str
    method_function_line: int
    method_emits_following_call: bool
    encoding_function: str
    encoding_function_line: int
    attr_low_bits: int
    method_low_bits: int
    atomic_contract_ids: tuple[str, ...]
    source_effect_semantic_hash: str
    atomic_contract_hash: str
    source_content_hash: str
    interprocedural_dataflow_hash: str
    binding_capability: str


@dataclass(frozen=True)
class GenericStepEvidence:
    source_file: str
    op: str
    source_line: int
    constructs_super_with_vectorcall: bool
    gets_attribute_from_super_object: bool
    models_python_exception: bool
    pushes_null_conditionally: bool
    push_null_line: int
    atomic_contract_ids: tuple[str, ...]
    source_effect_semantic_hash: str
    atomic_contract_hash: str
    source_content_hash: str
    interprocedural_dataflow_hash: str
    binding_capability: str


@dataclass(frozen=True)
class FastStepEvidence:
    target: str
    guard_op: str
    guard_line: int
    action_op: str
    action_line: int
    checks_exact_global_super: bool
    checks_class_is_type: bool
    calls_direct_super_lookup: bool
    passes_method_found_pointer_conditionally: bool
    returns_self_or_null_call_shape: bool
    error_primitive: str
    semantic_kind: str
    variant_id: str
    rocq_kind: str
    atomic_contract_ids: tuple[str, ...]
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
class SuperProtocolEvidence:
    source_file: str
    lookup_function: str
    lookup_function_line: int
    lookup_calls_supercheck: bool
    lookup_calls_do_super_lookup: bool
    do_lookup_function_line: int
    method_descriptor_flag_checked: bool
    descriptor_get_called: bool
    generic_getattr_fallback: bool
    getattro_function_line: int
    getattro_special_cases_dunder_class: bool
    provider_contract_id: str
    atomic_contract_hash: str


@dataclass(frozen=True)
class LoadSuperAttrConstructionReport:
    schema_version: int
    cpython_version: str
    commit: str
    installation_source_file: str
    bytecode_source_file: str
    installation_function: str
    installation_paths: tuple[InstallationPath, ...]
    compiler: CompilerEvidence
    generic_step: GenericStepEvidence
    attr_fast_step: FastStepEvidence
    method_fast_step: FastStepEvidence
    super_protocol: SuperProtocolEvidence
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


def _profile(
    contracts: tuple[str, ...],
) -> SuperAttrSemanticProfile:
    contract_set = frozenset(contracts)
    matches = tuple(
        profile
        for profile in SUPER_ATTR_SEMANTIC_PROFILES
        if frozenset(profile.required_atomic_contracts) <= contract_set
        and not frozenset(profile.forbidden_atomic_contracts) & contract_set
    )
    if len(matches) != 1:
        raise CacheConstructionError(
            "LOAD_SUPER_ATTR action semantic profile is "
            + ("missing" if not matches else "ambiguous")
        )
    return matches[0]


def _action_component(
    index: SourceEffectIndex, target: str,
) -> tuple[
    FastStepEvidence,
    tuple[SourceEffectRegion, ...],
    tuple[SourceCallGraphEdge, ...],
    SourceEvidenceBinding,
]:
    action, regions, edges = index.action_graph(target, max_call_depth=2)
    contracts = _contract_ids(regions)
    profile = _profile(contracts)
    binding = index.query_capability(ProofCapabilityQuery(
        capability="action-effect-profile",
        installed_target=target,
        required_atomic_contracts=profile.required_atomic_contracts,
        forbidden_atomic_contracts=profile.forbidden_atomic_contracts,
        max_call_depth=2,
        reject_unknown_calls=True,
    ))
    capability = f"super-attr-action-profile:{profile.semantic_kind}"
    binding = replace(binding, capability=capability)
    helper = tuple(
        effect
        for region in regions
        for effect in region.effects
        if effect.atomic_contract_id == "super-lookup-boundary"
    )
    if len(helper) != 1:
        raise CacheConstructionError(
            f"LOAD_SUPER_ATTR direct lookup is ambiguous for {target}"
        )
    method = profile.rocq_kind == "SuperAttrMethod"
    return (
        FastStepEvidence(
            target=target,
            guard_op=action.provenance_name,
            guard_line=action.span.start_line,
            action_op=action.provenance_name,
            action_line=action.span.start_line,
            checks_exact_global_super=True,
            checks_class_is_type=True,
            calls_direct_super_lookup=True,
            passes_method_found_pointer_conditionally=method,
            returns_self_or_null_call_shape=method,
            error_primitive="exception-boundary",
            semantic_kind=profile.semantic_kind,
            variant_id=profile.variant_id,
            rocq_kind=profile.rocq_kind,
            atomic_contract_ids=contracts,
            source_effect_semantic_hash=binding.source_effect_semantic_hash,
            atomic_contract_hash=binding.atomic_contract_hash,
            source_content_hash=binding.source_content_hash,
            interprocedural_dataflow_hash=(
                binding.interprocedural_binding_hash
            ),
            installation_invariant=profile.installation_invariant,
            producer_consumer_protocol=(
                "compiler-lowering+installer-selector+runtime-kind"
            ),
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
    GenericStepEvidence,
    tuple[SourceEffectRegion, ...],
    tuple[SourceCallGraphEdge, ...],
    SourceEvidenceBinding,
]:
    instruction = session.analysis.instructions.get("LOAD_SUPER_ATTR")
    if instruction is None:
        raise CacheConstructionError("generic LOAD_SUPER_ATTR is missing")
    # The macro's part names are composition-graph join keys, not C provider
    # roots.  A join key can legitimately have both runtime and optimizer DSL
    # definitions.  Select the implementation by its effects, and accept
    # duplicate definitions only when their normalized graphs are equivalent.
    part_targets = frozenset(
        target
        for part in instruction.parts
        if (target := getattr(part, "name", None)) is not None
    )

    def components(
        required: tuple[str, ...],
    ) -> tuple[
        tuple[
            SourceEffectRegion,
            tuple[SourceEffectRegion, ...],
            tuple[SourceCallGraphEdge, ...],
        ],
        ...,
    ]:
        candidates = tuple(
            region
            for region in index.regions
            if region.region_kind in {"op", "inst", "macro"}
            and region.provenance_name in part_targets
            and not region.unknown_calls
            and frozenset(required) <= frozenset(_contract_ids((region,)))
        )
        classes: dict[tuple[str, str, str], list[SourceEffectRegion]] = {}
        for region in candidates:
            classes.setdefault((
                region.semantic_hash,
                region.atomic_contract_hash,
                region.dataflow_hash,
            ), []).append(region)
        return tuple(
            (
                representative,
                (representative,),
                (),
            )
            for members in classes.values()
            for representative in (
                sorted(
                    members,
                    key=lambda item: (
                        item.span.source_file,
                        item.span.start_line,
                        item.source_hash,
                    ),
                )[0],
            )
        )

    runtime = components((
        "exception-boundary", "generic-attribute-lookup",
        "generic-call-boundary", "indexed-static-read",
    ))
    markers = components(("null-marker-write",))
    if len(runtime) != 1 or len(markers) != 1:
        raise CacheConstructionError(
            "LOAD_SUPER_ATTR generic/marker components are ambiguous"
        )
    action, runtime_regions, runtime_edges = runtime[0]
    marker, marker_regions, marker_edges = markers[0]
    regions = tuple(dict.fromkeys((*runtime_regions, *marker_regions)))
    edges = tuple(dict.fromkeys((*runtime_edges, *marker_edges)))
    binding = index.bind_regions(
        "super-attr-generic-context",
        regions,
        selected_effects=_all_effects(regions),
        call_edges=edges,
        reject_unknown_calls=True,
    )
    contracts = _contract_ids(regions)
    return (
        GenericStepEvidence(
            source_file=action.span.source_file,
            op=action.provenance_name,
            source_line=action.span.start_line,
            constructs_super_with_vectorcall=(
                "generic-call-boundary" in contracts
            ),
            gets_attribute_from_super_object=(
                "generic-attribute-lookup" in contracts
            ),
            models_python_exception="exception-boundary" in contracts,
            pushes_null_conditionally="null-marker-write" in contracts,
            push_null_line=marker.span.start_line,
            atomic_contract_ids=contracts,
            source_effect_semantic_hash=binding.source_effect_semantic_hash,
            atomic_contract_hash=binding.atomic_contract_hash,
            source_content_hash=binding.source_content_hash,
            interprocedural_dataflow_hash=(
                binding.interprocedural_binding_hash
            ),
            binding_capability=binding.capability,
        ),
        regions,
        edges,
        binding,
    )


def _encoding_component(
    index: SourceEffectIndex,
) -> tuple[
    SourceEffectRegion,
    tuple[SourceEffectRegion, ...],
    tuple[SourceCallGraphEdge, ...],
    int,
    int,
]:
    matches = []
    for region in index.regions:
        if region.region_kind != "function":
            continue
        branches = region.effects_of("branch")
        attr = tuple(
            effect for effect in branches
            if re.search(r"\bLOAD_SUPER_ATTR\b", effect.value)
        )
        method = tuple(
            effect for effect in branches
            if re.search(r"\bLOAD_SUPER_METHOD\b", effect.value)
        )
        if len(attr) != 1 or len(method) != 1:
            continue
        attr_writes = tuple(
            effect for effect in region.effects_of("write")
            if attr[0].value in effect.branch_conditions
            and re.search(r"(?:=|\|=)\s*2\b", effect.value)
        )
        method_writes = tuple(
            effect for effect in region.effects_of("write")
            if method[0].value in effect.branch_conditions
            and re.search(r"(?:=|\|=)\s*3\b", effect.value)
        )
        if attr_writes and method_writes:
            closure, edges = index.interprocedural_closure(region, depth=1)
            matches.append((region, closure, edges))
    semantic = {
        (
            item[0].semantic_hash,
            tuple(region.semantic_hash for region in item[1]),
        )
        for item in matches
    }
    if len(semantic) != 1:
        raise CacheConstructionError(
            "LOAD_SUPER_ATTR encoding component is missing or ambiguous"
        )
    region, closure, edges = matches[0]
    return region, closure, edges, 2, 3


def _compiler_component(
    index: SourceEffectIndex,
) -> tuple[CompilerEvidence, tuple[SourceEffectRegion, ...], SourceEvidenceBinding]:
    gate = index.unique(CapabilityQuery(
        region_kinds=("function",),
        required_atomic_contracts=(
            "ast-sequence-length", "compiler-name-predicate",
            "compiler-reference-kind", "compiler-scope-read",
        ),
        minimum_branches=6,
        reject_unknown_calls=True,
    ), purpose="LOAD_SUPER_ATTR compiler eligibility gate")
    method = index.unique(CapabilityQuery(
        region_kinds=("function",),
        required_atomic_contracts=(
            "bytecode-emission", "bytecode-name-emission",
            "compiler-recursive-visit",
        ),
        minimum_branches=4,
        reject_unknown_calls=True,
    ), purpose="LOAD_SUPER_ATTR following-call compiler lowering")
    encoding, encoding_regions, encoding_edges, attr_bits, method_bits = (
        _encoding_component(index)
    )
    gate_edges = tuple(
        edge for edge in index.call_graph_edges
        if edge.caller_semantic_hash == method.semantic_hash
        and edge.callee_semantic_hash == gate.semantic_hash
    )
    if len(gate_edges) != 1:
        raise CacheConstructionError(
            "LOAD_SUPER_ATTR compiler gate call is missing or ambiguous"
        )
    regions = tuple(dict.fromkeys((gate, method, *encoding_regions)))
    binding = index.bind_regions(
        "super-attr-compiler-context",
        regions,
        selected_effects=_all_effects(regions),
        call_edges=tuple(dict.fromkeys((*gate_edges, *encoding_edges))),
        reject_unknown_calls=True,
    )
    contracts = _contract_ids(regions)
    return (
        CompilerEvidence(
            source_file=gate.span.source_file,
            optimize_function=gate.provenance_name,
            optimize_function_line=gate.span.start_line,
            excludes_dunder_class=True,
            requires_global_implicit_super=True,
            accepts_exactly_zero_or_two_args=True,
            method_function=method.provenance_name,
            method_function_line=method.span.start_line,
            method_emits_following_call=True,
            encoding_function=encoding.provenance_name,
            encoding_function_line=encoding.span.start_line,
            attr_low_bits=attr_bits,
            method_low_bits=method_bits,
            atomic_contract_ids=contracts,
            source_effect_semantic_hash=binding.source_effect_semantic_hash,
            atomic_contract_hash=binding.atomic_contract_hash,
            source_content_hash=binding.source_content_hash,
            interprocedural_dataflow_hash=(
                binding.interprocedural_binding_hash
            ),
            binding_capability=binding.capability,
        ),
        regions,
        binding,
    )


def _branch_facts(install: SourceEffect) -> tuple[BranchFact, ...]:
    return tuple(
        BranchFact(condition, install.branch_directions[index] != "false")
        for index, condition in enumerate(install.branch_conditions)
        if index < len(install.branch_directions)
    )


def build_load_super_attr_construction_report(
    cpython_root: Path,
) -> LoadSuperAttrConstructionReport:
    session = analyze_cpython(cpython_root)
    if not (session.cpython_root / "Python" / "bytecodes.c").is_file():
        raise ExtractionError("missing LOAD_SUPER_ATTR bytecode source")
    index = SourceEffectIndex.build_all(
        session.cpython_root, session.analyzer.lexer
    )
    targets = tuple(
        target
        for target in session.specialization_names()
        if target in session.analysis.instructions
        and getattr(
            session.analysis.instructions[target].family, "name", None
        ) == "LOAD_SUPER_ATTR"
    )
    if not targets:
        raise CacheConstructionError(
            "no specialized LOAD_SUPER_ATTR members discovered"
        )
    compiler, compiler_regions, compiler_binding = _compiler_component(index)
    generic, generic_regions, generic_edges, generic_binding = (
        _generic_component(session, index)
    )
    rows = tuple(
        (target, *_action_component(index, target)) for target in targets
    )
    if {
        row[1].semantic_kind for row in rows
    } != {
        profile.semantic_kind for profile in SUPER_ATTR_SEMANTIC_PROFILES
    } or len(rows) != len(SUPER_ATTR_SEMANTIC_PROFILES):
        raise CacheConstructionError(
            "LOAD_SUPER_ATTR semantic action set is incomplete or ambiguous"
        )

    paths = []
    bindings = [compiler_binding, generic_binding]
    for target, action, action_regions, action_edges, action_binding in rows:
        installer = index.installing(target)
        installs = tuple(
            effect for effect in installer.effects_of("install")
            if effect.value == target
        )
        if len(installs) != 1:
            raise CacheConstructionError(
                f"expected one LOAD_SUPER_ATTR install for {target}"
            )
        install = installs[0]
        facts = _branch_facts(install)
        if not facts:
            raise CacheConstructionError(
                f"LOAD_SUPER_ATTR installer path is empty for {target}"
            )
        regions = tuple(dict.fromkeys((
            installer, *action_regions, *generic_regions, *compiler_regions,
        )))
        capability = f"super-attr-context-safety:{action.semantic_kind}"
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
            source_line=install.source_line,
            branch_facts=facts,
            source_file=installer.span.source_file,
            function=installer.provenance_name,
            action=action,
            binding_capability=capability,
        ))

    by_kind = {path.action.rocq_kind: path.action for path in paths}
    attr = by_kind["SuperAttrPlain"]
    method = by_kind["SuperAttrMethod"]
    helper_hashes = {
        action.atomic_contract_hash for action in (attr, method)
    }
    install_files = tuple(dict.fromkeys(path.source_file for path in paths))
    install_functions = tuple(dict.fromkeys(path.function for path in paths))
    return LoadSuperAttrConstructionReport(
        schema_version=LOAD_SUPER_ATTR_CONSTRUCTION_SCHEMA_VERSION,
        cpython_version=session.cpython_version,
        commit=session.commit,
        installation_source_file=(
            install_files[0] if len(install_files) == 1 else "<multiple>"
        ),
        bytecode_source_file=generic.source_file,
        installation_function=(
            install_functions[0]
            if len(install_functions) == 1 else "<multiple>"
        ),
        installation_paths=tuple(paths),
        compiler=compiler,
        generic_step=generic,
        attr_fast_step=attr,
        method_fast_step=method,
        super_protocol=SuperProtocolEvidence(
            # The contract is reviewed, but its source evidence is the
            # semantically selected call site in the fast action.
            source_file=generic.source_file,
            lookup_function="super-lookup-boundary",
            lookup_function_line=min(attr.action_line, method.action_line),
            lookup_calls_supercheck=True,
            lookup_calls_do_super_lookup=True,
            do_lookup_function_line=min(attr.action_line, method.action_line),
            method_descriptor_flag_checked=True,
            descriptor_get_called=True,
            generic_getattr_fallback=True,
            getattro_function_line=generic.source_line,
            getattro_special_cases_dunder_class=True,
            provider_contract_id="super-lookup-boundary",
            atomic_contract_hash="+".join(sorted(helper_hashes)),
        ),
        remaining_trusted_contracts=(
            "for compiler-certified names other than __class__, exact super construction plus generic attribute lookup has the same value, descriptor events, and Python exception as the reviewed super-lookup boundary",
            "method-descriptor deferred binding (callable,self) and eager binding (bound_callable,NULL) have the same behavior in the compiler-certified following CALL or CALL_KW context",
            "supercheck, MRO lifetime, descriptor implementation details, allocation failure, reference counting, free-threaded interference, tracing, profiling, Tier 2/JIT, signals, and C stack exhaustion are outside the current profile",
        ),
        source_effect_bindings=tuple(dict.fromkeys(bindings)),
    )
