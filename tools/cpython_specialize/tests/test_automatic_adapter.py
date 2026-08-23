from __future__ import annotations

import os
import subprocess
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

from tools.cpython_specialize.extractor import analyze_cpython, extract_from_session
from tools.cpython_specialize.installations import build_installation_report
from tools.cpython_specialize.legacy_rocq_codegen import CodegenError
from tools.cpython_specialize.templates import (
    DEFAULT_HELPER_SEMANTIC_CONTRACTS,
    MatchStatus,
    ProofStatus,
    TrustStatus,
    build_proof_plan,
    generic_operation_evidence,
    instantiate_rocq,
    match_rule,
)


class AutomaticAdapterTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        repository = Path(__file__).resolve().parents[3]
        default = repository.parent / "cpython-3.15.0b4"
        cls.repository = repository
        cls.cpython_root = Path(os.environ.get("CPYTHON_ROOT", default))
        if not cls.cpython_root.is_dir():
            raise unittest.SkipTest(
                f"CPython checkout not found: {cls.cpython_root}"
            )
        cls.session = analyze_cpython(cls.cpython_root)
        cls.rule = extract_from_session(cls.session, "BINARY_OP_ADD_INT")
        installations = build_installation_report(cls.cpython_root)
        cls.installations = installations
        cls.evidence = generic_operation_evidence(cls.rule, installations)
        cls.base_contract = next(
            contract
            for contract in DEFAULT_HELPER_SEMANTIC_CONTRACTS
            if contract.source_helper == "_PyCompactLong_Add"
        )

    def _leafless_rule_and_contract(self):
        helper = "_ReviewedAlphaCompactAdd"
        contract = replace(
            self.base_contract,
            source_helper=helper,
            source_contract=f"trusted:{helper}",
            semantic_sha256="",
            binding_sha256="",
        ).with_identity()
        action = replace(
            self.rule.fast_action,
            helper=helper,
            trusted_contract=f"trusted:{helper}",
            body=self.rule.fast_action.body.replace(
                "_PyCompactLong_Add", helper
            ),
        )
        rule = replace(
            self.rule,
            name="LEAFLESS_BINARY_ADD",
            opcode=65530,
            family="LEAFLESS_BINARY",
            deopt=replace(self.rule.deopt, target="LEAFLESS_BINARY"),
            fast_action=action,
        )
        contracts = DEFAULT_HELPER_SEMANTIC_CONTRACTS + (contract,)
        return rule, contract, contracts

    def test_existing_helper_uses_effect_ir_adapter(self) -> None:
        plan = build_proof_plan(
            self.rule, generic_evidence=self.evidence
        )
        self.assertEqual(plan.match_status, MatchStatus.UNIQUE)
        self.assertEqual(
            plan.extraction_adapter_id,
            "effect-ir.semantic-atoms.v1",
        )
        self.assertIsNotNone(plan.automatic_adapter)
        assert plan.automatic_adapter is not None
        self.assertEqual(
            plan.automatic_adapter.semantic_profile_id,
            "python.exact-compact-int.add.v1",
        )
        generated = instantiate_rocq(self.rule, self.evidence)
        self.assertIn(
            "automatic-adapter-schema: effect-ir.semantic-atoms.v1",
            generated,
        )
        self.assertIn("CompactIntBinaryTemplate.Instance", generated)

    def test_source_root_uses_guard_directed_generic_path_not_hand_agreement(self) -> None:
        plan = build_proof_plan(
            self.rule,
            generic_evidence=self.evidence,
            source_root=self.cpython_root,
            installation_report=self.installations,
        )
        self.assertIsNotNone(plan.generic_path_ir)
        assert plan.generic_path_ir is not None
        self.assertEqual(plan.generic_path_ir.semantic_operation, "add")
        agreement = next(
            item
            for item in plan.goal_directed_proof.obligations
            if item.kind == "fast-generic-agreement"
        )
        self.assertIn(
            "source-derived-generic-path",
            agreement.required_capabilities,
        )
        generated = instantiate_rocq(
            self.rule,
            self.evidence,
            self.installations,
            generic_path_ir=plan.generic_path_ir,
        )
        self.assertIn(
            "GuardDirectedCompactIntBinaryTemplate.Instance",
            generated,
        )
        self.assertIn("extracted_source_generic_path_agreement", generated)
        self.assertNotIn("generic_add_exact_int_agrees", generated)

    def test_source_path_is_independent_of_legacy_generic_theorem(self) -> None:
        base_plan = build_proof_plan(
            self.rule,
            generic_evidence=self.evidence,
            source_root=self.cpython_root,
            installation_report=self.installations,
        )
        assert base_plan.generic_path_ir is not None
        legacy = self.base_contract.legacy_generic_rocq
        assert legacy is not None
        changed = replace(
            self.base_contract,
            legacy_generic_rocq=replace(
                legacy,
                generic_agreement_theorem="deliberately_unavailable_theorem",
            ),
        )
        self.assertEqual(
            changed.binding_sha256,
            self.base_contract.binding_sha256,
            "legacy generic data must not affect helper binding identity",
        )
        contracts = tuple(
            changed if item is self.base_contract else item
            for item in DEFAULT_HELPER_SEMANTIC_CONTRACTS
        )
        changed_plan = build_proof_plan(
            self.rule,
            generic_evidence=self.evidence,
            source_root=self.cpython_root,
            installation_report=self.installations,
            helper_contracts=contracts,
        )
        self.assertEqual(changed_plan.match_status, MatchStatus.UNIQUE)
        assert changed_plan.generic_path_ir is not None
        base_generated = instantiate_rocq(
            self.rule,
            self.evidence,
            self.installations,
            generic_path_ir=base_plan.generic_path_ir,
        )
        changed_generated = instantiate_rocq(
            self.rule,
            self.evidence,
            self.installations,
            helper_contracts=contracts,
            generic_path_ir=changed_plan.generic_path_ir,
        )
        self.assertEqual(changed_generated, base_generated)
        self.assertNotIn("deliberately_unavailable_theorem", changed_generated)

    def test_exact_float_uses_source_derived_generic_path(self) -> None:
        rule = extract_from_session(self.session, "BINARY_OP_ADD_FLOAT")
        evidence = generic_operation_evidence(rule, self.installations)
        plan = build_proof_plan(
            rule,
            generic_evidence=evidence,
            source_root=self.cpython_root,
            installation_report=self.installations,
        )
        self.assertEqual(plan.match_status, MatchStatus.UNIQUE)
        self.assertIsNotNone(plan.generic_path_ir)
        assert plan.generic_path_ir is not None
        self.assertEqual(plan.generic_path_ir.value_domain, "exact-float")
        generated = instantiate_rocq(
            rule,
            evidence,
            self.installations,
            generic_path_ir=plan.generic_path_ir,
        )
        self.assertIn("extracted_source_generic_path_agreement", generated)
        self.assertNotIn("generic_add_float_agrees", generated)

        rocq = self.repository / "_opam" / "bin" / "rocq"
        dependencies = (
            self.repository / "sequential/cpython_common/FloatBinaryTemplate.vo",
            self.repository / "sequential/cpython_float_binary/BinaryOpFloat.vo",
        )
        if not rocq.is_file() or not all(path.is_file() for path in dependencies):
            self.skipTest("local Rocq kernel dependencies are not built")
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "GuardDirectedFloat.v"
            source.write_text(generated)
            subprocess.run(
                [
                    str(rocq),
                    "compile",
                    "-Q", "CRIS/itreeS", "ITreeS",
                    "-Q", "CRIS/theories", "CRIS",
                    "-Q", "CRIS/library", "CRIS",
                    "-Q", "CRIS/extract", "CRIS",
                    "-Q", "sequential/cpython_add_int", "CRIS.cpython_add_int",
                    "-Q", "sequential/cpython_float_binary", "CRIS.cpython_float_binary",
                    "-Q", "sequential/cpython_common", "CRIS.cpython_common",
                    str(source),
                ],
                cwd=self.repository,
                check=True,
                capture_output=True,
                text=True,
                timeout=60,
            )

    def test_human_helper_contract_enables_leafless_kernel_proof(self) -> None:
        rule, _contract, contracts = self._leafless_rule_and_contract()
        self.assertEqual(
            match_rule(rule, self.evidence).status,
            MatchStatus.UNSUPPORTED,
        )
        plan = build_proof_plan(
            rule,
            generic_evidence=self.evidence,
            helper_contracts=contracts,
        )
        self.assertEqual(plan.match_status, MatchStatus.UNIQUE)
        self.assertEqual(
            plan.extraction_adapter_id,
            "effect-ir.semantic-atoms.v1",
        )
        self.assertEqual(plan.trust_status, TrustStatus.CONTRACTS_USED)
        generated = instantiate_rocq(
            rule,
            self.evidence,
            helper_contracts=contracts,
        )
        self.assertIn('Definition opcode_name : string := "LEAFLESS_BINARY_ADD".', generated)
        self.assertIn(
            'Definition family_name : string := "LEAFLESS_BINARY".',
            generated,
        )

        rocq = self.repository / "_opam" / "bin" / "rocq"
        dependencies = (
            self.repository
            / "sequential/cpython_common/PureBinaryTemplate.vo",
            self.repository
            / "sequential/cpython_add_int/BinaryOpAddInt.vo",
        )
        if not rocq.is_file() or not all(path.is_file() for path in dependencies):
            self.skipTest("local Rocq kernel dependencies are not built")
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "LeaflessAutomaticAdapter.v"
            source.write_text(generated)
            subprocess.run(
                [
                    str(rocq),
                    "compile",
                    "-Q", "CRIS/itreeS", "ITreeS",
                    "-Q", "CRIS/theories", "CRIS",
                    "-Q", "CRIS/library", "CRIS",
                    "-Q", "CRIS/extract", "CRIS",
                    "-Q", "sequential/cpython_add_int", "CRIS.cpython_add_int",
                    "-Q", "sequential/cpython_common", "CRIS.cpython_common",
                    str(source),
                ],
                cwd=self.repository,
                check=True,
                capture_output=True,
                text=True,
                timeout=60,
            )

    def test_missing_contract_and_effect_drift_fail_closed(self) -> None:
        missing = replace(
            self.rule,
            fast_action=replace(self.rule.fast_action, trusted_contract=""),
        )
        plan = build_proof_plan(missing, generic_evidence=self.evidence)
        self.assertEqual(plan.proof_status, ProofStatus.OPEN)
        self.assertEqual(plan.trust_status, TrustStatus.CONTRACT_REQUIRED)
        with self.assertRaises(CodegenError):
            instantiate_rocq(missing, self.evidence)

        drifted = replace(
            self.rule,
            parts=self.rule.parts[:-1],
        )
        plan = build_proof_plan(drifted, generic_evidence=self.evidence)
        self.assertEqual(plan.match_status, MatchStatus.UNSUPPORTED)
        self.assertTrue(
            any(
                "semantic atom" in item and "macro-effect/" in item
                for item in plan.diagnostics
            )
        )
        with self.assertRaisesRegex(CodegenError, "automatic adapter rejected"):
            instantiate_rocq(drifted, self.evidence)

    def test_contract_identity_drift_is_rejected(self) -> None:
        broken = replace(self.base_contract, semantic_sha256="0" * 64)
        contracts = tuple(
            broken if item is self.base_contract else item
            for item in DEFAULT_HELPER_SEMANTIC_CONTRACTS
        )
        plan = build_proof_plan(
            self.rule,
            generic_evidence=self.evidence,
            helper_contracts=contracts,
        )
        self.assertEqual(plan.match_status, MatchStatus.UNSUPPORTED)
        self.assertTrue(
            any("identity drift" in item for item in plan.diagnostics)
        )

    def test_helper_lookup_is_operation_qualified(self) -> None:
        alternate = replace(
            self.base_contract,
            semantic_id="python.exact-compact-int.synthetic-subtract.v1",
            operation="subtract",
            semantic_sha256="",
            binding_sha256="",
        ).with_identity()
        plan = build_proof_plan(
            self.rule,
            generic_evidence=self.evidence,
            helper_contracts=(self.base_contract, alternate),
        )
        self.assertEqual(plan.match_status, MatchStatus.UNIQUE)
        self.assertIsNotNone(plan.automatic_adapter)
        assert plan.automatic_adapter is not None
        self.assertEqual(plan.automatic_adapter.operation, "add")


if __name__ == "__main__":
    unittest.main()
