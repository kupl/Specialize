"""Synthesize CALL/cache extraction adapters from typed structural evidence."""

from __future__ import annotations

from dataclasses import dataclass, replace
import hashlib
import json
from typing import Iterable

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
from .matcher import template_profile_bindings, validate_template_profile
from .normalize import NormalizedRule
from .registry import registered_templates
from .schema import StructuralAutomaticAdapterSpec, TemplateSpec
from .structural_adapter_semantics import (
    DEFAULT_STRUCTURAL_ADAPTER_CONTRACTS,
    StructuralAdapterContract,
    StructuralAdapterContractError,
    validate_structural_adapter_contract,
)


STRUCTURAL_AUTOMATIC_ADAPTER_SCHEMA_VERSION = 1
STRUCTURAL_ADAPTER_SCHEMA_ID = "effect-ir.call-cache.v1"


@dataclass(frozen=True)
class StructuralAdapterSynthesisResult:
    status: str
    adapter: StructuralAutomaticAdapterSpec | None
    contract: StructuralAdapterContract | None
    bindings: tuple[tuple[str, str], ...] = ()
    diagnostics: tuple[str, ...] = ()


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


def _slot_signature(part: object) -> str:
    inputs = getattr(part, "inputs", ())
    outputs = getattr(part, "outputs", ())

    def encode(slots: object) -> str:
        return ",".join(
            f"{slot.size}:{str(slot.peek).lower()}:{str(slot.used).lower()}"
            for slot in slots
        )

    return (
        f"{getattr(part, 'kind', '')}:{getattr(part, 'role', '')}:"
        f"in[{encode(inputs)}]:out[{encode(outputs)}]:"
        f"cache[{getattr(part, 'cache_widths', ())!r}]:"
        f"skip[{getattr(part, 'skip_size', None)}]"
    )


def _construction_key(rule: NormalizedRule) -> tuple[str, ...] | None:
    values = (
        rule.construction_kind,
        rule.generic_operation,
        rule.construction_installation_invariant,
        rule.construction_producer_consumer_protocol,
        rule.construction_stability_protocol,
        rule.construction_execution_protocol,
    )
    if any(value is None for value in values):
        return None
    return tuple(str(value) for value in values)


def _template(template_id: str) -> TemplateSpec:
    matches = tuple(
        template
        for template in registered_templates()
        if template.template_id == template_id
    )
    if len(matches) != 1:
        raise StructuralAdapterContractError(
            f"soundness profile is not uniquely registered: {template_id}"
        )
    return matches[0]


def lower_structural_adapter_effect_ir(
    rule: NormalizedRule,
    proof_effect_ir: ProofEffectIR,
    contract: StructuralAdapterContract,
) -> AdapterEffectIR:
    effects: list[Effect] = [
        _effect(
            EffectKind.SEMANTIC_PRIMITIVE,
            EffectPhase.SPECIALIZED,
            "reviewed-structural-transition",
            relation=contract.profile_kind,
            value=contract.generic_operation,
            operands=(
                f"construction:{contract.construction_kind}",
                f"boundary:{rule.action.semantic_boundary}",
                f"inputs:{rule.action.input_arity}",
                f"outputs:{rule.action.output_arity}",
                *(f"feature:{item}" for item in rule.action.semantic_features),
            ),
        ),
        _effect(
            EffectKind.OPERATION_AGREEMENT,
            EffectPhase.GENERIC,
            "specialized-generic-protocol",
            relation=(
                "equal"
                if rule.generic_operation == contract.generic_operation
                else "different"
            ),
        ),
        _effect(
            EffectKind.STACK_PROTOCOL,
            EffectPhase.SPECIALIZED,
            "macro-stack-cache-transition",
            relation=contract.part_protocol,
            operands=tuple(_slot_signature(part) for part in rule.parts),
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
            relation=contract.construction_kind,
            operands=(
                f"installation:{contract.installation_invariant}",
                f"producer-consumer:{contract.producer_consumer_protocol}",
                f"stability:{contract.stability_protocol}",
                f"execution:{contract.execution_protocol}",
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
        semantic_contract_id=contract.semantic_id,
        semantic_contract_sha256=contract.semantic_sha256,
        effects=identified_effects(effects),
    ).with_identity()


def _adapter_identity(
    effect_ir: AdapterEffectIR,
    contract: StructuralAdapterContract,
) -> str:
    return hashlib.sha256(
        json.dumps(
            {
                "schema_version": STRUCTURAL_AUTOMATIC_ADAPTER_SCHEMA_VERSION,
                "adapter_schema_id": STRUCTURAL_ADAPTER_SCHEMA_ID,
                "effect_ir_sha256": effect_ir.semantic_sha256,
                "semantic_contract_sha256": contract.semantic_sha256,
                "soundness_template_id": contract.soundness_template_id,
            },
            sort_keys=True,
            separators=(",", ":"),
        ).encode()
    ).hexdigest()


def synthesize_structural_adapter(
    rule: NormalizedRule,
    proof_effect_ir: ProofEffectIR,
    *,
    contracts: Iterable[StructuralAdapterContract] = (
        DEFAULT_STRUCTURAL_ADAPTER_CONTRACTS
    ),
) -> StructuralAdapterSynthesisResult:
    """Select and generate a CALL/cache adapter from semantic protocols."""

    key = _construction_key(rule)
    if key is None:
        return StructuralAdapterSynthesisResult("not-applicable", None, None)
    candidates: list[StructuralAdapterContract] = []
    recognized_domain = False
    try:
        for contract in contracts:
            validate_structural_adapter_contract(contract)
            if (
                contract.construction_kind == key[0]
                and contract.generic_operation == key[1]
            ):
                recognized_domain = True
            if contract.construction_key() == key:
                candidates.append(contract)
    except StructuralAdapterContractError as error:
        return StructuralAdapterSynthesisResult(
            "rejected", None, None, diagnostics=(str(error),)
        )
    if not candidates:
        if recognized_domain:
            return StructuralAdapterSynthesisResult(
                "rejected",
                None,
                None,
                diagnostics=(
                    "recognized CALL/cache construction kind but its "
                    "installer, stability, or execution protocol drifted",
                ),
            )
        return StructuralAdapterSynthesisResult("not-applicable", None, None)

    matches: list[
        tuple[
            StructuralAdapterContract,
            TemplateSpec,
            tuple[tuple[str, str], ...],
        ]
    ] = []
    rejections: list[str] = []
    for contract in candidates:
        try:
            template = _template(contract.soundness_template_id)
        except StructuralAdapterContractError as error:
            rejections.append(str(error))
            continue
        if (
            template.proof_backend != contract.rocq_backend
            or template.claim_kind.value != contract.claim_kind
        ):
            rejections.append(
                f"reviewed profile binding drift: {contract.semantic_id}"
            )
            continue
        matched, reason = validate_template_profile(template, rule)
        if not matched:
            rejections.append(f"{contract.semantic_id}: {reason}")
            continue
        try:
            bindings = template_profile_bindings(template, rule)
        except ValueError as error:
            rejections.append(str(error))
            continue
        matches.append((contract, template, bindings))

    if len(matches) != 1:
        if not matches:
            diagnostics = (
                "recognized CALL/cache protocol but source structure drifted",
                *tuple(rejections),
            )
        else:
            diagnostics = (
                "ambiguous CALL/cache semantic profile",
                *(item[0].semantic_id for item in matches),
            )
        return StructuralAdapterSynthesisResult(
            "rejected",
            None,
            None,
            diagnostics=tuple(dict.fromkeys(diagnostics)),
        )

    contract, _selected_template, bindings = matches[0]
    effect_ir = lower_structural_adapter_effect_ir(
        rule, proof_effect_ir, contract
    )
    adapter = StructuralAutomaticAdapterSpec(
        schema_version=STRUCTURAL_AUTOMATIC_ADAPTER_SCHEMA_VERSION,
        adapter_schema_id=STRUCTURAL_ADAPTER_SCHEMA_ID,
        semantic_profile_id=contract.semantic_id,
        effect_ir=effect_ir,
        semantic_contract_id=contract.semantic_id,
        semantic_contract_sha256=contract.semantic_sha256,
        binding_sha256=contract.binding_sha256,
        profile_kind=contract.profile_kind,
        construction_kind=contract.construction_kind,
        generic_operation=contract.generic_operation,
        installation_invariant=contract.installation_invariant,
        producer_consumer_protocol=contract.producer_consumer_protocol,
        stability_protocol=contract.stability_protocol,
        execution_protocol=contract.execution_protocol,
        action_kind=rule.action.kind,
        semantic_boundary=rule.action.semantic_boundary,
        input_arity=rule.action.input_arity,
        output_arity=rule.action.output_arity,
        soundness_template_id=contract.soundness_template_id,
        rocq_backend=contract.rocq_backend,
        semantic_sha256=_adapter_identity(effect_ir, contract),
    )
    return StructuralAdapterSynthesisResult(
        "ready", adapter, contract, bindings=bindings
    )
