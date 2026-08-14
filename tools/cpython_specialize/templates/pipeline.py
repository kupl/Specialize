from __future__ import annotations

from dataclasses import replace
from pathlib import Path
from typing import Iterable

from ..compact_long_c_verification import CompactLongCVerificationReport
from ..ir import SpecializationRule
from ..installations import (
    InstallationReport,
    predicate_semantic_bindings_for_target,
)
from ..predicate_semantics import rule_predicate_semantic_bindings
from .adapter_synthesis import (
    PURE_BINARY_ADAPTER_SCHEMA_ID,
    automatic_adapter_bindings,
    requirements_for_automatic_adapter,
    synthesize_automatic_adapter,
)
from .contracts import PROFILE_EXCLUSIONS, requirements_for
from .structural_adapter_semantics import (
    DEFAULT_STRUCTURAL_ADAPTER_CONTRACTS,
    StructuralAdapterContract,
)
from .structural_adapter_synthesis import (
    STRUCTURAL_ADAPTER_SCHEMA_ID,
    synthesize_structural_adapter,
)
from .evidence import (
    ComparisonEvidence,
    GenericOperationEvidence,
    ConstructionEvidence,
    TruthinessEvidence,
    UnpackSequenceEvidence,
    SubscriptEvidence,
)
from .matcher import match_normalized_rule
from .normalize import normalize_rule
from .proof_effect_lowering import lower_proof_effect_ir
from .proof_synthesis import (
    bind_semantic_contracts,
    select_contracts_by_semantic_schema,
    synthesize_proof_goal,
    validate_goal,
)
from .registry import registered_templates
from .schema import (
    ExtractionStatus,
    FAILURE_MODEL_BOUNDARY_SCHEMA_VERSION,
    FAILURE_MODEL_ID,
    FAILURE_OBSERVATION_BOUNDARY_ID,
    FailureModelBoundary,
    MatchResult,
    MatchStatus,
    ProofPlan,
    PROOF_PLAN_SCHEMA_VERSION,
    ProofClaimKind,
    ProofStatus,
    RuntimeReproductionStatus,
    TemplateSpec,
    TemplateRejection,
    TrustStatus,
    GoalSynthesisStatus,
)
from .witness_validation import (
    build_failure_witness_binding,
    failure_evidence_bundle_sha256,
)
from .proof_validation import (
    build_positive_proof_binding,
    positive_evidence_bundle_sha256,
)
from .fact_provenance import (
    build_fact_provenance,
    fact_provenance_sha256,
    validate_fact_provenance,
)
from .fact_coverage import (
    validate_live_fact_coverage,
    validate_plan_fact_coverage,
)
from ..helper_semantics import (
    DEFAULT_HELPER_SEMANTIC_CONTRACTS,
    HelperSemanticContract,
)


def template_by_id(template_id: str) -> TemplateSpec:
    matches = tuple(
        template
        for template in registered_templates()
        if template.template_id == template_id
    )
    if len(matches) != 1:
        raise ValueError(f"template id is not uniquely registered: {template_id}")
    return matches[0]


def build_proof_plan(
    rule: SpecializationRule,
    *,
    generic_evidence: GenericOperationEvidence | None = None,
    unpack_evidence: UnpackSequenceEvidence | None = None,
    truth_evidence: TruthinessEvidence | None = None,
    comparison_evidence: ComparisonEvidence | None = None,
    subscript_evidence: SubscriptEvidence | None = None,
    construction_evidence: ConstructionEvidence | None = None,
    generated_rocq: str | None = None,
    kernel_artifact: str | None = None,
    generated_rocq_sha256: str | None = None,
    source_root: Path | None = None,
    c_helper_verification: CompactLongCVerificationReport | None = None,
    installation_report: InstallationReport | None = None,
    helper_contracts: Iterable[HelperSemanticContract] = (
        DEFAULT_HELPER_SEMANTIC_CONTRACTS
    ),
    structural_adapter_contracts: Iterable[StructuralAdapterContract] = (
        DEFAULT_STRUCTURAL_ADAPTER_CONTRACTS
    ),
) -> ProofPlan:
    predicate_semantics = list(rule_predicate_semantic_bindings(rule))
    if installation_report is not None:
        predicate_semantics.extend(
            predicate_semantic_bindings_for_target(
                installation_report, rule.name
            )
        )
    predicate_semantics_tuple = tuple(dict.fromkeys(predicate_semantics))
    nsir = normalize_rule(
        rule,
        generic_evidence,
        unpack_evidence,
        truth_evidence,
        comparison_evidence,
        subscript_evidence,
        construction_evidence,
    )
    source_evidence = (
        nsir.generic_operation_provenance
        + nsir.sequence_evidence_provenance
        + nsir.truth_evidence_provenance
        + nsir.comparison_evidence_provenance
        + nsir.subscript_evidence_provenance
        + nsir.construction_evidence_provenance
    )
    proof_effect_ir = lower_proof_effect_ir(nsir)
    goal = synthesize_proof_goal(proof_effect_ir)
    goal_errors = validate_goal(goal)
    goal_obligations = tuple(item.kind for item in goal.obligations)
    if goal.status is not GoalSynthesisStatus.READY or goal_errors:
        return ProofPlan(
            schema_version=PROOF_PLAN_SCHEMA_VERSION,
            opcode=rule.name,
            opcode_number=rule.opcode,
            source_version=rule.source.cpython_version,
            source_commit=rule.source.commit,
            source_file=rule.source.file,
            source_line=rule.source.line,
            nsir_fingerprint=nsir.fingerprint(),
            template_id=None,
            template_bindings=(),
            extraction_status=ExtractionStatus.OK,
            match_status=MatchStatus.NOT_RUN,
            proof_status=ProofStatus.NOT_RUN,
            trust_status=TrustStatus.NOT_APPLICABLE,
            obligations=goal_obligations,
            contracts=(),
            profile_exclusions=(),
            source_evidence=source_evidence,
            diagnostics=goal.diagnostics + goal_errors,
            rocq_backend=None,
            generated_rocq=None,
            kernel_artifact=None,
            shadow_status="not-run",
            claim_kind=ProofClaimKind.NOT_APPLICABLE,
            predicate_semantics=predicate_semantics_tuple,
            goal_directed_proof=goal,
            extraction_adapter_id=None,
        )
    automatic = synthesize_automatic_adapter(
        rule,
        nsir,
        proof_effect_ir,
        helper_contracts=helper_contracts,
    )
    automatic_adapter = automatic.adapter
    automatic_contract = automatic.contract
    structural_contract = None
    if automatic.status == "ready":
        assert automatic_adapter is not None
        assert automatic_contract is not None
        result = MatchResult(
            status=MatchStatus.UNIQUE,
            fingerprint=nsir.fingerprint(),
            selected_template=automatic_adapter.soundness_template_id,
            bindings=automatic_adapter_bindings(nsir, automatic_contract),
            candidates=(),
            rejections=(),
        )
        extraction_adapter_id = automatic_adapter.adapter_schema_id
    elif automatic.status == "rejected":
        result = MatchResult(
            status=MatchStatus.UNSUPPORTED,
            fingerprint=nsir.fingerprint(),
            selected_template=None,
            bindings=(),
            candidates=(),
            rejections=tuple(
                TemplateRejection(PURE_BINARY_ADAPTER_SCHEMA_ID, diagnostic)
                for diagnostic in automatic.diagnostics
            ),
        )
        extraction_adapter_id = None
    else:
        structural = synthesize_structural_adapter(
            nsir,
            proof_effect_ir,
            contracts=structural_adapter_contracts,
        )
        if structural.status == "ready":
            assert structural.adapter is not None
            assert structural.contract is not None
            automatic_adapter = structural.adapter
            structural_contract = structural.contract
            result = MatchResult(
                status=MatchStatus.UNIQUE,
                fingerprint=nsir.fingerprint(),
                selected_template=automatic_adapter.soundness_template_id,
                bindings=structural.bindings,
                candidates=(),
                rejections=(),
            )
            extraction_adapter_id = automatic_adapter.adapter_schema_id
        elif structural.status == "rejected":
            result = MatchResult(
                status=MatchStatus.UNSUPPORTED,
                fingerprint=nsir.fingerprint(),
                selected_template=None,
                bindings=(),
                candidates=(),
                rejections=tuple(
                    TemplateRejection(
                        STRUCTURAL_ADAPTER_SCHEMA_ID, diagnostic
                    )
                    for diagnostic in structural.diagnostics
                ),
            )
            extraction_adapter_id = None
        else:
            result = match_normalized_rule(nsir)
            extraction_adapter_id = result.selected_template
    diagnostics = tuple(
        f"{rejection.template_id}: {rejection.reason}"
        for rejection in result.rejections
    ) + goal.diagnostics + goal_errors
    if result.status is not MatchStatus.UNIQUE or result.selected_template is None:
        return ProofPlan(
            schema_version=PROOF_PLAN_SCHEMA_VERSION,
            opcode=rule.name,
            opcode_number=rule.opcode,
            source_version=rule.source.cpython_version,
            source_commit=rule.source.commit,
            source_file=rule.source.file,
            source_line=rule.source.line,
            nsir_fingerprint=result.fingerprint,
            template_id=None,
            template_bindings=(),
            extraction_status=ExtractionStatus.OK,
            match_status=result.status,
            proof_status=ProofStatus.NOT_RUN,
            trust_status=TrustStatus.NOT_APPLICABLE,
            obligations=goal_obligations,
            contracts=(),
            profile_exclusions=(),
            source_evidence=source_evidence,
            diagnostics=diagnostics,
            rocq_backend=None,
            generated_rocq=None,
            kernel_artifact=None,
            shadow_status="not-run",
            claim_kind=ProofClaimKind.NOT_APPLICABLE,
            predicate_semantics=predicate_semantics_tuple,
            goal_directed_proof=goal,
            extraction_adapter_id=None,
        )

    template = template_by_id(result.selected_template)
    failure_binding = None
    positive_binding = None
    fact_provenance = ()
    fact_provenance_digest = None
    fact_provenance_status = "not-run"
    try:
        if automatic_adapter is not None:
            if automatic_contract is not None:
                extracted_contract_candidates = requirements_for_automatic_adapter(
                    rule,
                    automatic_contract,
                    c_helper_verification=c_helper_verification,
                )
            elif structural_contract is not None:
                extracted_contract_candidates = requirements_for(
                    template,
                    rule,
                    construction_evidence,
                    c_helper_verification=c_helper_verification,
                )
            else:
                raise ValueError("automatic adapter lacks semantic contract")
        else:
            extracted_contract_candidates = requirements_for(
                template,
                rule,
                construction_evidence,
                c_helper_verification=c_helper_verification,
            )
        requirements = select_contracts_by_semantic_schema(
            extracted_contract_candidates
        )
        goal = bind_semantic_contracts(goal, requirements)
        goal_errors = validate_goal(goal)
        if goal.status is not GoalSynthesisStatus.READY or goal_errors:
            raise ValueError(
                "goal-directed synthesis is not ready: "
                + "; ".join((*goal.diagnostics, *goal_errors))
            )
        if goal.claim_kind is not template.claim_kind:
            raise ValueError(
                "extraction adapter claim differs from effect-derived claim"
            )
        goal_obligations = tuple(item.kind for item in goal.obligations)
        profile_exclusions = tuple(
            dict.fromkeys(
                exclusion
                for requirement in requirements
                for exclusion in requirement.exclusions
            )
        )
        if source_root is not None:
            fact_provenance = build_fact_provenance(
                rule,
                nsir,
                contracts=requirements,
                source_evidence=source_evidence,
                source_root=source_root,
                predicate_semantics=predicate_semantics_tuple,
            )
            fact_provenance_digest = fact_provenance_sha256(fact_provenance)
            validate_fact_provenance(
                fact_provenance,
                expected_sha256=fact_provenance_digest,
                source_root=source_root,
            )
        if template.claim_kind is ProofClaimKind.REFINEMENT_REFUTATION:
            if construction_evidence is None:
                raise ValueError("refutation template lacks construction evidence")
            failure_binding = build_failure_witness_binding(
                rule,
                construction_evidence,
                template_id=template.template_id,
                template_bindings=result.bindings,
                nsir_fingerprint=result.fingerprint,
                source_evidence=source_evidence,
                fact_provenance=fact_provenance,
                fact_provenance_sha256=fact_provenance_digest or "",
                predicate_semantics=predicate_semantics_tuple,
            )
        else:
            positive_binding = build_positive_proof_binding(
                rule,
                nsir,
                template_id=template.template_id,
                template_bindings=result.bindings,
                obligations=goal_obligations,
                contracts=requirements,
                profile_exclusions=profile_exclusions,
                source_evidence=source_evidence,
                fact_provenance=fact_provenance,
                fact_provenance_sha256=fact_provenance_digest or "",
                predicate_semantics=predicate_semantics_tuple,
            )
        if source_root is not None:
            validate_live_fact_coverage(
                rule,
                nsir,
                contracts=requirements,
                source_evidence=source_evidence,
                facts=fact_provenance,
                positive_binding=positive_binding,
                failure_binding=failure_binding,
                predicate_semantics=predicate_semantics_tuple,
            )
            fact_provenance_status = "passed"
    except ValueError as error:
        return ProofPlan(
            schema_version=PROOF_PLAN_SCHEMA_VERSION,
            opcode=rule.name,
            opcode_number=rule.opcode,
            source_version=rule.source.cpython_version,
            source_commit=rule.source.commit,
            source_file=rule.source.file,
            source_line=rule.source.line,
            nsir_fingerprint=result.fingerprint,
            template_id=template.template_id,
            template_bindings=result.bindings,
            extraction_status=ExtractionStatus.OK,
            match_status=MatchStatus.UNIQUE,
            proof_status=ProofStatus.OPEN,
            trust_status=TrustStatus.CONTRACT_REQUIRED,
            obligations=goal_obligations,
            contracts=(),
            profile_exclusions=PROFILE_EXCLUSIONS,
            source_evidence=source_evidence,
            diagnostics=(str(error),),
            rocq_backend=(
                automatic_adapter.rocq_backend
                if automatic_adapter is not None
                else template.proof_backend
            ),
            generated_rocq=None,
            kernel_artifact=None,
            shadow_status="not-run",
            claim_kind=template.claim_kind,
            failure_state_predicate=(
                None if construction_evidence is None
                else construction_evidence.failure_state_predicate
            ),
            failure_generic_observation=(
                None if construction_evidence is None
                else construction_evidence.failure_generic_observation
            ),
            failure_specialized_observation=(
                None if construction_evidence is None
                else construction_evidence.failure_specialized_observation
            ),
            failure_witness_binding=failure_binding,
            failure_evidence_bundle_sha256=(
                None
                if failure_binding is None
                else failure_evidence_bundle_sha256(failure_binding)
            ),
            fact_provenance=fact_provenance,
            fact_provenance_sha256=fact_provenance_digest,
            fact_provenance_validation_status=fact_provenance_status,
            predicate_semantics=predicate_semantics_tuple,
            goal_directed_proof=goal,
            extraction_adapter_id=extraction_adapter_id,
            automatic_adapter=automatic_adapter,
        )

    return ProofPlan(
        schema_version=PROOF_PLAN_SCHEMA_VERSION,
        opcode=rule.name,
        opcode_number=rule.opcode,
        source_version=rule.source.cpython_version,
        source_commit=rule.source.commit,
        source_file=rule.source.file,
        source_line=rule.source.line,
        nsir_fingerprint=result.fingerprint,
        template_id=template.template_id,
        template_bindings=result.bindings,
        extraction_status=ExtractionStatus.OK,
        match_status=MatchStatus.UNIQUE,
        proof_status=ProofStatus.OPEN,
        trust_status=TrustStatus.CONTRACTS_USED,
        obligations=goal_obligations,
        contracts=requirements,
        profile_exclusions=profile_exclusions,
        source_evidence=source_evidence,
        diagnostics=("Rocq kernel check pending",),
        rocq_backend=(
            automatic_adapter.rocq_backend
            if automatic_adapter is not None
            else template.proof_backend
        ),
        generated_rocq=generated_rocq,
        kernel_artifact=kernel_artifact,
        shadow_status="pending",
        generated_rocq_sha256=generated_rocq_sha256,
        claim_kind=template.claim_kind,
        failure_state_predicate=(
            None if construction_evidence is None
            else construction_evidence.failure_state_predicate
        ),
        failure_generic_observation=(
            None if construction_evidence is None
            else construction_evidence.failure_generic_observation
        ),
        failure_specialized_observation=(
            None if construction_evidence is None
            else construction_evidence.failure_specialized_observation
        ),
        failure_witness_binding=failure_binding,
        failure_evidence_bundle_sha256=(
            None
            if failure_binding is None
            else failure_evidence_bundle_sha256(failure_binding)
        ),
        positive_proof_binding=positive_binding,
        positive_evidence_bundle_sha256=(
            None
            if positive_binding is None
            else positive_evidence_bundle_sha256(positive_binding)
        ),
        fact_provenance=fact_provenance,
        fact_provenance_sha256=fact_provenance_digest,
        fact_provenance_validation_status=fact_provenance_status,
        predicate_semantics=predicate_semantics_tuple,
        goal_directed_proof=goal,
        extraction_adapter_id=extraction_adapter_id,
        automatic_adapter=automatic_adapter,
    )


def mark_kernel_proved(
    plan: ProofPlan,
    *,
    kernel_artifact_sha256: str,
    kernel_checker: str,
) -> ProofPlan:
    if (
        plan.extraction_status is not ExtractionStatus.OK
        or plan.match_status is not MatchStatus.UNIQUE
        or plan.claim_kind is not ProofClaimKind.REFINEMENT
        or plan.trust_status is TrustStatus.CONTRACT_REQUIRED
        or plan.generated_rocq is None
        or plan.kernel_artifact is None
        or plan.generated_rocq_sha256 is None
        or not kernel_artifact_sha256
        or not kernel_checker
        or plan.positive_proof_binding is None
        or plan.positive_binding_validation_status != "passed"
        or not plan.positive_evidence_bundle_sha256
        or not plan.positive_theorem_statement_sha256
        or not plan.positive_refinement_theorem
        or not plan.fact_provenance
        or not plan.fact_provenance_sha256
        or plan.fact_provenance_validation_status != "passed"
        or plan.kernel_binding_validation_status != "passed"
        or not plan.generated_kernel_artifact
        or not plan.generated_kernel_artifact_sha256
        or not plan.kernel_dependency_path
        or not plan.kernel_dependency_path_sha256
        or not plan.goal_kernel_dependency_path
        or not plan.goal_kernel_dependency_path_sha256
        or plan.goal_directed_proof is None
        or plan.goal_directed_proof.status is not GoalSynthesisStatus.READY
        or validate_goal(plan.goal_directed_proof)
    ):
        raise ValueError(f"cannot mark incomplete proof plan proved: {plan.opcode}")
    validate_plan_fact_coverage(plan)
    return replace(
        plan,
        proof_status=ProofStatus.PROVED,
        diagnostics=("generated theorem accepted by the Rocq kernel",),
        kernel_artifact_sha256=kernel_artifact_sha256,
        kernel_check_status="passed",
        kernel_checker=kernel_checker,
    )


def mark_kernel_failure_region(
    plan: ProofPlan,
    *,
    kernel_artifact_sha256: str,
    kernel_checker: str,
    negative_witness: str,
    negative_witness_sha256: str,
    negative_witness_theorem: str,
    bug_classification: bool = False,
) -> ProofPlan:
    if (
        plan.extraction_status is not ExtractionStatus.OK
        or plan.match_status is not MatchStatus.UNIQUE
        or plan.claim_kind is not ProofClaimKind.REFINEMENT_REFUTATION
        or plan.trust_status is TrustStatus.CONTRACT_REQUIRED
        or plan.generated_rocq is None
        or plan.kernel_artifact is None
        or plan.generated_rocq_sha256 is None
        or not kernel_artifact_sha256
        or not kernel_checker
        or not negative_witness
        or not negative_witness_sha256
        or not negative_witness_theorem
        or bug_classification
        or plan.failure_witness_binding is None
        or plan.failure_binding_validation_status != "passed"
        or not plan.failure_evidence_bundle_sha256
        or not plan.failure_theorem_statement_sha256
        or not plan.failure_adapter_theorem
        or negative_witness_theorem != plan.failure_adapter_theorem
        or not plan.fact_provenance
        or not plan.fact_provenance_sha256
        or plan.fact_provenance_validation_status != "passed"
        or plan.kernel_binding_validation_status != "passed"
        or not plan.generated_kernel_artifact
        or not plan.generated_kernel_artifact_sha256
        or not plan.kernel_dependency_path
        or not plan.kernel_dependency_path_sha256
        or not plan.goal_kernel_dependency_path
        or not plan.goal_kernel_dependency_path_sha256
        or plan.goal_directed_proof is None
        or plan.goal_directed_proof.status is not GoalSynthesisStatus.READY
        or validate_goal(plan.goal_directed_proof)
    ):
        raise ValueError(
            f"cannot mark incomplete proof plan as a failure region: {plan.opcode}"
        )
    validate_plan_fact_coverage(plan)
    return replace(
        plan,
        proof_status=ProofStatus.FAILURE_REGION,
        diagnostics=("refinement refutation accepted by the Rocq kernel",),
        kernel_artifact_sha256=kernel_artifact_sha256,
        kernel_check_status="passed",
        kernel_checker=kernel_checker,
        negative_witness=negative_witness,
        negative_witness_sha256=negative_witness_sha256,
        negative_witness_theorem=negative_witness_theorem,
        bug_classification=False,
        runtime_reproduction_status=RuntimeReproductionStatus.NOT_ASSESSED,
        runtime_reproduction_artifact=None,
        runtime_reproduction_artifact_sha256=None,
        failure_model_boundary=FailureModelBoundary(
            schema_version=FAILURE_MODEL_BOUNDARY_SCHEMA_VERSION,
            model_id=FAILURE_MODEL_ID,
            observation_boundary_id=FAILURE_OBSERVATION_BOUNDARY_ID,
            profile_exclusions=plan.profile_exclusions,
        ),
    )
