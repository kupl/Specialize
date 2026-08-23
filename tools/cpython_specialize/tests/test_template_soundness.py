from __future__ import annotations

import unittest
from pathlib import Path
import tempfile

from tools.cpython_specialize.templates.registry import registered_extraction_adapters
from tools.cpython_specialize.templates.proof_validation import (
    _positive_dispatch_theorem,
)
from tools.cpython_specialize.templates.template_soundness import (
    SoundnessKind,
    TemplateSoundnessError,
    selected_theorem_variant,
    soundness_for,
    template_soundness_report,
    template_soundness_inventory,
    validate_generated_template_instantiation,
    validate_template_soundness_report,
    validate_template_soundness_inventory,
)


class TemplateSoundnessTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.project_root = Path(__file__).resolve().parents[3]

    def test_inventory_is_exhaustive_and_theorems_exist(self) -> None:
        validate_template_soundness_inventory(self.project_root)
        self.assertEqual(
            {entry.template_id for entry in template_soundness_inventory()},
            {template.template_id for template in registered_extraction_adapters()},
        )

    def test_positive_validator_accepts_each_call_frame_theorem_variant(
        self,
    ) -> None:
        for theorem in (
            "dispatch_call_py_exact_args_matches_generic",
            "dispatch_call_bound_method_exact_args_matches_generic",
            "dispatch_call_py_general_matches_generic",
            "dispatch_call_bound_method_general_matches_generic",
        ):
            with self.subTest(theorem=theorem):
                source = f"""
Theorem extracted_conditional_contextual_refinement :
  forall input,
    contextual_refinement (dispatch input) (generic input).
Proof.
  intros input. apply {theorem}.
Qed.
"""
                _positive_dispatch_theorem(
                    source,
                    "call.python-function-frame-entry.v1",
                )

    def test_positive_validator_follows_local_conditional_refinement(self) -> None:
        source = """
Theorem extracted_conditional_contextual_refinement :
  forall input,
    contextual_refinement (specialized input) (generic input).
Proof.
  intros input.
  apply CPythonSpecialization.conditional_contextual_refinement.
Qed.

Theorem extracted_input_dispatch_matches_generic :
  forall input,
    contextual_refinement (dispatch input) (generic input).
Proof. exact extracted_conditional_contextual_refinement. Qed.

Theorem extracted_dispatch_matches_generic :
  forall input,
    contextual_refinement (dispatch input) (generic input).
Proof. exact extracted_conditional_contextual_refinement. Qed.
"""
        name, _, _ = _positive_dispatch_theorem(source)
        self.assertEqual(name, "extracted_dispatch_matches_generic")

    def test_positive_validator_accepts_source_bound_guard_case_split(self) -> None:
        source = """
Definition generic_path_binding_sha256 : string := "source-bound".
Theorem extracted_conditional_contextual_refinement :
  forall input,
    contextual_refinement (extracted_dispatch input) (generic input).
Proof.
  intros input.
  unfold extracted_dispatch, extracted_generic.
  destruct (guard input); reflexivity.
Qed.
"""
        name, _, _ = _positive_dispatch_theorem(source)
        self.assertEqual(
            name, "extracted_conditional_contextual_refinement"
        )

    def test_positive_validator_prefers_named_conditional_theorem(self) -> None:
        source = """
Theorem extracted_conditional_contextual_refinement :
  forall input,
    contextual_refinement (extracted_dispatch input) (generic input).
Proof. apply CPythonSpecialization.conditional_contextual_refinement. Qed.
Theorem extracted_state_dispatch_refinement :
  forall input,
    contextual_refinement (extracted_dispatch input) (generic input).
Proof. exact extracted_conditional_contextual_refinement. Qed.
"""
        name, _, _ = _positive_dispatch_theorem(source)
        self.assertEqual(
            name, "extracted_conditional_contextual_refinement"
        )

    def test_call_kw_python_soundness_selects_direct_and_bound_variants(
        self,
    ) -> None:
        entry = soundness_for("call.keyword-python-frame-entry.v1")
        self.assertEqual(len(entry.theorem_variants), 3)
        for variant in entry.theorem_variants:
            with self.subTest(theorem=variant.theorem_name):
                validate_generated_template_instantiation(
                    entry.template_id,
                    "\n".join(
                        entry.generated_markers + variant.generated_markers
                    ),
                    project_root=self.project_root,
                )

    def test_load_attr_soundness_selects_each_dependency_artifact(self) -> None:
        entry = soundness_for("load-attr.versioned-direct-cache.v1")
        expected = {
            "LoadAttrInstanceValue.vo",
            "LoadAttrSlot.vo",
            "LoadAttrWithHint.vo",
            "LoadAttrModule.vo",
            "Specialization.vo",
        }
        selected = set()
        for variant in entry.theorem_variants:
            with self.subTest(theorem=variant.theorem_name):
                source = "\n".join(
                    entry.generated_markers + variant.generated_markers
                )
                actual = selected_theorem_variant(entry, source)
                self.assertIsNotNone(actual)
                selected.add(Path(actual.dependency_kernel_artifact).name)
        self.assertEqual(selected, expected)

    def test_compact_int_uses_structural_parameterized_theorem(self) -> None:
        entry = soundness_for("pure.exact-compact-int-binary.v1")
        self.assertIs(
            entry.soundness_kind,
            SoundnessKind.STRUCTURAL_PARAMETERIZED,
        )
        self.assertEqual(
            entry.theorem_name,
            "CompactIntBinaryTemplate.conditional_contextual_refinement",
        )
        self.assertEqual(
            entry.certificate_kind,
            "CompactIntBinaryTemplate.Instance",
        )
        self.assertEqual(len(entry.source_sha256(self.project_root) or ""), 64)

    def test_generated_add_int_instantiates_recorded_theorem(self) -> None:
        source = (
            self.project_root
            / "sequential/cpython_add_int/generated/BinaryOpAddIntExtracted.v"
        ).read_text()
        entry = validate_generated_template_instantiation(
            "pure.exact-compact-int-binary.v1",
            source,
            project_root=self.project_root,
        )
        self.assertIs(
            entry.soundness_kind,
            SoundnessKind.STRUCTURAL_PARAMETERIZED,
        )

    def test_float_binary_uses_structural_parameterized_theorem(self) -> None:
        for template_id in (
            "pure.exact-float-binary.v1",
            "pure.exact-float-consuming-binary.v1",
        ):
            with self.subTest(template_id=template_id):
                entry = soundness_for(template_id)
                self.assertIs(
                    entry.soundness_kind,
                    SoundnessKind.STRUCTURAL_PARAMETERIZED,
                )
                self.assertEqual(
                    entry.theorem_name,
                    (
                        "ExactFloatBinaryTemplate."
                        "conditional_contextual_refinement"
                    ),
                )
                self.assertEqual(
                    entry.certificate_kind,
                    "ExactFloatBinaryTemplate.Instance",
                )
                self.assertEqual(
                    len(entry.source_sha256(self.project_root) or ""),
                    64,
                )

    def test_consuming_exact_int_uses_structural_parameterized_theorem(self) -> None:
        entry = soundness_for("pure.exact-int-consuming-binary.v1")
        self.assertIs(
            entry.soundness_kind,
            SoundnessKind.STRUCTURAL_PARAMETERIZED,
        )
        self.assertEqual(
            entry.theorem_name,
            "ExactIntBinaryTemplate.conditional_contextual_refinement",
        )
        self.assertEqual(
            entry.certificate_kind,
            "ExactIntBinaryTemplate.Instance",
        )

    def test_consuming_exact_int_marker_tamper_is_consumer_local(self) -> None:
        exact_entry = soundness_for("pure.exact-int-consuming-binary.v1")
        exact_source = "\n".join(exact_entry.generated_markers)
        changed = exact_source.replace(
            "ExactIntBinaryTemplate.dispatch_matches_generic",
            "ExactIntBinaryTemplate.changed_dispatch_observation",
        )
        with self.assertRaisesRegex(
            TemplateSoundnessError, "omits soundness dependency"
        ):
            validate_generated_template_instantiation(
                "pure.exact-int-consuming-binary.v1",
                changed,
                project_root=self.project_root,
            )
        float_entry = soundness_for("pure.exact-float-consuming-binary.v1")
        sibling = validate_generated_template_instantiation(
            "pure.exact-float-consuming-binary.v1",
            "\n".join(float_entry.generated_markers),
            project_root=self.project_root,
        )
        self.assertIs(
            sibling.soundness_kind,
            SoundnessKind.STRUCTURAL_PARAMETERIZED,
        )

    def test_generated_float_rules_instantiate_recorded_theorem(self) -> None:
        generated = self.project_root / "sequential/cpython_float_binary/generated"
        for filename in (
            "BinaryOpAddFloatExtracted.v",
            "BinaryOpMultiplyFloatExtracted.v",
            "BinaryOpSubtractFloatExtracted.v",
        ):
            with self.subTest(filename=filename):
                entry = validate_generated_template_instantiation(
                    "pure.exact-float-binary.v1",
                    (generated / filename).read_text(),
                    project_root=self.project_root,
                )
                self.assertIs(
                    entry.soundness_kind,
                    SoundnessKind.STRUCTURAL_PARAMETERIZED,
                )

    def test_source_paths_use_generic_composition_with_legacy_variants(
        self,
    ) -> None:
        expected = {
            "truthiness.exact-value.v1": (
                "CPythonToBool.dispatch_with_stack_matches_generic",
                "CPythonToBool.truth_kind+truth_stack_protocol",
            ),
            "subscript.direct.v1": (
                "CPythonSubscript.dispatch_matches_generic",
                "CPythonSubscript.subscript_kind",
            ),
            "load-super-attr.compiler-certified-context.v1": (
                "CPythonLoadSuperAttr.dispatch_matches_generic",
                "LoadSuperAttrConstructionExtracted.InstalledInput",
            ),
            "iterator.get-iter-ordered-marker.v1": (
                "CPythonGetIter.dispatch_get_iter_matches_generic",
                "GetIterConstructionExtracted.InstalledInput",
            ),
            "iterator.for-iter-tagged-dispatch.v1": (
                "CPythonForIter.dispatch_for_iter_matches_generic",
                "ForIterConstructionExtracted.InstalledInput",
            ),
            "send.ordered-dispatch.v1": (
                "CPythonSend.dispatch_send_matches_generic",
                "SendConstructionExtracted.InstalledInput",
            ),
            "mutation.store-subscr-direct.v1": (
                "CPythonStoreSubscr.dispatch_store_subscr_matches_generic",
                "StoreSubscrConstructionExtracted.InstalledInput",
            ),
            "control-flow.backward-transfer.v1": (
                "CPythonControlFlow.dispatch_control_matches_generic",
                "ControlFlowConstructionExtracted.InstalledInput",
            ),
            "control-flow.resume-maintenance.v1": (
                "CPythonControlFlow.dispatch_control_matches_generic",
                "ControlFlowConstructionExtracted.InstalledInput",
            ),
            "membership.exact-container-direct.v1": (
                "CPythonContainsOp.dispatch_contains_matches_generic",
                "ContainsOpConstructionExtracted.InstalledInput",
            ),
            "binary.unicode-add-exact.v1": (
                "CPythonUnicodeAdd.dispatch_unicode_add_matches_generic",
                "UnicodeAddConstructionExtracted.InstalledInput",
            ),
            "load-global.ordered-cache-lookup.v1": (
                "CPythonLoadGlobal.dispatch_load_global_matches_generic",
                "LoadGlobalConstructionExtracted.InstalledInput",
            ),
        }
        for template_id, (theorem, _legacy_certificate) in expected.items():
            with self.subTest(template_id=template_id):
                entry = soundness_for(template_id)
                self.assertIs(
                    entry.soundness_kind,
                    SoundnessKind.STRUCTURAL_PARAMETERIZED,
                )
                self.assertEqual(
                    entry.theorem_name,
                    "CPythonSpecialization.conditional_contextual_refinement",
                )
                self.assertIn(
                    theorem,
                    {variant.theorem_name for variant in entry.theorem_variants},
                )
                self.assertEqual(
                    entry.certificate_kind,
                    "ProofObligations+GenericPathIR",
                )

        generated_cases = (
            (
                "truthiness.exact-value.v1",
                "sequential/cpython_to_bool/generated/ToBoolIntExtracted.v",
            ),
            (
                "subscript.direct.v1",
                "sequential/cpython_subscr/generated/"
                "BinaryOpSubscrListIntExtracted.v",
            ),
            (
                "load-super-attr.compiler-certified-context.v1",
                "sequential/cpython_load_super_attr/generated/"
                "LoadSuperAttrAttrExtracted.v",
            ),
            (
                "iterator.get-iter-ordered-marker.v1",
                "sequential/cpython_get_iter/generated/"
                "GetIterSelfExtracted.v",
            ),
            (
                "iterator.for-iter-tagged-dispatch.v1",
                "sequential/cpython_for_iter/generated/"
                "ForIterListExtracted.v",
            ),
            (
                "send.ordered-dispatch.v1",
                "sequential/cpython_send/generated/SendGenExtracted.v",
            ),
            (
                "mutation.store-subscr-direct.v1",
                "sequential/cpython_store_subscr/generated/"
                "StoreSubscrDictExtracted.v",
            ),
            (
                "control-flow.backward-transfer.v1",
                "sequential/cpython_control_flow/generated/"
                "JumpBackwardJitExtracted.v",
            ),
            (
                "control-flow.resume-maintenance.v1",
                "sequential/cpython_control_flow/generated/"
                "ResumeCheckExtracted.v",
            ),
            (
                "membership.exact-container-direct.v1",
                "sequential/cpython_contains_op/generated/"
                "ContainsOpDictExtracted.v",
            ),
            (
                "binary.unicode-add-exact.v1",
                "sequential/cpython_unicode_add/generated/"
                "BinaryOpAddUnicodeExtracted.v",
            ),
            (
                "load-global.ordered-cache-lookup.v1",
                "sequential/cpython_load_global/generated/"
                "LoadGlobalModuleExtracted.v",
            ),
        )
        for template_id, relative in generated_cases:
            with self.subTest(generated=relative):
                entry = validate_generated_template_instantiation(
                    template_id,
                    (self.project_root / relative).read_text(),
                    project_root=self.project_root,
                )
                self.assertIs(
                    entry.soundness_kind,
                    SoundnessKind.STRUCTURAL_PARAMETERIZED,
                )

    def test_float_consumer_tamper_is_isolated_from_sibling(self) -> None:
        generated = self.project_root / "sequential/cpython_float_binary/generated"
        add_source = (generated / "BinaryOpAddFloatExtracted.v").read_text()
        multiply_source = (
            generated / "BinaryOpMultiplyFloatExtracted.v"
        ).read_text()
        tampered_add = add_source.replace(
            "ExactFloatBinaryTemplate.dispatch_matches_generic",
            "ExactFloatBinaryTemplate.changed_dispatch_observation",
        )
        with self.assertRaisesRegex(
            TemplateSoundnessError, "omits soundness dependency"
        ):
            validate_generated_template_instantiation(
                "pure.exact-float-binary.v1",
                tampered_add,
                project_root=self.project_root,
            )
        sibling = validate_generated_template_instantiation(
            "pure.exact-float-binary.v1",
            multiply_source,
            project_root=self.project_root,
        )
        self.assertIs(
            sibling.soundness_kind,
            SoundnessKind.STRUCTURAL_PARAMETERIZED,
        )

    def test_missing_instance_or_theorem_fails_closed(self) -> None:
        source = (
            self.project_root
            / "sequential/cpython_add_int/generated/BinaryOpAddIntExtracted.v"
        ).read_text()
        changed = source.replace(
            "CompactIntBinaryTemplate.proof_obligations",
            "CompactIntBinaryTemplate.removed_obligations",
        )
        with self.assertRaisesRegex(
            TemplateSoundnessError, "omits soundness dependency"
        ):
            validate_generated_template_instantiation(
                "pure.exact-compact-int-binary.v1",
                changed,
                project_root=self.project_root,
            )

    def test_rule_local_certificate_tamper_is_isolated(self) -> None:
        sibling_source = (
            self.project_root
            / "sequential/cpython_add_int/generated/BinaryOpAddIntExtracted.v"
        ).read_text()
        tampered_consumer = sibling_source.replace(
            "CompactIntBinaryTemplate.dispatch_matches_generic",
            "CompactIntBinaryTemplate.changed_dispatch_observation",
        )
        with self.assertRaisesRegex(
            TemplateSoundnessError, "omits soundness dependency"
        ):
            validate_generated_template_instantiation(
                "pure.exact-compact-int-binary.v1",
                tampered_consumer,
                project_root=self.project_root,
            )
        sibling = validate_generated_template_instantiation(
            "pure.exact-compact-int-binary.v1",
            sibling_source,
            project_root=self.project_root,
        )
        self.assertIs(
            sibling.soundness_kind,
            SoundnessKind.STRUCTURAL_PARAMETERIZED,
        )

    def test_theorem_source_tamper_only_rejects_its_consumers(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            common = root / "sequential/cpython_common"
            common.mkdir(parents=True)
            compact_theorem = common / "PureBinaryTemplate.v"
            compact_theorem.write_text(
                "Theorem conditional_contextual_refinement : True. "
                "Proof. exact I. Qed.\n"
            )
            (common / "FloatBinaryTemplate.v").write_text(
                "Theorem conditional_contextual_refinement : True. "
                "Proof. exact I. Qed.\n"
            )
            (common / "Specialization.v").write_text(
                "Theorem conditional_contextual_refinement : True. "
                "Proof. exact I. Qed.\n"
            )
            compact_source = "\n".join(
                soundness_for(
                    "pure.exact-compact-int-binary.v1"
                ).generated_markers
            )
            generic_source = "\n".join(
                soundness_for(
                    "pure.exact-float-binary.v1"
                ).generated_markers
            )
            validate_generated_template_instantiation(
                "pure.exact-compact-int-binary.v1",
                compact_source,
                project_root=root,
            )
            validate_generated_template_instantiation(
                "pure.exact-float-binary.v1",
                generic_source,
                project_root=root,
            )
            compact_theorem.write_text("Definition unrelated := True.\n")
            with self.assertRaisesRegex(
                TemplateSoundnessError, "theorem is not declared"
            ):
                validate_generated_template_instantiation(
                    "pure.exact-compact-int-binary.v1",
                    compact_source,
                    project_root=root,
                )
            validate_generated_template_instantiation(
                "pure.exact-float-binary.v1",
                generic_source,
                project_root=root,
            )
            report = template_soundness_report(root)
            statuses = {
                item["template_id"]: item["validation_status"]
                for item in report["entries"]
            }
            self.assertEqual(
                statuses["pure.exact-compact-int-binary.v1"], "invalid"
            )
            self.assertEqual(
                statuses["pure.exact-float-binary.v1"], "valid"
            )

    def test_unknown_template_has_no_implicit_fallback(self) -> None:
        with self.assertRaisesRegex(
            TemplateSoundnessError, "not uniquely registered"
        ):
            soundness_for("new.unreviewed-template.v1")

    def test_report_binds_mapping_and_theorem_source_hashes(self) -> None:
        report = template_soundness_report(self.project_root)
        validate_template_soundness_report(report, self.project_root)
        self.assertEqual(len(report["report_id"]), 64)
        entries = report["entries"]
        self.assertEqual(len(entries), len(registered_extraction_adapters()))
        self.assertTrue(
            all(item["validation_status"] == "valid" for item in entries)
        )
        compact = next(
            item
            for item in entries
            if item["template_id"] == "pure.exact-compact-int-binary.v1"
        )
        self.assertEqual(
            compact["theorem_name"],
            "CompactIntBinaryTemplate.conditional_contextual_refinement",
        )
        self.assertEqual(len(compact["theorem_source_sha256"]), 64)

    def test_report_mapping_tamper_fails_closed(self) -> None:
        report = template_soundness_report(self.project_root)
        report["entries"][0]["theorem_name"] = "silently_changed"
        with self.assertRaisesRegex(
            TemplateSoundnessError, "differs from the registered theorems"
        ):
            validate_template_soundness_report(report, self.project_root)


if __name__ == "__main__":
    unittest.main()
