from __future__ import annotations

from dataclasses import replace
import os
from pathlib import Path
import tempfile
import unittest

from tools.cpython_specialize.call_one_arg_component_construction import (
    CALL_ONE_ARG_CONSTRUCTION_SCHEMA_VERSION,
    build_one_arg_builtin_class_call_construction_report,
)
from tools.cpython_specialize.call_one_arg_observable_ir import (
    ONE_ARG_BUILTIN_OBSERVABLE_IR_GRAMMAR_ID,
    validate_one_arg_builtin_observable_ir,
)
from tools.cpython_specialize.call_one_arg_compcert import (
    render_guard_selected_one_arg_call_certificate,
    render_guard_selected_one_arg_call_slice,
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
from tools.cpython_specialize.installations import build_installation_report
from tools.cpython_specialize.source_effect_ir import SourceEffectError
from tools.cpython_specialize.templates import (
    MatchStatus,
    TrustStatus,
    build_proof_plan,
    instantiate_rocq,
)
from tools.cpython_specialize.templates.evidence import (
    call_fixed_purpose_construction_evidence,
)


_TARGETS = ("CALL_TYPE_1", "CALL_STR_1", "CALL_TUPLE_1")

_EXPECTED_SHAPES = {
    "CALL_TYPE_1": (
        "direct-projection",
        "same-exact-type-projection-on-argument-zero",
        "generic-only",
        ("generic-periodic-quiescence",),
    ),
    "CALL_STR_1": (
        "direct-unary-provider",
        "same-opaque-unary-provider-on-argument-zero",
        "shared-suffix",
        (),
    ),
    "CALL_TUPLE_1": (
        "constructor-mediated-unary-provider",
        "same-opaque-unary-provider-via-exact-type-constructor",
        "shared-suffix",
        (),
    ),
}


class CallOneArgObservableIRTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.project = Path(__file__).resolve().parents[3]
        cls.cpython = cls.project.parent / "cpython-3.15.0b4"
        if not cls.cpython.is_dir():
            raise unittest.SkipTest("current CPython checkout is unavailable")
        cls.session = analyze_cpython(cls.cpython)
        cls.report = build_one_arg_builtin_class_call_construction_report(
            cls.cpython
        )
        cls.rows = {item.target: item for item in cls.report.rules}

    def test_current_source_extracts_three_structural_observations(self) -> None:
        self.assertEqual(
            self.report.schema_version,
            CALL_ONE_ARG_CONSTRUCTION_SCHEMA_VERSION,
        )
        self.assertEqual(set(self.rows), set(_TARGETS))
        for target, expected in _EXPECTED_SHAPES.items():
            with self.subTest(target=target):
                ir = self.rows[target].observable_ir
                validate_one_arg_builtin_observable_ir(ir)
                self.assertEqual(
                    ir.grammar_id,
                    ONE_ARG_BUILTIN_OBSERVABLE_IR_GRAMMAR_ID,
                )
                self.assertEqual(ir.route_kind, expected[0])
                self.assertEqual(ir.dataflow_kind, expected[1])
                self.assertEqual(ir.periodic_alignment_kind, expected[2])
                self.assertEqual(ir.context_frontiers, expected[3])
                roles = {item.role for item in ir.source_slices}
                self.assertTrue({
                    "type-vectorcall-initializer",
                    "fast-action",
                    "generic-call-transition",
                    "selected-vectorcall",
                    "result-validation",
                } <= roles)

    def test_construction_evidence_carries_observable_ir(self) -> None:
        for target in _TARGETS:
            with self.subTest(target=target):
                rule = extract_from_session(self.session, target)
                evidence = call_fixed_purpose_construction_evidence(
                    rule, self.report
                )
                self.assertEqual(
                    evidence.one_arg_call_observable_ir,
                    self.rows[target].observable_ir,
                )

    def test_semantic_mutation_fails_closed(self) -> None:
        ir = self.rows["CALL_STR_1"].observable_ir
        changed = replace(
            ir,
            dataflow_kind="same-helper-name-only",
        ).with_identity()
        with self.assertRaisesRegex(
            SourceEffectError, "invalid one-argument builtin observable IR"
        ):
            validate_one_arg_builtin_observable_ir(changed)

    def test_compcert_slice_keeps_provider_opaque_and_generic_independent(
        self,
    ) -> None:
        for target in _TARGETS:
            with self.subTest(target=target):
                ir = self.rows[target].observable_ir
                source = render_guard_selected_one_arg_call_slice(ir)
                certificate = render_guard_selected_one_arg_call_certificate(
                    generated_module="GuardSelectedOneArgCallClight"
                )
                self.assertEqual(
                    source.count("_CRISCommonUnaryObservation(object)"), 2
                )
                self.assertNotIn(ir.fast_provider, source)
                self.assertNotIn(ir.common_action_provider, source)
                self.assertIn(
                    "extracted_one_arg_observation_clight_identity",
                    certificate,
                )
                self.assertIn(
                    "extracted_one_arg_residual_clight_identity",
                    certificate,
                )

    def test_compcert_capability_is_selected_for_all_three_variants(
        self,
    ) -> None:
        for target in _TARGETS:
            with self.subTest(target=target):
                rule = extract_from_session(self.session, target)
                evidence = call_fixed_purpose_construction_evidence(
                    rule, self.report
                )
                self.assertEqual(
                    compcert_capability(
                        rule, construction_evidence=evidence
                    ),
                    "guard-selected-one-arg-call-observation",
                )

    def _toolchain(self) -> CompCertToolchain:
        return CompCertToolchain.discover(
            clightgen=Path(os.environ["COMPCERT_CLIGHTGEN"]),
            coqc=Path(os.environ["COMPCERT_COQC"]),
        )

    def _prove_checkout(self, cpython: Path) -> None:
        session = analyze_cpython(cpython)
        report = build_one_arg_builtin_class_call_construction_report(cpython)
        installations = build_installation_report(cpython)
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            for target in _TARGETS:
                with self.subTest(cpython=report.cpython_version, target=target):
                    rule = extract_from_session(session, target)
                    construction = call_fixed_purpose_construction_evidence(
                        rule, report
                    )
                    output = root / target
                    bundle = build_guard_selected_compcert_evidence(
                        cpython_root=cpython,
                        project_root=self.project,
                        rule=rule,
                        installation_report=installations,
                        output_dir=output,
                        toolchain=self._toolchain(),
                        construction_evidence=construction,
                    )
                    plan = build_proof_plan(
                        rule,
                        construction_evidence=construction,
                        source_root=cpython,
                        compcert_evidence=bundle.evidence,
                        installation_report=installations,
                        helper_contracts=(),
                    )
                    self.assertIs(plan.match_status, MatchStatus.UNIQUE)
                    expected_contract_count = 4 if target == "CALL_TYPE_1" else 3
                    self.assertEqual(len(plan.contracts), expected_contract_count)
                    expected_trust = (
                        TrustStatus.CONTRACTS_USED
                        if target == "CALL_TYPE_1"
                        else TrustStatus.SOURCE_DERIVED
                    )
                    self.assertIs(plan.trust_status, expected_trust)
                    self.assertFalse(any(
                        item.source_contract == f"trusted:uop:_{target}"
                        for item in plan.contracts
                    ))
                    self.assertEqual(
                        sum(
                            item.source_contract.startswith("trusted-hybrid:")
                            for item in plan.contracts
                        ),
                        1 if target == "CALL_TYPE_1" else 0,
                    )
                    generated = instantiate_rocq(
                        rule,
                        installation_report=installations,
                        construction_evidence=construction,
                        compcert_evidence=bundle.evidence,
                        helper_contracts=(),
                        generic_path_ir=bundle.generic_path,
                    )
                    self.assertNotIn(
                        "then extracted_specialized input", generated
                    )
                    self.assertNotIn(
                        "source_one_arg_runtime_sound", generated
                    )
                    self.assertIn(
                        "generic_selected_one_arg_call", generated
                    )
                    self.assertIn(
                        "one_arg_refinement_with_clight_receipt", generated
                    )
                    self.assertIn(
                        "Theorem extracted_source_checked_refinement",
                        generated,
                    )
                    self.assertIn(
                        "OneArgSourceCheckedRefinement", generated
                    )
                    self.assertIn(
                        "destruct (extracted_source_checked_refinement",
                        generated,
                    )
                    artifact = compile_compcert_specialization_artifact(
                        project_root=self.project,
                        output_dir=output,
                        rule=rule,
                        generated_source=generated,
                        toolchain=self._toolchain(),
                        rule_evidence=bundle,
                    )
                    self.assertTrue(artifact.kernel_path.is_file())

    @unittest.skipUnless(
        os.environ.get("COMPCERT_CLIGHTGEN")
        and os.environ.get("COMPCERT_COQC"),
        "CompCert/Rocq integration toolchain is not configured",
    )
    def test_current_source_reaches_final_kernel_for_all_three(self) -> None:
        self._prove_checkout(self.cpython)

    def test_heldout_314_has_same_semantic_ir(self) -> None:
        heldout = self.project.parent / "cpython-fresh-3.14-8ece4da"
        if not heldout.is_dir():
            self.skipTest("held-out CPython 3.14 checkout is unavailable")
        report = build_one_arg_builtin_class_call_construction_report(heldout)
        heldout_rows = {item.target: item for item in report.rules}
        self.assertEqual(set(heldout_rows), set(_TARGETS))
        for target in _TARGETS:
            with self.subTest(target=target):
                current = self.rows[target].observable_ir
                observed = heldout_rows[target].observable_ir
                validate_one_arg_builtin_observable_ir(observed)
                self.assertEqual(
                    observed.semantic_sha256, current.semantic_sha256
                )
                self.assertNotEqual(
                    observed.binding_sha256, current.binding_sha256
                )

    @unittest.skipUnless(
        os.environ.get("COMPCERT_CLIGHTGEN")
        and os.environ.get("COMPCERT_COQC"),
        "CompCert/Rocq integration toolchain is not configured",
    )
    def test_heldout_314_reaches_final_kernel_for_all_three(self) -> None:
        heldout = self.project.parent / "cpython-fresh-3.14-8ece4da"
        if not heldout.is_dir():
            self.skipTest("held-out CPython 3.14 checkout is unavailable")
        session = analyze_cpython(heldout)
        for target in _TARGETS:
            self.assertEqual(
                extract_from_session(session, target).fast_action.outputs,
                ("res",),
            )
        self._prove_checkout(heldout)


if __name__ == "__main__":
    unittest.main()
