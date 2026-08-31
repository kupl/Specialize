from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path

from tools.cpython_specialize.call_capability_construction import (
    build_python_frame_call_construction_report,
)
from tools.cpython_specialize.compcert_bridge import (
    CompCertToolchain,
    build_guard_selected_call_version_cache_clight_evidence,
)
from tools.cpython_specialize.compcert_evidence_factory import (
    compile_compcert_specialization_artifact,
)
from tools.cpython_specialize.extractor import (
    analyze_cpython,
    extract_from_session,
)
from tools.cpython_specialize.generic_path_ir import (
    extract_construction_guard_directed_generic_path,
)
from tools.cpython_specialize.installations import build_installation_report
from tools.cpython_specialize.source_effect_ir import SourceEffectIndex
from tools.cpython_specialize.templates.evidence import (
    call_frame_construction_evidence,
)
from tools.cpython_specialize.templates.instantiate import instantiate_rocq
from tools.cpython_specialize.templates.pipeline import build_proof_plan


class HeldoutImplicitExactCallCompCertTests(unittest.TestCase):
    """Kernel-check 3.14's implicit exact and general Python CALL routes."""

    @classmethod
    def setUpClass(cls) -> None:
        repository = Path(__file__).resolve().parents[3]
        default = repository.parent / "cpython-fresh-3.14-8ece4da"
        cls.cpython_root = Path(
            os.environ.get("CPYTHON_HELDOUT_ROOT", default)
        )
        if not cls.cpython_root.is_dir():
            raise unittest.SkipTest(
                f"held-out CPython checkout not found: {cls.cpython_root}"
            )
        if not (
            os.environ.get("COMPCERT_CLIGHTGEN")
            and os.environ.get("COMPCERT_COQC")
        ):
            raise unittest.SkipTest(
                "CompCert/Rocq integration toolchain is not configured"
            )
        cls.repository = repository
        cls.session = analyze_cpython(cls.cpython_root)
        cls.report = build_python_frame_call_construction_report(
            cls.cpython_root
        )
        cls.source_index = SourceEffectIndex.build_all(
            cls.cpython_root, cls.session.analyzer.lexer
        )
        cls.installations = build_installation_report(cls.cpython_root)
        cls.toolchain = CompCertToolchain.discover(
            clightgen=Path(os.environ["COMPCERT_CLIGHTGEN"]),
            coqc=Path(os.environ["COMPCERT_COQC"]),
        )

    def test_implicit_exact_routes_close_without_reviewed_contracts(
        self,
    ) -> None:
        expected = {
            "CALL_PY_EXACT_ARGS": "direct-exact-implicit-stack",
            "CALL_BOUND_METHOD_EXACT_ARGS": (
                "bound-exact-implicit-stack"
            ),
        }
        with tempfile.TemporaryDirectory() as temporary:
            output_root = Path(temporary)
            for name, variant in expected.items():
                with self.subTest(opcode=name):
                    rule = extract_from_session(self.session, name)
                    construction = call_frame_construction_evidence(
                        rule, self.report
                    )
                    generic_path = (
                        extract_construction_guard_directed_generic_path(
                            rule, self.cpython_root, construction
                        )
                    )
                    output = output_root / name
                    checked = (
                        build_guard_selected_call_version_cache_clight_evidence(
                            cpython_root=self.cpython_root,
                            project_root=self.repository,
                            rule=rule,
                            construction_report=self.report,
                            construction_evidence=construction,
                            generic_path=generic_path,
                            output_dir=output,
                            toolchain=self.toolchain,
                            source_index=self.source_index,
                        )
                    )
                    self.assertEqual(checked.variant_id, variant)
                    self.assertEqual(checked.frontier_contracts, ())
                    self.assertIsNotNone(checked.exact_frame_ir)
                    assert checked.exact_frame_ir is not None
                    self.assertEqual(
                        checked.exact_frame_ir.macro_stack_boundary,
                        "implicit-generated-stack-boundary",
                    )

                    plan = build_proof_plan(
                        rule,
                        construction_evidence=construction,
                        source_root=self.cpython_root,
                        compcert_evidence=checked,
                        installation_report=self.installations,
                        helper_contracts=(),
                    )
                    self.assertEqual(plan.match_status.value, "unique")
                    self.assertEqual(plan.trust_status.value, "source-derived")
                    self.assertEqual(len(plan.contracts), 2)
                    self.assertTrue(all(
                        contract.source_contract
                        == (
                            "compcert-guard-selected-call-exact-frame:"
                            + checked.evidence_id
                        )
                        for contract in plan.contracts
                    ))

                    generated = instantiate_rocq(
                        rule,
                        construction_evidence=construction,
                        installation_report=self.installations,
                        compcert_evidence=checked,
                        helper_contracts=(),
                        generic_path_ir=generic_path,
                    )
                    self.assertIn(
                        "cache_runtime_state : cache_reachable_state",
                        generated,
                    )
                    self.assertIn(
                        "(cache_initial_memory (cache_runtime_state s))",
                        generated,
                    )
                    self.assertNotIn(
                        "initial_memory : Memory.Mem.mem", generated
                    )
                    self.assertNotIn("installed_cache_history", generated)
                    self.assertNotIn("installed_frame_contract", generated)
                    self.assertNotIn("required_hybrid_contract", generated)
                    self.assertIn(
                        "Theorem relation_rule_local_ctx_refines",
                        generated,
                    )
                    artifact = compile_compcert_specialization_artifact(
                        project_root=self.repository,
                        output_dir=output,
                        rule=rule,
                        generated_source=generated,
                        toolchain=self.toolchain,
                    )
                    self.assertTrue(artifact.kernel_path.is_file())

    def test_implicit_general_routes_close_without_reviewed_contracts(
        self,
    ) -> None:
        expected = {
            "CALL_PY_GENERAL": "direct-general-implicit-stack",
            "CALL_BOUND_METHOD_GENERAL": (
                "bound-general-implicit-stack"
            ),
        }
        with tempfile.TemporaryDirectory() as temporary:
            output_root = Path(temporary)
            for name, variant in expected.items():
                with self.subTest(opcode=name):
                    rule = extract_from_session(self.session, name)
                    construction = call_frame_construction_evidence(
                        rule, self.report
                    )
                    generic_path = (
                        extract_construction_guard_directed_generic_path(
                            rule, self.cpython_root, construction
                        )
                    )
                    output = output_root / name
                    checked = (
                        build_guard_selected_call_version_cache_clight_evidence(
                            cpython_root=self.cpython_root,
                            project_root=self.repository,
                            rule=rule,
                            construction_report=self.report,
                            construction_evidence=construction,
                            generic_path=generic_path,
                            output_dir=output,
                            toolchain=self.toolchain,
                            source_index=self.source_index,
                        )
                    )
                    self.assertEqual(checked.variant_id, variant)
                    self.assertEqual(checked.frontier_contracts, ())
                    self.assertIsNotNone(checked.general_frame_ir)
                    assert checked.general_frame_ir is not None
                    self.assertEqual(
                        checked.general_frame_ir.macro_stack_boundary,
                        "implicit-generated-stack-boundary",
                    )
                    self.assertEqual(
                        checked.general_frame_ir.shared_provider_symbol,
                        "_PyEvalFramePushAndInit",
                    )

                    plan = build_proof_plan(
                        rule,
                        construction_evidence=construction,
                        source_root=self.cpython_root,
                        compcert_evidence=checked,
                        installation_report=self.installations,
                        helper_contracts=(),
                    )
                    self.assertEqual(plan.match_status.value, "unique")
                    self.assertEqual(plan.trust_status.value, "source-derived")
                    self.assertEqual(len(plan.contracts), 2)
                    self.assertTrue(all(
                        contract.source_contract
                        == (
                            "compcert-guard-selected-call-general-frame:"
                            + checked.evidence_id
                        )
                        for contract in plan.contracts
                    ))

                    generated = instantiate_rocq(
                        rule,
                        construction_evidence=construction,
                        installation_report=self.installations,
                        compcert_evidence=checked,
                        helper_contracts=(),
                        generic_path_ir=generic_path,
                    )
                    self.assertIn(
                        "cache_runtime_state : cache_reachable_state",
                        generated,
                    )
                    self.assertIn(
                        "(cache_initial_memory (cache_runtime_state s))",
                        generated,
                    )
                    self.assertNotIn(
                        "initial_memory : Memory.Mem.mem", generated
                    )
                    self.assertNotIn("installed_cache_history", generated)
                    self.assertNotIn("installed_frame_contract", generated)
                    self.assertNotIn("required_hybrid_contract", generated)
                    self.assertIn(
                        "Theorem relation_rule_local_ctx_refines",
                        generated,
                    )
                    artifact = compile_compcert_specialization_artifact(
                        project_root=self.repository,
                        output_dir=output,
                        rule=rule,
                        generated_source=generated,
                        toolchain=self.toolchain,
                    )
                    self.assertTrue(artifact.kernel_path.is_file())


if __name__ == "__main__":
    unittest.main()
