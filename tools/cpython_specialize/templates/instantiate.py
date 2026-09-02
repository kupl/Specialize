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
    UnicodeAddClightEvidence,
    UnicodeInplaceAddClightEvidence,
    bind_compcert_operation_to_rule,
    derive_compcert_helper_semantic_contract,
)
from ..binary_extend_compcert import BinaryExtendRelationalClightEvidence
from ..generic_path_ir import GenericPathIR
from ..ir import SpecializationRule
from ..installations import InstallationReport
from ..rocq_codegen import (
    CodegenError,
    generate_automatic_adapter_rocq,
    generate_direct_automatic_adapter_rocq,
    generate_structural_automatic_adapter_rocq,
)
from .adapter_synthesis import (
    requirements_for_automatic_adapter,
    synthesize_automatic_adapter,
)
from .contracts import (
    requirements_for_direct_contract,
    requirements_for_structural_blueprint,
)
from .direct_adapter_synthesis import synthesize_direct_adapter
from .structural_adapter_synthesis import synthesize_structural_adapter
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
from .pipeline import extraction_adapter_by_id
from .proof_synthesis import (
    bind_semantic_contracts,
    select_contracts_by_semantic_schema,
    synthesize_proof_goal,
    validate_goal,
)
from .schema import GoalSynthesisStatus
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
from ..reviewed_atomic_catalog import DEFAULT_ATOMIC_CONTRACT_CATALOG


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
    compcert_evidence: CompCertClightEvidence | None = None,
    helper_contracts: Iterable[HelperSemanticContract] = (
        DEFAULT_HELPER_SEMANTIC_CONTRACTS
    ),
    atomic_contract_catalog: AtomicContractCatalog = (
        DEFAULT_ATOMIC_CONTRACT_CATALOG
    ),
    generic_path_ir: GenericPathIR | None = None,
) -> str:
    if (
        compcert_evidence is not None
        and not isinstance(
            compcert_evidence, BinaryExtendRelationalClightEvidence
        )
    ):
        rule = bind_compcert_operation_to_rule(rule, compcert_evidence)
    if generic_path_ir is not None and generic_evidence is not None:
        generic_evidence = replace(
            generic_evidence,
            operation=generic_path_ir.semantic_operation,
        )
    nsir = normalize_rule(
        rule,
        generic_evidence,
        unpack_evidence,
        truth_evidence,
        comparison_evidence,
        subscript_evidence,
        construction_evidence,
    )
    proof_effect_ir = lower_proof_effect_ir(nsir, generic_path_ir)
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
            raise CodegenError(
                "CompCert helper evidence requires a guard-directed generic path"
            )
        derived_contract = derive_compcert_helper_semantic_contract(
            rule, generic_path_ir, compcert_evidence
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
    automatic = synthesize_automatic_adapter(
        rule,
        nsir,
        proof_effect_ir,
        helper_contracts=effective_helper_contracts,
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
                compcert_evidence=compcert_evidence,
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
            generic_path_ir=generic_path_ir,
            compcert_evidence=compcert_evidence,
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
        atomic_catalog=atomic_contract_catalog,
    )
    if structural.status == "rejected":
        raise CodegenError(
            f"automatic stateful adapter rejected {rule.name}: "
            + "; ".join(structural.diagnostics)
        )
    if structural.status == "ready":
        assert structural.adapter is not None
        assert structural.contract is not None
        adapter = extraction_adapter_by_id(
            structural.adapter.soundness_template_id
        )
        try:
            candidates = requirements_for_structural_blueprint(
                adapter,
                rule,
                structural.contract,
                construction_evidence,
                c_helper_verification=c_helper_verification,
                compcert_evidence=compcert_evidence,
            )
            contracts = select_contracts_by_semantic_schema(candidates)
            proof_goal = bind_semantic_contracts(proof_goal, contracts)
            goal_errors = validate_goal(proof_goal)
            if proof_goal.status is not GoalSynthesisStatus.READY or goal_errors:
                raise ValueError(
                    "semantic contract binding left unresolved obligations: "
                    + "; ".join((*proof_goal.diagnostics, *goal_errors))
                )
            if proof_goal.claim_kind is not adapter.claim_kind:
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
            generic_path_ir=generic_path_ir,
            compcert_evidence=compcert_evidence,
        )
        try:
            validate_generated_template_instantiation(
                structural.adapter.soundness_template_id,
                generated,
                project_root=Path(__file__).resolve().parents[3],
            )
        except TemplateSoundnessError as error:
            raise CodegenError(
                f"unresolved automatic stateful adapter soundness: {error}"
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

    direct = synthesize_direct_adapter(
        nsir,
        proof_effect_ir,
        atomic_catalog=atomic_contract_catalog,
    )
    if direct.status == "rejected":
        raise CodegenError(
            f"automatic direct adapter rejected {rule.name}: "
            + "; ".join(direct.diagnostics)
        )
    if direct.status == "ready":
        assert direct.adapter is not None
        assert direct.contract is not None
        adapter = extraction_adapter_by_id(
            direct.adapter.soundness_adapter_id
        )
        try:
            candidates = requirements_for_direct_contract(
                rule,
                direct.contract,
                compcert_evidence=compcert_evidence,
            )
            contracts = select_contracts_by_semantic_schema(candidates)
            proof_goal = bind_semantic_contracts(proof_goal, contracts)
            goal_errors = validate_goal(proof_goal)
            if proof_goal.status is not GoalSynthesisStatus.READY or goal_errors:
                raise ValueError(
                    "semantic contract binding left unresolved obligations: "
                    + "; ".join((*proof_goal.diagnostics, *goal_errors))
                )
            if proof_goal.claim_kind is not adapter.claim_kind:
                raise ValueError(
                    "direct adapter claim differs from effect-derived claim"
                )
        except ValueError as error:
            raise CodegenError(f"unresolved trusted contract: {error}") from error
        generated = generate_direct_automatic_adapter_rocq(
            rule,
            direct.adapter,
            direct.contract,
            installation_report,
            installation_provenance=installation_provenance,
            fact_provenance_sha256=fact_provenance_sha256,
            proof_goal=proof_goal,
            generic_path_ir=generic_path_ir,
            compcert_evidence=compcert_evidence,
        )
        try:
            validate_generated_template_instantiation(
                direct.adapter.soundness_adapter_id,
                generated,
                project_root=Path(__file__).resolve().parents[3],
            )
        except TemplateSoundnessError as error:
            raise CodegenError(
                f"unresolved automatic direct adapter soundness: {error}"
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

    raise CodegenError(
        f"no reviewed semantic-atom adapter applies to {rule.name}; "
        "legacy leaf matching is not a proof authority"
    )
