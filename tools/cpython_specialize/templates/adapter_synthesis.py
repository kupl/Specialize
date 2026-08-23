"""Synthesize extraction adapters from Effect IR and helper contracts."""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import re
from typing import Iterable

from ..compact_long_c_verification import (
    CompactLongCVerificationReport,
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
from ..ir import SpecializationRule
from .contracts import PROFILE_EXCLUSIONS
from ..helper_semantics import (
    DEFAULT_HELPER_SEMANTIC_CONTRACTS,
    HelperSemanticContract,
    HelperSemanticContractError,
    resolve_helper_semantic_contract,
)
from .normalize import NormalizedRule
from .macro_effect_ir import compose_macro_effect
from .automatic_semantic_binding import compose_helper_binding
from .semantic_atoms import ATOMIC_ADAPTER_SCHEMA_ID
from .schema import (
    AutomaticAdapterSpec,
    ContractPredicate,
    ContractRequirement,
)


AUTOMATIC_ADAPTER_SCHEMA_VERSION = 2
PURE_BINARY_ADAPTER_SCHEMA_ID = ATOMIC_ADAPTER_SCHEMA_ID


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


def lower_adapter_effect_ir(
    rule: NormalizedRule,
    proof_effect_ir: ProofEffectIR,
    contract: HelperSemanticContract,
) -> AdapterEffectIR:
    """Lower concrete normalized evidence after the helper has been reviewed."""

    macro_result = compose_macro_effect(rule)
    if macro_result.effect is None:
        raise ValueError("cannot lower unresolved macro effect: " + "; ".join(
            macro_result.diagnostics
        ))
    macro_effect = macro_result.effect
    effects: list[Effect] = [
        _effect(
            EffectKind.SEMANTIC_PRIMITIVE,
            EffectPhase.SPECIALIZED,
            "reviewed-helper-primitive",
            relation=contract.value_domain,
            value=contract.operation,
            operands=(
                f"boundary:{rule.action.semantic_boundary}",
                f"macro-effect:{macro_effect.semantic_sha256}",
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
            relation="canonical-whole-macro",
            operands=(
                f"inputs:{macro_effect.input_extent.render()}",
                f"outputs:{macro_effect.output_extent.render()}",
                f"realization:{macro_effect.realization_kind}",
                f"source-witness:{macro_effect.source_witness_sha256}",
            ),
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



def _adapter_identity(
    ir: AdapterEffectIR,
    contract: HelperSemanticContract,
    semantic_binding_sha256: str,
) -> str:
    # Concrete helper/Rocq names and binding hash are deliberately absent.
    return hashlib.sha256(
        json.dumps(
            {
                "schema_version": AUTOMATIC_ADAPTER_SCHEMA_VERSION,
                "adapter_schema_id": PURE_BINARY_ADAPTER_SCHEMA_ID,
                "effect_ir_sha256": ir.semantic_sha256,
                "helper_semantic_sha256": contract.semantic_sha256,
                "semantic_binding_sha256": semantic_binding_sha256,
                "soundness_template_id": contract.rocq.soundness_template_id,
            },
            sort_keys=True,
            separators=(",", ":"),
        ).encode()
    ).hexdigest()



def synthesize_automatic_adapter(
    rule: SpecializationRule,
    normalized: NormalizedRule,
    proof_effect_ir: ProofEffectIR,
    *,
    helper_contracts: Iterable[HelperSemanticContract] = (
        DEFAULT_HELPER_SEMANTIC_CONTRACTS
    ),
) -> AdapterSynthesisResult:
    """Compose an adapter from independent helper-contract semantic atoms."""

    try:
        contract = resolve_helper_semantic_contract(
            normalized.action.helper,
            helper_contracts,
            operation=normalized.action.semantic_operation,
        )
    except HelperSemanticContractError as error:
        return AdapterSynthesisResult("rejected", None, None, (str(error),))
    if contract is None:
        if normalized.action.helper is None:
            return AdapterSynthesisResult("not-applicable", None, None)
        try:
            helper_contract = resolve_helper_semantic_contract(
                normalized.action.helper, helper_contracts
            )
        except HelperSemanticContractError as error:
            return AdapterSynthesisResult(
                "rejected", None, None, (str(error),)
            )
        if helper_contract is not None:
            return AdapterSynthesisResult(
                "rejected",
                None,
                helper_contract,
                (
                    "reviewed helper operation disagrees with the extracted "
                    f"semantic operation: {helper_contract.operation}/"
                    f"{normalized.action.semantic_operation}",
                ),
            )
        # Unknown helpers may belong to a source-derived structural
        # transition.  Only a helper already present in this production's
        # reviewed catalog makes the production authoritative.
        return AdapterSynthesisResult("not-applicable", None, None)
    binding_errors: list[str] = []
    helper_call = re.compile(
        rf"(?<![A-Za-z0-9_]){re.escape(contract.source_helper)}"
        r"(?![A-Za-z0-9_])"
    )
    if helper_call.search(rule.fast_action.body) is None:
        binding_errors.append("fast-action body does not call the reviewed helper")
    adapter_ir = lower_adapter_effect_ir(normalized, proof_effect_ir, contract)
    atomic = compose_helper_binding(
        normalized, proof_effect_ir, adapter_ir, contract
    )
    diagnostics = tuple(binding_errors) + atomic.diagnostics
    if diagnostics:
        return AdapterSynthesisResult(
            "rejected", None, contract, tuple(dict.fromkeys(diagnostics))
        )
    assert atomic.binding_ir is not None
    adapter = AutomaticAdapterSpec(
        schema_version=AUTOMATIC_ADAPTER_SCHEMA_VERSION,
        adapter_schema_id=PURE_BINARY_ADAPTER_SCHEMA_ID,
        semantic_profile_id=contract.semantic_id,
        effect_ir=adapter_ir,
        semantic_binding_ir=atomic.binding_ir,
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
        rocq_backend="effect-ir-helper-contract",
        semantic_sha256=_adapter_identity(
            adapter_ir, contract, atomic.binding_ir.semantic_sha256
        ),
    )
    return AdapterSynthesisResult("ready", adapter, contract)


def automatic_adapter_bindings(
    normalized: NormalizedRule,
    contract: HelperSemanticContract,
) -> tuple[tuple[str, str], ...]:
    """Compatibility bindings for artifact routing and source audit."""

    macro_result = compose_macro_effect(normalized)
    macro_bindings = (
        ()
        if macro_result.effect is None
        else (
            ("macro-effect-ir", macro_result.effect.semantic_sha256),
            (
                "macro-effect-source-witness",
                macro_result.effect.source_witness_sha256,
            ),
        )
    )
    return (
        ("family", normalized.family),
        ("value_domain", contract.value_domain),
        ("semantic_boundary", normalized.action.semantic_boundary),
        ("operation", contract.operation),
        ("generic_operation", normalized.generic_operation or ""),
        ("helper", normalized.action.helper or ""),
        *macro_bindings,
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
    if c_helper_verification is not None:
        receipt = c_helper_verification.receipt_for(
            contract.source_helper, contract.operation
        )
        return (
            ContractRequirement(
                contract_id=(
                    "cpython.integer-helper-source-boundary."
                    f"{contract.operation}.v1"
                ),
                source_contract=receipt.remaining_trusted_boundary,
                semantic_boundary=(
                    "integer-helper-" + receipt.verification_mode
                ),
                provenance=(
                    f"{provenance}; source-bound C verification receipt "
                    f"{receipt.receipt_id}; {receipt.source_file}:"
                    f"{receipt.source_start_line}-{receipt.source_end_line} "
                    f"sha256={receipt.source_body_sha256}; Rocq theorems "
                    f"{receipt.rocq_arithmetic_theorem}, "
                    f"{receipt.rocq_no_overflow_theorem}; "
                    f"{receipt.rocq_source} sha256={receipt.rocq_source_sha256}; "
                    f"frontier={receipt.frontier_contracts!r}; "
                    f"dependencies={receipt.source_dependencies!r}"
                ),
                exclusions=PROFILE_EXCLUSIONS,
                preconditions=(
                    ContractPredicate("left", "python-value-domain", contract.value_domain),
                    ContractPredicate("right", "python-value-domain", contract.value_domain),
                    ContractPredicate(
                        "c-arithmetic",
                        "verification-status",
                        receipt.verification_mode,
                    ),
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
