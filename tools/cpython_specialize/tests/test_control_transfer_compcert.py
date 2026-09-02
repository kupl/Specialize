from __future__ import annotations

from dataclasses import replace
import json
import os
from pathlib import Path
import tempfile
import unittest

from tools.cpython_specialize.compcert_bridge import (
    CompCertBridgeError,
    CompCertToolchain,
    GuardSelectedControlTransferClightEvidence,
)
from tools.cpython_specialize.compcert_evidence_factory import (
    build_guard_selected_compcert_evidence,
    compile_compcert_specialization_artifact,
    compcert_capability,
)
from tools.cpython_specialize.control_flow_component_construction import (
    build_control_flow_construction_report,
)
from tools.cpython_specialize.control_transfer_compcert import (
    supports_guard_selected_control_transfer,
    validate_guard_selected_control_transfer_macro_binding,
)
from tools.cpython_specialize.extractor import (
    analyze_cpython,
    extract_from_session,
)
from tools.cpython_specialize.generic_path_ir import (
    extract_construction_guard_directed_generic_path,
)
from tools.cpython_specialize.installations import build_installation_report
from tools.cpython_specialize.templates import build_proof_plan, instantiate_rocq
from tools.cpython_specialize.templates.evidence import (
    control_transfer_construction_evidence,
)


PROJECT_ROOT = Path(__file__).resolve().parents[3]
CURRENT_CPYTHON = Path(os.environ.get(
    "CPYTHON_ROOT",
    PROJECT_ROOT.parent / "cpython-3.15.0b4",
))
HAS_COMPCERT = bool(
    os.environ.get("COMPCERT_CLIGHTGEN")
    and os.environ.get("COMPCERT_COQC")
)


class ControlTransferCompCertExtractionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        if not CURRENT_CPYTHON.is_dir():
            raise unittest.SkipTest("current CPython source tree is unavailable")
        cls.session = analyze_cpython(CURRENT_CPYTHON)
        cls.report = build_control_flow_construction_report(CURRENT_CPYTHON)

    @classmethod
    def _inputs(cls, name: str):
        rule = extract_from_session(cls.session, name)
        construction = control_transfer_construction_evidence(
            rule, cls.report
        )
        return rule, construction

    def test_only_supported_tier1_control_shapes_select_capability(self) -> None:
        rule, construction = self._inputs("JUMP_BACKWARD_NO_JIT")
        self.assertTrue(
            supports_guard_selected_control_transfer(rule, construction)
        )
        self.assertEqual(
            compcert_capability(rule, construction_evidence=construction),
            "guard-selected-control-transfer-observation",
        )
        jit_rule, jit_construction = self._inputs("JUMP_BACKWARD_JIT")
        self.assertFalse(
            supports_guard_selected_control_transfer(
                jit_rule, jit_construction
            )
        )
        resume_rule, resume_construction = self._inputs("RESUME_CHECK")
        self.assertTrue(
            supports_guard_selected_control_transfer(
                resume_rule, resume_construction
            )
        )
        self.assertEqual(
            compcert_capability(
                resume_rule,
                construction_evidence=resume_construction,
            ),
            "guard-selected-control-transfer-observation",
        )
        resume_jit, resume_jit_construction = self._inputs(
            "RESUME_CHECK_JIT"
        )
        self.assertFalse(
            supports_guard_selected_control_transfer(
                resume_jit, resume_jit_construction
            )
        )

    def test_selected_route_is_independent_and_source_bound(self) -> None:
        rule, construction = self._inputs("JUMP_BACKWARD_NO_JIT")
        path = extract_construction_guard_directed_generic_path(
            rule, CURRENT_CPYTHON, construction
        )
        self.assertTrue(path.resolved)
        self.assertEqual(path.semantic_operation, "backward-control-transfer")
        self.assertEqual(path.input_arity, 0)
        self.assertEqual(path.output_arity, 0)
        self.assertGreaterEqual(len(path.steps), 4)
        self.assertTrue(all(
            step.kind == "generic-specialized-relation"
            for step in path.steps
        ))
        resume_rule, resume_construction = self._inputs("RESUME_CHECK")
        resume_path = extract_construction_guard_directed_generic_path(
            resume_rule, CURRENT_CPYTHON, resume_construction
        )
        self.assertTrue(resume_path.resolved)
        self.assertEqual(
            resume_path.semantic_operation, "resume-maintenance-check"
        )
        self.assertEqual(len(resume_path.semantic_frontier), 2)
        self.assertGreaterEqual(len(resume_path.steps), 8)

    def test_shape_and_tier_mutations_fail_closed(self) -> None:
        rule, construction = self._inputs("JUMP_BACKWARD_NO_JIT")
        mutated_rule = replace(
            rule,
            fast_action=replace(
                rule.fast_action,
                body=rule.fast_action.body.replace("check_periodics", "changed"),
            ),
        )
        self.assertFalse(
            supports_guard_selected_control_transfer(
                mutated_rule, construction
            )
        )
        mutated_construction = replace(
            construction,
            variant_id="backward-periodic-jit",
        )
        self.assertFalse(
            supports_guard_selected_control_transfer(
                rule, mutated_construction
            )
        )
        resume_rule, resume_construction = self._inputs("RESUME_CHECK")
        mutated_resume = replace(
            resume_rule,
            fast_action=replace(
                resume_rule.fast_action,
                body=resume_rule.fast_action.body.replace(
                    "eval_breaker != version", "changed"
                ),
            ),
        )
        self.assertFalse(
            supports_guard_selected_control_transfer(
                mutated_resume, resume_construction
            )
        )


@unittest.skipUnless(HAS_COMPCERT, "CompCert toolchain is not configured")
class ControlTransferCompCertKernelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        if not CURRENT_CPYTHON.is_dir():
            raise unittest.SkipTest("current CPython source tree is unavailable")
        cls.session = analyze_cpython(CURRENT_CPYTHON)
        cls.report = build_control_flow_construction_report(CURRENT_CPYTHON)
        cls.installations = build_installation_report(CURRENT_CPYTHON)
        cls.toolchain = CompCertToolchain.discover(
            clightgen=Path(os.environ["COMPCERT_CLIGHTGEN"]),
            coqc=Path(os.environ["COMPCERT_COQC"]),
        )

    def test_tier1_backward_reaches_top_kernel_without_whole_contract(self) -> None:
        rule = extract_from_session(self.session, "JUMP_BACKWARD_NO_JIT")
        construction = control_transfer_construction_evidence(
            rule, self.report
        )
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            bundle = build_guard_selected_compcert_evidence(
                cpython_root=CURRENT_CPYTHON,
                project_root=PROJECT_ROOT,
                rule=rule,
                installation_report=self.installations,
                output_dir=output,
                toolchain=self.toolchain,
                construction_evidence=construction,
            )
            evidence = bundle.evidence
            self.assertIsInstance(
                evidence, GuardSelectedControlTransferClightEvidence
            )
            assert isinstance(
                evidence, GuardSelectedControlTransferClightEvidence
            )
            self.assertEqual(evidence.variant_id, "backward-periodic-tier1")
            self.assertEqual(evidence.macro_input_extent, (0, 0, 0))
            self.assertEqual(evidence.macro_output_extent, (0, 0, 0))
            self.assertEqual(len(evidence.retained_frontier_contracts), 1)

            plan = build_proof_plan(
                rule,
                construction_evidence=construction,
                source_root=CURRENT_CPYTHON,
                compcert_evidence=evidence,
                installation_report=self.installations,
                helper_contracts=(),
            )
            source_contracts = tuple(
                contract.source_contract for contract in plan.contracts
            )
            self.assertEqual(len(source_contracts), 2)
            self.assertEqual(sum(
                item.startswith(
                    "compcert-guard-selected-control-transfer:"
                )
                for item in source_contracts
            ), 1)
            self.assertEqual(sum(
                item.startswith("trusted-hybrid:")
                for item in source_contracts
            ), 1)
            self.assertFalse(any(
                item.startswith("trusted:macro:")
                for item in source_contracts
            ))

            generated = instantiate_rocq(
                rule,
                construction_evidence=construction,
                installation_report=self.installations,
                compcert_evidence=evidence,
                helper_contracts=(),
                generic_path_ir=bundle.generic_path,
            )
            self.assertIn(evidence.rocq_relational_theorem, generated)
            self.assertIn("Definition extracted_selected_generic", generated)
            self.assertNotIn("then extracted_specialized input", generated)
            compiled = compile_compcert_specialization_artifact(
                project_root=PROJECT_ROOT,
                output_dir=output,
                rule=rule,
                generated_source=generated,
                toolchain=self.toolchain,
                rule_evidence=bundle,
            )
            self.assertTrue(compiled.kernel_path.is_file())
            assert compiled.receipt_dependency_path is not None
            dependency = json.loads(
                compiled.receipt_dependency_path.read_text()
            )
            self.assertEqual(
                dependency["capability"],
                "guard-selected-control-transfer-observation",
            )
            self.assertEqual(len(dependency["receipt_paths"]), 1)

            mutated = replace(
                rule,
                fast_action=replace(
                    rule.fast_action,
                    body=rule.fast_action.body + " /* mutation */",
                ),
            )
            with self.assertRaises(CompCertBridgeError):
                validate_guard_selected_control_transfer_macro_binding(
                    mutated, evidence
                )

    def test_tier1_resume_reaches_top_kernel_without_whole_contract(self) -> None:
        rule = extract_from_session(self.session, "RESUME_CHECK")
        construction = control_transfer_construction_evidence(
            rule, self.report
        )
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            bundle = build_guard_selected_compcert_evidence(
                cpython_root=CURRENT_CPYTHON,
                project_root=PROJECT_ROOT,
                rule=rule,
                installation_report=self.installations,
                output_dir=output,
                toolchain=self.toolchain,
                construction_evidence=construction,
            )
            evidence = bundle.evidence
            self.assertIsInstance(
                evidence, GuardSelectedControlTransferClightEvidence
            )
            assert isinstance(
                evidence, GuardSelectedControlTransferClightEvidence
            )
            self.assertEqual(evidence.variant_id, "resume-maintenance-tier1")
            self.assertEqual(
                evidence.source_profile, "resume-maintenance-tier1"
            )
            self.assertEqual(evidence.macro_input_extent, (0, 0, 0))
            self.assertEqual(evidence.macro_output_extent, (0, 0, 0))
            self.assertEqual(len(evidence.retained_frontier_contracts), 2)

            plan = build_proof_plan(
                rule,
                construction_evidence=construction,
                source_root=CURRENT_CPYTHON,
                compcert_evidence=evidence,
                installation_report=self.installations,
                helper_contracts=(),
            )
            source_contracts = tuple(
                contract.source_contract for contract in plan.contracts
            )
            self.assertEqual(len(source_contracts), 3)
            self.assertEqual(sum(
                item.startswith(
                    "compcert-guard-selected-control-transfer:"
                )
                for item in source_contracts
            ), 1)
            self.assertEqual(sum(
                item.startswith("trusted-hybrid:")
                for item in source_contracts
            ), 2)
            self.assertFalse(any(
                item.startswith(("trusted:macro:", "trusted:uop:"))
                for item in source_contracts
            ))

            generated = instantiate_rocq(
                rule,
                construction_evidence=construction,
                installation_report=self.installations,
                compcert_evidence=evidence,
                helper_contracts=(),
                generic_path_ir=bundle.generic_path,
            )
            self.assertIn(evidence.rocq_relational_theorem, generated)
            self.assertIn("Definition extracted_selected_generic", generated)
            self.assertNotIn("then extracted_specialized input", generated)
            compiled = compile_compcert_specialization_artifact(
                project_root=PROJECT_ROOT,
                output_dir=output,
                rule=rule,
                generated_source=generated,
                toolchain=self.toolchain,
                rule_evidence=bundle,
            )
            self.assertTrue(compiled.kernel_path.is_file())
            assert compiled.receipt_dependency_path is not None
            dependency = json.loads(
                compiled.receipt_dependency_path.read_text()
            )
            self.assertEqual(
                dependency["capability"],
                "guard-selected-control-transfer-observation",
            )
            self.assertEqual(len(dependency["receipt_paths"]), 1)

            mutated = replace(
                rule,
                fast_action=replace(
                    rule.fast_action,
                    body=rule.fast_action.body + " /* mutation */",
                ),
            )
            with self.assertRaises(CompCertBridgeError):
                validate_guard_selected_control_transfer_macro_binding(
                    mutated, evidence
                )
