"""Synthesize extraction adapters from Effect IR and helper contracts."""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import re
from typing import Iterable

from ..compact_long_c_verification import (
    CompactLongCVerificationReport,
    REMAINING_COMPACT_LONG_BOUNDARY,
)
from ..effect_ir import (
    ADAPTER_EFFECT_IR_SCHEMA_VERSION,
    PROOF_EFFECT_IR_SCHEMA_VERSION,
    AdapterEffectIR,
    Effect,
    EffectKind,
    EffectPhase,
    ProofEffectIR,
    digest,
    identified_effects,
)
from ..ir import SpecializationRule
from .contracts import PROFILE_EXCLUSIONS
from ..helper_semantics import (
    DEFAULT_HELPER_SEMANTIC_CONTRACTS,
    HelperSemanticContract,
    HelperSemanticContractError,
    resolve_helper_semantic_contract,
)
from .normalize import NormalizedRule
from .schema import (
    AutomaticAdapterSpec,
    ContractPredicate,
    ContractRequirement,
)


AUTOMATIC_ADAPTER_SCHEMA_VERSION = 1
PURE_BINARY_ADAPTER_SCHEMA_ID = "effect-ir.pure-binary-helper.v1"


@dataclass(frozen=True)
class AdapterSynthesisResult:
    status: str
    adapter: AutomaticAdapterSpec | None
    contract: HelperSemanticContract | None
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
        origin="adapter-effect-lowering",
    )


def _proof_effect_ir_sha256(effect_ir: ProofEffectIR) -> str:
    return digest(effect_ir.to_dict())


def _slot_signature(part: object) -> str:
    inputs = getattr(part, "inputs", ())
    outputs = getattr(part, "outputs", ())
    encode = lambda slots: ",".join(
        f"{slot.size}:{str(slot.peek).lower()}:{str(slot.used).lower()}"
        for slot in slots
    )
    return (
        f"{getattr(part, 'kind', '')}:{getattr(part, 'role', '')}:"
        f"in[{encode(inputs)}]:out[{encode(outputs)}]:"
        f"skip[{getattr(part, 'skip_size', None)}]"
    )


def _stack_protocol(rule: NormalizedRule) -> tuple[str, tuple[str, ...]]:
    action_parts = tuple(part for part in rule.parts if part.role == "action")
    cleanup_parts = tuple(
        part for part in rule.parts if part.role == "cleanup-pop"
    )
    supported_roles = {"guard:0", "guard:1", "inline-cache-skip", "action", "cleanup-pop"}
    if len(action_parts) != 1 or any(
        part.role not in supported_roles for part in rule.parts
    ):
        protocol = "unresolved"
    elif (
        rule.action.input_arity == 2
        and rule.action.output_arity == 3
        and len(cleanup_parts) == 2
        and all(len(part.inputs) == 1 and not part.outputs for part in cleanup_parts)
    ):
        protocol = "binary-separate-cleanup"
    elif (
        rule.action.input_arity == 2
        and rule.action.output_arity == 1
        and not cleanup_parts
    ):
        protocol = "binary-consuming-action"
    else:
        protocol = "unresolved"
    return protocol, tuple(_slot_signature(part) for part in rule.parts)


def lower_adapter_effect_ir(
    rule: NormalizedRule,
    proof_effect_ir: ProofEffectIR,
    contract: HelperSemanticContract,
) -> AdapterEffectIR:
    """Lower concrete normalized evidence after the helper has been reviewed."""

    protocol, part_signatures = _stack_protocol(rule)
    effects: list[Effect] = [
        _effect(
            EffectKind.SEMANTIC_PRIMITIVE,
            EffectPhase.SPECIALIZED,
            "reviewed-helper-primitive",
            relation=contract.value_domain,
            value=contract.operation,
            operands=(
                f"boundary:{rule.action.semantic_boundary}",
                f"inputs:{rule.action.input_arity}",
                f"outputs:{rule.action.output_arity}",
                *(
                    f"feature:{feature}"
                    for feature in rule.action.semantic_features
                ),
            ),
        ),
        _effect(
            EffectKind.OPERATION_AGREEMENT,
            EffectPhase.GENERIC,
            "specialized-generic-operation",
            relation="equal" if (
                rule.action.semantic_operation
                == rule.generic_operation
                == contract.operation
            ) else "different",
        ),
        _effect(
            EffectKind.STACK_PROTOCOL,
            EffectPhase.SPECIALIZED,
            "macro-stack-transition",
            relation=protocol,
            operands=part_signatures,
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
                "operand-domain-guard",
                relation=guard.semantic_kind,
                operands=(
                    f"offsets:{guard.stack_offsets!r}",
                    f"physical:{guard.physical_offsets!r}",
                    f"exit:{guard.exit_kind}",
                ),
            )
        )
    for precondition in rule.action.preconditions:
        effects.append(
            _effect(
                EffectKind.ACTION_DOMAIN,
                EffectPhase.PRECONDITION,
                "helper-action-domain",
                relation=precondition.semantic_kind,
                operands=(f"offsets:{precondition.stack_offsets!r}",),
            )
        )
    for item in rule.runtime_effects:
        effects.append(
            _effect(
                EffectKind.EXCEPTION_BOUNDARY,
                EffectPhase.SPECIALIZED,
                f"{item.role}-runtime",
                relation=item.classification,
                operands=(f"primitive:{item.primitive}",),
            )
        )
    for item in rule.exits:
        effects.append(
            _effect(
                EffectKind.EXCEPTION_BOUNDARY,
                EffectPhase.SPECIALIZED,
                f"{item.role}-exit",
                relation=item.classification,
                operands=(f"exit:{item.exit_kind}",),
            )
        )
    effects.append(
        _effect(
            EffectKind.PURE_ACTION,
            EffectPhase.SPECIALIZED,
            "action-purity",
            relation=(
                "pure"
                if any(
                    part.role == "action" and "pure" in part.annotations
                    for part in rule.parts
                )
                else "observable"
            ),
            value=len(rule.counter_effects),
        )
    )
    return AdapterEffectIR(
        schema_version=ADAPTER_EFFECT_IR_SCHEMA_VERSION,
        proof_effect_ir_sha256=_proof_effect_ir_sha256(proof_effect_ir),
        semantic_contract_id=contract.semantic_id,
        semantic_contract_sha256=contract.semantic_sha256,
        effects=identified_effects(effects),
    ).with_identity()


def _effects(ir: AdapterEffectIR, kind: EffectKind) -> tuple[Effect, ...]:
    return tuple(effect for effect in ir.effects if effect.kind is kind)


def _adapter_identity(
    ir: AdapterEffectIR,
    contract: HelperSemanticContract,
) -> str:
    # Concrete helper/Rocq names and binding hash are deliberately absent.
    return hashlib.sha256(
        json.dumps(
            {
                "schema_version": AUTOMATIC_ADAPTER_SCHEMA_VERSION,
                "adapter_schema_id": PURE_BINARY_ADAPTER_SCHEMA_ID,
                "effect_ir_sha256": ir.semantic_sha256,
                "helper_semantic_sha256": contract.semantic_sha256,
                "soundness_template_id": contract.rocq.soundness_template_id,
            },
            sort_keys=True,
            separators=(",", ":"),
        ).encode()
    ).hexdigest()


def _validate_pure_binary_effects(
    rule: NormalizedRule,
    proof_effect_ir: ProofEffectIR,
    adapter_ir: AdapterEffectIR,
    contract: HelperSemanticContract,
) -> tuple[str, ...]:
    diagnostics: list[str] = list(adapter_ir.lowering_diagnostics)
    if proof_effect_ir.schema_version != PROOF_EFFECT_IR_SCHEMA_VERSION:
        diagnostics.append("unsupported proof Effect IR schema")
    if adapter_ir.schema_version != ADAPTER_EFFECT_IR_SCHEMA_VERSION:
        diagnostics.append("unsupported adapter Effect IR schema")
    required_proof_kinds = {
        EffectKind.SPECIALIZED_TRANSITION,
        EffectKind.GENERIC_TRANSITION,
        EffectKind.DEOPT,
        EffectKind.PURE_ACTION,
    }
    proof_kinds = {effect.kind for effect in proof_effect_ir.effects}
    missing = required_proof_kinds - proof_kinds
    if missing:
        diagnostics.append(
            "proof Effect IR lacks " + ", ".join(sorted(item.value for item in missing))
        )
    if any(effect.kind is EffectKind.OBSERVABLE for effect in proof_effect_ir.effects):
        diagnostics.append("observable fast action is not a pure-binary adapter")
    primitives = _effects(adapter_ir, EffectKind.SEMANTIC_PRIMITIVE)
    if len(primitives) != 1:
        diagnostics.append("adapter needs exactly one semantic primitive")
    agreements = _effects(adapter_ir, EffectKind.OPERATION_AGREEMENT)
    if len(agreements) != 1 or agreements[0].relation != "equal":
        diagnostics.append("helper, fast action, and generic operation disagree")
    stacks = _effects(adapter_ir, EffectKind.STACK_PROTOCOL)
    if len(stacks) != 1 or stacks[0].relation != contract.stack_protocol:
        diagnostics.append("stack/cleanup protocol differs from helper contract")
    deopts = _effects(adapter_ir, EffectKind.DEOPT)
    if len(deopts) != 1 or deopts[0].relation != "generic-target":
        diagnostics.append("guard miss does not deopt to the generic transition")
    if (
        rule.action.semantic_boundary != contract.semantic_boundary
        or rule.action.input_arity != contract.input_arity
        or rule.action.output_arity != contract.output_arity
        or rule.action.semantic_features != contract.required_action_features
    ):
        diagnostics.append("fast-action shape differs from helper contract")
    guards = tuple(
        sorted(
            (guard.semantic_kind, guard.stack_offsets, guard.exit_kind)
            for guard in rule.guards
        )
    )
    expected_guards = tuple(
        sorted(
            (contract.guard_semantic_kind, (offset,), "EXIT_IF")
            for offset in contract.guard_offsets
        )
    )
    if guards != expected_guards:
        diagnostics.append("guard domains/offsets differ from helper contract")
    preconditions = tuple(
        (item.semantic_kind, item.stack_offsets)
        for item in rule.action.preconditions
    )
    if preconditions != contract.action_preconditions:
        diagnostics.append("fast-action assertions differ from helper contract")
    runtime = tuple(
        (item.primitive, item.classification)
        for item in rule.runtime_effects
        if item.role == "action"
    )
    if runtime != contract.runtime_effects or any(
        item.role != "action" for item in rule.runtime_effects
    ):
        diagnostics.append("runtime effect boundary differs from helper contract")
    action_exits = tuple(
        (item.exit_kind, item.classification)
        for item in rule.exits
        if item.role == "action"
    )
    if action_exits != contract.action_exits:
        diagnostics.append("action exit boundary differs from helper contract")
    guard_exits = tuple(
        (item.exit_kind, item.classification)
        for item in rule.exits
        if item.role == "guard"
    )
    if guard_exits != (
        ("EXIT_IF", "specialization_guard"),
        ("EXIT_IF", "specialization_guard"),
    ):
        diagnostics.append("guard exit protocol differs from pure-binary profile")
    if any(item.role == "auxiliary" for item in rule.exits):
        diagnostics.append("unexpected auxiliary exit")
    if rule.counter_effects:
        diagnostics.append("pure-binary adapter does not admit state counters")
    purity = _effects(adapter_ir, EffectKind.PURE_ACTION)
    if len(purity) != 1 or purity[0].relation != "pure":
        diagnostics.append("fast action is not source-annotated pure")
    return tuple(dict.fromkeys(diagnostics))


def synthesize_automatic_adapter(
    rule: SpecializationRule,
    normalized: NormalizedRule,
    proof_effect_ir: ProofEffectIR,
    *,
    helper_contracts: Iterable[HelperSemanticContract] = (
        DEFAULT_HELPER_SEMANTIC_CONTRACTS
    ),
) -> AdapterSynthesisResult:
    """Try the closed-world helper adapter generator before leaf matching."""

    try:
        contract = resolve_helper_semantic_contract(
            normalized.action.helper,
            helper_contracts,
            operation=normalized.action.semantic_operation,
        )
    except HelperSemanticContractError as error:
        return AdapterSynthesisResult("rejected", None, None, (str(error),))
    if contract is None:
        return AdapterSynthesisResult("not-applicable", None, None)
    binding_errors: list[str] = []
    helper_call = re.compile(
        rf"(?<![A-Za-z0-9_]){re.escape(contract.source_helper)}"
        r"(?![A-Za-z0-9_])"
    )
    if helper_call.search(rule.fast_action.body) is None:
        binding_errors.append("fast-action body does not call the reviewed helper")
    adapter_ir = lower_adapter_effect_ir(normalized, proof_effect_ir, contract)
    diagnostics = tuple(binding_errors) + _validate_pure_binary_effects(
        normalized, proof_effect_ir, adapter_ir, contract
    )
    if diagnostics:
        return AdapterSynthesisResult(
            "rejected", None, contract, tuple(dict.fromkeys(diagnostics))
        )
    adapter = AutomaticAdapterSpec(
        schema_version=AUTOMATIC_ADAPTER_SCHEMA_VERSION,
        adapter_schema_id=PURE_BINARY_ADAPTER_SCHEMA_ID,
        semantic_profile_id=contract.semantic_id,
        effect_ir=adapter_ir,
        helper_semantic_id=contract.semantic_id,
        helper_semantic_sha256=contract.semantic_sha256,
        helper_binding_sha256=contract.binding_sha256,
        operation=contract.operation,
        value_domain=contract.value_domain,
        semantic_boundary=contract.semantic_boundary,
        stack_protocol=contract.stack_protocol,
        input_arity=contract.input_arity,
        output_arity=contract.output_arity,
        soundness_template_id=contract.rocq.soundness_template_id,
        rocq_backend="effect-ir-pure-binary-helper",
        semantic_sha256=_adapter_identity(adapter_ir, contract),
    )
    return AdapterSynthesisResult("ready", adapter, contract)


def automatic_adapter_bindings(
    normalized: NormalizedRule,
    contract: HelperSemanticContract,
) -> tuple[tuple[str, str], ...]:
    """Compatibility bindings for artifact routing and source audit."""

    return (
        ("family", normalized.family),
        ("value_domain", contract.value_domain),
        ("semantic_boundary", normalized.action.semantic_boundary),
        ("operation", contract.operation),
        ("generic_operation", normalized.generic_operation or ""),
        ("helper", normalized.action.helper or ""),
    )


def requirements_for_automatic_adapter(
    rule: SpecializationRule,
    contract: HelperSemanticContract,
    *,
    c_helper_verification: CompactLongCVerificationReport | None = None,
) -> tuple[ContractRequirement, ...]:
    """Materialize the human helper boundary as a typed proof contract."""

    if rule.fast_action.trusted_contract != contract.source_contract:
        raise ValueError(
            f"required source contract {contract.source_contract!r} is absent"
        )
    provenance = (
        f"{rule.source.file}:{rule.fast_action.source_line}; "
        f"reviewed helper semantic id {contract.semantic_id}; "
        f"semantic sha256={contract.semantic_sha256}; "
        f"binding sha256={contract.binding_sha256}; "
        f"adapter synthesized from {PURE_BINARY_ADAPTER_SCHEMA_ID}"
    )
    if (
        contract.value_domain == "exact-compact-int"
        and c_helper_verification is not None
    ):
        receipt = c_helper_verification.receipt_for(
            contract.source_helper, contract.operation
        )
        return (
            ContractRequirement(
                contract_id=(
                    "cpython.compact-long-representation."
                    f"{contract.operation}.v1"
                ),
                source_contract=REMAINING_COMPACT_LONG_BOUNDARY,
                semantic_boundary=(
                    "compact-long-object-representation-allocation-and-null-exit"
                ),
                provenance=(
                    f"{provenance}; source-bound C verification receipt "
                    f"{receipt.receipt_id}; {receipt.source_file}:"
                    f"{receipt.source_start_line}-{receipt.source_end_line} "
                    f"sha256={receipt.source_body_sha256}; Rocq theorems "
                    f"{receipt.rocq_arithmetic_theorem}, "
                    f"{receipt.rocq_no_overflow_theorem}; "
                    f"{receipt.rocq_source} sha256={receipt.rocq_source_sha256}"
                ),
                exclusions=PROFILE_EXCLUSIONS,
                preconditions=(
                    ContractPredicate("left", "python-value-domain", contract.value_domain),
                    ContractPredicate("right", "python-value-domain", contract.value_domain),
                    ContractPredicate("c-arithmetic", "verification-status", "source-bound-kernel-proved"),
                    ContractPredicate("c-arithmetic", "binary-operation", contract.operation),
                    ContractPredicate("result-allocation", "outcome", "success"),
                ),
                postconditions=(
                    ContractPredicate("result", "python-value-domain", "exact-int"),
                    ContractPredicate("result", "denotes-verified-c-arithmetic", contract.operation),
                ),
            ),
        )
    return (
        ContractRequirement(
            contract_id=contract.contract_id,
            source_contract=contract.source_contract,
            semantic_boundary=contract.semantic_boundary,
            provenance=provenance,
            exclusions=PROFILE_EXCLUSIONS,
            preconditions=(
                ContractPredicate("left", "python-value-domain", contract.value_domain),
                ContractPredicate("right", "python-value-domain", contract.value_domain),
                ContractPredicate("fast-expression", "binary-operation", contract.operation),
                ContractPredicate("result-allocation", "outcome", "success"),
            ),
            postconditions=(
                ContractPredicate("result", "python-value-domain", "exact-int"),
                ContractPredicate("result", "denotes-binary-operation", contract.operation),
            ),
        ),
    )
