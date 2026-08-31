from __future__ import annotations

from dataclasses import replace
import os
import tempfile
import unittest
from pathlib import Path

from tools.cpython_specialize.cache_construction import CacheConstructionError
from tools.cpython_specialize.call_capability_construction import (
    build_builtin_fast_call_construction_report,
    build_method_descriptor_call_construction_report,
    build_python_frame_call_construction_report,
)
from tools.cpython_specialize.call_builtin_observable_ir import (
    _observable_precondition,
    validate_builtin_call_observable_ir,
)
from tools.cpython_specialize.call_method_descriptor_observable_ir import (
    validate_method_descriptor_call_observable_ir,
)
from tools.cpython_specialize.call_exact_frame_ir import (
    CallExactFrameIRError,
    derive_call_exact_frame_ir,
)
from tools.cpython_specialize.call_general_frame_ir import (
    CallGeneralFrameIRError,
    derive_call_general_frame_ir,
)
from tools.cpython_specialize.call_version_cache_ir import (
    CallVersionCacheIRError,
    derive_call_version_cache_ir,
)
from tools.cpython_specialize.compcert_bridge import (
    CompCertBridgeError,
    CompCertToolchain,
    render_guard_selected_call_version_cache_certificate,
    validate_guard_selected_call_version_cache_clight_evidence,
)
from tools.cpython_specialize.compcert_evidence_factory import (
    build_guard_selected_compcert_evidence,
    compile_compcert_specialization_artifact,
)
from tools.cpython_specialize.extractor import (
    analyze_cpython,
    extract_from_session,
)
from tools.cpython_specialize.source_effect_ir import (
    SourceEffectError,
    SourceEffectIndex,
)
from tools.cpython_specialize.installations import build_installation_report
from tools.cpython_specialize.templates.instantiate import instantiate_rocq
from tools.cpython_specialize.templates.pipeline import build_proof_plan
from tools.cpython_specialize.templates.evidence import (
    call_frame_construction_evidence,
)


class CallVersionCacheCertificateRenderingTests(unittest.TestCase):
    def test_exposes_concrete_heap_bridge(self) -> None:
        class CacheIR:
            version_first_valid = 2
            version_cleared = 1

            @staticmethod
            def validate() -> None:
                return None

        rendered = render_guard_selected_call_version_cache_certificate(
            generated_module="GuardSelectedCallVersionCacheClight",
            version_cache_ir=CacheIR(),
        )
        for marker in (
            "concrete_reachable_version_cache 1%Z 2%Z [1%Z]",
            "extracted_call_version_cache_install_heap_execution",
            "extracted_call_version_cache_clear_heap_execution",
            "extracted_call_version_cache_install_constructs_reachable_state",
            "extracted_call_version_cache_clear_constructs_reachable_state",
            "extracted_call_version_cache_guard_heap_equivalence",
            "extracted_call_version_cache_memory",
        ):
            with self.subTest(marker=marker):
                self.assertIn(marker, rendered)


class CallGuardSelectedSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        repository = Path(__file__).resolve().parents[3]
        default = repository.parent / "cpython-3.15.0b4"
        cls.cpython_root = Path(os.environ.get("CPYTHON_ROOT", default))
        if not cls.cpython_root.is_dir():
            raise unittest.SkipTest(
                f"CPython checkout not found: {cls.cpython_root}"
            )
        cls.session = analyze_cpython(cls.cpython_root)
        cls.rule = extract_from_session(
            cls.session, "CALL_PY_EXACT_ARGS"
        )
        cls.report = build_python_frame_call_construction_report(
            cls.cpython_root
        )
        cls.evidence = call_frame_construction_evidence(
            cls.rule, cls.report
        )
        cls.bound_rule = extract_from_session(
            cls.session, "CALL_BOUND_METHOD_EXACT_ARGS"
        )
        cls.bound_evidence = call_frame_construction_evidence(
            cls.bound_rule, cls.report
        )
        cls.general_rule = extract_from_session(
            cls.session, "CALL_PY_GENERAL"
        )
        cls.general_evidence = call_frame_construction_evidence(
            cls.general_rule, cls.report
        )
        cls.bound_general_rule = extract_from_session(
            cls.session, "CALL_BOUND_METHOD_GENERAL"
        )
        cls.bound_general_evidence = call_frame_construction_evidence(
            cls.bound_general_rule, cls.report
        )

    def _override(self, relative: str, old: str, new: str) -> Path:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        source = (self.cpython_root / relative).read_text(
            errors="surrogateescape"
        )
        self.assertEqual(source.count(old), 1)
        changed = source.replace(old, new, 1)
        path = Path(temporary.name) / Path(relative).name
        path.write_text(changed, errors="surrogateescape")
        return path

    @staticmethod
    def _selected_generic_binding(report):
        matches = tuple(
            binding
            for binding in report.source_effect_bindings
            if binding.capability
            == "call-generic-selected-python-frame"
        )
        if len(matches) != 1:
            raise AssertionError(
                "expected one guard-selected Python-frame binding"
            )
        return matches[0]

    def test_unselected_generic_fallback_does_not_enter_proof_slice(
        self,
    ) -> None:
        call = (
            "PyObject* res_o = "
            "_Py_VectorCallInstrumentation_StackRefSteal(\n"
            "                callable,\n"
            "                arguments,\n"
            "                total_args,\n"
            "                PyStackRef_NULL,"
        )
        renamed = (
            "PyObject* res_o = "
            "_Py_VectorCallInstrumentation_StackRefSteal_UNSELECTED(\n"
            "                callable,\n"
            "                arguments,\n"
            "                total_args,\n"
            "                PyStackRef_NULL,"
        )
        override = self._override("Python/bytecodes.c", call, renamed)
        changed_report = build_python_frame_call_construction_report(
            self.cpython_root,
            bytecodes_source=override,
        )

        before = self._selected_generic_binding(self.report)
        after = self._selected_generic_binding(changed_report)
        self.assertEqual(
            before.source_effect_semantic_hash,
            after.source_effect_semantic_hash,
        )
        self.assertEqual(
            before.atomic_contract_hash,
            after.atomic_contract_hash,
        )
        self.assertEqual(
            before.interprocedural_binding_hash,
            after.interprocedural_binding_hash,
        )
        self.assertEqual(before.source_content_hash, after.source_content_hash)
        self.assertEqual(
            before.selected_source_spans, after.selected_source_spans
        )

        changed_text = override.read_text(errors="surrogateescape")
        changed_line = changed_text[:changed_text.index(renamed)].count(
            "\n"
        ) + 1
        self.assertTrue(after.selected_source_spans)
        self.assertTrue(all(
            not (
                span.source_file == "Python/bytecodes.c"
                and span.start_line <= changed_line <= span.end_line
            )
            for span in after.selected_source_spans
        ))

    def test_uninvalidated_function_field_mutation_fails_closed(
        self,
    ) -> None:
        source = (self.cpython_root / "Objects/funcobject.c").read_text(
            errors="surrogateescape"
        )
        candidates = (
            (
                "    _PyFunction_ClearVersion(func);\n"
                "    func->vectorcall = vectorcall;"
            ),
            (
                "    func_clear_version(interp, func);\n"
                "    func->vectorcall = vectorcall;"
            ),
        )
        matches = tuple(item for item in candidates if source.count(item) == 1)
        self.assertEqual(len(matches), 1)
        original = matches[0]
        mutated = "    func->vectorcall = vectorcall;"
        override = self._override(
            "Objects/funcobject.c", original, mutated
        )
        source_index = SourceEffectIndex.build_all(
            self.cpython_root,
            self.session.analyzer.lexer,
            source_overrides={"Objects/funcobject.c": override},
        )

        with self.assertRaisesRegex(
            CallVersionCacheIRError,
            "mutation lacks constructor/clear classification",
        ):
            derive_call_version_cache_ir(
                self.cpython_root,
                self.rule,
                self.report,
                self.evidence,
                source_index=source_index,
            )

    def test_exact_frame_positional_copy_mutation_fails_closed(
        self,
    ) -> None:
        override = self._override(
            "Python/ceval.c",
            "        localsplus[j] = args[j];",
            "        localsplus[j] = args[j + 1];",
        )
        source_index = SourceEffectIndex.build_all(
            self.cpython_root,
            self.session.analyzer.lexer,
            source_overrides={"Python/ceval.c": override},
        )

        with self.assertRaisesRegex(
            CallExactFrameIRError,
            "exact CALL helper source no longer normalizes structurally",
        ):
            derive_call_exact_frame_ir(
                self.cpython_root,
                self.rule,
                self.report,
                self.evidence,
                source_index=source_index,
            )

    def test_bound_exact_expansion_mutation_fails_closed(self) -> None:
        generic_prefix = (
            "op(_MAYBE_EXPAND_METHOD, "
            "(callable, self_or_null, unused[oparg] -- "
            "callable, self_or_null, unused[oparg])) {\n"
            "            if (PyStackRef_TYPE(callable) == &PyMethod_Type "
            "&& PyStackRef_IsNull(self_or_null)) {\n"
            "                PyObject *callable_o = "
            "PyStackRef_AsPyObjectBorrow(callable);\n"
            "                PyObject *self = "
            "((PyMethodObject *)callable_o)->im_self;\n"
            "                self_or_null = "
            "PyStackRef_FromPyObjectNew(self);\n"
            "                PyObject *method = "
            "((PyMethodObject *)callable_o)->"
        )
        override = self._override(
            "Python/bytecodes.c",
            generic_prefix + "im_func;",
            generic_prefix + "im_self;",
        )
        source_index = SourceEffectIndex.build_all(
            self.cpython_root,
            self.session.analyzer.lexer,
            source_overrides={"Python/bytecodes.c": override},
        )

        with self.assertRaisesRegex(
            CallExactFrameIRError,
            "bound-method CALL source expansions no longer agree",
        ):
            derive_call_exact_frame_ir(
                self.cpython_root,
                self.bound_rule,
                self.report,
                self.bound_evidence,
                source_index=source_index,
            )
        with self.assertRaisesRegex(
            CallGeneralFrameIRError,
            "bound-method general CALL source expansions no longer agree",
        ):
            derive_call_general_frame_ir(
                self.cpython_root,
                self.bound_general_rule,
                self.report,
                self.bound_general_evidence,
                source_index=source_index,
            )

    def test_general_shared_provider_argument_mutation_fails_closed(
        self,
    ) -> None:
        original = (
            "_PyInterpreterFrame *new_frame = _PyEvalFramePushAndInit(\n"
            "                    tstate, callable, locals,\n"
            "                    arguments, total_args, NULL, frame"
        )
        mutated = (
            "_PyInterpreterFrame *new_frame = _PyEvalFramePushAndInit(\n"
            "                    tstate, callable, locals,\n"
            "                    arguments + 1, total_args, NULL, frame"
        )
        override = self._override(
            "Python/bytecodes.c", original, mutated
        )
        changed_report = build_python_frame_call_construction_report(
            self.cpython_root,
            bytecodes_source=override,
        )
        source_index = SourceEffectIndex.build_all(
            self.cpython_root,
            self.session.analyzer.lexer,
            source_overrides={"Python/bytecodes.c": override},
        )
        with self.assertRaisesRegex(
            CallGeneralFrameIRError,
            "share one provider ABI",
        ):
            derive_call_general_frame_ir(
                self.cpython_root,
                self.general_rule,
                changed_report,
                self.general_evidence,
                source_index=source_index,
            )

    def test_general_shared_provider_ir_is_source_derived(self) -> None:
        source_index = SourceEffectIndex.build_all(
            self.cpython_root, self.session.analyzer.lexer
        )
        for rule, construction, variant, atom_count in (
            (
                self.general_rule,
                self.general_evidence,
                "direct-general",
                7,
            ),
            (
                self.bound_general_rule,
                self.bound_general_evidence,
                "bound-general",
                9,
            ),
        ):
            with self.subTest(variant=variant):
                frame_ir = derive_call_general_frame_ir(
                    self.cpython_root,
                    rule,
                    self.report,
                    construction,
                    source_index=source_index,
                )
                self.assertEqual(frame_ir.variant_id, variant)
                self.assertEqual(
                    frame_ir.shared_provider_symbol,
                    "_PyEvalFramePushAndInit",
                )
                self.assertEqual(
                    frame_ir.provider_observation_projection,
                    "same-provider-full-clight-execution-set",
                )
                self.assertEqual(len(frame_ir.source_atoms), atom_count)

    @unittest.skipUnless(
        os.environ.get("COMPCERT_CLIGHTGEN")
        and os.environ.get("COMPCERT_COQC"),
        "CompCert/Rocq integration toolchain is not configured",
    )
    def test_call_exact_frame_compcert_closes_selected_specialization(
        self,
    ) -> None:
        project = Path(__file__).resolve().parents[3]
        toolchain = CompCertToolchain.discover(
            clightgen=Path(os.environ["COMPCERT_CLIGHTGEN"]),
            coqc=Path(os.environ["COMPCERT_COQC"]),
        )
        installations = build_installation_report(self.cpython_root)
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary)
            bundle = build_guard_selected_compcert_evidence(
                cpython_root=self.cpython_root,
                project_root=project,
                rule=self.rule,
                installation_report=installations,
                output_dir=output,
                toolchain=toolchain,
                construction_evidence=self.evidence,
            )
            self.assertEqual(
                bundle.evidence.status,
                "guard-selected-call-exact-frame-clight-kernel-checked",
            )
            self.assertIsNotNone(bundle.evidence.exact_frame_ir)
            self.assertEqual(bundle.evidence.frontier_contracts, ())
            self.assertIn(
                "execution-constructed-reachable-state",
                bundle.evidence.source_projection_kind,
            )
            self.assertIn(
                "heap-guard-equivalence",
                bundle.evidence.source_projection_kind,
            )
            certificate_source = (
                output
                / "generated"
                / "GuardSelectedCallVersionCacheClightCertificate.v"
            ).read_text()
            self.assertIn(
                bundle.evidence.rocq_install_reachable_constructor_theorem,
                certificate_source,
            )
            self.assertIn(
                bundle.evidence.rocq_clear_reachable_constructor_theorem,
                certificate_source,
            )
            self.assertIn(
                bundle.evidence.rocq_reachable_guard_heap_theorem,
                certificate_source,
            )
            self.assertTrue(all(
                step.source_symbol
                == "call-generic-selected-python-frame"
                for step in bundle.generic_path.steps
                if step.kind == "generic-transition"
            ))
            plan = build_proof_plan(
                self.rule,
                construction_evidence=self.evidence,
                source_root=self.cpython_root,
                compcert_evidence=bundle.evidence,
                installation_report=installations,
                helper_contracts=(),
            )
            self.assertEqual(plan.match_status.value, "unique")
            self.assertEqual(plan.trust_status.value, "source-derived")
            self.assertEqual(len(plan.contracts), 2)
            self.assertTrue(all(
                contract.source_contract
                == (
                    "compcert-guard-selected-call-exact-frame:"
                    + bundle.evidence.evidence_id
                )
                for contract in plan.contracts
            ))
            generated = instantiate_rocq(
                self.rule,
                installation_report=installations,
                construction_evidence=self.evidence,
                compcert_evidence=bundle.evidence,
                helper_contracts=(),
                generic_path_ir=bundle.generic_path,
            )
            self.assertIn(
                "Definition cache_lifecycle_receipt",
                generated,
            )
            self.assertIn("cache_runtime_state : cache_reachable_state", generated)
            self.assertIn("Definition cache_initial_memory", generated)
            self.assertIn("Definition cache_guard_heap_receipt", generated)
            self.assertIn("Hversion_from_heap", generated)
            self.assertIn(
                "(cache_initial_memory (cache_runtime_state s))",
                generated,
            )
            self.assertNotIn("initial_memory : Memory.Mem.mem", generated)
            self.assertIn(
                "extracted_call_version_cache_reachable_lifecycle",
                generated,
            )
            self.assertNotIn("installed_cache_history", generated)
            self.assertNotIn("cached_version_valid :", generated)
            self.assertIn(
                str(bundle.evidence.frame_rocq_projection_theorem),
                generated,
            )
            self.assertIn("opaque_generic_outside_guard", generated)
            self.assertNotIn("source_runtime_frame_sound", generated)
            self.assertNotIn("installed_frame_contract", generated)
            self.assertNotIn("required_hybrid_contract", generated)
            self.assertNotIn("trusted-hybrid", generated)
            self.assertNotIn(
                "From CRIS.cpython_call Require Import CallPyExactArgs.",
                generated,
            )
            self.assertIn(
                "From CRIS.common Require Import CRIS.", generated
            )
            self.assertIn(
                "Theorem relation_rule_local_ctx_refines", generated
            )
            self.assertIn(
                "guarantee (CallPyExactArgsExtracted.extracted_generic",
                generated,
            )

            drifted_projection = replace(
                bundle.evidence,
                source_projection_kind="unchecked",
            )
            drifted_projection = replace(
                drifted_projection,
                evidence_id=drifted_projection.expected_evidence_id(),
            )
            with self.assertRaisesRegex(
                CompCertBridgeError, "incomplete"
            ):
                validate_guard_selected_call_version_cache_clight_evidence(
                    drifted_projection
                )

            artifact = compile_compcert_specialization_artifact(
                project_root=project,
                output_dir=output,
                rule=self.rule,
                generated_source=generated,
                toolchain=toolchain,
            )
            self.assertTrue(artifact.kernel_path.is_file())
            self.assertTrue(set(artifact.rocq_axioms) <= {
                "ClassicalDedekindReals.sig_not_dec",
                "ClassicalDedekindReals.sig_forall_dec",
                "inline_assembly_sem",
                "Events.inline_assembly_sem",
                "FunctionalExtensionality.functional_extensionality_dep",
                "external_functions_sem",
                "Events.external_functions_sem",
                "Classical_Prop.classic",
                "proof_irrelevance",
                "Eqdep.Eq_rect_eq.eq_rect_eq",
                "constructive_definite_description",
                "classic",
                "bisim_is_eq",
                "functional_extensionality_dep",
            })

    @unittest.skipUnless(
        os.environ.get("COMPCERT_CLIGHTGEN")
        and os.environ.get("COMPCERT_COQC"),
        "CompCert/Rocq integration toolchain is not configured",
    )
    def test_bound_exact_frame_compcert_closes_selected_specialization(
        self,
    ) -> None:
        project = Path(__file__).resolve().parents[3]
        toolchain = CompCertToolchain.discover(
            clightgen=Path(os.environ["COMPCERT_CLIGHTGEN"]),
            coqc=Path(os.environ["COMPCERT_COQC"]),
        )
        installations = build_installation_report(self.cpython_root)
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary)
            bundle = build_guard_selected_compcert_evidence(
                cpython_root=self.cpython_root,
                project_root=project,
                rule=self.bound_rule,
                installation_report=installations,
                output_dir=output,
                toolchain=toolchain,
                construction_evidence=self.bound_evidence,
            )
            self.assertEqual(
                bundle.capability,
                "guard-selected-call-exact-frame-observation",
            )
            frame_ir = bundle.evidence.exact_frame_ir
            self.assertIsNotNone(frame_ir)
            assert frame_ir is not None
            self.assertEqual(frame_ir.variant_id, "bound-exact")
            self.assertEqual(
                frame_ir.bound_method_normalization,
                "specialized-and-generic-expansion-agree",
            )
            self.assertEqual(
                {atom.role for atom in frame_ir.source_atoms}
                & {
                    "fast-bound-method-expansion",
                    "generic-bound-method-expansion",
                },
                {
                    "fast-bound-method-expansion",
                    "generic-bound-method-expansion",
                },
            )
            self.assertEqual(bundle.evidence.frontier_contracts, ())

            plan = build_proof_plan(
                self.bound_rule,
                construction_evidence=self.bound_evidence,
                source_root=self.cpython_root,
                compcert_evidence=bundle.evidence,
                installation_report=installations,
                helper_contracts=(),
            )
            self.assertEqual(plan.match_status.value, "unique")
            self.assertEqual(plan.trust_status.value, "source-derived")
            self.assertEqual(len(plan.contracts), 2)
            self.assertTrue(all(
                contract.source_contract
                == (
                    "compcert-guard-selected-call-exact-frame:"
                    + bundle.evidence.evidence_id
                )
                for contract in plan.contracts
            ))

            generated = instantiate_rocq(
                self.bound_rule,
                installation_report=installations,
                construction_evidence=self.bound_evidence,
                compcert_evidence=bundle.evidence,
                helper_contracts=(),
                generic_path_ir=bundle.generic_path,
            )
            self.assertIn(
                str(bundle.evidence.frame_rocq_projection_theorem),
                generated,
            )
            self.assertIn(
                "(cache_initial_memory (cache_runtime_state s))",
                generated,
            )
            self.assertNotIn("initial_memory : Memory.Mem.mem", generated)
            self.assertNotIn("installed_frame_contract", generated)
            self.assertNotIn("required_hybrid_contract", generated)

            artifact = compile_compcert_specialization_artifact(
                project_root=project,
                output_dir=output,
                rule=self.bound_rule,
                generated_source=generated,
                toolchain=toolchain,
            )
            self.assertTrue(artifact.kernel_path.is_file())

    @unittest.skipUnless(
        os.environ.get("COMPCERT_CLIGHTGEN")
        and os.environ.get("COMPCERT_COQC"),
        "CompCert/Rocq integration toolchain is not configured",
    )
    def test_general_frame_compcert_closes_selected_specialization(
        self,
    ) -> None:
        project = Path(__file__).resolve().parents[3]
        toolchain = CompCertToolchain.discover(
            clightgen=Path(os.environ["COMPCERT_CLIGHTGEN"]),
            coqc=Path(os.environ["COMPCERT_COQC"]),
        )
        installations = build_installation_report(self.cpython_root)
        for rule, construction, expected_variant in (
            (
                self.general_rule,
                self.general_evidence,
                "direct-general",
            ),
            (
                self.bound_general_rule,
                self.bound_general_evidence,
                "bound-general",
            ),
        ):
            with self.subTest(variant=expected_variant):
                with tempfile.TemporaryDirectory() as temporary:
                    output = Path(temporary)
                    bundle = build_guard_selected_compcert_evidence(
                        cpython_root=self.cpython_root,
                        project_root=project,
                        rule=rule,
                        installation_report=installations,
                        output_dir=output,
                        toolchain=toolchain,
                        construction_evidence=construction,
                    )
                    self.assertEqual(
                        bundle.capability,
                        "guard-selected-call-general-frame-observation",
                    )
                    self.assertEqual(
                        bundle.evidence.status,
                        (
                            "guard-selected-call-general-frame-"
                            "clight-kernel-checked"
                        ),
                    )
                    frame_ir = bundle.evidence.general_frame_ir
                    self.assertIsNotNone(frame_ir)
                    assert frame_ir is not None
                    self.assertEqual(frame_ir.variant_id, expected_variant)
                    self.assertEqual(
                        frame_ir.shared_provider_symbol,
                        "_PyEvalFramePushAndInit",
                    )
                    self.assertEqual(bundle.evidence.frontier_contracts, ())

                    plan = build_proof_plan(
                        rule,
                        construction_evidence=construction,
                        source_root=self.cpython_root,
                        compcert_evidence=bundle.evidence,
                        installation_report=installations,
                        helper_contracts=(),
                    )
                    self.assertEqual(plan.match_status.value, "unique")
                    self.assertEqual(
                        plan.trust_status.value, "source-derived"
                    )
                    self.assertEqual(len(plan.contracts), 2)
                    self.assertTrue(all(
                        contract.source_contract
                        == (
                            "compcert-guard-selected-call-general-frame:"
                            + bundle.evidence.evidence_id
                        )
                        for contract in plan.contracts
                    ))

                    generated = instantiate_rocq(
                        rule,
                        installation_report=installations,
                        construction_evidence=construction,
                        compcert_evidence=bundle.evidence,
                        helper_contracts=(),
                        generic_path_ir=bundle.generic_path,
                    )
                    self.assertIn(
                        str(bundle.evidence.frame_rocq_projection_theorem),
                        generated,
                    )
                    self.assertIn(
                        "opaque_generic_outside_guard", generated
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
                    self.assertNotIn(
                        "installed_frame_contract", generated
                    )
                    self.assertNotIn(
                        "required_hybrid_contract", generated
                    )
                    self.assertNotIn("trusted-hybrid", generated)
                    self.assertIn(
                        "Theorem relation_rule_local_ctx_refines",
                        generated,
                    )
                    self.assertNotIn(
                        "From CRIS.cpython_call Require Import "
                        "CallPyExactArgs.",
                        generated,
                    )
                    self.assertNotIn(
                        "source_runtime_frame_sound", generated
                    )

                    artifact = compile_compcert_specialization_artifact(
                        project_root=project,
                        output_dir=output,
                        rule=rule,
                        generated_source=generated,
                        toolchain=toolchain,
                    )
                    self.assertTrue(artifact.kernel_path.is_file())


class NonPythonCallGuardSelectedSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        repository = Path(__file__).resolve().parents[3]
        default = repository.parent / "cpython-3.15.0b4"
        cls.cpython_root = Path(os.environ.get("CPYTHON_ROOT", default))
        if not cls.cpython_root.is_dir():
            raise unittest.SkipTest(
                f"CPython checkout not found: {cls.cpython_root}"
            )
        cls.report = build_builtin_fast_call_construction_report(
            cls.cpython_root
        )

    def _override(self, old: str, new: str) -> Path:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        source = (
            self.cpython_root / "Python" / "bytecodes.c"
        ).read_text(errors="surrogateescape")
        start = source.index("op(_DO_CALL,")
        end = source.index("op(_MONITOR_CALL,", start)
        fragment = source[start:end]
        self.assertEqual(fragment.count(old), 1)
        path = Path(temporary.name) / "bytecodes.c"
        path.write_text(
            source[:start] + fragment.replace(old, new, 1) + source[end:],
            errors="surrogateescape",
        )
        return path

    def _override_unique_source(self, old: str, new: str) -> Path:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        source = (
            self.cpython_root / "Python" / "bytecodes.c"
        ).read_text(errors="surrogateescape")
        self.assertEqual(source.count(old), 1)
        path = Path(temporary.name) / "bytecodes.c"
        path.write_text(
            source.replace(old, new, 1), errors="surrogateescape"
        )
        return path

    @staticmethod
    def _generic_binding(report):
        matches = tuple(
            binding
            for binding in report.source_effect_bindings
            if binding.capability == "call-generic-selected-non-python"
        )
        if len(matches) != 1:
            raise AssertionError(
                "expected one guard-selected non-Python binding"
            )
        return matches[0]

    def test_only_false_vectorcall_branch_enters_source_evidence(self) -> None:
        binding = self._generic_binding(self.report)
        self.assertEqual(len(binding.path_predicates), 2)
        self.assertTrue(all(
            direction == "false"
            for _condition, direction in binding.path_predicates
        ))
        self.assertTrue(any(
            "PyFunction_Type" in condition
            for condition, _direction in binding.path_predicates
        ))
        self.assertTrue(any(
            "INSTRUMENTED_CALL" in condition
            for condition, _direction in binding.path_predicates
        ))
        self.assertIn(
            "generic-call-boundary",
            self.report.generic_call.atomic_contract_ids,
        )
        self.assertIn(
            "exception-boundary",
            self.report.generic_call.atomic_contract_ids,
        )
        self.assertNotIn(
            "frame-entry", self.report.generic_call.atomic_contract_ids
        )
        self.assertNotIn(
            "checked-frame-dispatch",
            self.report.generic_call.atomic_contract_ids,
        )

        text = (
            self.cpython_root / "Python" / "bytecodes.c"
        ).read_text(errors="surrogateescape")
        dispatch_line = text[:text.index(
            "DISPATCH_INLINED(new_frame);"
        )].count("\n") + 1
        vectorcall_line = text[:text.index(
            "_Py_VectorCallInstrumentation_StackRefSteal("
        )].count("\n") + 1
        self.assertTrue(binding.selected_source_spans)
        self.assertFalse(any(
            span.source_file == "Python/bytecodes.c"
            and span.start_line <= dispatch_line <= span.end_line
            for span in binding.selected_source_spans
        ))
        self.assertTrue(any(
            span.source_file == "Python/bytecodes.c"
            and span.start_line <= vectorcall_line <= span.end_line
            for span in binding.selected_source_spans
        ))
        context_bindings = tuple(
            item for item in self.report.source_effect_bindings
            if item.capability.startswith("call-builtin-context:")
        )
        self.assertEqual(len(context_bindings), 3)
        self.assertTrue(all(
            item.path_predicates == binding.path_predicates
            and not any(
                span.source_file == "Python/bytecodes.c"
                and span.start_line <= dispatch_line <= span.end_line
                for span in item.selected_source_spans
            )
            for item in context_bindings
        ))

    def test_builtin_observable_ir_separates_payload_from_residuals(
        self,
    ) -> None:
        self.assertEqual(len(self.report.rules), 3)
        providers = set()
        for row in self.report.rules:
            with self.subTest(target=row.target):
                ir = row.observable_ir
                self.assertEqual(ir.variant_id, row.variant_id)
                self.assertEqual(
                    ir.payload_components,
                    (
                        "native-entrypoint",
                        "self",
                        "argument-vector",
                        "positional-arity",
                        "keyword-names",
                    ),
                )
                self.assertEqual(
                    ir.payload_dataflow_kind,
                    (
                        "meth-o-same-callable+single-positional-argument"
                        if row.variant_id == "builtin-o"
                        else (
                            "fastcall-keywords-same-callable+argument-vector"
                            if "keywords" in row.variant_id
                            else "fastcall-same-callable+argument-vector"
                        )
                    ),
                )
                self.assertEqual(
                    ir.fast_guard_effect_protocol,
                    "guard-evaluation-prefix-before-native-action",
                )
                self.assertEqual(
                    ir.fast_guard_layout_kind,
                    "separate-prefix-members",
                )
                self.assertTrue(ir.fast_guard_source_bindings)
                self.assertTrue(all(
                    item.role.startswith("fast-guard-")
                    for item in ir.fast_guard_source_bindings
                ))
                self.assertEqual(
                    ir.generic_only_observable_effects,
                    (
                        "generic-recursion-entry-and-restore-observation",
                        "generic-function-result-validation-observation",
                    ),
                )
                self.assertEqual(ir.generic_opcode_symbol, "CALL")
                self.assertNotEqual(
                    ir.generic_opcode_value,
                    ir.instrumented_opcode_value,
                )
                self.assertEqual(ir.guard_type_symbol, "PyCFunction_Type")
                self.assertEqual(
                    ir.generic_frame_type_symbol, "PyFunction_Type"
                )
                self.assertEqual(len(ir.source_slices), 11)
                self.assertEqual(
                    {
                        item.semantic_kind: (
                            item.normalized_condition,
                            item.source_roles,
                        )
                        for item in ir.observable_preconditions
                    },
                    {
                        "recursion-entry-success": (
                            "recursion-entry-expression-evaluates-zero-and-"
                            "restore-has-no-observable-effect",
                            (
                                "native-entry-projection",
                                "recursion-entry",
                                "recursion-restore",
                            ),
                        ),
                        "native-result-error-coherence": (
                            "result-nonnull-xor-error-set",
                            (
                                "fast-provider",
                                "vectorcall-tstate",
                                "result-validation",
                            ),
                        ),
                    },
                )
                self.assertTrue(all(
                    item.source_expression
                    and len(item.binding_sha256) == 64
                    for item in ir.observable_preconditions
                ))
                self.assertEqual(len(ir.generic_path_predicates), 2)
                self.assertTrue(all(
                    direction == "false"
                    for _condition, direction in ir.generic_path_predicates
                ))
                providers.add(ir.selected_vectorcall_provider)
        self.assertEqual(
            providers,
            {
                "cfunction_vectorcall_FASTCALL",
                "cfunction_vectorcall_FASTCALL_KEYWORDS",
                "cfunction_vectorcall_O",
            },
        )

    def test_observable_precondition_authority_binds_source_content(
        self,
    ) -> None:
        ir = self.report.rules[0].observable_ir
        original = next(
            item for item in ir.observable_preconditions
            if item.semantic_kind == "recursion-entry-success"
        )
        changed_slices = tuple(
            replace(item, source_sha256="f" * 64)
            if item.role == "recursion-restore"
            else item
            for item in ir.source_slices
        )
        changed = _observable_precondition(
            semantic_kind=original.semantic_kind,
            normalized_condition=original.normalized_condition,
            source_expression=original.source_expression,
            source_roles=original.source_roles,
            source_slices=changed_slices,
        )
        self.assertEqual(
            changed.semantic_sha256, original.semantic_sha256
        )
        self.assertNotEqual(
            changed.binding_sha256, original.binding_sha256
        )

    def test_guard_prefix_protocol_identity_fails_closed(self) -> None:
        ir = self.report.rules[0].observable_ir
        with self.assertRaises(SourceEffectError):
            validate_builtin_call_observable_ir(replace(
                ir,
                fast_guard_effect_protocol="unchecked-guard-layout",
            ))

    def test_unselected_python_frame_body_does_not_change_slice(self) -> None:
        override = self._override(
            "frame->return_offset = INSTRUCTION_SIZE;",
            "frame->return_offset = INSTRUCTION_SIZE + 0;",
        )
        changed = build_builtin_fast_call_construction_report(
            self.cpython_root, bytecodes_source=override
        )
        before = self._generic_binding(self.report)
        after = self._generic_binding(changed)
        self.assertEqual(
            before.source_effect_semantic_hash,
            after.source_effect_semantic_hash,
        )
        self.assertEqual(before.atomic_contract_hash, after.atomic_contract_hash)
        self.assertEqual(
            before.interprocedural_binding_hash,
            after.interprocedural_binding_hash,
        )
        self.assertEqual(before.source_content_hash, after.source_content_hash)
        self.assertEqual(before.path_predicates, after.path_predicates)

    def test_selected_vectorcall_mutation_fails_closed(self) -> None:
        override = self._override(
            "_Py_VectorCallInstrumentation_StackRefSteal(",
            "_Py_VectorCallInstrumentation_StackRefSteal_CHANGED(",
        )
        with self.assertRaisesRegex(
            CacheConstructionError,
            "selected non-Python|semantic action set|incomplete|ambiguous",
        ):
            build_builtin_fast_call_construction_report(
                self.cpython_root, bytecodes_source=override
            )

    def test_builtin_o_payload_mutation_fails_closed(self) -> None:
        override = self._override_unique_source(
            "PyStackRef_AsPyObjectBorrow(arg));",
            "PyStackRef_AsPyObjectBorrow(callable));",
        )
        with self.assertRaises(CacheConstructionError):
            build_builtin_fast_call_construction_report(
                self.cpython_root, bytecodes_source=override
            )

    def test_builtin_o_guard_after_action_fails_closed(self) -> None:
        override = self._override_unique_source(
            "            _CHECK_RECURSION_LIMIT +\n"
            "            _CALL_BUILTIN_O +",
            "            _CALL_BUILTIN_O +\n"
            "            _CHECK_RECURSION_LIMIT +",
        )
        with self.assertRaises(CacheConstructionError):
            build_builtin_fast_call_construction_report(
                self.cpython_root, bytecodes_source=override
            )

    def test_missing_instruction_selector_evidence_fails_closed(self) -> None:
        override = self._override(
            "opcode == INSTRUMENTED_CALL",
            "false",
        )
        with self.assertRaisesRegex(
            CacheConstructionError,
            "fallthrough|component|semantic action set|ambiguous",
        ):
            build_builtin_fast_call_construction_report(
                self.cpython_root, bytecodes_source=override
            )


class MethodDescriptorCallGuardSelectedSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        repository = Path(__file__).resolve().parents[3]
        default = repository.parent / "cpython-3.15.0b4"
        cls.cpython_root = Path(os.environ.get("CPYTHON_ROOT", default))
        if not cls.cpython_root.is_dir():
            raise unittest.SkipTest(
                f"CPython checkout not found: {cls.cpython_root}"
            )
        cls.report = build_method_descriptor_call_construction_report(
            cls.cpython_root
        )

    def _override_file(self, relative: str, old: str, new: str) -> Path:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        source = (self.cpython_root / relative).read_text(
            errors="surrogateescape"
        )
        self.assertEqual(source.count(old), 1)
        path = Path(temporary.name) / Path(relative).name
        path.write_text(
            source.replace(old, new, 1), errors="surrogateescape"
        )
        return path

    @staticmethod
    def _generic_binding(report):
        matches = tuple(
            binding
            for binding in report.source_effect_bindings
            if binding.capability == "call-generic-selected-non-python"
        )
        if len(matches) != 1:
            raise AssertionError(
                "expected one guard-selected non-Python binding"
            )
        return matches[0]

    def test_four_variants_share_one_native_payload_grammar(self) -> None:
        expected = {
            "descriptor-fastcall": (
                "method-fastcall-same-entry+receiver+vector+arity"
            ),
            "descriptor-fastcall-keywords": (
                "method-fastcall-keywords-same-entry+receiver+vector+arity+"
                "null-keywords"
            ),
            "descriptor-noargs": (
                "method-noargs-same-entry+receiver+null-argument"
            ),
            "descriptor-one-arg": (
                "method-one-arg-same-entry+receiver+single-argument"
            ),
        }
        self.assertEqual(len(self.report.rules), 4)
        for row in self.report.rules:
            with self.subTest(target=row.target):
                ir = row.observable_ir
                validate_method_descriptor_call_observable_ir(ir)
                self.assertEqual(
                    ir.payload_dataflow_kind, expected[row.variant_id]
                )
                self.assertEqual(
                    ir.payload_components,
                    (
                        "native-entrypoint",
                        "self",
                        "argument-vector",
                        "positional-arity",
                        "keyword-names",
                    ),
                )
                self.assertEqual(
                    ir.generic_only_observable_effects,
                    (
                        "generic-method-descriptor-validation-observation",
                        "generic-recursion-entry-and-restore-observation",
                        "generic-function-result-validation-observation",
                    ),
                )
                self.assertEqual(len(ir.source_slices), 15)
                self.assertEqual(len(ir.observable_preconditions), 3)
                self.assertEqual(len(ir.generic_path_predicates), 2)
                self.assertTrue(all(
                    direction == "false"
                    for _condition, direction in ir.generic_path_predicates
                ))

    def test_unselected_python_frame_body_does_not_change_slice(self) -> None:
        override = self._override_file(
            "Python/bytecodes.c",
            "\n            frame->return_offset = INSTRUCTION_SIZE;",
            "\n            frame->return_offset = INSTRUCTION_SIZE + 0;",
        )
        changed = build_method_descriptor_call_construction_report(
            self.cpython_root, bytecodes_source=override
        )
        before = self._generic_binding(self.report)
        after = self._generic_binding(changed)
        self.assertEqual(
            (
                before.source_effect_semantic_hash,
                before.atomic_contract_hash,
                before.interprocedural_binding_hash,
                before.source_content_hash,
                before.selected_source_spans,
            ),
            (
                after.source_effect_semantic_hash,
                after.atomic_contract_hash,
                after.interprocedural_binding_hash,
                after.source_content_hash,
                after.selected_source_spans,
            ),
        )
        self.assertEqual(
            {
                row.variant_id: (
                    row.observable_ir.semantic_sha256,
                    row.observable_ir.binding_sha256,
                )
                for row in self.report.rules
            },
            {
                row.variant_id: (
                    row.observable_ir.semantic_sha256,
                    row.observable_ir.binding_sha256,
                )
                for row in changed.rules
            },
        )

    def test_selected_constructor_mutation_fails_closed(self) -> None:
        override = self._override_file(
            "Objects/descrobject.c",
            "            vectorcall = method_vectorcall_FASTCALL;",
            "            vectorcall = method_vectorcall_NOARGS;",
        )
        with self.assertRaisesRegex(
            CacheConstructionError,
            "observable payload|vectorcall route|incomplete|ambiguous",
        ):
            build_method_descriptor_call_construction_report(
                self.cpython_root,
                source_overrides={"Objects/descrobject.c": override},
            )

    def test_selected_payload_mutation_fails_closed(self) -> None:
        original = (
            "            PyObject *res_o = "
            "_PyCallMethodDescriptorFast_StackRef(\n"
            "                callable,\n"
            "                cfunc,\n"
            "                self,\n"
            "                arguments,\n"
            "                total_args\n"
            "            );"
        )
        mutated = original.replace(
            "                arguments,\n",
            "                arguments + 1,\n",
        )
        override = self._override_file(
            "Python/bytecodes.c", original, mutated
        )
        with self.assertRaises(CacheConstructionError):
            build_method_descriptor_call_construction_report(
                self.cpython_root, bytecodes_source=override
            )

    def test_guard_after_action_fails_closed(self) -> None:
        original = (
            "            _GUARD_CALLABLE_METHOD_DESCRIPTOR_FAST +\n"
            "            _CALL_METHOD_DESCRIPTOR_FAST +"
        )
        mutated = (
            "            _CALL_METHOD_DESCRIPTOR_FAST +\n"
            "            _GUARD_CALLABLE_METHOD_DESCRIPTOR_FAST +"
        )
        override = self._override_file(
            "Python/bytecodes.c", original, mutated
        )
        with self.assertRaises(CacheConstructionError):
            build_method_descriptor_call_construction_report(
                self.cpython_root, bytecodes_source=override
            )


if __name__ == "__main__":
    unittest.main()
