"""Synthesize stateful extraction adapters from typed structural evidence."""

from __future__ import annotations

from dataclasses import dataclass, replace
import hashlib
import json
from typing import Iterable

from ..atomic_contract_catalog import (
    AtomicContractCatalog,
    AtomicContractCatalogError,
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
from .normalize import NormalizedRule
from .macro_effect_ir import macro_effect_satisfies_constraints
from .registry import registered_renderer_witnesses
from .schema import StructuralAutomaticAdapterSpec, RendererTerminalWitnessSpec
from .structural_atomic_binding import bind_structural_semantic_scope
from .semantic_atoms import ATOMIC_ADAPTER_SCHEMA_ID, SemanticBindingIR
from .structural_adapter_semantics import (
    DEFAULT_STRUCTURAL_RENDERER_CAPABILITIES,
    StructuralAdapterContractError,
    StructuralProofBlueprint,
    StructuralRendererCapability,
    STRUCTURAL_PROOF_BLUEPRINT_SCHEMA_VERSION,
    structural_protocol_components,
    validate_structural_proof_blueprint,
)
from .typed_layout_grammar import (
    layout_satisfies_constraints,
    parse_typed_layout,
)
from .typed_renderer_bindings import typed_renderer_bindings
from ..reviewed_atomic_catalog import DEFAULT_ATOMIC_CONTRACT_CATALOG
from ..guard_prefix_ir import (
    GUARD_EVALUATION_PREFIX_PROTOCOL,
    canonical_action_exit_signature,
)


STRUCTURAL_AUTOMATIC_ADAPTER_SCHEMA_VERSION = 3
STRUCTURAL_ADAPTER_SCHEMA_ID = ATOMIC_ADAPTER_SCHEMA_ID


@dataclass(frozen=True)
class StructuralAdapterSynthesisResult:
    status: str
    adapter: StructuralAutomaticAdapterSpec | None
    blueprint: StructuralProofBlueprint | None
    bindings: tuple[tuple[str, str], ...] = ()
    diagnostics: tuple[str, ...] = ()

    @property
    def contract(self) -> StructuralProofBlueprint | None:
        """Compatibility alias for callers migrating from leaf profiles."""

        return self.blueprint


def _effect(
    kind: EffectKind,
    phase: EffectPhase,
    subject: str,
    *,
    relation: str | None = None,
    value: int | str | bool | None = None,
    operands: tuple[str, ...] = (),
) -> Effect:
    return Effect(
        kind=kind,
        phase=phase,
        subject=subject,
        relation=relation,
        value=value,
        operands=operands,
        origin="structural-adapter-effect-lowering",
    )


def _renderer_witness(template_id: str) -> RendererTerminalWitnessSpec:
    matches = tuple(
        adapter
        for adapter in registered_renderer_witnesses()
        if adapter.adapter_id == template_id
    )
    if len(matches) != 1:
        raise StructuralAdapterContractError(
            f"soundness profile is not uniquely registered: {template_id}"
        )
    return matches[0]


def _action_exit_protocol_matches(
    rule: NormalizedRule,
    capability: StructuralRendererCapability,
) -> bool:
    """Compare semantic action exits after source-proved guard erasure.

    Guard count and whether those guards live in the action uop are source
    layout facts.  Non-guard fallbacks, retries, and errors remain exact
    renderer inputs.  Erasure is enabled only by the content-bound
    SourceEffect guard-prefix certificate.
    """

    guard_prefix_proved = (
        GUARD_EVALUATION_PREFIX_PROTOCOL
        in rule.construction_source_semantic_atoms
    )
    actual = canonical_action_exit_signature(
        (
            (item.exit_kind, item.classification)
            for item in rule.exits
            if item.role == "action"
        ),
        guard_prefix_proved=guard_prefix_proved,
    )
    return any(
        actual == canonical_action_exit_signature(
            signature,
            guard_prefix_proved=guard_prefix_proved,
        )
        for signature in capability.action_exit_signatures
    )


def lower_structural_adapter_effect_ir(
    rule: NormalizedRule,
    proof_effect_ir: ProofEffectIR,
    blueprint: StructuralProofBlueprint,
) -> AdapterEffectIR:
    effects: list[Effect] = [
        _effect(
            EffectKind.SEMANTIC_PRIMITIVE,
            EffectPhase.SPECIALIZED,
            "reviewed-structural-transition",
            relation=blueprint.profile_kind,
            value=blueprint.generic_operation,
            operands=(
                f"construction:{blueprint.construction_kind}",
                *(
                    ()
                    if blueprint.selector_operation is None
                    else (
                        f"selector-operation:{blueprint.selector_operation}",
                    )
                ),
                f"macro-effect:{blueprint.macro_effect_semantic_sha256}",
                *(f"feature:{item}" for item in rule.action.semantic_features),
            ),
        ),
        _effect(
            EffectKind.OPERATION_AGREEMENT,
            EffectPhase.GENERIC,
            "specialized-generic-protocol",
            relation=(
                "equal"
                if rule.generic_operation == blueprint.generic_operation
                else "different"
            ),
        ),
        _effect(
            EffectKind.STACK_PROTOCOL,
            EffectPhase.SPECIALIZED,
            "macro-stack-cache-transition",
            relation="canonical-whole-macro",
            operands=(
                f"inputs:{blueprint.macro_input_extent!r}",
                f"outputs:{blueprint.macro_output_extent!r}",
                f"realization:{blueprint.macro_realization_kind}",
                "source-witness:"
                f"{blueprint.macro_effect_source_witness_sha256}",
            ),
        ),
        _effect(
            EffectKind.DEOPT,
            EffectPhase.SPECIALIZED,
            "generic-deopt-edge",
            relation=(
                "generic-target"
                if rule.family == rule.deopt_target
                else "different-target"
            ),
        ),
        _effect(
            EffectKind.INSTALLER_PROTOCOL,
            EffectPhase.INSTALLER,
            "reviewed-producer-consumer-join",
            relation=blueprint.construction_kind,
            operands=(
                *(
                    f"installation:{item}"
                    for item in blueprint.installation_components
                ),
                *(
                    f"producer-consumer:{item}"
                    for item in blueprint.producer_consumer_components
                ),
                *(
                    f"stability:{item}"
                    for item in blueprint.stability_components
                ),
                *(
                    f"execution:{item}"
                    for item in blueprint.execution_components
                ),
                *(
                    f"source-atom:{item}"
                    for item in blueprint.source_semantic_atoms
                ),
            ),
        ),
    ]
    for guard in rule.guards:
        effects.append(
            _effect(
                EffectKind.GUARD_PREDICATE,
                EffectPhase.GUARD,
                "profile-guard",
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
                "profile-counter",
                relation=counter.access_kind,
                value=counter.delta,
                operands=(
                    f"role:{counter.role}",
                    f"conditional:{str(counter.conditional).lower()}",
                ),
            )
        )
    # Preserve the already name-erased cache/frame/observation capabilities in
    # the executable adapter certificate.  Their semantic hashes are
    # recomputed under the adapter-lowering origin.
    carried_kinds = {
        EffectKind.CACHE_READ,
        EffectKind.VERSION_STABILITY,
        EffectKind.FRAME_ENTRY,
        EffectKind.OBSERVABLE,
        EffectKind.SELECTOR_PROTOCOL,
    }
    effects.extend(
        replace(
            effect,
            origin="structural-adapter-effect-lowering",
            semantic_sha256="",
        )
        for effect in proof_effect_ir.effects
        if effect.kind in carried_kinds
    )
    return AdapterEffectIR(
        schema_version=ADAPTER_EFFECT_IR_SCHEMA_VERSION,
        proof_effect_ir_sha256=digest(proof_effect_ir.to_dict()),
        semantic_contract_id=blueprint.semantic_id,
        semantic_contract_sha256=blueprint.semantic_sha256,
        effects=identified_effects(effects),
    ).with_identity()


def _adapter_identity(
    effect_ir: AdapterEffectIR,
    blueprint: StructuralProofBlueprint,
    semantic_binding_sha256: str,
) -> str:
    return hashlib.sha256(
        json.dumps(
            {
                "schema_version": STRUCTURAL_AUTOMATIC_ADAPTER_SCHEMA_VERSION,
                "adapter_schema_id": STRUCTURAL_ADAPTER_SCHEMA_ID,
                "effect_ir_sha256": effect_ir.semantic_sha256,
                "semantic_contract_sha256": blueprint.semantic_sha256,
                "semantic_binding_sha256": semantic_binding_sha256,
                "renderer_capability_sha256": (
                    blueprint.renderer_capability_sha256
                ),
                "soundness_template_id": blueprint.soundness_template_id,
            },
            sort_keys=True,
            separators=(",", ":"),
        ).encode()
    ).hexdigest()


def synthesize_structural_adapter(
    rule: NormalizedRule,
    proof_effect_ir: ProofEffectIR,
    *,
    atomic_catalog: AtomicContractCatalog = DEFAULT_ATOMIC_CONTRACT_CATALOG,
    renderer_capabilities: Iterable[StructuralRendererCapability] = (
        DEFAULT_STRUCTURAL_RENDERER_CAPABILITIES
    ),
) -> StructuralAdapterSynthesisResult:
    """Assemble a stateful proof blueprint from independent semantic atoms.

    No leaf profile or family contract supplies semantic atoms or selects a
    renderer.  Both decisions come from source atoms, the common catalog, and
    independently reviewed renderer capabilities.
    """

    if rule.construction_kind is None:
        return StructuralAdapterSynthesisResult("not-applicable", None, None)
    if not rule.construction_source_projection_valid:
        return StructuralAdapterSynthesisResult(
            "rejected",
            None,
            None,
            diagnostics=(
                "construction evidence projections do not share one source binding",
            ),
        )
    layout_result = parse_typed_layout(rule)
    if layout_result.status != "ready" or layout_result.layout is None:
        return StructuralAdapterSynthesisResult(
            "rejected", None, None, diagnostics=layout_result.diagnostics
        )
    layout = layout_result.layout
    try:
        atomic_catalog.validate()
        capabilities = tuple(renderer_capabilities)
        for capability in capabilities:
            if capability != capability.with_identity():
                raise StructuralAdapterContractError(
                    f"renderer capability identity drift: "
                    f"{capability.capability_id}"
                )
    except (AtomicContractCatalogError, StructuralAdapterContractError) as error:
        return StructuralAdapterSynthesisResult(
            "rejected", None, None, diagnostics=(str(error),)
        )

    construction_operation = (
        rule.construction_kind,
        rule.generic_operation or "unresolved",
    )
    candidates = tuple(
        capability
        for capability in capabilities
        if construction_operation in capability.construction_operations
        and macro_effect_satisfies_constraints(
            layout.macro_effect, capability.macro_effects
        )
        and layout_satisfies_constraints(
            layout, capability.layout_constraints
        )
        and (
            rule.selector_operation is None
            or rule.selector_operation in capability.selector_operations
        )
        and _action_exit_protocol_matches(rule, capability)
    )
    if not candidates:
        return StructuralAdapterSynthesisResult("not-applicable", None, None)
    matches: list[
        tuple[
            StructuralRendererCapability,
            RendererTerminalWitnessSpec,
            SemanticBindingIR,
        ]
    ] = []
    rejections: list[str] = []
    for capability in candidates:
        renderer_id = capability.renderer_id
        scope_id = capability.semantic_scope_id
        try:
            atomic = bind_structural_semantic_scope(
                rule,
                proof_effect_ir,
                semantic_scope_id=capability.semantic_scope_id,
                scope_id=scope_id,
                catalog=atomic_catalog,
            )
        except StructuralAdapterContractError as error:
            rejections.append(str(error))
            continue
        if atomic.status != "ready":
            rejections.extend(atomic.diagnostics)
            continue
        assert atomic.binding_ir is not None
        try:
            adapter = _renderer_witness(renderer_id)
        except StructuralAdapterContractError as error:
            rejections.append(str(error))
            continue
        if (
            adapter.rocq_renderer != capability.rocq_backend
            or adapter.claim_kind.value != capability.claim_kind
        ):
            rejections.append(
                f"renderer capability binding drift: {capability.capability_id}"
            )
            continue
        matches.append((capability, adapter, atomic.binding_ir))

    if len(matches) != 1:
        if not matches:
            diagnostics = (
                "recognized stateful atoms exceed every renderer capability",
                *tuple(rejections),
            )
        else:
            diagnostics = (
                "ambiguous structural renderer capability",
                *(item[0].capability_id for item in matches),
            )
        return StructuralAdapterSynthesisResult(
            "rejected",
            None,
            None,
            diagnostics=tuple(dict.fromkeys(diagnostics)),
        )

    capability, _selected_adapter, semantic_binding_ir = matches[0]
    try:
        blueprint = StructuralProofBlueprint(
            schema_version=STRUCTURAL_PROOF_BLUEPRINT_SCHEMA_VERSION,
            semantic_id="",
            profile_kind=capability.profile_kind,
            construction_kind=rule.construction_kind,
            generic_operation=rule.generic_operation or "unresolved",
            selector_operation=rule.selector_operation,
            installation_components=structural_protocol_components(
                rule.construction_installation_invariant
            ),
            producer_consumer_components=structural_protocol_components(
                rule.construction_producer_consumer_protocol
            ),
            stability_components=structural_protocol_components(
                rule.construction_stability_protocol
            ),
            execution_components=structural_protocol_components(
                rule.construction_execution_protocol
            ),
            source_transition_kind=rule.construction_transition_kind,
            source_semantic_atoms=rule.construction_source_semantic_atoms,
            source_binding_sha256=rule.construction_source_binding_sha256,
            macro_input_extent=layout.macro_effect.input_extent.key(),
            macro_output_extent=layout.macro_effect.output_extent.key(),
            macro_realization_kind=layout.macro_effect.realization_kind,
            macro_effect_semantic_sha256=(
                layout.macro_effect.semantic_sha256
            ),
            macro_effect_source_witness_sha256=(
                layout.macro_effect.source_witness_sha256
            ),
            semantic_capability_scope_id=capability.semantic_scope_id,
            claim_kind=capability.claim_kind,
            value_domain=capability.value_domain,
            renderer_capability_id=capability.capability_id,
            renderer_capability_sha256=capability.semantic_sha256,
            soundness_template_id=capability.renderer_id,
            rocq_backend=capability.rocq_backend,
            semantic_binding_sha256=semantic_binding_ir.semantic_sha256,
            layout_semantic_sha256=layout.semantic_sha256,
        ).with_identity()
        validate_structural_proof_blueprint(blueprint, capability)
    except StructuralAdapterContractError as error:
        return StructuralAdapterSynthesisResult(
            "rejected", None, None, diagnostics=(str(error),)
        )
    effect_ir = lower_structural_adapter_effect_ir(
        rule, proof_effect_ir, blueprint
    )
    # Preserve mature artifact/layout parameters when the renderer can
    # recover them.  Failure is intentionally non-fatal: these values route
    # generated files and pretty-print model parameters; they do not approve
    # the semantic blueprint or select its proof schema.
    try:
        layout_bindings = typed_renderer_bindings(
            capability.renderer_id, rule
        )
    except ValueError:
        layout_bindings = ()
    bindings = (
        *layout_bindings,
        ("renderer-capability", capability.capability_id),
        ("semantic-capability-scope", capability.semantic_scope_id),
        ("macro-effect-ir", layout.macro_effect.semantic_sha256),
        ("macro-effect-source-witness", layout.macro_effect.source_witness_sha256),
        ("structural-blueprint", blueprint.semantic_id),
        ("semantic-binding-ir", semantic_binding_ir.semantic_sha256),
        ("typed-layout-ir", layout.semantic_sha256),
        *(
            ()
            if rule.construction_source_binding_sha256 is None
            else ((
                "source-effect-binding",
                rule.construction_source_binding_sha256,
            ),)
        ),
    )
    adapter = StructuralAutomaticAdapterSpec(
        schema_version=STRUCTURAL_AUTOMATIC_ADAPTER_SCHEMA_VERSION,
        adapter_schema_id=STRUCTURAL_ADAPTER_SCHEMA_ID,
        semantic_profile_id=blueprint.semantic_id,
        effect_ir=effect_ir,
        semantic_binding_ir=semantic_binding_ir,
        semantic_contract_id=blueprint.semantic_id,
        semantic_contract_sha256=blueprint.semantic_sha256,
        binding_sha256=blueprint.binding_sha256,
        profile_kind=blueprint.profile_kind,
        construction_kind=blueprint.construction_kind,
        generic_operation=blueprint.generic_operation,
        selector_operation=blueprint.selector_operation,
        installation_invariant="+".join(
            blueprint.installation_components
        ),
        producer_consumer_protocol="+".join(
            blueprint.producer_consumer_components
        ),
        stability_protocol="+".join(blueprint.stability_components),
        execution_protocol="+".join(blueprint.execution_components),
        action_kind=rule.action.kind,
        semantic_boundary=rule.action.semantic_boundary,
        input_arity=rule.action.input_arity,
        output_arity=rule.action.output_arity,
        soundness_template_id=blueprint.soundness_template_id,
        rocq_backend=blueprint.rocq_backend,
        semantic_sha256=_adapter_identity(
            effect_ir, blueprint, semantic_binding_ir.semantic_sha256
        ),
    )
    return StructuralAdapterSynthesisResult(
        "ready", adapter, blueprint, bindings=bindings
    )
