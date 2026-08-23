"""Compatibility matching API backed by the typed effect grammar."""

from __future__ import annotations

from typing import Iterable

from ..atomic_contract_catalog import AtomicContractCatalog
from ..helper_semantics import (
    DEFAULT_HELPER_SEMANTIC_CONTRACTS,
    HelperSemanticContract,
)
from ..ir import SpecializationRule
from ..reviewed_atomic_catalog import DEFAULT_ATOMIC_CONTRACT_CATALOG
from .evidence import (
    ComparisonEvidence,
    ConstructionEvidence,
    GenericOperationEvidence,
    SubscriptEvidence,
    TruthinessEvidence,
    UnpackSequenceEvidence,
    subscript_evidence_is_coherent,
)
from .normalize import normalize_rule
from .proof_effect_lowering import lower_proof_effect_ir
from .schema import (
    ExtractionAdapterRejection,
    MatchResult,
    MatchStatus,
)
from .source_rule_coherence import source_rule_coherence_diagnostics
from .typed_effect_grammar import parse_typed_effect_grammar


def match_rule(
    rule: SpecializationRule,
    generic_evidence: GenericOperationEvidence | None = None,
    adapters: object | None = None,
    unpack_evidence: UnpackSequenceEvidence | None = None,
    truth_evidence: TruthinessEvidence | None = None,
    comparison_evidence: ComparisonEvidence | None = None,
    subscript_evidence: SubscriptEvidence | None = None,
    construction_evidence: ConstructionEvidence | None = None,
    *,
    helper_contracts: Iterable[
        HelperSemanticContract
    ] = DEFAULT_HELPER_SEMANTIC_CONTRACTS,
    atomic_catalog: AtomicContractCatalog = DEFAULT_ATOMIC_CONTRACT_CATALOG,
) -> MatchResult:
    """Return the historical MatchResult without leaf-profile search."""

    if subscript_evidence is not None and not subscript_evidence_is_coherent(
        rule, subscript_evidence
    ):
        normalized = normalize_rule(
            rule,
            generic_evidence,
            unpack_evidence,
            truth_evidence,
            comparison_evidence,
            subscript_evidence,
            construction_evidence,
        )
        return MatchResult(
            MatchStatus.UNSUPPORTED,
            normalized.fingerprint(),
            None,
            (),
            (),
            (
                ExtractionAdapterRejection(
                    "effect-production.direct-transition.v1",
                    "direct installer semantic capability is not bound to its source route",
                ),
            ),
        )

    normalized = normalize_rule(
        rule,
        generic_evidence,
        unpack_evidence,
        truth_evidence,
        comparison_evidence,
        subscript_evidence,
        construction_evidence,
    )
    fingerprint = normalized.fingerprint()
    coherence = source_rule_coherence_diagnostics(rule)
    if coherence:
        return MatchResult(
            MatchStatus.UNSUPPORTED,
            fingerprint,
            None,
            (),
            (),
            tuple(
                ExtractionAdapterRejection("source-rule-coherence", item)
                for item in coherence
            ),
        )
    if adapters is not None:
        return MatchResult(
            MatchStatus.UNSUPPORTED,
            fingerprint,
            None,
            (),
            (),
            (
                ExtractionAdapterRejection(
                    "typed-effect-grammar",
                    "custom leaf adapter lists are no longer proof inputs",
                ),
            ),
        )
    proof_effect_ir = lower_proof_effect_ir(normalized)
    grammar = parse_typed_effect_grammar(
        rule,
        normalized,
        proof_effect_ir,
        helper_contracts=helper_contracts,
        atomic_catalog=atomic_catalog,
    )
    if grammar.status == "ready" and grammar.renderer_id is not None:
        return MatchResult(
            MatchStatus.UNIQUE,
            fingerprint,
            grammar.renderer_id,
            grammar.bindings,
            (),
            (),
        )
    grammar_id = grammar.production_id or "typed-effect-grammar"
    return MatchResult(
        MatchStatus.UNSUPPORTED,
        fingerprint,
        None,
        (),
        (),
        tuple(
            ExtractionAdapterRejection(grammar_id, diagnostic)
            for diagnostic in grammar.diagnostics
        ),
    )
