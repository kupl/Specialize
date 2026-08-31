"""Typed effect grammar for source-derived adapter synthesis.

The grammar has three semantic productions.  Renderer/layout witnesses are
terminals selected *after* a production has recognized a complete typed
effect structure; they are not extraction profiles and cannot select a proof
schema.  This module deliberately does not import the leaf matcher or family
registry.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Iterable

from ..atomic_contract_catalog import AtomicContractCatalog
from ..effect_ir import ProofEffectIR, digest
from ..helper_semantics import HelperSemanticContract
from ..ir import SpecializationRule
from ..reviewed_atomic_catalog import DEFAULT_ATOMIC_CONTRACT_CATALOG
from .adapter_synthesis import (
    AdapterSynthesisResult,
    automatic_adapter_bindings,
    synthesize_automatic_adapter,
)
from .direct_adapter_synthesis import (
    DirectAdapterSynthesisResult,
    synthesize_direct_adapter,
)
from .normalize import NormalizedRule
from .schema import (
    AutomaticAdapterSpec,
    DirectAutomaticAdapterSpec,
    StructuralAutomaticAdapterSpec,
)
from .structural_adapter_synthesis import (
    StructuralAdapterSynthesisResult,
    synthesize_structural_adapter,
)
from .typed_layout_grammar import parse_typed_layout


TYPED_EFFECT_GRAMMAR_SCHEMA_VERSION = 1


@dataclass(frozen=True)
class EffectGrammarProduction:
    """One name-independent production over typed source/effect evidence."""

    production_id: str
    nonterminal: str
    required_evidence_kind: str
    adapter_kind: str
    precedence: int
    semantic_sha256: str = ""

    def with_identity(self) -> "EffectGrammarProduction":
        from dataclasses import replace

        payload = {
            "schema_version": TYPED_EFFECT_GRAMMAR_SCHEMA_VERSION,
            "nonterminal": self.nonterminal,
            "required_evidence_kind": self.required_evidence_kind,
            "adapter_kind": self.adapter_kind,
            "precedence": self.precedence,
        }
        return replace(self, semantic_sha256=digest(payload))


TYPED_EFFECT_PRODUCTIONS = tuple(
    production.with_identity()
    for production in (
        EffectGrammarProduction(
            production_id="effect-production.reviewed-helper-transition.v1",
            nonterminal="specialized-transition",
            required_evidence_kind="reviewed-helper-semantic-contract",
            adapter_kind="helper-contract",
            precedence=300,
        ),
        EffectGrammarProduction(
            production_id="effect-production.stateful-transition.v1",
            nonterminal="specialized-transition",
            required_evidence_kind="construction-effect-components",
            adapter_kind="structural",
            precedence=200,
        ),
        EffectGrammarProduction(
            production_id="effect-production.direct-transition.v1",
            nonterminal="specialized-transition",
            required_evidence_kind="direct-semantic-atoms",
            adapter_kind="direct",
            precedence=100,
        ),
    )
)


EffectDerivedAdapter = (
    AutomaticAdapterSpec
    | StructuralAutomaticAdapterSpec
    | DirectAutomaticAdapterSpec
)
EffectDerivedContract = object


@dataclass(frozen=True)
class TypedEffectGrammarResult:
    status: str
    production_id: str | None
    adapter_kind: str | None
    renderer_id: str | None
    adapter: EffectDerivedAdapter | None
    contract: EffectDerivedContract | None
    bindings: tuple[tuple[str, str], ...] = ()
    diagnostics: tuple[str, ...] = ()


def _helper_result(
    result: AdapterSynthesisResult,
    normalized: NormalizedRule,
) -> TypedEffectGrammarResult:
    production = TYPED_EFFECT_PRODUCTIONS[0]
    return TypedEffectGrammarResult(
        status=result.status,
        production_id=(
            None if result.status == "not-applicable" else production.production_id
        ),
        adapter_kind=(
            None if result.status == "not-applicable" else production.adapter_kind
        ),
        renderer_id=(
            None
            if result.adapter is None
            else result.adapter.soundness_template_id
        ),
        adapter=result.adapter,
        contract=result.contract,
        bindings=(
            ()
            if result.contract is None
            else (
                *automatic_adapter_bindings(normalized, result.contract),
                ("effect-grammar-production", production.production_id),
            )
        ),
        diagnostics=result.diagnostics,
    )


def _structural_result(
    result: StructuralAdapterSynthesisResult,
) -> TypedEffectGrammarResult:
    production = TYPED_EFFECT_PRODUCTIONS[1]
    return TypedEffectGrammarResult(
        status=result.status,
        production_id=(
            None if result.status == "not-applicable" else production.production_id
        ),
        adapter_kind=(
            None if result.status == "not-applicable" else production.adapter_kind
        ),
        renderer_id=(
            None
            if result.adapter is None
            else result.adapter.soundness_template_id
        ),
        adapter=result.adapter,
        contract=result.contract,
        bindings=(
            result.bindings
            if result.status != "ready"
            else (
                *result.bindings,
                ("effect-grammar-production", production.production_id),
            )
        ),
        diagnostics=result.diagnostics,
    )


def _direct_result(
    result: DirectAdapterSynthesisResult,
) -> TypedEffectGrammarResult:
    production = TYPED_EFFECT_PRODUCTIONS[2]
    return TypedEffectGrammarResult(
        status=result.status,
        production_id=(
            None if result.status == "not-applicable" else production.production_id
        ),
        adapter_kind=(
            None if result.status == "not-applicable" else production.adapter_kind
        ),
        renderer_id=(
            None
            if result.adapter is None
            else result.adapter.soundness_adapter_id
        ),
        adapter=result.adapter,
        contract=result.contract,
        bindings=(
            result.bindings
            if result.status != "ready"
            else (
                *result.bindings,
                ("effect-grammar-production", production.production_id),
            )
        ),
        diagnostics=result.diagnostics,
    )


def parse_typed_effect_grammar(
    source_rule: SpecializationRule,
    normalized: NormalizedRule,
    proof_effect_ir: ProofEffectIR,
    *,
    helper_contracts: Iterable[HelperSemanticContract],
    atomic_catalog: AtomicContractCatalog = DEFAULT_ATOMIC_CONTRACT_CATALOG,
) -> TypedEffectGrammarResult:
    """Parse one normalized rule using the three typed productions.

    Precedence resolves only distinct evidence classes.  A production that
    recognizes its evidence and then rejects it fails closed; a later
    production cannot reinterpret the same rule as a weaker transition.
    """

    try:
        helper_synthesis = synthesize_automatic_adapter(
            source_rule,
            normalized,
            proof_effect_ir,
            helper_contracts=helper_contracts,
        )
    except ValueError as error:
        production = TYPED_EFFECT_PRODUCTIONS[0]
        return TypedEffectGrammarResult(
            status="rejected",
            production_id=production.production_id,
            adapter_kind=production.adapter_kind,
            renderer_id=None,
            adapter=None,
            contract=None,
            diagnostics=(str(error),),
        )
    helper = _helper_result(helper_synthesis, normalized)
    if helper.status != "not-applicable":
        layout = parse_typed_layout(normalized)
        if layout.status != "ready" or layout.layout is None:
            return replace(
                helper,
                status="rejected",
                adapter=None,
                bindings=(),
                diagnostics=(*helper.diagnostics, *layout.diagnostics),
            )
        if helper.status == "ready":
            return replace(
                helper,
                bindings=(
                    *helper.bindings,
                    ("typed-layout-ir", layout.layout.semantic_sha256),
                ),
            )
        return helper

    structural = _structural_result(
        synthesize_structural_adapter(
            normalized,
            proof_effect_ir,
            atomic_catalog=atomic_catalog,
        )
    )
    if structural.status != "not-applicable":
        return structural

    direct = _direct_result(
        synthesize_direct_adapter(
            normalized,
            proof_effect_ir,
            atomic_catalog=atomic_catalog,
        )
    )
    if direct.status != "not-applicable":
        return direct

    return TypedEffectGrammarResult(
        status="not-applicable",
        production_id=None,
        adapter_kind=None,
        renderer_id=None,
        adapter=None,
        contract=None,
        diagnostics=("no typed effect grammar production applies",),
    )
