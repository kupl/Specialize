from __future__ import annotations

"""Name-independent source evidence for specialized control transfer.

Concrete opcode spellings are extraction join keys only.  Provider discovery
starts from the generic family action graph and selects installer/action
components by reviewed effects, fields, ordering, and interprocedural dataflow.
"""

from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from .cache_construction import CacheConstructionError
from .extractor import ExtractionError, analyze_cpython, extract_from_session
from .installations import BranchFact
from .ir import RuntimeEffect
from .source_effect_ir import (
    SourceCallGraphEdge,
    SourceEffect,
    SourceEffectIndex,
    SourceEffectRegion,
    SourceEvidenceBinding,
)


CONTROL_FLOW_CONSTRUCTION_SCHEMA_VERSION = 2

# Compatibility join keys used by legacy generated backends.  They are never
# used to choose a source provider or semantic component.
JUMP_NO_JIT = "JUMP_BACKWARD_NO_JIT"
JUMP_JIT = "JUMP_BACKWARD_JIT"
RESUME_CHECK = "RESUME_CHECK"
RESUME_CHECK_JIT = "RESUME_CHECK_JIT"
TARGETS = (JUMP_NO_JIT, JUMP_JIT, RESUME_CHECK, RESUME_CHECK_JIT)

_CONTROL_FAMILIES = ("JUMP_BACKWARD", "RESUME")
_TIER2_CONTRACTS = frozenset({
    "adaptive-counter-transition",
    "tier2-entry-boundary",
    "tier2-entry-predicate",
    "tier2-entry-transfer",
})


@dataclass(frozen=True)
class ControlBaseSemantics:
    semantic_kind: str
    required_atomic_contracts: tuple[str, ...]
    forbidden_atomic_contracts: tuple[str, ...]
    required_field_kinds: tuple[str, ...]
    tier1_variant: str
    tier2_variant: str
    tier1_rocq_kind: str
    tier2_rocq_kind: str
    installation_invariant: str
    producer_consumer_protocol: str
    stability_protocol: str
    tier1_execution_protocol: str
    tier2_execution_protocol: str
    tier1_remaining_contract_indexes: tuple[int, ...]
    tier2_remaining_contract_indexes: tuple[int, ...]
    generic_operation: str


CONTROL_BASE_SEMANTICS = (
    ControlBaseSemantics(
        semantic_kind="backward-periodic-transfer",
        required_atomic_contracts=(
            "control-transfer",
            "exception-boundary",
            "instruction-offset-projection",
            "periodic-event-boundary",
        ),
        forbidden_atomic_contracts=("guard-control-exit",),
        required_field_kinds=(),
        tier1_variant="backward-periodic-tier1",
        tier2_variant="backward-periodic-jit",
        tier1_rocq_kind="JumpBackwardNoJit",
        tier2_rocq_kind="JumpBackwardJit",
        installation_invariant="generic-backward-opcode+selected-tier-mode",
        producer_consumer_protocol=(
            "generic-backward-specializer+atomic-opcode-install"
        ),
        stability_protocol="verified-backward-offset+periodic-check-before-jump",
        tier1_execution_protocol="periodic-exception-then-negative-oparg-transfer",
        tier2_execution_protocol=(
            "periodic-exception+negative-oparg-transfer+guarded-tier2-entry"
        ),
        tier1_remaining_contract_indexes=(0,),
        tier2_remaining_contract_indexes=(0, 2, 3, 4),
        generic_operation="backward-control-transfer",
    ),
    ControlBaseSemantics(
        semantic_kind="resume-maintenance",
        required_atomic_contracts=(
            "atomic-load", "frame-code-projection", "guard-control-exit",
        ),
        forbidden_atomic_contracts=("periodic-event-boundary",),
        required_field_kinds=(
            "instrumentation-version", "thread-bytecode-index",
        ),
        tier1_variant="resume-maintenance-tier1",
        tier2_variant="resume-maintenance-jit",
        tier1_rocq_kind="ResumeCheck",
        tier2_rocq_kind="ResumeCheckJit",
        installation_invariant="untraced-resume+selected-tier-mode",
        producer_consumer_protocol=(
            "resume-specializer+maintenance-check+optional-jit-counter"
        ),
        stability_protocol=(
            "runtime-signal+eval-breaker-version+tlbc-revalidation"
        ),
        tier1_execution_protocol=(
            "three-way-deopt-or-observationally-silent-resume"
        ),
        tier2_execution_protocol=(
            "three-way-deopt+observationally-silent-resume+guarded-tier2-entry"
        ),
        tier1_remaining_contract_indexes=(1, 4),
        tier2_remaining_contract_indexes=(1, 2, 3, 4),
        generic_operation="resume-maintenance-check",
    ),
)


@dataclass(frozen=True)
class ControlActionComponentEvidence:
    semantic_kind: str
    tier2_enabled: bool
    variant_id: str
    rocq_kind: str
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
    generic_operation: str


@dataclass(frozen=True)
class InstallationPath:
    target: str
    source_file: str
    function: str
    source_line: int
    resolution: str
    branch_facts: tuple[BranchFact, ...]
    action: ControlActionComponentEvidence
    binding_capability: str


@dataclass(frozen=True)
class InstructionEvidence:
    target: str
    source_line: int
    opcode: int
    family: str
    deopt_target: str
    macro_parts: tuple[str, ...]
    guards: tuple[tuple[str, str], ...]
    runtime_effects: tuple[RuntimeEffect, ...]
    trusted_contract: str
    semantic_kind: str
    tier2_enabled: bool


@dataclass(frozen=True)
class GenericInstructionEvidence:
    semantic_kind: str
    family_join_key: str
    source_file: str
    source_line: int
    region_kind: str
    atomic_contract_ids: tuple[str, ...]
    field_kinds: tuple[str, ...]
    source_effect_semantic_hash: str
    atomic_contract_hash: str
    source_content_hash: str
    interprocedural_dataflow_hash: str


@dataclass(frozen=True)
class JitEvidence:
    source_file: str
    source_line: int
    semantic_kind: str
    atomic_contract_ids: tuple[str, ...]
    checks_tier2_eligibility: bool
    performs_counter_transition: bool
    crosses_tier2_boundary: bool
    transfers_to_tier2: bool


@dataclass(frozen=True)
class ControlFlowConstructionReport:
    schema_version: int
    cpython_version: str
    commit: str
    bytecode_source_file: str
    specialization_source_file: str
    installations: tuple[InstallationPath, ...]
    execution: tuple[InstructionEvidence, ...]
    generic_instructions: tuple[GenericInstructionEvidence, ...]
    jit: JitEvidence
    remaining_trusted_contracts: tuple[str, ...]
    source_effect_bindings: tuple[SourceEvidenceBinding, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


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


def _base_semantics(
    owner: str,
    contracts: tuple[str, ...],
    fields: tuple[str, ...],
) -> ControlBaseSemantics:
    contract_set = frozenset(contracts)
    field_set = frozenset(fields)
    matches = tuple(
        base
        for base in CONTROL_BASE_SEMANTICS
        if frozenset(base.required_atomic_contracts) <= contract_set
        and not frozenset(base.forbidden_atomic_contracts) & contract_set
        and frozenset(base.required_field_kinds) <= field_set
    )
    if len(matches) != 1:
        raise CacheConstructionError(
            f"{owner} control semantic base is "
            f"{'missing' if not matches else 'ambiguous'}"
        )
    return matches[0]


def _tier2_enabled(owner: str, contracts: tuple[str, ...]) -> bool:
    present = _TIER2_CONTRACTS & frozenset(contracts)
    if present and present != _TIER2_CONTRACTS:
        raise CacheConstructionError(
            f"{owner} has a partial tier-2 effect bundle: {sorted(present)}"
        )
    return bool(present)


def _action_component(
    effect_index: SourceEffectIndex,
    target: str,
) -> tuple[
    ControlActionComponentEvidence,
    tuple[SourceEffectRegion, ...],
    tuple[SourceCallGraphEdge, ...],
]:
    action, regions, edges = effect_index.action_graph(target, max_call_depth=2)
    _require_closed(target, regions)
    contracts = _contract_ids(regions)
    fields = _field_kinds(regions)
    base = _base_semantics(target, contracts, fields)
    tier2 = _tier2_enabled(target, contracts)
    return (
        ControlActionComponentEvidence(
            semantic_kind=base.semantic_kind,
            tier2_enabled=tier2,
            variant_id=base.tier2_variant if tier2 else base.tier1_variant,
            rocq_kind=base.tier2_rocq_kind if tier2 else base.tier1_rocq_kind,
            source_file=action.span.source_file,
            source_line=action.span.start_line,
            source_effect_semantic_hash=action.semantic_hash,
            atomic_contract_hash=action.atomic_contract_hash,
            source_content_hash=action.source_hash,
            interprocedural_dataflow_hash=action.dataflow_hash,
            atomic_contract_ids=contracts,
            field_kinds=fields,
            installation_invariant=base.installation_invariant,
            producer_consumer_protocol=base.producer_consumer_protocol,
            stability_protocol=base.stability_protocol,
            execution_protocol=(
                base.tier2_execution_protocol
                if tier2 else base.tier1_execution_protocol
            ),
            remaining_contract_indexes=(
                base.tier2_remaining_contract_indexes
                if tier2 else base.tier1_remaining_contract_indexes
            ),
            generic_operation=base.generic_operation,
        ),
        regions,
        edges,
    )


def _generic_component(
    effect_index: SourceEffectIndex,
    family: str,
) -> tuple[
    GenericInstructionEvidence,
    tuple[SourceEffectRegion, ...],
    tuple[SourceCallGraphEdge, ...],
]:
    action, regions, edges = effect_index.action_graph(family, max_call_depth=2)
    _require_closed(f"generic {family}", regions)
    contracts = _contract_ids(regions)
    fields = _field_kinds(regions)
    contract_set = frozenset(contracts)
    field_set = frozenset(fields)
    matches = []
    if {
        "control-transfer", "exception-boundary",
        "instruction-offset-projection", "opcode-install",
        "periodic-event-boundary",
    } <= contract_set and "guard-control-exit" not in contract_set:
        matches.append("backward-periodic-transfer")
    if {
        "atomic-load", "frame-code-projection", "instrumentation-boundary",
        "opcode-install", "periodic-event-boundary",
    } <= contract_set and {
        "instrumentation-version", "thread-bytecode-index",
    } <= field_set:
        matches.append("resume-maintenance")
    if len(matches) != 1:
        raise CacheConstructionError(
            f"generic {family} control component is "
            f"{'missing' if not matches else 'ambiguous'}"
        )
    return (
        GenericInstructionEvidence(
            semantic_kind=matches[0],
            family_join_key=family,
            source_file=action.span.source_file,
            source_line=action.span.start_line,
            region_kind=action.region_kind,
            atomic_contract_ids=contracts,
            field_kinds=fields,
            source_effect_semantic_hash=action.semantic_hash,
            atomic_contract_hash=action.atomic_contract_hash,
            source_content_hash=action.source_hash,
            interprocedural_dataflow_hash=action.dataflow_hash,
        ),
        regions,
        edges,
    )


def _branch_facts(install: SourceEffect) -> tuple[BranchFact, ...]:
    result = []
    for index, condition in enumerate(install.branch_conditions):
        direction = (
            install.branch_directions[index]
            if index < len(install.branch_directions)
            else "true"
        )
        result.append(BranchFact(condition, direction != "false"))
    if (
        len(install.arguments) == 2
        and install.arguments[0]
        and install.arguments[1] in {"true", "false"}
    ):
        result.append(
            BranchFact(
                install.arguments[0], install.arguments[1] == "true"
            )
        )
    return tuple(dict.fromkeys(result))


def _instruction_evidence(
    rule: Any, action: ControlActionComponentEvidence
) -> InstructionEvidence:
    if rule.family != rule.deopt.target:
        raise CacheConstructionError(f"{rule.name} family/deopt changed")
    return InstructionEvidence(
        target=rule.name,
        source_line=rule.source.line,
        opcode=rule.opcode,
        family=rule.family,
        deopt_target=rule.deopt.target,
        macro_parts=tuple(
            getattr(part, "name", "flush") for part in rule.parts
        ),
        guards=tuple((guard.uop, guard.condition) for guard in rule.guards),
        runtime_effects=rule.runtime_effects,
        trusted_contract=rule.fast_action.trusted_contract,
        semantic_kind=action.semantic_kind,
        tier2_enabled=action.tier2_enabled,
    )


def _jit_evidence(
    jit_regions: tuple[SourceEffectRegion, ...],
) -> JitEvidence:
    candidates = tuple(
        region
        for region in jit_regions
        if any(
            effect.atomic_contract_id == "tier2-entry-boundary"
            for effect in region.effects
        )
    )
    classes: dict[str, list[SourceEffectRegion]] = {}
    for region in candidates:
        classes.setdefault(region.semantic_hash, []).append(region)
    if len(classes) != 1:
        raise CacheConstructionError(
            f"tier-2 source component is ambiguous: {len(classes)} classes"
        )
    region = sorted(
        next(iter(classes.values())),
        key=lambda item: (
            item.span.source_file, item.span.start_line, item.source_hash
        ),
    )[0]
    contracts = _contract_ids((region,))
    contract_set = frozenset(contracts)
    if not _TIER2_CONTRACTS <= contract_set:
        raise CacheConstructionError("tier-2 source component is incomplete")
    return JitEvidence(
        source_file=region.span.source_file,
        source_line=region.span.start_line,
        semantic_kind="guarded-tier2-entry",
        atomic_contract_ids=contracts,
        checks_tier2_eligibility="tier2-entry-predicate" in contract_set,
        performs_counter_transition=(
            "adaptive-counter-transition" in contract_set
        ),
        crosses_tier2_boundary="tier2-entry-boundary" in contract_set,
        transfers_to_tier2="tier2-entry-transfer" in contract_set,
    )


def build_control_flow_construction_report(
    cpython_root: Path,
) -> ControlFlowConstructionReport:
    session = analyze_cpython(cpython_root)
    if not (session.cpython_root / "Python" / "bytecodes.c").is_file():
        raise ExtractionError("missing control-flow bytecode source")

    effect_index = SourceEffectIndex.build_all(
        session.cpython_root, session.analyzer.lexer
    )
    family_targets: dict[str, list[str]] = {
        family: [] for family in _CONTROL_FAMILIES
    }
    for target in session.specialization_names():
        instruction = session.analysis.instructions.get(target)
        family = getattr(instruction, "family", None)
        family_name = getattr(family, "name", None)
        if family_name in family_targets:
            family_targets[family_name].append(target)
    family_targets = {
        family: targets
        for family, targets in family_targets.items()
        if targets
    }
    if len(family_targets) != len(_CONTROL_FAMILIES):
        raise CacheConstructionError(
            "required control-flow semantic families are missing"
        )

    generic_by_family = {}
    generic_graphs = {}
    for family in family_targets:
        generic, regions, edges = _generic_component(effect_index, family)
        if generic.semantic_kind in {
            item.semantic_kind for item in generic_by_family.values()
        }:
            raise CacheConstructionError(
                "control-flow generic semantic components are ambiguous"
            )
        generic_by_family[family] = generic
        generic_graphs[family] = (regions, edges)

    paths = []
    executions = []
    bindings = []
    jit_regions = []
    for family, targets in family_targets.items():
        generic = generic_by_family[family]
        generic_regions, generic_edges = generic_graphs[family]
        for target in targets:
            action, action_regions, action_edges = _action_component(
                effect_index, target
            )
            if action.semantic_kind != generic.semantic_kind:
                raise CacheConstructionError(
                    f"{target} action disagrees with its generic component"
                )
            (
                install_region,
                install,
                installation_regions,
                installation_edges,
            ) = effect_index.action_installation(
                family, target, max_call_depth=2
            )
            if (
                tuple(region.semantic_hash for region in installation_regions)
                != tuple(region.semantic_hash for region in generic_regions)
                or tuple(installation_edges) != tuple(generic_edges)
            ):
                raise CacheConstructionError(
                    f"{target} installer/generic action graph changed"
                )
            facts = _branch_facts(install)
            if not facts:
                raise CacheConstructionError(
                    f"{target} installer has no proven selector path"
                )
            evidence_regions = tuple(dict.fromkeys((
                *generic_regions, *action_regions,
            )))
            evidence_edges = tuple(dict.fromkeys((
                *generic_edges, *action_edges,
            )))
            capability = (
                f"control-transfer-safety:{action.semantic_kind}:"
                f"{'tier2' if action.tier2_enabled else 'tier1'}"
            )
            binding = effect_index.bind_regions(
                capability,
                evidence_regions,
                selected_effects=_all_effects(evidence_regions),
                call_edges=evidence_edges,
                reject_unknown_calls=True,
            )
            bindings.append(binding)
            paths.append(InstallationPath(
                target=target,
                source_file=install_region.span.source_file,
                function=install_region.provenance_name,
                source_line=install.source_line,
                resolution="source-effect-callgraph-dataflow",
                branch_facts=facts,
                action=action,
                binding_capability=capability,
            ))
            rule = extract_from_session(session, target)
            if rule.family != family:
                raise CacheConstructionError(
                    f"{target} extraction family changed"
                )
            executions.append(_instruction_evidence(rule, action))
            if action.tier2_enabled:
                jit_regions.extend(action_regions)

    semantic_variants = tuple(path.action.variant_id for path in paths)
    if len(set(semantic_variants)) != len(semantic_variants):
        raise CacheConstructionError(
            "control-flow semantic variant binding is ambiguous"
        )
    if not jit_regions:
        raise CacheConstructionError("control-flow tier-2 component is missing")
    jit = _jit_evidence(tuple(dict.fromkeys(jit_regions)))

    source_files = tuple(dict.fromkeys(
        item.source_file for item in generic_by_family.values()
    ))
    install_files = tuple(dict.fromkeys(path.source_file for path in paths))
    return ControlFlowConstructionReport(
        schema_version=CONTROL_FLOW_CONSTRUCTION_SCHEMA_VERSION,
        cpython_version=session.cpython_version,
        commit=session.commit,
        bytecode_source_file=(
            source_files[0] if len(source_files) == 1 else "<multiple>"
        ),
        specialization_source_file=(
            install_files[0] if len(install_files) == 1 else "<multiple>"
        ),
        installations=tuple(paths),
        execution=tuple(executions),
        generic_instructions=tuple(generic_by_family.values()),
        jit=jit,
        remaining_trusted_contracts=(
            "the bytecode verifier and instruction decoder establish oparg <= the current instruction offset for backward jumps",
            "matching eval-breaker/instrumentation/TLBC checks make the omitted generic RESUME maintenance observationally silent",
            "tier-2 tracing or executor entry has the same eventual Python-level outcome as continued tier-1 execution",
            "counter updates and opcode replacement are internal and unobservable at the selected contextual boundary",
            "free-threaded bytecode replacement and Emscripten signal-clock mutation are represented only by their extracted guards",
        ),
        source_effect_bindings=tuple(bindings),
    )
