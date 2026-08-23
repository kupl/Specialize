"""Synthesize direct/composite adapters from the common atomic catalog."""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Iterable

from ..atomic_contract_catalog import (
    ATOMIC_CONTRACT_CATALOG_SCHEMA_VERSION,
    AtomicContractCatalog,
    AtomicContractCatalogError,
    ReviewedAtomicContractEntry,
)
from ..effect_ir import (
    ADAPTER_EFFECT_IR_SCHEMA_VERSION,
    AdapterEffectIR,
    Effect,
    EffectKind,
    EffectPhase,
    ProofEffectIR,
    digest,
    identified_effects,
)
from .direct_adapter_semantics import (
    DEFAULT_DIRECT_RENDERER_CAPABILITIES,
    DIRECT_ADAPTER_CONTRACT_SCHEMA_VERSION,
    DirectAdapterContract,
    DirectAdapterContractError,
    DirectRendererCapability,
    DIRECT_RENDERER_CAPABILITY_SCHEMA_VERSION,
    truthiness_contract_for,
    validate_direct_adapter_contract,
    validate_direct_renderer_capability,
)
from .direct_atomic_semantics import (
    bind_direct_semantic_scope,
    extracted_direct_atoms,
)
from .normalize import NormalizedRule
from .macro_effect_ir import (
    MacroEffectConstraint,
    StackExtent,
    compose_macro_effect,
    macro_effect_satisfies_constraints,
)
from .registry import registered_renderer_witnesses
from .schema import DirectAutomaticAdapterSpec, RendererTerminalWitnessSpec
from .semantic_atoms import ATOMIC_ADAPTER_SCHEMA_ID, SemanticBindingIR
from ..reviewed_atomic_catalog import DEFAULT_ATOMIC_CONTRACT_CATALOG
from .typed_layout_grammar import parse_typed_layout
from .typed_renderer_bindings import typed_renderer_bindings


DIRECT_AUTOMATIC_ADAPTER_SCHEMA_VERSION = 2
DIRECT_ADAPTER_SCHEMA_ID = ATOMIC_ADAPTER_SCHEMA_ID


@dataclass(frozen=True)
class DirectAdapterSynthesisResult:
    status: str
    adapter: DirectAutomaticAdapterSpec | None
    contract: DirectAdapterContract | None
    bindings: tuple[tuple[str, str], ...] = ()
    diagnostics: tuple[str, ...] = ()


def _recognized_profile_kind(rule: NormalizedRule) -> str | None:
    evidence = (
        (rule.sequence_container is not None, "sequence"),
        (rule.truth_value_domain is not None, "truthiness"),
        (rule.comparison_value_domain is not None, "comparison"),
        (rule.subscript_variant_id is not None, "subscript"),
    )
    present = tuple(kind for condition, kind in evidence if condition)
    if len(present) > 1:
        return "conflicting-installer-evidence"
    if present:
        return present[0]
    if (
        rule.action.semantic_operation in {"add", "multiply", "subtract"}
        and rule.guards
        and all(guard.semantic_kind == "exact-float" for guard in rule.guards)
    ):
        return "pure-float"
    return None


def _renderer_witness_by_id(adapter_id: str) -> RendererTerminalWitnessSpec:
    matches = tuple(
        adapter
        for adapter in registered_renderer_witnesses()
        if adapter.adapter_id == adapter_id
    )
    if len(matches) != 1:
        raise DirectAdapterContractError(
            f"direct renderer witness is not uniquely registered: {adapter_id}"
        )
    return matches[0]


def _operation_binding(rule: NormalizedRule) -> tuple[str, str, str, str]:
    return (
        rule.generic_operation or "unresolved",
        rule.action.semantic_operation or "implicit-direct-transition",
        "helper-call" if rule.action.helper is not None else "direct-uop",
        rule.action.helper or "",
    )


def _capability_from_composed_contract(
    contract: DirectAdapterContract,
    rule: NormalizedRule,
) -> DirectRendererCapability:
    generic_operations = tuple(
        atom.semantic_id
        for atom in contract.expected_atoms
        if atom.kind.value == "generic-operation"
    )
    action_operations = tuple(
        atom.semantic_id
        for atom in contract.expected_atoms
        if atom.kind.value == "action-primitive"
        and dict(atom.parameters).get("role") == "operation"
    )
    macro_atoms = tuple(
        atom
        for atom in contract.expected_atoms
        if atom.kind.value == "macro-effect"
    )
    macro_result = compose_macro_effect(rule)
    if (
        len(generic_operations) != 1
        or len(action_operations) != 1
        or len(macro_atoms) != 1
        or macro_result.effect is None
    ):
        raise DirectAdapterContractError(
            "composed direct contract lacks renderer capability atoms"
        )
    semantic_scope_id = (
        "semantic-capability."
        f"{digest({'contract': contract.semantic_sha256})[:20]}.v1"
    )
    macro_parameters = dict(macro_atoms[0].parameters)
    return DirectRendererCapability(
        schema_version=DIRECT_RENDERER_CAPABILITY_SCHEMA_VERSION,
        capability_id="",
        profile_kind=contract.profile_kind,
        operation_bindings=((
            generic_operations[0],
            action_operations[0],
            contract.source_binding_kind,
            contract.source_helper or "",
        ),),
        semantic_scope_id=semantic_scope_id,
        macro_effects=(
            MacroEffectConstraint(
                input_extent=StackExtent(
                    int(macro_parameters["input-constant"]),
                    int(macro_parameters["input-oparg"]),
                    int(macro_parameters["input-oparg-low-bit"]),
                ),
                output_extent=StackExtent(
                    int(macro_parameters["output-constant"]),
                    int(macro_parameters["output-oparg"]),
                    int(macro_parameters["output-oparg-low-bit"]),
                ),
                realization_kinds=(macro_result.effect.realization_kind,),
            ),
        ),
        action_exit_signatures=(
            tuple(
                sorted(
                    (item.exit_kind, item.classification)
                    for item in rule.exits
                    if item.role == "action"
                )
            ),
        ),
        claim_kind=contract.claim_kind,
        renderer_id=contract.soundness_adapter_id,
        rocq_backend=contract.rocq_backend,
        model_kinds=(contract.rocq_kind,),
    ).with_identity()


def _catalog_with_composed_contract(
    catalog: AtomicContractCatalog,
    contract: DirectAdapterContract,
    semantic_scope_id: str,
) -> AtomicContractCatalog:
    scope = semantic_scope_id
    entries = list(catalog.entries)
    by_key = {entry.key(): index for index, entry in enumerate(entries)}
    for atom in contract.expected_atoms:
        identified = atom.with_identity()
        index = by_key.get(identified.key())
        if index is not None:
            existing = entries[index]
            entries[index] = replace(
                existing,
                scopes=tuple(sorted({*existing.scopes, scope})),
                semantic_sha256="",
            ).with_identity()
            continue
        contract_id = (
            "direct.atomic."
            f"{digest({'atom': identified.semantic_sha256})[:24]}.v1"
        )
        entry = ReviewedAtomicContractEntry(
            schema_version=ATOMIC_CONTRACT_CATALOG_SCHEMA_VERSION,
            contract_id=contract_id,
            semantic_kind=identified.kind.value,
            semantic_id=identified.semantic_id,
            parameters=identified.parameters,
            scopes=(scope,),
            reviewed_meaning=(
                f"reviewed direct semantic atom {identified.kind.value}/"
                f"{identified.semantic_id}"
            ),
        ).with_identity()
        by_key[entry.key()] = len(entries)
        entries.append(entry)
    extended = AtomicContractCatalog(
        schema_version=catalog.schema_version,
        catalog_id=catalog.catalog_id,
        entries=tuple(entries),
        source_patterns=catalog.source_patterns,
    ).with_identity()
    extended.validate()
    return extended


def _assembled_direct_contract(
    rule: NormalizedRule,
    capability: DirectRendererCapability,
) -> DirectAdapterContract:
    source_binding_kind = (
        "helper-call" if rule.action.helper is not None else "direct-uop"
    )
    return DirectAdapterContract(
        schema_version=DIRECT_ADAPTER_CONTRACT_SCHEMA_VERSION,
        semantic_id="",
        profile_kind=capability.profile_kind,
        expected_atoms=extracted_direct_atoms(rule),
        source_binding_kind=source_binding_kind,
        source_helper=rule.action.helper,
        soundness_adapter_id=capability.renderer_id,
        rocq_backend=capability.rocq_backend,
        claim_kind=capability.claim_kind,
        source_variant_id="source-assembled",
        rocq_kind=(
            capability.model_kinds[0]
            if len(capability.model_kinds) == 1
            else "source-derived"
        ),
    ).with_identity()


def _effect(
    kind: EffectKind,
    phase: EffectPhase,
    subject: str,
    *,
    relation: str | None = None,
    value: str | int | bool | None = None,
    operands: tuple[str, ...] = (),
) -> Effect:
    return Effect(
        kind=kind,
        phase=phase,
        subject=subject,
        relation=relation,
        value=value,
        operands=operands,
        origin="direct-atomic-adapter-lowering",
    )


def lower_direct_adapter_effect_ir(
    rule: NormalizedRule,
    proof_effect_ir: ProofEffectIR,
    contract: DirectAdapterContract,
) -> AdapterEffectIR:
    """Preserve the atom composition as executable adapter evidence."""

    effects: list[Effect] = [
        _effect(
            EffectKind.SEMANTIC_PRIMITIVE,
            EffectPhase.SPECIALIZED,
            "atom-composed-transition",
            relation=contract.profile_kind,
            value=rule.generic_operation or "unresolved",
            operands=tuple(
                f"atom:{atom.kind.value}:{atom.semantic_sha256}"
                for atom in contract.expected_atoms
            ),
        ),
        _effect(
            EffectKind.OPERATION_AGREEMENT,
            EffectPhase.GENERIC,
            "source-derived-generic-operation",
            relation="reviewed-atomic-contract",
            value=rule.generic_operation or "unresolved",
        ),
        _effect(
            EffectKind.STACK_PROTOCOL,
            EffectPhase.SPECIALIZED,
            "atom-composed-stack-transition",
            relation="exact-atom-coverage",
        ),
        _effect(
            EffectKind.DEOPT,
            EffectPhase.SPECIALIZED,
            "generic-deopt-edge",
            relation=(
                "generic-target"
                if rule.deopt_target == rule.family
                else "different-target"
            ),
        ),
    ]
    for guard in rule.guards:
        effects.append(
            _effect(
                EffectKind.GUARD_PREDICATE,
                EffectPhase.GUARD,
                "atomic-guard",
                relation=guard.semantic_kind,
                operands=(
                    f"logical:{guard.stack_offsets!r}",
                    f"physical:{guard.physical_offsets!r}",
                    f"exit:{guard.exit_kind}",
                ),
            )
        )
    for runtime in rule.runtime_effects:
        effects.append(
            _effect(
                EffectKind.EXCEPTION_BOUNDARY,
                EffectPhase.SPECIALIZED,
                f"{runtime.role}-runtime",
                relation=runtime.classification,
                operands=(f"primitive:{runtime.primitive}",),
            )
        )
    for counter in rule.counter_effects:
        effects.append(
            _effect(
                EffectKind.COUNTER_TRANSITION,
                EffectPhase.SPECIALIZED,
                "atomic-counter",
                relation=counter.access_kind,
                value=counter.delta,
                operands=(
                    f"role:{counter.role}",
                    f"conditional:{str(counter.conditional).lower()}",
                ),
            )
        )
    return AdapterEffectIR(
        schema_version=ADAPTER_EFFECT_IR_SCHEMA_VERSION,
        proof_effect_ir_sha256=digest(proof_effect_ir.to_dict()),
        semantic_contract_id=contract.semantic_id,
        semantic_contract_sha256=contract.semantic_sha256,
        effects=identified_effects(effects),
    ).with_identity()


def _adapter_identity(
    effect_ir: AdapterEffectIR,
    contract: DirectAdapterContract,
    binding: SemanticBindingIR,
) -> str:
    return digest(
        {
            "schema_version": DIRECT_AUTOMATIC_ADAPTER_SCHEMA_VERSION,
            "adapter_schema_id": DIRECT_ADAPTER_SCHEMA_ID,
            "effect_ir_sha256": effect_ir.semantic_sha256,
            "semantic_contract_sha256": contract.semantic_sha256,
            "semantic_binding_sha256": binding.semantic_sha256,
            "soundness_adapter_id": contract.soundness_adapter_id,
        }
    )


def synthesize_direct_adapter(
    rule: NormalizedRule,
    proof_effect_ir: ProofEffectIR,
    *,
    atomic_catalog: AtomicContractCatalog = DEFAULT_ATOMIC_CONTRACT_CATALOG,
    renderer_capabilities: Iterable[DirectRendererCapability] = (
        DEFAULT_DIRECT_RENDERER_CAPABILITIES
    ),
) -> DirectAdapterSynthesisResult:
    """Assemble a direct contract from source atoms and renderer capability."""

    profile_kind = _recognized_profile_kind(rule)
    if profile_kind is None:
        return DirectAdapterSynthesisResult("not-applicable", None, None)
    if profile_kind == "conflicting-installer-evidence":
        return DirectAdapterSynthesisResult(
            "rejected",
            None,
            None,
            diagnostics=("multiple direct installer evidence domains are populated",),
        )
    layout_result = parse_typed_layout(rule)
    if layout_result.status != "ready" or layout_result.layout is None:
        return DirectAdapterSynthesisResult(
            "rejected", None, None, diagnostics=layout_result.diagnostics
        )

    catalog = atomic_catalog
    capabilities = tuple(renderer_capabilities)
    if profile_kind == "truthiness":
        truth_contract = truthiness_contract_for(rule)
        if truth_contract is None:
            return DirectAdapterSynthesisResult(
                "rejected",
                None,
                None,
                diagnostics=("truthiness components do not form a reviewed atomic contract",),
            )
        truth_capability = _capability_from_composed_contract(
            truth_contract, rule
        )
        catalog = _catalog_with_composed_contract(
            catalog,
            truth_contract,
            truth_capability.semantic_scope_id,
        )
        capabilities = (*capabilities, truth_capability)

    candidates: list[tuple[DirectRendererCapability, SemanticBindingIR]] = []
    rejections: list[str] = []
    try:
        catalog.validate()
        for capability in capabilities:
            validate_direct_renderer_capability(capability)
            if capability.profile_kind != profile_kind:
                continue
            action_exit_signature = tuple(
                sorted(
                    (item.exit_kind, item.classification)
                    for item in rule.exits
                    if item.role == "action"
                )
            )
            if (
                _operation_binding(rule) not in capability.operation_bindings
                or not macro_effect_satisfies_constraints(
                    layout_result.layout.macro_effect,
                    capability.macro_effects,
                )
                or action_exit_signature
                not in capability.action_exit_signatures
            ):
                continue
            atomic = bind_direct_semantic_scope(
                rule,
                proof_effect_ir,
                semantic_scope_id=capability.semantic_scope_id,
                catalog=catalog,
            )
            if atomic.status == "ready":
                assert atomic.binding_ir is not None
                candidates.append((capability, atomic.binding_ir))
            else:
                rejections.extend(atomic.diagnostics)
    except (AtomicContractCatalogError, DirectAdapterContractError) as error:
        return DirectAdapterSynthesisResult(
            "rejected", None, None, diagnostics=(str(error),)
        )

    if len(candidates) != 1:
        if candidates:
            diagnostics = (
                "ambiguous direct semantic atom composition",
                *(item[0].capability_id for item in candidates),
            )
        else:
            diagnostics = (
                "recognized direct transition lacks a complete atomic semantic binding",
                *tuple(dict.fromkeys(rejections)),
            )
        return DirectAdapterSynthesisResult(
            "rejected", None, None, diagnostics=diagnostics
        )

    capability, binding = candidates[0]
    contract = _assembled_direct_contract(rule, capability)
    validate_direct_adapter_contract(contract)
    try:
        renderer_witness = _renderer_witness_by_id(capability.renderer_id)
    except DirectAdapterContractError as error:
        return DirectAdapterSynthesisResult(
            "rejected", None, None, diagnostics=(str(error),)
        )
    if (
        renderer_witness.rocq_renderer != capability.rocq_backend
        or renderer_witness.claim_kind.value != capability.claim_kind
    ):
        return DirectAdapterSynthesisResult(
            "rejected",
            None,
            None,
            diagnostics=("direct semantic contract renderer binding drifted",),
        )
    try:
        bindings = typed_renderer_bindings(capability.renderer_id, rule)
    except ValueError as error:
        return DirectAdapterSynthesisResult(
            "rejected", None, None, diagnostics=(str(error),)
        )

    effect_ir = lower_direct_adapter_effect_ir(rule, proof_effect_ir, contract)
    adapter = DirectAutomaticAdapterSpec(
        schema_version=DIRECT_AUTOMATIC_ADAPTER_SCHEMA_VERSION,
        adapter_schema_id=DIRECT_ADAPTER_SCHEMA_ID,
        semantic_profile_id=contract.semantic_id,
        effect_ir=effect_ir,
        semantic_binding_ir=binding,
        semantic_contract_id=contract.semantic_id,
        semantic_contract_sha256=contract.semantic_sha256,
        binding_sha256=contract.binding_sha256,
        profile_kind=contract.profile_kind,
        soundness_adapter_id=contract.soundness_adapter_id,
        rocq_backend=contract.rocq_backend,
        semantic_sha256=_adapter_identity(effect_ir, contract, binding),
    )
    return DirectAdapterSynthesisResult(
        "ready",
        adapter,
        contract,
        bindings=(
            *bindings,
            ("semantic-capability-scope", capability.semantic_scope_id),
            (
                "macro-effect-ir",
                layout_result.layout.macro_effect.semantic_sha256,
            ),
            (
                "macro-effect-source-witness",
                layout_result.layout.macro_effect.source_witness_sha256,
            ),
            ("typed-layout-ir", layout_result.layout.semantic_sha256),
        ),
    )
