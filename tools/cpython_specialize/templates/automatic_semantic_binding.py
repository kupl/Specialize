"""Proof-boundary checks for atom-composed automatic adapters."""

from __future__ import annotations

from ..effect_ir import (
    ADAPTER_EFFECT_IR_SCHEMA_VERSION,
    PROOF_EFFECT_IR_SCHEMA_VERSION,
    AdapterEffectIR,
    EffectKind,
    ProofEffectIR,
)
from ..helper_semantics import HelperSemanticContract
from .helper_atomic_semantics import bind_helper_semantics
from .normalize import NormalizedRule
from .semantic_atoms import SemanticBindingResult


def compose_helper_binding(
    rule: NormalizedRule,
    proof_effect_ir: ProofEffectIR,
    adapter_effect_ir: AdapterEffectIR,
    contract: HelperSemanticContract,
) -> SemanticBindingResult:
    """Compose source facts with a helper contract and check proof readiness."""

    binding = bind_helper_semantics(rule, proof_effect_ir, contract)
    diagnostics: list[str] = list(binding.diagnostics)
    diagnostics.extend(adapter_effect_ir.lowering_diagnostics)
    if proof_effect_ir.schema_version != PROOF_EFFECT_IR_SCHEMA_VERSION:
        diagnostics.append("unsupported proof Effect IR schema")
    if adapter_effect_ir.schema_version != ADAPTER_EFFECT_IR_SCHEMA_VERSION:
        diagnostics.append("unsupported adapter Effect IR schema")
    required = {
        EffectKind.SPECIALIZED_TRANSITION,
        EffectKind.GENERIC_TRANSITION,
        EffectKind.DEOPT,
        EffectKind.PURE_ACTION,
    }
    kinds = {effect.kind for effect in proof_effect_ir.effects}
    missing = required - kinds
    if missing:
        diagnostics.append(
            "proof Effect IR lacks "
            + ", ".join(sorted(item.value for item in missing))
        )
    if EffectKind.OBSERVABLE in kinds:
        diagnostics.append("observable fast action needs a non-pure contract")
    if diagnostics:
        return SemanticBindingResult(
            status="rejected",
            binding_ir=None,
            diagnostics=tuple(dict.fromkeys(diagnostics)),
        )
    return binding
