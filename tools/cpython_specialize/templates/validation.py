from __future__ import annotations

from collections import Counter
from pathlib import Path
from typing import Iterable, Mapping

from ..compact_long_c_verification import (
    CompactLongCVerificationError,
    CompactLongCVerificationReport,
    validate_compact_long_c_verification_identity,
)
from .discovery import DiscoveryInventory
from .manifest import RunManifest, selected_contracts_hash, sha256_file
from .tcb import TCBInventory, validate_tcb_inventory
from .template_soundness import (
    TemplateSoundnessError,
    validate_template_soundness_report,
)
from .schema import (
    ExtractionStatus,
    FAILURE_MODEL_BOUNDARY_SCHEMA_VERSION,
    FAILURE_MODEL_ID,
    FAILURE_OBSERVATION_BOUNDARY_ID,
    MatchStatus,
    PROOF_PLAN_SCHEMA_VERSION,
    ProofPlan,
    ProofClaimKind,
    ProofStatus,
    RuntimeReproductionStatus,
    TrustStatus,
)
from .contract_authority import is_source_derived_contract_authority
from .witness_validation import (
    FailureWitnessValidationError,
    validate_failure_binding_plan,
    validate_failure_witness_source,
)
from .proof_validation import (
    PositiveProofValidationError,
    validate_positive_binding_plan,
    validate_positive_proof_source,
)
from .kernel_binding import (
    KernelBindingError,
    validate_recorded_kernel_binding,
)
from .parameterized_artifacts import (
    ParameterizedArtifactError,
    artifact_identity_for_plan,
)
from .providers import EvidenceProviderStatus, provider_status_errors
from .fact_provenance import (
    FactProvenanceError,
    validate_fact_provenance_structure,
)
from .fact_coverage import FactCoverageError, validate_plan_fact_coverage
from .contract_lint import (
    ContractLintSeverity,
    contract_lint_summary,
    lint_selected_contracts,
)


REPORT_SCHEMA_VERSION = 12


class ReportValidationError(ValueError):
    pass


def _status_counts(
    plans: Iterable[ProofPlan], attribute: str
) -> dict[str, int]:
    values = Counter(str(getattr(plan, attribute)) for plan in plans)
    return dict(sorted(values.items()))


def _check_hashed_artifact(
    *,
    errors: list[str],
    opcode: str,
    label: str,
    root: Path,
    relative_path: str | None,
    expected_sha256: str | None,
) -> None:
    if relative_path is None and expected_sha256 is None:
        return
    if relative_path is None or expected_sha256 is None:
        errors.append(f"{opcode}: {label} path/hash must be recorded together")
        return
    path = root / relative_path
    if not path.is_file():
        errors.append(f"{opcode}: missing {label} artifact: {relative_path}")
        return
    actual = sha256_file(path)
    if actual != expected_sha256:
        errors.append(
            f"{opcode}: {label} hash mismatch: {actual} != {expected_sha256}"
        )


def validation_errors(
    plans: Iterable[ProofPlan],
    discovery: DiscoveryInventory,
    manifest: RunManifest,
    *,
    artifact_root: Path,
) -> tuple[str, ...]:
    plans = tuple(plans)
    errors: list[str] = []

    if manifest.run_id != manifest.expected_run_id():
        errors.append("run manifest id does not match its canonical payload")
    if manifest.selection_mode != discovery.selection_mode:
        errors.append("run manifest selection mode differs from discovery")
    if f"--{manifest.selection_mode}" not in manifest.command_profile:
        errors.append("run manifest command profile omits its selection mode")
    if manifest.kernel_check_requested != (
        "--kernel-check" in manifest.command_profile
    ):
        errors.append("run manifest command profile misstates kernel checking")
    if discovery.status == "ok":
        if not discovery.selection_complete:
            errors.append("source discovery/report accounting is incomplete")
        if manifest.source_version != discovery.source_version:
            errors.append("run manifest source version differs from discovery")
        if manifest.source_commit != discovery.source_commit:
            errors.append("run manifest source commit differs from discovery")
    if manifest.selected_contracts_sha256 != selected_contracts_hash(plans):
        errors.append("selected contract set differs from run manifest")

    for diagnostic in lint_selected_contracts(plans):
        if diagnostic.severity is ContractLintSeverity.ERROR:
            errors.append(
                f"contract-lint[{diagnostic.code.value}]: {diagnostic.message}"
            )

    if len({plan.opcode for plan in plans}) != len(plans):
        errors.append("report contains duplicate opcode identities")

    generated_owners: dict[str, str] = {}
    identity_owners: dict[str, str] = {}

    for plan in plans:
        prefix = f"{plan.opcode}:"
        if plan.schema_version != PROOF_PLAN_SCHEMA_VERSION:
            errors.append(
                f"{prefix} unsupported ProofPlan schema {plan.schema_version}"
            )
        provenance_fields_present = (
            bool(plan.fact_provenance)
            or plan.fact_provenance_sha256 is not None
        )
        if plan.fact_provenance_validation_status == "passed":
            if not plan.fact_provenance or not plan.fact_provenance_sha256:
                errors.append(
                    f"{prefix} passed fact provenance has no ledger/hash"
                )
            else:
                try:
                    validate_fact_provenance_structure(
                        plan.fact_provenance,
                        expected_sha256=plan.fact_provenance_sha256,
                    )
                except FactProvenanceError as error:
                    errors.append(
                        f"{prefix} fact provenance ledger is invalid: {error}"
                    )
                if plan.proof_status in (
                    ProofStatus.PROVED,
                    ProofStatus.FAILURE_REGION,
                ):
                    try:
                        validate_plan_fact_coverage(plan)
                    except FactCoverageError as error:
                        errors.append(
                            f"{prefix} proof fact coverage is invalid: {error}"
                        )
        elif provenance_fields_present:
            errors.append(
                f"{prefix} unvalidated fact provenance carries acceptance evidence"
            )
        if plan.generated_rocq is not None:
            if plan.artifact_identity is None:
                errors.append(f"{prefix} generated artifact has no rule identity")
            else:
                previous = identity_owners.get(plan.artifact_identity)
                if previous is not None and previous != plan.opcode:
                    errors.append(
                        f"{prefix} artifact identity is also owned by {previous}"
                    )
                identity_owners[plan.artifact_identity] = plan.opcode
                try:
                    expected_identity = artifact_identity_for_plan(plan)
                except ParameterizedArtifactError as error:
                    errors.append(f"{prefix} invalid artifact identity: {error}")
                else:
                    if plan.artifact_identity != expected_identity:
                        errors.append(
                            f"{prefix} artifact identity differs from source/NSIR"
                        )
            previous = generated_owners.get(plan.generated_rocq)
            if previous is not None and previous != plan.opcode:
                errors.append(
                    f"{prefix} generated artifact slot is also owned by {previous}"
                )
            generated_owners[plan.generated_rocq] = plan.opcode
        elif plan.artifact_identity is not None:
            errors.append(f"{prefix} artifact identity has no generated artifact")
        if plan.extraction_status is ExtractionStatus.OK:
            if plan.source_version != manifest.source_version:
                errors.append(f"{prefix} source version differs from manifest")
            if plan.source_commit != manifest.source_commit:
                errors.append(f"{prefix} source commit differs from manifest")
        elif (
            plan.match_status is not MatchStatus.NOT_RUN
            or plan.proof_status is not ProofStatus.NOT_RUN
            or plan.trust_status is not TrustStatus.NOT_APPLICABLE
        ):
            errors.append(f"{prefix} extraction failure did not stop later stages")

        if plan.match_status is not MatchStatus.UNIQUE:
            if plan.proof_status is not ProofStatus.NOT_RUN:
                errors.append(f"{prefix} non-unique match cannot carry a proof result")
            if plan.trust_status is not TrustStatus.NOT_APPLICABLE:
                errors.append(f"{prefix} non-unique match cannot carry a trust result")
            if plan.template_id is not None:
                errors.append(f"{prefix} non-unique match selected a template")
            if plan.claim_kind is not ProofClaimKind.NOT_APPLICABLE:
                errors.append(f"{prefix} non-unique match carries a proof claim")
        elif plan.template_id is None:
            errors.append(f"{prefix} unique match has no selected template")
        elif plan.claim_kind is ProofClaimKind.NOT_APPLICABLE:
            errors.append(f"{prefix} unique match has no proof claim")

        if plan.proof_status is ProofStatus.PROVED:
            if plan.claim_kind is not ProofClaimKind.REFINEMENT:
                errors.append(f"{prefix} positive proof has a refutation claim")
            if plan.extraction_status is not ExtractionStatus.OK:
                errors.append(f"{prefix} proved without successful extraction")
            if plan.match_status is not MatchStatus.UNIQUE:
                errors.append(f"{prefix} proved without a unique template")
            if plan.kernel_check_status != "passed":
                errors.append(f"{prefix} proved without a passed kernel check")
            if not plan.kernel_checker:
                errors.append(f"{prefix} proved without recording the kernel checker")
            if not manifest.kernel_check_requested:
                errors.append(f"{prefix} proved in a run that did not request kernel check")
            if plan.positive_binding_validation_status != "passed":
                errors.append(
                    f"{prefix} proved without an independently validated theorem binding"
                )
            if plan.kernel_binding_validation_status != "passed":
                errors.append(
                    f"{prefix} proved without a validated generated-module "
                    "kernel dependency"
                )
            if plan.fact_provenance_validation_status != "passed":
                errors.append(
                    f"{prefix} proved without source-validated fact provenance"
                )
            if not plan.positive_theorem_statement_sha256:
                errors.append(
                    f"{prefix} proved without a refinement theorem statement hash"
                )
            if not plan.positive_refinement_theorem:
                errors.append(
                    f"{prefix} proved without a refinement theorem identity"
                )
        elif (
            plan.proof_status is not ProofStatus.FAILURE_REGION
            and plan.kernel_check_status == "passed"
        ):
            errors.append(f"{prefix} passed kernel check is not reflected as a proof result")

        if plan.proof_status is ProofStatus.FAILURE_REGION:
            if plan.claim_kind is not ProofClaimKind.REFINEMENT_REFUTATION:
                errors.append(f"{prefix} failure region has no refutation claim")
            if plan.match_status is not MatchStatus.UNIQUE:
                errors.append(f"{prefix} failure region has no unique semantic model")
            if plan.kernel_check_status != "passed":
                errors.append(f"{prefix} failure region lacks a passed Rocq witness check")
            if plan.kernel_binding_validation_status != "passed":
                errors.append(
                    f"{prefix} failure region lacks a validated generated-module "
                    "kernel dependency"
                )
            if plan.fact_provenance_validation_status != "passed":
                errors.append(
                    f"{prefix} failure region lacks source-validated fact provenance"
                )
            _check_hashed_artifact(
                errors=errors,
                opcode=plan.opcode,
                label="negative witness",
                root=artifact_root,
                relative_path=plan.negative_witness,
                expected_sha256=plan.negative_witness_sha256,
            )
            if plan.negative_witness is None:
                errors.append(f"{prefix} failure region lacks a negative witness")
            if not plan.negative_witness_theorem:
                errors.append(f"{prefix} failure region lacks a witness theorem")
            elif plan.negative_witness_theorem != plan.failure_adapter_theorem:
                errors.append(
                    f"{prefix} negative witness theorem differs from validated adapter"
                )
            if not plan.failure_state_predicate:
                errors.append(f"{prefix} failure region lacks an input predicate")
            if not plan.failure_generic_observation:
                errors.append(f"{prefix} failure region lacks a generic observation")
            if not plan.failure_specialized_observation:
                errors.append(f"{prefix} failure region lacks a specialized observation")
            if plan.bug_classification is not False:
                errors.append(
                    f"{prefix} automatic failure region must not classify a CPython bug"
                )
            if plan.runtime_reproduction_status is None:
                errors.append(
                    f"{prefix} failure region lacks runtime reproduction status"
                )
            elif (
                plan.runtime_reproduction_status
                is RuntimeReproductionStatus.NOT_ASSESSED
            ):
                if (
                    plan.runtime_reproduction_artifact is not None
                    or plan.runtime_reproduction_artifact_sha256 is not None
                ):
                    errors.append(
                        f"{prefix} unassessed runtime reproduction carries an artifact"
                    )
            else:
                _check_hashed_artifact(
                    errors=errors,
                    opcode=plan.opcode,
                    label="runtime reproduction",
                    root=artifact_root,
                    relative_path=plan.runtime_reproduction_artifact,
                    expected_sha256=plan.runtime_reproduction_artifact_sha256,
                )
            boundary = plan.failure_model_boundary
            if boundary is None:
                errors.append(f"{prefix} failure region lacks a model boundary")
            else:
                if boundary.schema_version != FAILURE_MODEL_BOUNDARY_SCHEMA_VERSION:
                    errors.append(f"{prefix} failure model boundary schema changed")
                if boundary.model_id != FAILURE_MODEL_ID:
                    errors.append(f"{prefix} failure model boundary id changed")
                if (
                    boundary.observation_boundary_id
                    != FAILURE_OBSERVATION_BOUNDARY_ID
                ):
                    errors.append(
                        f"{prefix} failure observation boundary id changed"
                    )
                if boundary.profile_exclusions != plan.profile_exclusions:
                    errors.append(
                        f"{prefix} failure model profile exclusions differ from plan"
                    )
        elif (
            plan.negative_witness is not None
            or plan.negative_witness_sha256 is not None
            or plan.negative_witness_theorem is not None
            or plan.bug_classification is not None
            or plan.runtime_reproduction_status is not None
            or plan.runtime_reproduction_artifact is not None
            or plan.runtime_reproduction_artifact_sha256 is not None
            or plan.failure_model_boundary is not None
        ):
            errors.append(f"{prefix} negative witness is attached to a non-failure result")

        if plan.claim_kind is ProofClaimKind.REFINEMENT_REFUTATION:
            try:
                validate_failure_binding_plan(plan)
            except FailureWitnessValidationError as error:
                detail = (
                    " | diagnostics: " + "; ".join(plan.diagnostics)
                    if plan.diagnostics
                    else ""
                )
                errors.append(f"{prefix} {error}{detail}")
            if plan.generated_rocq is None:
                if plan.failure_binding_validation_status != "not-run":
                    errors.append(
                        f"{prefix} ungenerated failure adapter carries validation status"
                    )
                if (
                    plan.failure_theorem_statement_sha256 is not None
                    or plan.failure_adapter_theorem is not None
                ):
                    errors.append(
                        f"{prefix} ungenerated failure adapter carries theorem evidence"
                    )
            else:
                generated_path = artifact_root / plan.generated_rocq
                if generated_path.is_file():
                    try:
                        validated_adapter = validate_failure_witness_source(
                            plan, generated_path.read_text()
                        )
                    except (OSError, UnicodeError, FailureWitnessValidationError) as error:
                        errors.append(
                            f"{prefix} failure-witness source binding is invalid: {error}"
                        )
                    else:
                        if plan.failure_binding_validation_status != "passed":
                            errors.append(
                                f"{prefix} valid failure adapter lacks passed binding status"
                            )
                        if (
                            plan.failure_theorem_statement_sha256
                            != validated_adapter.theorem_statement_sha256
                        ):
                            errors.append(
                                f"{prefix} failure theorem statement hash mismatch"
                            )
                        if (
                            plan.failure_evidence_bundle_sha256
                            != validated_adapter.evidence_bundle_sha256
                        ):
                            errors.append(
                                f"{prefix} failure evidence bundle hash mismatch"
                            )
                        if (
                            plan.failure_adapter_theorem
                            != validated_adapter.adapter_theorem
                        ):
                            errors.append(
                                f"{prefix} failure adapter theorem identity mismatch"
                            )
        elif (
            plan.failure_witness_binding is not None
            or plan.failure_evidence_bundle_sha256 is not None
            or plan.failure_theorem_statement_sha256 is not None
            or plan.failure_binding_validation_status != "not-run"
            or plan.failure_adapter_theorem is not None
        ):
            errors.append(
                f"{prefix} failure-witness binding is attached to a positive claim"
            )
        if (
            plan.claim_kind is not ProofClaimKind.REFINEMENT_REFUTATION
            and any(
                item is not None
                for item in (
                    plan.failure_state_predicate,
                    plan.failure_generic_observation,
                    plan.failure_specialized_observation,
                )
            )
        ):
            errors.append(f"{prefix} failure observations are attached to a positive claim")

        if plan.claim_kind is ProofClaimKind.REFINEMENT:
            if plan.positive_proof_binding is None:
                if plan.generated_rocq is not None or plan.proof_status is ProofStatus.PROVED:
                    errors.append(
                        f"{prefix} generated positive proof lacks an evidence bundle"
                    )
                if (
                    plan.positive_evidence_bundle_sha256 is not None
                    or plan.positive_theorem_statement_sha256 is not None
                    or plan.positive_refinement_theorem is not None
                    or plan.positive_binding_validation_status != "not-run"
                ):
                    errors.append(
                        f"{prefix} positive proof evidence exists without a binding"
                    )
            else:
                try:
                    validate_positive_binding_plan(plan)
                except PositiveProofValidationError as error:
                    errors.append(f"{prefix} {error}")
                if plan.generated_rocq is None:
                    if plan.positive_binding_validation_status not in {
                        "not-run",
                        "failed",
                    }:
                        errors.append(
                            f"{prefix} ungenerated positive proof carries validation success"
                        )
                    if (
                        plan.positive_theorem_statement_sha256 is not None
                        or plan.positive_refinement_theorem is not None
                    ):
                        errors.append(
                            f"{prefix} ungenerated positive proof carries theorem evidence"
                        )
                else:
                    generated_path = artifact_root / plan.generated_rocq
                    if generated_path.is_file():
                        try:
                            validated_proof = validate_positive_proof_source(
                                plan, generated_path.read_text()
                            )
                        except (
                            OSError,
                            UnicodeError,
                            PositiveProofValidationError,
                        ) as error:
                            errors.append(
                                f"{prefix} positive proof source binding is invalid: {error}"
                            )
                        else:
                            if plan.positive_binding_validation_status != "passed":
                                errors.append(
                                    f"{prefix} valid positive proof lacks passed binding status"
                                )
                            if (
                                plan.positive_theorem_statement_sha256
                                != validated_proof.theorem_statement_sha256
                            ):
                                errors.append(
                                    f"{prefix} positive theorem statement hash mismatch"
                                )
                            if (
                                plan.positive_evidence_bundle_sha256
                                != validated_proof.evidence_bundle_sha256
                            ):
                                errors.append(
                                    f"{prefix} positive evidence bundle hash mismatch"
                                )
                            if (
                                plan.positive_refinement_theorem
                                != validated_proof.refinement_theorem
                            ):
                                errors.append(
                                    f"{prefix} positive refinement theorem identity mismatch"
                                )
        elif (
            plan.positive_proof_binding is not None
            or plan.positive_evidence_bundle_sha256 is not None
            or plan.positive_theorem_statement_sha256 is not None
            or plan.positive_binding_validation_status != "not-run"
            or plan.positive_refinement_theorem is not None
        ):
            errors.append(
                f"{prefix} positive proof binding is attached to a non-positive claim"
            )

        if plan.trust_status is TrustStatus.CONTRACTS_USED:
            if not plan.contracts:
                errors.append(f"{prefix} contracts-used has no approved contracts")
        elif plan.trust_status is TrustStatus.SOURCE_DERIVED:
            if any(
                not is_source_derived_contract_authority(
                    contract.source_contract
                )
                for contract in plan.contracts
            ):
                errors.append(
                    f"{prefix} source-derived proof contains a reviewed contract"
                )
        elif plan.trust_status is TrustStatus.CONTRACT_REQUIRED:
            if plan.proof_status is not ProofStatus.OPEN:
                errors.append(f"{prefix} missing contract is not an open obligation")
        elif plan.trust_status is TrustStatus.NOT_APPLICABLE:
            if plan.proof_status is not ProofStatus.NOT_RUN:
                errors.append(f"{prefix} not-applicable trust has a proof result")

        if plan.generated_rocq is not None and plan.generated_rocq_sha256 is None:
            errors.append(f"{prefix} generated Rocq artifact has no content hash")
        _check_hashed_artifact(
            errors=errors,
            opcode=plan.opcode,
            label="generated Rocq",
            root=artifact_root,
            relative_path=plan.generated_rocq,
            expected_sha256=plan.generated_rocq_sha256,
        )
        if plan.kernel_check_status == "passed":
            _check_hashed_artifact(
                errors=errors,
                opcode=plan.opcode,
                label="kernel",
                root=artifact_root,
                relative_path=plan.kernel_artifact,
                expected_sha256=plan.kernel_artifact_sha256,
            )
        elif plan.kernel_artifact_sha256 is not None or plan.kernel_checker is not None:
            errors.append(f"{prefix} unchecked kernel artifact carries acceptance evidence")

        kernel_binding_fields_present = (
            plan.generated_kernel_artifact is not None
            or plan.generated_kernel_artifact_sha256 is not None
            or bool(plan.kernel_dependency_path)
            or plan.kernel_dependency_path_sha256 is not None
            or bool(plan.goal_kernel_dependency_path)
            or plan.goal_kernel_dependency_path_sha256 is not None
        )
        if plan.kernel_binding_validation_status == "passed":
            _check_hashed_artifact(
                errors=errors,
                opcode=plan.opcode,
                label="generated kernel",
                root=artifact_root,
                relative_path=plan.generated_kernel_artifact,
                expected_sha256=plan.generated_kernel_artifact_sha256,
            )
            try:
                validate_recorded_kernel_binding(plan, artifact_root)
            except (OSError, UnicodeError, KernelBindingError) as error:
                errors.append(
                    f"{prefix} generated-module kernel binding is invalid: {error}"
                )
        elif kernel_binding_fields_present:
            errors.append(
                f"{prefix} unvalidated kernel dependency carries acceptance evidence"
            )

    return tuple(errors)


def validate_run(
    plans: Iterable[ProofPlan],
    discovery: DiscoveryInventory,
    manifest: RunManifest,
    *,
    artifact_root: Path,
) -> None:
    errors = validation_errors(
        plans,
        discovery,
        manifest,
        artifact_root=artifact_root,
    )
    if errors:
        raise ReportValidationError("\n".join(errors))


def validate_summary(
    report: Mapping[str, object],
    plans: Iterable[ProofPlan],
    discovery: DiscoveryInventory,
    manifest: RunManifest,
    tcb_inventory: TCBInventory,
    template_soundness: Mapping[str, object],
    provider_statuses: tuple[EvidenceProviderStatus, ...],
    c_helper_verification: CompactLongCVerificationReport | None,
    *,
    project_root: Path,
) -> None:
    plans = tuple(plans)
    expected: dict[str, object] = {
        "schema_version": REPORT_SCHEMA_VERSION,
        "run_manifest": manifest.to_dict(),
        "tcb_inventory": tcb_inventory.to_dict(),
        "template_soundness": dict(template_soundness),
        "evidence_providers": [
            status.to_dict() for status in provider_statuses
        ],
        "c_helper_verification": (
            None
            if c_helper_verification is None
            else c_helper_verification.to_dict()
        ),
        "discovery": discovery.to_dict(),
        "total": len(plans),
        "extraction_status": _status_counts(plans, "extraction_status"),
        "match_status": _status_counts(plans, "match_status"),
        "proof_status": _status_counts(plans, "proof_status"),
        "trust_status": _status_counts(plans, "trust_status"),
        "contract_lint": contract_lint_summary(plans),
        "false_acceptance_policy": "fail-closed",
        "plans": [plan.to_dict() for plan in plans],
    }
    tcb_errors = validate_tcb_inventory(tcb_inventory, manifest)
    if tcb_errors:
        raise ReportValidationError("\n".join(tcb_errors))
    try:
        validate_template_soundness_report(template_soundness, project_root)
    except TemplateSoundnessError as error:
        raise ReportValidationError(str(error)) from error
    provider_errors = provider_status_errors(provider_statuses)
    if provider_errors:
        raise ReportValidationError("\n".join(provider_errors))
    if c_helper_verification is not None:
        try:
            validate_compact_long_c_verification_identity(
                c_helper_verification
            )
        except CompactLongCVerificationError as error:
            raise ReportValidationError(str(error)) from error
    if dict(report) != expected:
        raise ReportValidationError(
            "report summary is inconsistent with validated proof plans"
        )
