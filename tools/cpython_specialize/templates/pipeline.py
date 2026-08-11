from __future__ import annotations

from dataclasses import replace
from pathlib import Path

from ..compact_long_c_verification import CompactLongCVerificationReport
from ..ir import SpecializationRule
from .contracts import PROFILE_EXCLUSIONS, requirements_for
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
from .registry import registered_templates
from .schema import (
    ExtractionStatus,
    FAILURE_MODEL_BOUNDARY_SCHEMA_VERSION,
    FAILURE_MODEL_ID,
    FAILURE_OBSERVATION_BOUNDARY_ID,
    FailureModelBoundary,
    MatchStatus,
    ProofPlan,
    PROOF_PLAN_SCHEMA_VERSION,
    ProofClaimKind,
    ProofStatus,
    RuntimeReproductionStatus,
    TemplateSpec,
    TrustStatus,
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


CORE_OBLIGATIONS = (
    "guard-sufficiency",
    "guarded-contextual-refinement",
    "deopt-preservation",
    "conditional-dispatch-refinement",
)

FAILURE_REGION_OBLIGATIONS = (
    "guarded-contextual-refinement-refutation",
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
) -> ProofPlan:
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
    result = match_normalized_rule(nsir)
    diagnostics = tuple(
        f"{rejection.template_id}: {rejection.reason}"
        for rejection in result.rejections
    )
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
            obligations=(),
            contracts=(),
            profile_exclusions=(),
            source_evidence=source_evidence,
            diagnostics=diagnostics,
            rocq_backend=None,
            generated_rocq=None,
            kernel_artifact=None,
            shadow_status="not-run",
            claim_kind=ProofClaimKind.NOT_APPLICABLE,
        )

    template = template_by_id(result.selected_template)
    failure_binding = None
    positive_binding = None
    fact_provenance = ()
    fact_provenance_digest = None
    fact_provenance_status = "not-run"
    try:
        requirements = requirements_for(
            template,
            rule,
            construction_evidence,
            c_helper_verification=c_helper_verification,
        )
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
            )
        else:
            positive_binding = build_positive_proof_binding(
                rule,
                nsir,
                template_id=template.template_id,
                template_bindings=result.bindings,
                obligations=CORE_OBLIGATIONS,
                contracts=requirements,
                profile_exclusions=profile_exclusions,
                source_evidence=source_evidence,
                fact_provenance=fact_provenance,
                fact_provenance_sha256=fact_provenance_digest or "",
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
            obligations=(
                CORE_OBLIGATIONS
                if template.claim_kind is ProofClaimKind.REFINEMENT
                else FAILURE_REGION_OBLIGATIONS
            ),
            contracts=(),
            profile_exclusions=PROFILE_EXCLUSIONS,
            source_evidence=source_evidence,
            diagnostics=(str(error),),
            rocq_backend=template.proof_backend,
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
        obligations=(
            CORE_OBLIGATIONS
            if template.claim_kind is ProofClaimKind.REFINEMENT
            else FAILURE_REGION_OBLIGATIONS
        ),
        contracts=requirements,
        profile_exclusions=profile_exclusions,
        source_evidence=source_evidence,
        diagnostics=("Rocq kernel check pending",),
        rocq_backend=template.proof_backend,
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
