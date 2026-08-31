from __future__ import annotations

from dataclasses import replace
import os
from pathlib import Path
import tempfile
import unittest

from tools.cpython_specialize.call_fixed_component_construction import (
    CALL_FIXED_CONSTRUCTION_SCHEMA_VERSION,
    build_fixed_purpose_one_arg_call_construction_report,
)
from tools.cpython_specialize.call_len_observable_ir import (
    CALL_LEN_OBSERVABLE_IR_GRAMMAR_ID,
    validate_call_len_observable_ir,
)
from tools.cpython_specialize.call_len_compcert import (
    render_guard_selected_len_call_certificate,
    render_guard_selected_len_call_slice,
)
from tools.cpython_specialize.compcert_bridge import CompCertToolchain
from tools.cpython_specialize.compcert_evidence_factory import (
    build_guard_selected_compcert_evidence,
    compile_compcert_specialization_artifact,
    compcert_capability,
)
from tools.cpython_specialize.extractor import (
    analyze_cpython,
    extract_from_session,
)
from tools.cpython_specialize.source_effect_ir import SourceEffectError
from tools.cpython_specialize.installations import build_installation_report
from tools.cpython_specialize.templates import (
    MatchStatus,
    TrustStatus,
    build_proof_plan,
    instantiate_rocq,
)
from tools.cpython_specialize.templates.evidence import (
    call_fixed_purpose_construction_evidence,
)


class CallLenObservableIRTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.project = Path(__file__).resolve().parents[3]
        cls.cpython = cls.project.parent / "cpython-3.15.0b4"
        if not cls.cpython.is_dir():
            raise unittest.SkipTest("current CPython checkout is unavailable")
        cls.session = analyze_cpython(cls.cpython)
        cls.report = build_fixed_purpose_one_arg_call_construction_report(
            cls.cpython
        )
        cls.row = next(
            item
            for item in cls.report.rules
            if item.semantic_kind == "fixed-len-one"
        )

    def test_current_source_extracts_common_length_and_boxing_path(self) -> None:
        self.assertEqual(
            self.report.schema_version,
            CALL_FIXED_CONSTRUCTION_SCHEMA_VERSION,
        )
        ir = self.row.len_observable_ir
        self.assertIsNotNone(ir)
        assert ir is not None
        validate_call_len_observable_ir(ir)
        self.assertEqual(ir.grammar_id, CALL_LEN_OBSERVABLE_IR_GRAMMAR_ID)
        self.assertEqual(
            ir.dataflow_kind,
            "same-object-size-result+negative-error+same-ssize-boxer",
        )
        self.assertEqual(
            ir.context_frontiers,
            (
                "callable-cache-len-provider-runtime-adequacy",
                "generic-periodic-quiescence",
            ),
        )
        roles = {item.role for item in ir.source_slices}
        self.assertTrue({
            "fast-action",
            "fast-length-alias",
            "common-length-provider",
            "generic-len-provider",
            "common-boxer-provider",
            "runtime-cache-initializer",
            "builtin-len-methoddef",
            "builtin-method-table",
            "builtin-module-definition",
            "generic-route-recursion-entry",
            "generic-route-result-validation",
        } <= roles)

    def test_construction_evidence_carries_len_observable_ir(self) -> None:
        rule = extract_from_session(self.session, "CALL_LEN")
        evidence = call_fixed_purpose_construction_evidence(
            rule, self.report
        )
        self.assertIsNotNone(evidence.len_call_observable_ir)
        self.assertEqual(
            evidence.len_call_observable_ir,
            self.row.len_observable_ir,
        )

    def test_semantic_mutation_fails_closed(self) -> None:
        ir = self.row.len_observable_ir
        assert ir is not None
        changed = replace(
            ir,
            dataflow_kind="same-helper-name-only",
        ).with_identity()
        with self.assertRaisesRegex(
            SourceEffectError, "invalid fixed len observable IR"
        ):
            validate_call_len_observable_ir(changed)

    def test_compcert_slice_keeps_helpers_opaque_and_generic_independent(
        self,
    ) -> None:
        ir = self.row.len_observable_ir
        assert ir is not None
        source = render_guard_selected_len_call_slice(ir)
        certificate = render_guard_selected_len_call_certificate(
            generated_module="GuardSelectedLenCallClight"
        )
        self.assertEqual(source.count("_CRISPyObjectSize(object)"), 2)
        self.assertEqual(source.count("_CRISPyLongFromSsizeT(length)"), 2)
        self.assertNotIn(ir.fast_length_provider, source)
        self.assertNotIn(ir.generic_provider, source)
        self.assertIn("extracted_len_observation_clight_identity", certificate)
        self.assertIn("extracted_len_residual_clight_identity", certificate)

    def test_compcert_capability_is_selected_from_fixed_len_evidence(
        self,
    ) -> None:
        rule = extract_from_session(self.session, "CALL_LEN")
        evidence = call_fixed_purpose_construction_evidence(
            rule, self.report
        )
        self.assertEqual(
            compcert_capability(rule, construction_evidence=evidence),
            "guard-selected-len-call-observation",
        )

    @unittest.skipUnless(
        os.environ.get("COMPCERT_CLIGHTGEN")
        and os.environ.get("COMPCERT_COQC"),
        "CompCert/Rocq integration toolchain is not configured",
    )
    def test_current_source_proves_without_whole_call_contract(self) -> None:
        rule = extract_from_session(self.session, "CALL_LEN")
        construction = call_fixed_purpose_construction_evidence(
            rule, self.report
        )
        installations = build_installation_report(self.cpython)
        toolchain = CompCertToolchain.discover(
            clightgen=Path(os.environ["COMPCERT_CLIGHTGEN"]),
            coqc=Path(os.environ["COMPCERT_COQC"]),
        )
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary)
            bundle = build_guard_selected_compcert_evidence(
                cpython_root=self.cpython,
                project_root=self.project,
                rule=rule,
                installation_report=installations,
                output_dir=output,
                toolchain=toolchain,
                construction_evidence=construction,
            )
            evidence = bundle.evidence
            plan = build_proof_plan(
                rule,
                construction_evidence=construction,
                source_root=self.cpython,
                compcert_evidence=evidence,
                installation_report=installations,
                helper_contracts=(),
            )
            self.assertIs(plan.match_status, MatchStatus.UNIQUE)
            self.assertIs(plan.trust_status, TrustStatus.CONTRACTS_USED)
            self.assertEqual(len(plan.contracts), 6)
            self.assertFalse(any(
                item.source_contract == "trusted:uop:_CALL_LEN"
                for item in plan.contracts
            ))
            self.assertEqual(
                sum(
                    item.source_contract.startswith("trusted-hybrid:")
                    for item in plan.contracts
                ),
                2,
            )
            generated = instantiate_rocq(
                rule,
                installation_report=installations,
                construction_evidence=construction,
                compcert_evidence=evidence,
                helper_contracts=(),
                generic_path_ir=bundle.generic_path,
            )
            self.assertNotIn("then extracted_specialized input", generated)
            self.assertNotIn("source_fixed_runtime_sound", generated)
            self.assertIn(evidence.rocq_relational_theorem, generated)
            self.assertIn(
                "Theorem extracted_source_checked_refinement", generated
            )
            self.assertIn("FixedLenSourceCheckedRefinement", generated)
            self.assertIn(
                "destruct (extracted_source_checked_refinement", generated
            )
            artifact = compile_compcert_specialization_artifact(
                project_root=self.project,
                output_dir=output,
                rule=rule,
                generated_source=generated,
                toolchain=toolchain,
                rule_evidence=bundle,
            )
            self.assertTrue(artifact.kernel_path.is_file())

    def test_heldout_314_has_same_semantic_ir(self) -> None:
        heldout = self.project.parent / "cpython-fresh-3.14-8ece4da"
        if not heldout.is_dir():
            self.skipTest("held-out CPython 3.14 checkout is unavailable")
        report = build_fixed_purpose_one_arg_call_construction_report(heldout)
        row = next(
            item
            for item in report.rules
            if item.semantic_kind == "fixed-len-one"
        )
        ir = row.len_observable_ir
        current = self.row.len_observable_ir
        self.assertIsNotNone(ir)
        self.assertIsNotNone(current)
        assert ir is not None and current is not None
        validate_call_len_observable_ir(ir)
        self.assertEqual(ir.semantic_sha256, current.semantic_sha256)
        self.assertNotEqual(ir.binding_sha256, current.binding_sha256)

    @unittest.skipUnless(
        os.environ.get("COMPCERT_CLIGHTGEN")
        and os.environ.get("COMPCERT_COQC"),
        "CompCert/Rocq integration toolchain is not configured",
    )
    def test_heldout_314_consuming_shape_reaches_final_kernel(self) -> None:
        heldout = self.project.parent / "cpython-fresh-3.14-8ece4da"
        if not heldout.is_dir():
            self.skipTest("held-out CPython 3.14 checkout is unavailable")
        session = analyze_cpython(heldout)
        rule = extract_from_session(session, "CALL_LEN")
        self.assertEqual(rule.fast_action.outputs, ("res",))
        report = build_fixed_purpose_one_arg_call_construction_report(heldout)
        construction = call_fixed_purpose_construction_evidence(rule, report)
        installations = build_installation_report(heldout)
        toolchain = CompCertToolchain.discover(
            clightgen=Path(os.environ["COMPCERT_CLIGHTGEN"]),
            coqc=Path(os.environ["COMPCERT_COQC"]),
        )
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary)
            bundle = build_guard_selected_compcert_evidence(
                cpython_root=heldout,
                project_root=self.project,
                rule=rule,
                installation_report=installations,
                output_dir=output,
                toolchain=toolchain,
                construction_evidence=construction,
            )
            self.assertEqual(len(bundle.project_module_sources), 1)
            self.assertIn(
                report.cpython_version,
                bundle.project_module_sources[0].source,
            )
            plan = build_proof_plan(
                rule,
                construction_evidence=construction,
                source_root=heldout,
                compcert_evidence=bundle.evidence,
                installation_report=installations,
                helper_contracts=(),
            )
            self.assertIs(plan.match_status, MatchStatus.UNIQUE)
            self.assertEqual(len(plan.contracts), 6)
            generated = instantiate_rocq(
                rule,
                installation_report=installations,
                construction_evidence=construction,
                compcert_evidence=bundle.evidence,
                helper_contracts=(),
                generic_path_ir=bundle.generic_path,
            )
            self.assertNotIn("then extracted_specialized input", generated)
            self.assertIn(
                "Theorem extracted_source_checked_refinement", generated
            )
            self.assertIn("FixedLenSourceCheckedRefinement", generated)
            self.assertIn(
                "destruct (extracted_source_checked_refinement", generated
            )
            artifact = compile_compcert_specialization_artifact(
                project_root=self.project,
                output_dir=output,
                rule=rule,
                generated_source=generated,
                toolchain=toolchain,
                rule_evidence=bundle,
            )
            self.assertTrue(artifact.kernel_path.is_file())


if __name__ == "__main__":
    unittest.main()
