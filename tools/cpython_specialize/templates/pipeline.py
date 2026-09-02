from __future__ import annotations

from dataclasses import replace
from pathlib import Path
from typing import Iterable

from ..atomic_contract_catalog import AtomicContractCatalog
from ..compact_long_c_verification import CompactLongCVerificationReport
from ..compcert_bridge import (
    CompCertClightEvidence,
    ConsumingFloatBinaryClightEvidence,
    FloatBinaryClightEvidence,
    GuardSelectedOneArgCallClightEvidence,
    GuardSelectedLenCallClightEvidence,
    GuardSelectedCallPeriodicClightEvidence,
    GuardSelectedNonPythonCallClightEvidence,
    GuardSelectedIteratorClightEvidence,
    GuardSelectedFrameTransferClightEvidence,
    GuardSelectedCallVersionCacheClightEvidence,
    GuardSelectedIndexedSequenceClightEvidence,
    GuardSelectedLoadGlobalClightEvidence,
    GuardSelectedLoadAttrClightEvidence,
    GuardSelectedControlTransferClightEvidence,
    GuardSelectedStoreAttrClightEvidence,
    GuardSelectedStoreSubscrClightEvidence,
    GuardSelectedSequenceUnpackClightEvidence,
    GuardSelectedNormalizedBinaryClightEvidence,
    GuardSelectedOpaqueBinaryCallClightEvidence,
    GuardedUnaryClightEvidence,
    IntTruthClightEvidence,
    SingletonTruthClightEvidence,
    SharedLeafClightEvidence,
    UnicodeAddClightEvidence,
    UnicodeInplaceAddClightEvidence,
    bind_compcert_operation_to_rule,
    derive_compcert_helper_semantic_contract,
)
from ..binary_extend_compcert import BinaryExtendRelationalClightEvidence
from ..generic_path_ir import (
    GenericPathExtractionError,
    GenericPathIR,
    extract_always_true_guard_directed_generic_path,
    extract_construction_guard_directed_generic_path,
    extract_contains_guard_directed_generic_path,
    extract_comparison_guard_directed_generic_path,
    extract_guard_directed_generic_path,
    extract_truthiness_guard_directed_generic_path,
    extract_unpack_guard_directed_generic_path,
    extract_subscript_guard_directed_generic_path,
    extract_store_subscr_guard_directed_generic_path,
    extract_hybrid_getitem_guard_directed_generic_path,
    extract_load_global_guard_directed_generic_path,
    extract_load_attr_guard_directed_generic_path,
    extract_store_attr_guard_directed_generic_path,
    supports_guard_directed_generic_path,
)
from ..ir import SpecializationRule
from ..installations import (
    InstallationReport,
    predicate_semantic_bindings_for_target,
)
from ..predicate_semantics import rule_predicate_semantic_bindings
from .adapter_synthesis import (
    requirements_for_automatic_adapter,
)
from .contracts import (
    PROFILE_EXCLUSIONS,
    requirements_for,
    requirements_for_direct_contract,
    requirements_for_structural_blueprint,
)
from .evidence import (
    ComparisonEvidence,
    GenericOperationEvidence,
    ConstructionEvidence,
    TruthinessEvidence,
    UnpackSequenceEvidence,
    SubscriptEvidence,
)
from .normalize import normalize_rule
from .proof_effect_lowering import lower_proof_effect_ir
from .proof_synthesis import (
    bind_semantic_contracts,
    select_contracts_by_semantic_schema,
    synthesize_proof_goal,
    validate_goal,
)
from .registry import registered_extraction_adapters
from .typed_effect_grammar import parse_typed_effect_grammar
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
    ExtractionAdapterSpec,
    ExtractionAdapterRejection,
    TrustStatus,
    GoalSynthesisStatus,
)
from .contract_authority import is_source_derived_contract_authority
from .witness_validation import (
    build_failure_witness_binding,
    failure_evidence_bundle_sha256,
)


def _trust_status_for_requirements(requirements) -> TrustStatus:
    """Distinguish content-bound source evidence from reviewed contracts."""

    if all(
        is_source_derived_contract_authority(requirement.source_contract)
        for requirement in requirements
    ):
        return TrustStatus.SOURCE_DERIVED
    return TrustStatus.CONTRACTS_USED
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
from ..reviewed_atomic_catalog import DEFAULT_ATOMIC_CONTRACT_CATALOG


def extraction_adapter_by_id(adapter_id: str) -> ExtractionAdapterSpec:
    matches = tuple(
        adapter
        for adapter in registered_extraction_adapters()
        if adapter.adapter_id == adapter_id
    )
    if len(matches) != 1:
        raise ValueError(f"adapter id is not uniquely registered: {adapter_id}")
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
    compcert_evidence: CompCertClightEvidence | None = None,
    installation_report: InstallationReport | None = None,
    helper_contracts: Iterable[HelperSemanticContract] = (
        DEFAULT_HELPER_SEMANTIC_CONTRACTS
    ),
    atomic_contract_catalog: AtomicContractCatalog = (
        DEFAULT_ATOMIC_CONTRACT_CATALOG
    ),
) -> ProofPlan:
    generic_path_ir: GenericPathIR | None = None
    generic_path_error: str | None = None
    if source_root is not None:
        try:
            if (
                generic_evidence is not None
                and (
                    supports_guard_directed_generic_path(rule)
                    or isinstance(compcert_evidence, SharedLeafClightEvidence)
                )
            ):
                generic_path_ir = extract_guard_directed_generic_path(
                    rule,
                    source_root,
                    generic_evidence.switch_cases,
                )
                # The operation now comes from the selected generic C leaf.
                # The old selector-name catalog remains a shadow datum only.
                generic_evidence = replace(
                    generic_evidence,
                    operation=generic_path_ir.semantic_operation,
                )
            elif truth_evidence is not None:
                generic_path_ir = (
                    extract_truthiness_guard_directed_generic_path(
                        rule,
                        source_root,
                        truth_evidence,
                        defer_action_agreement_to_c=isinstance(
                            compcert_evidence,
                            (
                                IntTruthClightEvidence,
                                SingletonTruthClightEvidence,
                                GuardedUnaryClightEvidence,
                            ),
                        ),
                    )
                )
            elif unpack_evidence is not None:
                generic_path_ir = extract_unpack_guard_directed_generic_path(
                    rule,
                    source_root,
                    unpack_evidence,
                    defer_action_agreement_to_c=isinstance(
                        compcert_evidence,
                        GuardSelectedSequenceUnpackClightEvidence,
                    ),
                )
            elif comparison_evidence is not None:
                generic_path_ir = (
                    extract_comparison_guard_directed_generic_path(
                        rule,
                        source_root,
                        comparison_evidence,
                        defer_action_agreement_to_c=isinstance(
                            compcert_evidence,
                            GuardSelectedNormalizedBinaryClightEvidence,
                        ),
                    )
                )
            elif subscript_evidence is not None:
                generic_path_ir = extract_subscript_guard_directed_generic_path(
                    rule,
                    source_root,
                    subscript_evidence,
                    defer_action_agreement_to_c=isinstance(
                        compcert_evidence,
                        (
                            GuardSelectedOpaqueBinaryCallClightEvidence,
                            GuardSelectedIndexedSequenceClightEvidence,
                        ),
                    ),
                )
            elif (
                construction_evidence is not None
                and construction_evidence.evidence_kind
                == "to-bool-always-true-construction"
            ):
                generic_path_ir = (
                    extract_always_true_guard_directed_generic_path(
                        rule,
                        source_root,
                        construction_evidence,
                    )
                )
            elif (
                construction_evidence is not None
                and construction_evidence.evidence_kind
                == "cache-version-ordered-lookup"
                and isinstance(
                    compcert_evidence,
                    GuardSelectedLoadGlobalClightEvidence,
                )
            ):
                generic_path_ir = (
                    extract_load_global_guard_directed_generic_path(
                        rule,
                        source_root,
                        construction_evidence,
                    )
                )
            elif (
                construction_evidence is not None
                and construction_evidence.evidence_kind
                == "cache-version-frame-entry"
            ):
                generic_path_ir = (
                    extract_hybrid_getitem_guard_directed_generic_path(
                        rule,
                        source_root,
                        construction_evidence,
                    )
                )
            elif (
                construction_evidence is not None
                and construction_evidence.evidence_kind
                == "contains-op-construction"
            ):
                generic_path_ir = extract_contains_guard_directed_generic_path(
                    rule,
                    source_root,
                    construction_evidence,
                    defer_action_agreement_to_c=isinstance(
                        compcert_evidence,
                        GuardSelectedOpaqueBinaryCallClightEvidence,
                    ),
                )
            elif (
                construction_evidence is not None
                and construction_evidence.evidence_kind
                == "store-subscr-construction"
                and construction_evidence.variant_id in {
                    "native-dict-store-slot-mutation",
                    "exact-list-compact-index-mutation",
                }
            ):
                generic_path_ir = (
                    extract_store_subscr_guard_directed_generic_path(
                        rule,
                        source_root,
                        construction_evidence,
                        defer_action_agreement_to_c=isinstance(
                            compcert_evidence,
                            GuardSelectedStoreSubscrClightEvidence,
                        ),
                    )
                )
            elif (
                construction_evidence is not None
                and construction_evidence.evidence_kind
                == "cache-version-store-mutation-routing"
                and isinstance(
                    compcert_evidence,
                    GuardSelectedStoreAttrClightEvidence,
                )
            ):
                generic_path_ir = (
                    extract_store_attr_guard_directed_generic_path(
                        rule,
                        source_root,
                        construction_evidence,
                    )
                )
            elif (
                construction_evidence is not None
                and rule.family == "LOAD_ATTR"
                and construction_evidence.evidence_kind.startswith(
                    "cache-version-"
                )
            ):
                generic_path_ir = (
                    extract_load_attr_guard_directed_generic_path(
                        rule,
                        source_root,
                        construction_evidence,
                    )
                )
            elif (
                construction_evidence is not None
                and construction_evidence.guard_directed_source is not None
            ):
                generic_path_ir = (
                    extract_construction_guard_directed_generic_path(
                        rule,
                        source_root,
                        construction_evidence,
                    )
                )
        except GenericPathExtractionError as error:
            generic_path_error = str(error)
    if (
        compcert_evidence is not None
        and generic_path_ir is not None
        and not isinstance(
            compcert_evidence, BinaryExtendRelationalClightEvidence
        )
    ):
        try:
            rule = bind_compcert_operation_to_rule(rule, compcert_evidence)
        except ValueError as error:
            generic_path_error = str(error)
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
        + (() if generic_path_ir is None else generic_path_ir.provenance)
        + (
            ()
            if compcert_evidence is None
            else compcert_evidence.source_provenance
        )
    )
    proof_effect_ir = lower_proof_effect_ir(nsir, generic_path_ir)
    goal = synthesize_proof_goal(proof_effect_ir)
    goal_errors = validate_goal(goal)
    goal_obligations = tuple(item.kind for item in goal.obligations)
    if generic_path_error is not None:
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
            extraction_status=ExtractionStatus.FAILURE,
            match_status=MatchStatus.NOT_RUN,
            proof_status=ProofStatus.NOT_RUN,
            trust_status=TrustStatus.NOT_APPLICABLE,
            obligations=goal_obligations,
            contracts=(),
            profile_exclusions=(),
            source_evidence=source_evidence,
            diagnostics=(
                "guard-directed generic path extraction failed: "
                + generic_path_error,
            ),
            rocq_backend=None,
            generated_rocq=None,
            kernel_artifact=None,
            shadow_status="not-run",
            claim_kind=ProofClaimKind.NOT_APPLICABLE,
            predicate_semantics=predicate_semantics_tuple,
            goal_directed_proof=goal,
            extraction_adapter_id=None,
            generic_path_ir=generic_path_ir,
        )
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
            generic_path_ir=generic_path_ir,
        )
    effective_helper_contracts = tuple(helper_contracts)
    if (
        compcert_evidence is not None
        and not isinstance(
            compcert_evidence,
            (
                FloatBinaryClightEvidence,
                ConsumingFloatBinaryClightEvidence,
                UnicodeAddClightEvidence,
                UnicodeInplaceAddClightEvidence,
                IntTruthClightEvidence,
                SingletonTruthClightEvidence,
                GuardedUnaryClightEvidence,
                GuardSelectedOneArgCallClightEvidence,
                GuardSelectedLenCallClightEvidence,
                GuardSelectedCallPeriodicClightEvidence,
                GuardSelectedNonPythonCallClightEvidence,
                GuardSelectedIteratorClightEvidence,
                GuardSelectedFrameTransferClightEvidence,
                GuardSelectedCallVersionCacheClightEvidence,
                GuardSelectedIndexedSequenceClightEvidence,
                GuardSelectedLoadGlobalClightEvidence,
                GuardSelectedLoadAttrClightEvidence,
                GuardSelectedControlTransferClightEvidence,
                GuardSelectedStoreAttrClightEvidence,
                GuardSelectedStoreSubscrClightEvidence,
                GuardSelectedSequenceUnpackClightEvidence,
                GuardSelectedNormalizedBinaryClightEvidence,
                GuardSelectedOpaqueBinaryCallClightEvidence,
                BinaryExtendRelationalClightEvidence,
            ),
        )
    ):
        if generic_path_ir is None:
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
                extraction_status=ExtractionStatus.FAILURE,
                match_status=MatchStatus.NOT_RUN,
                proof_status=ProofStatus.NOT_RUN,
                trust_status=TrustStatus.NOT_APPLICABLE,
                obligations=goal_obligations,
                contracts=(),
                profile_exclusions=(),
                source_evidence=source_evidence,
                diagnostics=(
                    "CompCert helper evidence requires a guard-directed "
                    "generic path",
                ),
                rocq_backend=None,
                generated_rocq=None,
                kernel_artifact=None,
                shadow_status="not-run",
                claim_kind=ProofClaimKind.NOT_APPLICABLE,
                predicate_semantics=predicate_semantics_tuple,
                goal_directed_proof=goal,
                extraction_adapter_id=None,
                generic_path_ir=generic_path_ir,
            )
        try:
            derived_contract = derive_compcert_helper_semantic_contract(
                rule, generic_path_ir, compcert_evidence
            )
        except ValueError as error:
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
                extraction_status=ExtractionStatus.FAILURE,
                match_status=MatchStatus.NOT_RUN,
                proof_status=ProofStatus.NOT_RUN,
                trust_status=TrustStatus.NOT_APPLICABLE,
                obligations=goal_obligations,
                contracts=(),
                profile_exclusions=(),
                source_evidence=source_evidence,
                diagnostics=(str(error),),
                rocq_backend=None,
                generated_rocq=None,
                kernel_artifact=None,
                shadow_status="not-run",
                claim_kind=ProofClaimKind.NOT_APPLICABLE,
                predicate_semantics=predicate_semantics_tuple,
                goal_directed_proof=goal,
                extraction_adapter_id=None,
                generic_path_ir=generic_path_ir,
            )
        effective_helper_contracts = (
            derived_contract,
            *(
                contract
                for contract in effective_helper_contracts
                if not (
                    contract.source_helper == derived_contract.source_helper
                    and contract.operation == derived_contract.operation
                )
            ),
        )
    grammar = parse_typed_effect_grammar(
        rule,
        nsir,
        proof_effect_ir,
        helper_contracts=effective_helper_contracts,
        atomic_catalog=atomic_contract_catalog,
    )
    automatic_adapter = grammar.adapter
    automatic_contract = (
        grammar.contract if grammar.adapter_kind == "helper-contract" else None
    )
    structural_contract = (
        grammar.contract if grammar.adapter_kind == "structural" else None
    )
    direct_contract = (
        grammar.contract if grammar.adapter_kind == "direct" else None
    )
    if grammar.status == "ready":
        assert automatic_adapter is not None
        assert grammar.contract is not None
        assert grammar.renderer_id is not None
        result = MatchResult(
            status=MatchStatus.UNIQUE,
            fingerprint=nsir.fingerprint(),
            selected_template=grammar.renderer_id,
            bindings=grammar.bindings,
            candidates=(),
            rejections=(),
        )
        extraction_adapter_id = automatic_adapter.adapter_schema_id
    else:
        grammar_id = grammar.production_id or "typed-effect-grammar"
        result = MatchResult(
            status=MatchStatus.UNSUPPORTED,
            fingerprint=nsir.fingerprint(),
            selected_template=None,
            bindings=(),
            candidates=(),
            rejections=tuple(
                ExtractionAdapterRejection(grammar_id, diagnostic)
                for diagnostic in grammar.diagnostics
            ),
        )
        extraction_adapter_id = None
    diagnostics = tuple(
        f"{rejection.adapter_id}: {rejection.reason}"
        for rejection in result.rejections
    ) + goal.diagnostics + goal_errors
    if result.status is not MatchStatus.UNIQUE or result.selected_adapter_id is None:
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
            generic_path_ir=generic_path_ir,
        )

    adapter = extraction_adapter_by_id(result.selected_adapter_id)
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
                    compcert_evidence=compcert_evidence,
                )
            elif structural_contract is not None:
                extracted_contract_candidates = (
                    requirements_for_structural_blueprint(
                        adapter,
                        rule,
                        structural_contract,
                        construction_evidence,
                        c_helper_verification=c_helper_verification,
                        compcert_evidence=compcert_evidence,
                    )
                )
            elif direct_contract is not None:
                extracted_contract_candidates = requirements_for_direct_contract(
                    rule,
                    direct_contract,
                    compcert_evidence=compcert_evidence,
                )
            else:
                raise ValueError("automatic adapter lacks semantic contract")
        else:
            extracted_contract_candidates = requirements_for(
                adapter,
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
        if goal.claim_kind is not adapter.claim_kind:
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
        if adapter.claim_kind is ProofClaimKind.REFINEMENT_REFUTATION:
            if construction_evidence is None:
                raise ValueError("refutation adapter lacks construction evidence")
            failure_binding = build_failure_witness_binding(
                rule,
                construction_evidence,
                template_id=adapter.adapter_id,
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
                template_id=adapter.adapter_id,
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
            template_id=adapter.adapter_id,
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
                else adapter.rocq_renderer
            ),
            generated_rocq=None,
            kernel_artifact=None,
            shadow_status="not-run",
            claim_kind=adapter.claim_kind,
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
            generic_path_ir=generic_path_ir,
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
        template_id=adapter.adapter_id,
        template_bindings=result.bindings,
        extraction_status=ExtractionStatus.OK,
        match_status=MatchStatus.UNIQUE,
        proof_status=ProofStatus.OPEN,
        trust_status=_trust_status_for_requirements(requirements),
        obligations=goal_obligations,
        contracts=requirements,
        profile_exclusions=profile_exclusions,
        source_evidence=source_evidence,
        diagnostics=("Rocq kernel check pending",),
        rocq_backend=(
            automatic_adapter.rocq_backend
            if automatic_adapter is not None
            else adapter.rocq_renderer
        ),
        generated_rocq=generated_rocq,
        kernel_artifact=kernel_artifact,
        shadow_status="pending",
        generated_rocq_sha256=generated_rocq_sha256,
        claim_kind=adapter.claim_kind,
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
        generic_path_ir=generic_path_ir,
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
