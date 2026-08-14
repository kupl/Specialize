from __future__ import annotations

from dataclasses import replace
import unittest

from tools.cpython_specialize.templates.frozen_mode import (
    FROZEN_CLASSIFIER_ID,
    FrozenResult,
    classify_plan,
    classify_report,
    frozen_classification_errors,
    provisional_policy_errors,
    reject_provisional_plan,
    target_identity_errors,
)
from tools.cpython_specialize.templates.schema import (
    ContractPredicate,
    ContractRequirement,
    ExtractionStatus,
    MatchStatus,
    ProofClaimKind,
    ProofPlan,
    ProofStatus,
    TrustStatus,
)
from tools.cpython_specialize.templates.contract_identity import (
    semantic_contract_schema_id,
)


def _serialized_plan(**updates: object) -> dict[str, object]:
    plan: dict[str, object] = {
        "opcode": "SYNTHETIC",
        "source_file": "Python/bytecodes.c",
        "source_line": 1,
        "nsir_fingerprint": "fingerprint",
        "positive_proof_binding": {
            "source_rule_sha256": "source-rule-one",
        },
        "diagnostics": [],
        "extraction_status": "ok",
        "match_status": "unique",
        "proof_status": "proved",
        "kernel_check_status": "passed",
        "claim_kind": "refinement",
        "positive_binding_validation_status": "passed",
        "failure_binding_validation_status": "not-run",
        "kernel_binding_validation_status": "passed",
        "negative_witness": None,
    }
    plan.update(updates)
    return plan


def _provisional(contract: ContractRequirement) -> ProofPlan:
    return ProofPlan(
        schema_version=13,
        opcode="SYNTHETIC",
        opcode_number=1,
        source_version="3.test",
        source_commit="a" * 40,
        source_file="Python/bytecodes.c",
        source_line=1,
        nsir_fingerprint="fingerprint",
        template_id="template.allowed",
        template_bindings=(),
        extraction_status=ExtractionStatus.OK,
        match_status=MatchStatus.UNIQUE,
        proof_status=ProofStatus.OPEN,
        trust_status=TrustStatus.CONTRACTS_USED,
        obligations=("conditional-dispatch-refinement",),
        contracts=(contract,),
        profile_exclusions=(),
        source_evidence=(),
        diagnostics=("Rocq kernel check pending",),
        rocq_backend="backend.allowed",
        generated_rocq=None,
        kernel_artifact=None,
        shadow_status="pending",
        claim_kind=ProofClaimKind.REFINEMENT,
    )


class FrozenModeTests(unittest.TestCase):
    def test_four_way_classifier_is_fail_closed(self) -> None:
        self.assertEqual(classify_plan(_serialized_plan()), FrozenResult.PROVED)
        self.assertEqual(
            classify_plan(
                _serialized_plan(
                    proof_status="verification-failure-region",
                    claim_kind="refinement-refutation",
                    positive_binding_validation_status="not-run",
                    failure_binding_validation_status="passed",
                    negative_witness="witness.vo",
                )
            ),
            FrozenResult.REFUTED,
        )
        self.assertEqual(
            classify_plan(
                _serialized_plan(
                    proof_status="open-obligation", kernel_check_status="not-run"
                )
            ),
            FrozenResult.OPEN,
        )
        self.assertEqual(
            classify_plan(_serialized_plan(kernel_binding_validation_status="not-run")),
            FrozenResult.REJECTED,
        )

    def test_source_identity_overlap_overrides_a_proof(self) -> None:
        policy = {"development_source_rule_ids": ["source-rule-one"]}
        result = classify_report({"plans": [_serialized_plan()]}, policy)
        self.assertEqual(
            result["counts"],
            {"open": 0, "proved": 0, "refuted": 0, "rejected": 1},
        )
        self.assertTrue(result["entries"][0]["development_identity_overlap"])

    def test_classifier_record_is_recomputed(self) -> None:
        policy = {"development_source_rule_ids": []}
        report = {"plans": [_serialized_plan()]}
        recorded = classify_report(report, policy)
        self.assertEqual(
            frozen_classification_errors(recorded, report=report, policy=policy), ()
        )
        recorded["counts"]["proved"] = 0
        self.assertTrue(
            frozen_classification_errors(recorded, report=report, policy=policy)
        )

    def test_unseen_contract_schema_is_stopped_before_codegen(self) -> None:
        contract = ContractRequirement(
            contract_id="exact.variant.v1",
            source_contract="trusted:source",
            semantic_boundary="direct-uop",
            provenance="Python/bytecodes.c:1",
            exclusions=(),
            preconditions=(ContractPredicate("left", "domain", "exact-int"),),
            postconditions=(),
        )
        plan = _provisional(contract)
        allowed = {
            "template_ids": ["template.allowed"],
            "proof_backend_ids": ["backend.allowed"],
            "semantic_contract_schema_ids": [semantic_contract_schema_id(contract)],
        }
        self.assertEqual(provisional_policy_errors(plan, allowed), ())
        denied = dict(allowed)
        denied["semantic_contract_schema_ids"] = []
        reasons = provisional_policy_errors(plan, denied)
        rejected = reject_provisional_plan(plan, reasons)
        self.assertEqual(rejected.proof_status, ProofStatus.OPEN)
        self.assertEqual(rejected.trust_status, TrustStatus.CONTRACT_REQUIRED)
        self.assertEqual(rejected.contracts, ())
        self.assertTrue(rejected.diagnostics[-1].startswith("frozen-policy-rejected:"))

    def test_same_development_target_is_rejected(self) -> None:
        policy = {
            "development_source_version": "3.dev",
            "development_source_commit": "a" * 40,
        }
        self.assertTrue(
            target_identity_errors(
                policy, source_version="3.dev", source_commit="a" * 40
            )
        )
        self.assertEqual(
            target_identity_errors(
                policy, source_version="3.held", source_commit="b" * 40
            ),
            (),
        )


if __name__ == "__main__":
    unittest.main()
