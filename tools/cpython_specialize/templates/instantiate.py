from __future__ import annotations

from pathlib import Path
from typing import Iterable

from ..compact_long_c_verification import CompactLongCVerificationReport
from ..ir import SpecializationRule
from ..installations import InstallationReport
from ..rocq_codegen import (
    CodegenError,
    generate_automatic_adapter_rocq,
    generate_structural_automatic_adapter_rocq,
    generate_template_rocq,
)
from .adapter_synthesis import (
    requirements_for_automatic_adapter,
    synthesize_automatic_adapter,
)
from .contracts import requirements_for
from .structural_adapter_semantics import (
    DEFAULT_STRUCTURAL_ADAPTER_CONTRACTS,
    StructuralAdapterContract,
)
from .structural_adapter_synthesis import synthesize_structural_adapter
from .evidence import (
    ComparisonEvidence,
    GenericOperationEvidence,
    ConstructionEvidence,
    TruthinessEvidence,
    UnpackSequenceEvidence,
    SubscriptEvidence,
)
from .matcher import match_rule
from .normalize import normalize_rule
from .proof_effect_lowering import lower_proof_effect_ir
from .pipeline import template_by_id
from .proof_synthesis import (
    bind_semantic_contracts,
    select_contracts_by_semantic_schema,
    synthesize_proof_goal,
    validate_goal,
)
from .schema import GoalSynthesisStatus, MatchStatus
from .template_soundness import (
    TemplateSoundnessError,
    validate_generated_template_instantiation,
)
from .goal_soundness import (
    GoalSoundnessError,
    validate_generated_goal_composition,
)
from ..helper_semantics import (
    DEFAULT_HELPER_SEMANTIC_CONTRACTS,
    HelperSemanticContract,
)


def instantiate_rocq(
    rule: SpecializationRule,
    generic_evidence: GenericOperationEvidence | None = None,
    installation_report: InstallationReport | None = None,
    unpack_evidence: UnpackSequenceEvidence | None = None,
    truth_evidence: TruthinessEvidence | None = None,
    comparison_evidence: ComparisonEvidence | None = None,
    subscript_evidence: SubscriptEvidence | None = None,
    construction_evidence: ConstructionEvidence | None = None,
    fact_provenance_sha256: str | None = None,
    c_helper_verification: CompactLongCVerificationReport | None = None,
    helper_contracts: Iterable[HelperSemanticContract] = (
        DEFAULT_HELPER_SEMANTIC_CONTRACTS
    ),
    structural_adapter_contracts: Iterable[StructuralAdapterContract] = (
        DEFAULT_STRUCTURAL_ADAPTER_CONTRACTS
    ),
) -> str:
    nsir = normalize_rule(
        rule,
        generic_evidence,
        unpack_evidence,
        truth_evidence,
        comparison_evidence,
        subscript_evidence,
        construction_evidence,
    )
    proof_effect_ir = lower_proof_effect_ir(nsir)
    proof_goal = synthesize_proof_goal(proof_effect_ir)
    goal_errors = validate_goal(proof_goal)
    if proof_goal.status is not GoalSynthesisStatus.READY or goal_errors:
        raise CodegenError(
            f"goal-directed proof synthesis rejected {rule.name}: "
            + "; ".join((*proof_goal.diagnostics, *goal_errors))
        )

    installation_provenance = (
        truth_evidence.installation_locations
        if truth_evidence is not None
        else (
            comparison_evidence.installation_locations
            if comparison_evidence is not None
            else (
                subscript_evidence.installation_locations
                if subscript_evidence is not None
                else (
                    construction_evidence.installation_locations
                    if construction_evidence is not None
                    else None
                )
            )
        )
    )
    automatic = synthesize_automatic_adapter(
        rule,
        nsir,
        proof_effect_ir,
        helper_contracts=helper_contracts,
    )
    if automatic.status == "rejected":
        raise CodegenError(
            f"automatic adapter rejected {rule.name}: "
            + "; ".join(automatic.diagnostics)
        )
    if automatic.status == "ready":
        assert automatic.adapter is not None
        assert automatic.contract is not None
        try:
            candidates = requirements_for_automatic_adapter(
                rule,
                automatic.contract,
                c_helper_verification=c_helper_verification,
            )
            contracts = select_contracts_by_semantic_schema(candidates)
            proof_goal = bind_semantic_contracts(proof_goal, contracts)
            goal_errors = validate_goal(proof_goal)
            if proof_goal.status is not GoalSynthesisStatus.READY or goal_errors:
                raise ValueError(
                    "semantic contract binding left unresolved obligations: "
                    + "; ".join((*proof_goal.diagnostics, *goal_errors))
                )
        except ValueError as error:
            raise CodegenError(f"unresolved trusted contract: {error}") from error
        generated = generate_automatic_adapter_rocq(
            rule,
            automatic.adapter,
            automatic.contract,
            installation_report,
            installation_provenance=installation_provenance,
            fact_provenance_sha256=fact_provenance_sha256,
            proof_goal=proof_goal,
        )
        try:
            validate_generated_template_instantiation(
                automatic.adapter.soundness_template_id,
                generated,
                project_root=Path(__file__).resolve().parents[3],
            )
        except TemplateSoundnessError as error:
            raise CodegenError(
                f"unresolved automatic adapter soundness: {error}"
            ) from error
        try:
            validate_generated_goal_composition(
                proof_goal,
                generated,
                project_root=Path(__file__).resolve().parents[3],
            )
        except GoalSoundnessError as error:
            raise CodegenError(f"unresolved goal composition: {error}") from error
        return generated

    structural = synthesize_structural_adapter(
        nsir,
        proof_effect_ir,
        contracts=structural_adapter_contracts,
    )
    if structural.status == "rejected":
        raise CodegenError(
            f"automatic CALL/cache adapter rejected {rule.name}: "
            + "; ".join(structural.diagnostics)
        )
    if structural.status == "ready":
        assert structural.adapter is not None
        assert structural.contract is not None
        template = template_by_id(
            structural.adapter.soundness_template_id
        )
        try:
            candidates = requirements_for(
                template,
                rule,
                construction_evidence,
                c_helper_verification=c_helper_verification,
            )
            contracts = select_contracts_by_semantic_schema(candidates)
            proof_goal = bind_semantic_contracts(proof_goal, contracts)
            goal_errors = validate_goal(proof_goal)
            if proof_goal.status is not GoalSynthesisStatus.READY or goal_errors:
                raise ValueError(
                    "semantic contract binding left unresolved obligations: "
                    + "; ".join((*proof_goal.diagnostics, *goal_errors))
                )
            if proof_goal.claim_kind is not template.claim_kind:
                raise ValueError(
                    "structural adapter claim differs from effect-derived claim"
                )
        except ValueError as error:
            raise CodegenError(f"unresolved trusted contract: {error}") from error
        generated = generate_structural_automatic_adapter_rocq(
            rule,
            structural.adapter,
            structural.contract,
            installation_report,
            installation_provenance=installation_provenance,
            fact_provenance_sha256=fact_provenance_sha256,
            normalized_rule=nsir,
            proof_goal=proof_goal,
        )
        try:
            validate_generated_template_instantiation(
                structural.adapter.soundness_template_id,
                generated,
                project_root=Path(__file__).resolve().parents[3],
            )
        except TemplateSoundnessError as error:
            raise CodegenError(
                f"unresolved automatic CALL/cache adapter soundness: {error}"
            ) from error
        try:
            validate_generated_goal_composition(
                proof_goal,
                generated,
                project_root=Path(__file__).resolve().parents[3],
            )
        except GoalSoundnessError as error:
            raise CodegenError(f"unresolved goal composition: {error}") from error
        return generated

    # Leaf matching begins only after the proof schema and typed obligations
    # are fixed.  Its remaining job is to choose a source extraction/rendering
    # adapter; it is not allowed to select a theorem.
    result = match_rule(
        rule,
        generic_evidence,
        unpack_evidence=unpack_evidence,
        truth_evidence=truth_evidence,
        comparison_evidence=comparison_evidence,
        subscript_evidence=subscript_evidence,
        construction_evidence=construction_evidence,
    )
    if result.status is not MatchStatus.UNIQUE or result.selected_template is None:
        reasons = "; ".join(
            f"{item.template_id}: {item.reason}" for item in result.rejections
        )
        raise CodegenError(
            f"no unique proof template for {rule.name} ({result.status}): {reasons}"
        )
    template = template_by_id(result.selected_template)
    try:
        extracted_contract_candidates = requirements_for(
            template,
            rule,
            construction_evidence,
            c_helper_verification=c_helper_verification,
        )
        candidate_contracts = select_contracts_by_semantic_schema(
            extracted_contract_candidates
        )
        proof_goal = bind_semantic_contracts(proof_goal, candidate_contracts)
        goal_errors = validate_goal(proof_goal)
        if proof_goal.status is not GoalSynthesisStatus.READY or goal_errors:
            raise ValueError(
                "semantic contract binding left unresolved obligations: "
                + "; ".join((*proof_goal.diagnostics, *goal_errors))
            )
        if proof_goal.claim_kind is not template.claim_kind:
            raise ValueError(
                "extraction adapter claim differs from effect-derived claim"
            )
    except ValueError as error:
        raise CodegenError(f"unresolved trusted contract: {error}") from error
    generated = generate_template_rocq(
        rule,
        template.proof_backend,
        installation_report,
        installation_provenance=installation_provenance,
        fact_provenance_sha256=fact_provenance_sha256,
        normalized_rule=nsir,
        proof_goal=proof_goal,
    )
    try:
        validate_generated_template_instantiation(
            template.template_id,
            generated,
            project_root=Path(__file__).resolve().parents[3],
        )
    except TemplateSoundnessError as error:
        raise CodegenError(f"unresolved template soundness: {error}") from error
    try:
        validate_generated_goal_composition(
            proof_goal,
            generated,
            project_root=Path(__file__).resolve().parents[3],
        )
    except GoalSoundnessError as error:
        raise CodegenError(f"unresolved goal composition: {error}") from error
    return generated
