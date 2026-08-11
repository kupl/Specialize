from __future__ import annotations

from dataclasses import replace
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
import shlex

from tools.cpython_specialize.extractor import analyze_cpython, extract_from_session
from tools.cpython_specialize.installations import build_installation_report
from tools.cpython_specialize.templates.artifacts import ArtifactTarget
from tools.cpython_specialize.templates.artifacts import artifact_for_plan
from tools.cpython_specialize.templates.evidence import generic_operation_evidence
from tools.cpython_specialize.templates.instantiate import instantiate_rocq
from tools.cpython_specialize.templates.pipeline import build_proof_plan
from tools.cpython_specialize.templates.parameterized_artifacts import (
    ParameterizedArtifactError,
    artifact_identity_for_plan,
    parameterize_artifact,
    route_rule_artifact,
)
from tools.cpython_specialize.templates.schema import (
    ExtractionStatus,
    MatchStatus,
    PROOF_PLAN_SCHEMA_VERSION,
    ProofClaimKind,
    ProofPlan,
    ProofStatus,
    TrustStatus,
)


def _plan(*, line: int = 40, opcode: str = "RULE", number: int = 1) -> ProofPlan:
    return ProofPlan(
        schema_version=PROOF_PLAN_SCHEMA_VERSION,
        opcode=opcode,
        opcode_number=number,
        source_version="3.test",
        source_commit="a" * 40,
        source_file="Python/bytecodes.c",
        source_line=line,
        nsir_fingerprint="nsir-0123456789abcdef",
        template_id="test.family.v1",
        template_bindings=(("kind", "same-variant"),),
        extraction_status=ExtractionStatus.OK,
        match_status=MatchStatus.UNIQUE,
        proof_status=ProofStatus.OPEN,
        trust_status=TrustStatus.CONTRACTS_USED,
        obligations=("guard-sufficiency",),
        contracts=(),
        profile_exclusions=(),
        source_evidence=("source:fixture",),
        diagnostics=(),
        rocq_backend="test",
        generated_rocq=None,
        kernel_artifact=None,
        shadow_status="pending",
        claim_kind=ProofClaimKind.REFINEMENT,
    )


class ParameterizedArtifactTests(unittest.TestCase):
    def test_identity_is_alpha_invariant_but_source_specific(self) -> None:
        original = _plan()
        renamed = replace(original, opcode="RENAMED_RULE", opcode_number=65535)
        moved = replace(original, source_line=41)
        self.assertEqual(
            artifact_identity_for_plan(original),
            artifact_identity_for_plan(renamed),
        )
        self.assertNotEqual(
            artifact_identity_for_plan(original),
            artifact_identity_for_plan(moved),
        )

    def test_dependency_slice_is_cloned_and_kernel_compiles(self) -> None:
        repository = Path(__file__).resolve().parents[3]
        rocq = repository / "_opam/bin/rocq"
        if not rocq.is_file():
            self.skipTest(f"Rocq is not installed: {rocq}")

        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "generated").mkdir()
            (root / "proof").mkdir()
            (root / "proof/Specialized.v").write_text(
                "From Demo.generated Require Import Rule.\n"
                "Module Specialized.\n"
                "Definition value : nat := Rule.value.\n"
                "End Specialized.\n"
            )
            (root / "proof/Family.v").write_text(
                "From Demo.generated Require Import Rule.\n"
                "From Demo.proof Require Import Specialized.\n"
                "Module Family.\n"
                "Theorem linked : Specialized.value = Rule.value.\n"
                "Proof. reflexivity. Qed.\n"
                "End Family.\n"
            )
            (root / ".Makefile.coq.d").write_text(
                "./proof/Family.vo: ./proof/Specialized.vo "
                "./generated/Rule.vo\n"
                "./proof/Specialized.vo: ./generated/Rule.vo\n"
            )
            generated_source = (
                "Module Rule.\n"
                "Definition value : nat := 7.\n"
                "Theorem value_ok : value = 7.\n"
                "Proof. reflexivity. Qed.\n"
                "End Rule.\n"
            )
            canonical = ArtifactTarget(
                generated_rocq="generated/Rule.v",
                kernel_artifact="proof/Family.vo",
            )
            (root / canonical.generated_rocq).write_text(generated_source)
            direct = route_rule_artifact(
                plan=_plan(line=40),
                canonical=canonical,
                generated_source=generated_source,
                project_root=root,
                artifact_owners={},
                owner="FIRST_RULE",
            )
            self.assertEqual(direct.target, canonical)
            self.assertEqual(len(direct.outputs), 1)
            materialized = route_rule_artifact(
                plan=_plan(line=41),
                canonical=canonical,
                generated_source=generated_source,
                project_root=root,
                artifact_owners={canonical.generated_rocq: "FIRST_RULE"},
                owner="SECOND_RULE",
            )
            self.assertEqual(len(materialized.outputs), 3)
            self.assertIn("__artifact_", materialized.target.generated_rocq)
            self.assertIn("__artifact_", materialized.target.kernel_artifact)
            for relative, source in materialized.outputs:
                path = root / relative
                path.write_text(source)
                self.assertNotRegex(source, r"\b(?:Rule|Specialized|Family)\b")

            generated = root / materialized.target.generated_rocq
            specialized = next(
                root / path
                for path, _ in materialized.outputs
                if "/Specialized__artifact_" in path
            )
            kernel = Path(materialized.target.kernel_artifact).with_suffix(".v")
            for source in (generated, specialized, root / kernel):
                subprocess.run(
                    [str(rocq), "compile", "-Q", str(root), "Demo", str(source)],
                    cwd=root,
                    check=True,
                    capture_output=True,
                    text=True,
                    timeout=30,
                )
            self.assertTrue((root / materialized.target.kernel_artifact).is_file())

    def test_prior_revision_on_disk_collision_is_parameterized(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "generated").mkdir()
            (root / "proof").mkdir()
            (root / "generated/Rule.v").write_text(
                "Module Rule. Definition value : nat := 3. End Rule.\n"
            )
            (root / "proof/Specialized.v").write_text(
                "From Demo.generated Require Import Rule.\n"
                "Module Specialized. Definition value := Rule.value. "
                "End Specialized.\n"
            )
            (root / "proof/Family.v").write_text(
                "From Demo.proof Require Import Specialized.\n"
                "Module Family. Definition value := Specialized.value. "
                "End Family.\n"
            )
            (root / ".Makefile.coq.d").write_text(
                "./proof/Family.vo: ./proof/Specialized.vo\n"
                "./proof/Specialized.vo: ./generated/Rule.vo\n"
            )
            routed = route_rule_artifact(
                plan=_plan(),
                canonical=ArtifactTarget(
                    generated_rocq="generated/Rule.v",
                    kernel_artifact="proof/Family.vo",
                ),
                generated_source=(
                    "Module Rule. Definition value : nat := 7. End Rule.\n"
                ),
                project_root=root,
                artifact_owners={},
                owner="FRESH_REVISION_RULE",
            )
            self.assertIn("__artifact_", routed.target.generated_rocq)
            self.assertEqual(len(routed.outputs), 3)

    def test_off_path_source_override_is_cloned_transitively(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "generated").mkdir()
            (root / "proof").mkdir()
            (root / "proof/Header.v").write_text(
                "From Demo.generated Require Import Aux.\n"
                "Module HeaderSig. Definition value := Aux.value. End HeaderSig.\n"
            )
            (root / "proof/Specialized.v").write_text(
                "From Demo.generated Require Import Rule.\n"
                "From Demo.proof Require Import Header.\n"
                "Module Specialized. Definition value := "
                "Rule.value + HeaderSig.value. End Specialized.\n"
            )
            (root / "proof/Family.v").write_text(
                "From Demo.proof Require Import Specialized.\n"
                "Module Family. Definition value := Specialized.value. "
                "End Family.\n"
            )
            (root / ".Makefile.coq.d").write_text(
                "./proof/Family.vo: ./proof/Specialized.vo\n"
                "./proof/Specialized.vo: "
                "./generated/Rule.vo ./proof/Header.vo\n"
                "./proof/Header.vo: ./generated/Aux.vo\n"
            )

            materialized = parameterize_artifact(
                plan=_plan(),
                canonical=ArtifactTarget(
                    generated_rocq="generated/Rule.v",
                    kernel_artifact="proof/Family.vo",
                ),
                generated_source=(
                    "Module Rule. Definition value : nat := 7. End Rule.\n"
                ),
                project_root=root,
                source_overrides={
                    "generated/Aux.v": (
                        "Module Aux. Definition value : nat := 11. End Aux.\n"
                    )
                },
            )

        paths = tuple(path for path, _ in materialized.outputs)
        self.assertEqual(len(paths), 5)
        self.assertTrue(
            any("/Aux__artifact_" in f"/{path}" for path in paths)
        )
        specialized = next(
            source
            for path, source in materialized.outputs
            if "/Specialized__artifact_" in f"/{path}"
        )
        self.assertIn("Header__artifact_", specialized)
        self.assertNotIn("Require Import Header.", specialized)
        header = next(
            source
            for path, source in materialized.outputs
            if "/Header__artifact_" in f"/{path}"
        )
        self.assertIn("Aux__artifact_", header)
        self.assertNotIn("Require Import Aux.", header)

    def test_missing_kernel_dependency_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / ".Makefile.coq.d").write_text(
                "./proof/Family.vo: ./proof/Unrelated.vo\n"
            )
            with self.assertRaisesRegex(
                ParameterizedArtifactError, "does not depend"
            ):
                parameterize_artifact(
                    plan=_plan(),
                    canonical=ArtifactTarget(
                        generated_rocq="generated/Rule.v",
                        kernel_artifact="proof/Family.vo",
                    ),
                    generated_source="Module Rule. End Rule.\n",
                    project_root=root,
                )

    def test_direct_rule_certificates_are_structural_and_rule_local(self) -> None:
        cases = (
            (
                "subscript.direct.v1",
                (("subscript_kind", "KExactDict"),),
                "sequential/cpython_subscr/generated/CurrentSubscriptExtracted.v",
                "sequential/cpython_subscr/SubscriptRuleCRISProof__artifact_",
                "CRIS.cpython_subscr.generated Require Import "
                "CurrentSubscriptExtracted__artifact_",
                "CPython.BINARY_OP_SUBSCR_DICT.dispatch",
            ),
            (
                "truthiness.exact-value.v1",
                (("truth_kind", "KIntExact"),),
                "sequential/cpython_to_bool/generated/CurrentTruthExtracted.v",
                "sequential/cpython_to_bool/ToBoolRuleCRISProof__artifact_",
                "CRIS.cpython_to_bool.generated Require Import "
                "CurrentTruthExtracted__artifact_",
                "CPython.TO_BOOL_INT.dispatch",
            ),
            (
                "sequence.unpack-exact-list.v1",
                (
                    ("sequence_container", "exact-list"),
                    ("sequence_arity_mode", "dynamic"),
                    ("sequence_fixed_arity", ""),
                ),
                (
                    "sequential/cpython_unpack_tuple/generated/"
                    "CurrentUnpackExtracted.v"
                ),
                (
                    "sequential/cpython_unpack_tuple/"
                    "UnpackRuleCRISProof__artifact_"
                ),
                "CRIS.cpython_unpack_tuple.generated Require Import "
                "CurrentUnpackExtracted__artifact_",
                "CPython.UNPACK_SEQUENCE_LIST.dispatch",
            ),
            (
                "call.python-function-frame-entry.v1",
                (("call_frame_kind", "DirectExact"),),
                (
                    "sequential/cpython_call/generated/"
                    "CurrentCallFrameExtracted.v"
                ),
                "sequential/cpython_call/CallRuleCRISProof__artifact_",
                "CRIS.cpython_call.generated Require Import "
                "CurrentCallFrameExtracted__artifact_",
                "CPython.CALL.rule-local.dispatch",
            ),
            (
                "call.non-python-general-vectorcall.v1",
                (("call_non_python_kind", "GeneralVectorcall"),),
                (
                    "sequential/cpython_call/generated/"
                    "CurrentCallNonPyExtracted.v"
                ),
                "sequential/cpython_call/CallRuleCRISProof__artifact_",
                "CRIS.cpython_call.generated Require Import "
                "CurrentCallNonPyExtracted__artifact_",
                "CPython.CALL.rule-local.dispatch",
            ),
            (
                "call.exact-cfunction-fastcall.v1",
                (("call_builtin_kind", "BuiltinFast"),),
                (
                    "sequential/cpython_call/generated/"
                    "CurrentCallBuiltinExtracted.v"
                ),
                "sequential/cpython_call/CallRuleCRISProof__artifact_",
                "CRIS.cpython_call.generated Require Import "
                "CurrentCallBuiltinExtracted__artifact_",
                "CPython.CALL.rule-local.dispatch",
            ),
            (
                "call.exact-method-descriptor.v1",
                (("call_method_descriptor_kind", "MethodDescriptorO"),),
                (
                    "sequential/cpython_call/generated/"
                    "CurrentCallMethodExtracted.v"
                ),
                "sequential/cpython_call/CallRuleCRISProof__artifact_",
                "CRIS.cpython_call.generated Require Import "
                "CurrentCallMethodExtracted__artifact_",
                "CPython.CALL.rule-local.dispatch",
            ),
            (
                "call.exact-builtin-class-one-arg.v1",
                (("call_fixed_purpose_kind", "CallTypeOne"),),
                (
                    "sequential/cpython_call/generated/"
                    "CurrentCallOneArgExtracted.v"
                ),
                "sequential/cpython_call/CallRuleCRISProof__artifact_",
                "CRIS.cpython_call.generated Require Import "
                "CurrentCallOneArgExtracted__artifact_",
                "CPython.CALL.rule-local.dispatch",
            ),
            (
                "call.fixed-purpose-native-one-arg.v1",
                (("call_fixed_purpose_kind", "CallLen"),),
                (
                    "sequential/cpython_call/generated/"
                    "CurrentCallFixedPurposeExtracted.v"
                ),
                "sequential/cpython_call/CallRuleCRISProof__artifact_",
                "CRIS.cpython_call.generated Require Import "
                "CurrentCallFixedPurposeExtracted__artifact_",
                "CPython.CALL.rule-local.dispatch",
            ),
        )
        with tempfile.TemporaryDirectory() as temporary:
            for index, (
                template_id,
                bindings,
                generated_path,
                certificate_prefix,
                expected_import,
                expected_function_name,
            ) in enumerate(cases):
                plan = replace(
                    _plan(line=100 + index),
                    template_id=template_id,
                    template_bindings=bindings,
                )
                canonical = ArtifactTarget(
                    generated_rocq=generated_path,
                    kernel_artifact="unused/FamilyProof.vo",
                )
                module = Path(generated_path).stem
                routed = route_rule_artifact(
                    plan=plan,
                    canonical=canonical,
                    generated_source=f"Module {module}. End {module}.\n",
                    project_root=Path(temporary),
                    artifact_owners={},
                    owner=f"ALPHA_RENAMED_RULE_{index}",
                )

                self.assertEqual(len(routed.outputs), 2)
                self.assertTrue(
                    routed.target.kernel_artifact.startswith(certificate_prefix)
                )
                certificate_source = next(
                    source
                    for path, source in routed.outputs
                    if path != routed.target.generated_rocq
                )
                self.assertIn(expected_import, certificate_source)
                self.assertIn(expected_function_name, certificate_source)
                self.assertNotIn("SiblingExtracted", certificate_source)
                self.assertNotIn("Header", certificate_source)
                self.assertNotIn("ConstructionExtracted", certificate_source)
                self.assertNotIn("ALPHA_RENAMED_RULE", certificate_source)
                if template_id == "sequence.unpack-exact-list.v1":
                    self.assertIn(
                        "Ret (dispatch_unpack_list arg.1 arg.2)",
                        certificate_source,
                    )
                    self.assertNotIn(
                        "CPythonSpecialization.dispatch",
                        certificate_source,
                    )
                if template_id == "sequence.unpack-exact-tuple.v1":
                    self.assertIn(
                        ".extracted_dispatch arg.1 arg.2)",
                        certificate_source,
                    )
                    self.assertIn(
                        "extracted_dispatch_matches_generic",
                        certificate_source,
                    )
                    self.assertNotIn(
                        "extracted_framework_dispatch_matches_generic",
                        certificate_source,
                    )

    def test_direct_rule_certificate_unknown_kind_fails_closed(self) -> None:
        plan = replace(
            _plan(),
            template_id="subscript.direct.v1",
            template_bindings=(("subscript_kind", "KFutureKind"),),
        )
        with tempfile.TemporaryDirectory() as temporary:
            with self.assertRaisesRegex(
                ParameterizedArtifactError,
                "unsupported direct-subscript structural kind",
            ):
                route_rule_artifact(
                    plan=plan,
                    canonical=ArtifactTarget(
                        generated_rocq=(
                            "sequential/cpython_subscr/generated/"
                            "FutureExtracted.v"
                        ),
                        kernel_artifact="unused/FamilyProof.vo",
                    ),
                    generated_source=(
                        "Module FutureExtracted. End FutureExtracted.\n"
                    ),
                    project_root=Path(temporary),
                    artifact_owners={},
                    owner="FUTURE_RULE",
                )

    def test_load_attr_rule_certificates_are_structural_and_rule_local(
        self,
    ) -> None:
        cases = (
            (
                "load-attr.versioned-direct-cache.v1",
                ("load_attr_kind", "InlineValues"),
                "sequential/cpython_load_attr/generated/CurrentInline.v",
                "sequential/cpython_load_attr/LoadAttrRuleCRISProof__artifact_",
                "CPython.LOAD_ATTR.direct.rule-local.dispatch",
            ),
            (
                "load-attr.versioned-direct-cache.v1",
                ("load_attr_kind", "ObjectSlot"),
                "sequential/cpython_load_attr/generated/CurrentSlot.v",
                "sequential/cpython_load_attr/LoadAttrRuleCRISProof__artifact_",
                "CPython.LOAD_ATTR.direct.rule-local.dispatch",
            ),
            (
                "load-attr.versioned-direct-cache.v1",
                ("load_attr_kind", "MaterializedDictHint"),
                "sequential/cpython_load_attr/generated/CurrentHint.v",
                "sequential/cpython_load_attr/LoadAttrRuleCRISProof__artifact_",
                "CPython.LOAD_ATTR.direct.rule-local.dispatch",
            ),
            (
                "load-attr.versioned-direct-cache.v1",
                ("load_attr_kind", "ModuleDict"),
                "sequential/cpython_load_attr/generated/CurrentModule.v",
                "sequential/cpython_load_attr/LoadAttrRuleCRISProof__artifact_",
                "CPython.LOAD_ATTR.direct.rule-local.dispatch",
            ),
            (
                "load-attr.versioned-direct-cache-tier1-owner-close.v1",
                ("load_attr_kind", "InlineValues"),
                "sequential/cpython_load_attr/generated/CurrentTier1Inline.v",
                "sequential/cpython_load_attr/LoadAttrRuleCRISProof__artifact_",
                "CPython.LOAD_ATTR.direct.rule-local.dispatch",
            ),
            (
                "load-attr.versioned-direct-cache-tier1-owner-close.v1",
                ("load_attr_kind", "MaterializedDictHint"),
                "sequential/cpython_load_attr/generated/CurrentTier1Hint.v",
                "sequential/cpython_load_attr/LoadAttrRuleCRISProof__artifact_",
                "CPython.LOAD_ATTR.direct.rule-local.dispatch",
            ),
            (
                "load-attr.callable-frame-entry.v1",
                ("load_attr_callable_kind", "KProperty"),
                (
                    "sequential/cpython_load_attr_callable/generated/"
                    "CurrentProperty.v"
                ),
                (
                    "sequential/cpython_load_attr_callable/"
                    "LoadAttrCallableRuleCRISProof__artifact_"
                ),
                "CPython.LOAD_ATTR.callable.rule-local.dispatch",
            ),
            (
                "load-attr.callable-frame-entry.v1",
                ("load_attr_callable_kind", "KGetAttribute"),
                (
                    "sequential/cpython_load_attr_callable/generated/"
                    "CurrentGetAttribute.v"
                ),
                (
                    "sequential/cpython_load_attr_callable/"
                    "LoadAttrCallableRuleCRISProof__artifact_"
                ),
                "CPython.LOAD_ATTR.callable.rule-local.dispatch",
            ),
            (
                "load-attr.class-descriptor-cache.v1",
                ("load_attr_class_kind", "ClassImmutableMetaclass"),
                "sequential/cpython_load_attr/generated/CurrentClass.v",
                "sequential/cpython_load_attr/LoadAttrRuleCRISProof__artifact_",
                "CPython.LOAD_ATTR.class.rule-local.dispatch",
            ),
            (
                "load-attr.class-descriptor-cache.v1",
                ("load_attr_class_kind", "ClassWithMetaclassCheck"),
                "sequential/cpython_load_attr/generated/CurrentMetaclass.v",
                "sequential/cpython_load_attr/LoadAttrRuleCRISProof__artifact_",
                "CPython.LOAD_ATTR.class.rule-local.dispatch",
            ),
            (
                "load-attr.class-descriptor-cache-tier1-no-record.v1",
                ("load_attr_class_kind", "ClassImmutableMetaclass"),
                "sequential/cpython_load_attr/generated/CurrentTier1Class.v",
                "sequential/cpython_load_attr/LoadAttrRuleCRISProof__artifact_",
                "CPython.LOAD_ATTR.class.rule-local.dispatch",
            ),
        )
        with tempfile.TemporaryDirectory() as temporary:
            for index, (
                template_id,
                binding,
                generated_path,
                certificate_prefix,
                function_name,
            ) in enumerate(cases):
                with self.subTest(binding=binding):
                    plan = replace(
                        _plan(line=500 + index),
                        template_id=template_id,
                        template_bindings=(binding,),
                    )
                    module = Path(generated_path).stem
                    routed = route_rule_artifact(
                        plan=plan,
                        canonical=ArtifactTarget(
                            generated_rocq=generated_path,
                            kernel_artifact="unused/LoadAttrFamilyProof.vo",
                        ),
                        generated_source=f"Module {module}. End {module}.\n",
                        project_root=Path(temporary),
                        artifact_owners={},
                        owner=f"ALPHA_LOAD_ATTR_{index}",
                    )

                    self.assertEqual(len(routed.outputs), 2)
                    self.assertTrue(
                        routed.target.kernel_artifact.startswith(
                            certificate_prefix
                        )
                    )
                    certificate = next(
                        source
                        for path, source in routed.outputs
                        if path != routed.target.generated_rocq
                    )
                    parameterized_module = Path(
                        routed.target.generated_rocq
                    ).stem
                    self.assertIn(parameterized_module, certificate)
                    self.assertIn(function_name, certificate)
                    self.assertNotIn("LoadAttrHeader", certificate)
                    self.assertNotIn("LoadAttrSpecialized", certificate)
                    self.assertNotIn("ConstructionExtracted", certificate)
                    self.assertNotIn("ALPHA_LOAD_ATTR", certificate)

    def test_load_attr_rule_certificate_unknown_kind_fails_closed(self) -> None:
        plan = replace(
            _plan(),
            template_id="load-attr.versioned-direct-cache.v1",
            template_bindings=(("load_attr_kind", "FutureDirectKind"),),
        )
        with tempfile.TemporaryDirectory() as temporary:
            with self.assertRaisesRegex(
                ParameterizedArtifactError,
                "unsupported direct LOAD_ATTR structural kind",
            ):
                route_rule_artifact(
                    plan=plan,
                    canonical=ArtifactTarget(
                        generated_rocq=(
                            "sequential/cpython_load_attr/generated/"
                            "FutureLoadAttrExtracted.v"
                        ),
                        kernel_artifact="unused/LoadAttrCRISProof.vo",
                    ),
                    generated_source=(
                        "Module FutureLoadAttrExtracted. "
                        "End FutureLoadAttrExtracted.\n"
                    ),
                    project_root=Path(temporary),
                    artifact_owners={},
                    owner="FUTURE_LOAD_ATTR",
                )

    def test_unpack_rule_certificate_unknown_shape_fails_closed(self) -> None:
        plan = replace(
            _plan(),
            template_id="sequence.unpack-exact-list.v1",
            template_bindings=(
                ("sequence_container", "future-sequence"),
                ("sequence_arity_mode", "dynamic"),
                ("sequence_fixed_arity", ""),
            ),
        )
        with tempfile.TemporaryDirectory() as temporary:
            with self.assertRaisesRegex(
                ParameterizedArtifactError,
                "unsupported exact-sequence structural shape",
            ):
                route_rule_artifact(
                    plan=plan,
                    canonical=ArtifactTarget(
                        generated_rocq=(
                            "sequential/cpython_unpack_tuple/generated/"
                            "FutureUnpackExtracted.v"
                        ),
                        kernel_artifact="unused/FamilyProof.vo",
                    ),
                    generated_source=(
                        "Module FutureUnpackExtracted. "
                        "End FutureUnpackExtracted.\n"
                    ),
                    project_root=Path(temporary),
                    artifact_owners={},
                    owner="FUTURE_UNPACK_RULE",
                )

    def test_call_rule_certificate_unknown_kind_fails_closed(self) -> None:
        plan = replace(
            _plan(),
            template_id="call.exact-method-descriptor.v1",
            template_bindings=(("call_method_descriptor_kind", "Future"),),
        )
        with tempfile.TemporaryDirectory() as temporary:
            with self.assertRaisesRegex(
                ParameterizedArtifactError,
                "unsupported CALL core structural kind",
            ):
                route_rule_artifact(
                    plan=plan,
                    canonical=ArtifactTarget(
                        generated_rocq=(
                            "sequential/cpython_call/generated/"
                            "FutureCallExtracted.v"
                        ),
                        kernel_artifact="unused/CallCRISProof.vo",
                    ),
                    generated_source=(
                        "Module FutureCallExtracted. End FutureCallExtracted.\n"
                    ),
                    project_root=Path(temporary),
                    artifact_owners={},
                    owner="FUTURE_CALL_RULE",
                )

    def test_rule_certificate_parameterizes_required_auxiliary(self) -> None:
        plan = replace(
            _plan(),
            template_id="sequence.unpack-exact-list.v1",
            template_bindings=(
                ("sequence_container", "exact-list"),
                ("sequence_arity_mode", "dynamic"),
                ("sequence_fixed_arity", ""),
            ),
        )
        generated_path = (
            "sequential/cpython_unpack_tuple/generated/CurrentUnpackExtracted.v"
        )
        auxiliary_path = (
            "sequential/cpython_unpack_tuple/generated/"
            "UnpackInstallationExtracted.v"
        )
        with tempfile.TemporaryDirectory() as temporary:
            routed = route_rule_artifact(
                plan=plan,
                canonical=ArtifactTarget(
                    generated_rocq=generated_path,
                    kernel_artifact="unused/FamilyProof.vo",
                ),
                generated_source=(
                    "From Demo.generated Require Import "
                    "UnpackInstallationExtracted.\n"
                    "Module CurrentUnpackExtracted.\n"
                    "Definition value := "
                    "UnpackInstallationExtracted.value.\n"
                    "End CurrentUnpackExtracted.\n"
                ),
                project_root=Path(temporary),
                artifact_owners={},
                owner="UNPACK_RULE",
                auxiliary_sources={
                    auxiliary_path: (
                        "Module UnpackInstallationExtracted.\n"
                        "Definition value : nat := 2.\n"
                        "End UnpackInstallationExtracted.\n"
                    )
                },
            )

        self.assertEqual(len(routed.outputs), 3)
        auxiliary_output = next(
            (path, source)
            for path, source in routed.outputs
            if "UnpackInstallationExtracted__artifact_" in path
        )
        self.assertIn("__artifact_", auxiliary_output[0])
        self.assertNotIn(
            "Module UnpackInstallationExtracted.", auxiliary_output[1]
        )
        self.assertNotIn(
            "Require Import UnpackInstallationExtracted.",
            routed.generated_source,
        )

    def test_call_rule_certificate_selects_only_its_capability_auxiliary(
        self,
    ) -> None:
        plan = replace(
            _plan(),
            template_id="call.exact-method-descriptor.v1",
            template_bindings=(
                ("call_method_descriptor_kind", "MethodDescriptorO"),
            ),
        )
        generated_path = (
            "sequential/cpython_call/generated/CurrentCallMethodExtracted.v"
        )
        selected = "CallMethodDescriptorConstructionExtracted"
        auxiliary_modules = (
            "CallPythonFrameConstructionExtracted",
            "CallNonPythonGeneralConstructionExtracted",
            "CallBuiltinFastConstructionExtracted",
            selected,
            "CallOneArgBuiltinClassConstructionExtracted",
            "CallFixedPurposeOneArgConstructionExtracted",
        )
        auxiliary_sources = {
            f"sequential/cpython_call/generated/{module}.v": (
                f"Module {module}. Definition value : nat := 2. "
                f"End {module}.\n"
            )
            for module in auxiliary_modules
        }
        with tempfile.TemporaryDirectory() as temporary:
            routed = route_rule_artifact(
                plan=plan,
                canonical=ArtifactTarget(
                    generated_rocq=generated_path,
                    kernel_artifact="unused/CallCRISProof.vo",
                ),
                generated_source=(
                    "From CRIS.cpython_call.generated Require Import "
                    f"{selected}.\n"
                    "Module CurrentCallMethodExtracted.\n"
                    f"Definition value := {selected}.value.\n"
                    "End CurrentCallMethodExtracted.\n"
                ),
                project_root=Path(temporary),
                artifact_owners={},
                owner="CALL_METHOD_DESCRIPTOR_O",
                auxiliary_sources=auxiliary_sources,
            )

        self.assertEqual(len(routed.outputs), 3)
        self.assertTrue(
            routed.target.kernel_artifact.startswith(
                "sequential/cpython_call/CallRuleCRISProof__artifact_"
            )
        )
        paths = tuple(path for path, _ in routed.outputs)
        self.assertTrue(
            any(f"{selected}__artifact_" in path for path in paths)
        )
        for sibling in auxiliary_modules:
            if sibling != selected:
                self.assertFalse(
                    any(f"{sibling}__artifact_" in path for path in paths)
                )

    def test_refutation_adapter_parameterizes_its_capability_auxiliary(
        self,
    ) -> None:
        plan = replace(
            _plan(),
            template_id="call.frame-entry-missing-recursion-guard.v1",
            template_bindings=(
                ("call_extended_kind", "KeywordBoundMissingRecursion"),
            ),
            claim_kind=ProofClaimKind.REFINEMENT_REFUTATION,
        )
        generated_path = (
            "sequential/cpython_call/generated/"
            "CallKwBoundMethodFailureExtracted.v"
        )
        auxiliary_module = "CallKwBoundMethodConstructionExtracted"
        auxiliary_path = (
            "sequential/cpython_call/generated/"
            f"{auxiliary_module}.v"
        )
        with tempfile.TemporaryDirectory() as temporary:
            routed = route_rule_artifact(
                plan=plan,
                canonical=ArtifactTarget(
                    generated_rocq=generated_path,
                    kernel_artifact=str(
                        Path(generated_path).with_suffix(".vo")
                    ),
                ),
                generated_source=(
                    "From CRIS.cpython_call.generated Require Import "
                    f"{auxiliary_module}.\n"
                    "Module CallKwBoundMethodFailureExtracted.\n"
                    f"Definition value := {auxiliary_module}.value.\n"
                    "End CallKwBoundMethodFailureExtracted.\n"
                ),
                project_root=Path(temporary),
                artifact_owners={},
                owner="CALL_KW_BOUND_METHOD",
                auxiliary_sources={
                    auxiliary_path: (
                        f"Module {auxiliary_module}.\n"
                        "Definition value : nat := 2.\n"
                        f"End {auxiliary_module}.\n"
                    )
                },
            )

        self.assertEqual(len(routed.outputs), 2)
        self.assertEqual(
            routed.target.kernel_artifact,
            str(Path(routed.target.generated_rocq).with_suffix(".vo")),
        )
        paths = tuple(path for path, _ in routed.outputs)
        self.assertTrue(
            any(f"{auxiliary_module}__artifact_" in path for path in paths)
        )
        self.assertIn(
            f"{auxiliary_module}__artifact_", routed.generated_source
        )

    def test_real_float_family_dependency_slice_kernel_compiles(self) -> None:
        repository = Path(__file__).resolve().parents[3]
        default = repository.parent / "cpython-3.15.0b4"
        cpython_root = Path(os.environ.get("CPYTHON_ROOT", default))
        rocq = repository / "_opam/bin/rocq"
        if not cpython_root.is_dir():
            self.skipTest(f"CPython fixture is missing: {cpython_root}")
        if not rocq.is_file():
            self.skipTest(f"Rocq is not installed: {rocq}")

        # Other integration tests may have rebuilt a canonical .vo against a
        # temporary generated theorem. Re-establish this test's declared
        # dependency graph instead of depending on ambient build order.
        environment = os.environ.copy()
        environment["PATH"] = (
            f"{rocq.parent}{os.pathsep}{environment.get('PATH', '')}"
        )
        # A clean all-supported run temporarily adds content-addressed modules
        # to the generated Rocq project. Rebuild the project file, then remove
        # its dependency cache so this canonical-target test is independent of
        # that prior build order.
        subprocess.run(
            ["make", "-B", "Makefile.coq"],
            cwd=repository,
            check=True,
            capture_output=True,
            text=True,
            env=environment,
        )
        (repository / ".Makefile.coq.d").unlink(missing_ok=True)
        subprocess.run(
            [
                "make",
                "-B",
                "-f",
                "Makefile.coq",
                "sequential/cpython_float_binary/FloatBinaryCRISProof.vo",
            ],
            cwd=repository,
            check=True,
            capture_output=True,
            text=True,
            env=environment,
        )

        session = analyze_cpython(cpython_root)
        installations = build_installation_report(cpython_root)
        original = extract_from_session(session, "BINARY_OP_ADD_FLOAT")
        rule = replace(
            original,
            source=replace(original.source, line=original.source.line + 1),
        )
        evidence = generic_operation_evidence(rule, installations)
        plan = build_proof_plan(rule, generic_evidence=evidence)
        canonical = artifact_for_plan(plan)
        self.assertIsNotNone(canonical)
        assert canonical is not None
        generated = instantiate_rocq(rule, evidence, installations)
        materialized = parameterize_artifact(
            plan=plan,
            canonical=canonical,
            generated_source=generated,
            project_root=repository,
        )

        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            for relative, source in materialized.outputs:
                path = root / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(source)

            loadpath: list[str] = []
            for line in (repository / "_CoqProject").read_text().splitlines():
                words = shlex.split(line)
                if len(words) == 3 and words[0] in {"-Q", "-R"}:
                    physical = Path(words[1])
                    if not physical.is_absolute():
                        physical = repository / physical
                    loadpath.extend((words[0], str(physical), words[2]))
            temporary_family = root / "sequential/cpython_float_binary"
            loadpath.extend(
                ("-Q", str(temporary_family), "CRIS.cpython_float_binary")
            )

            generated_path = root / materialized.target.generated_rocq
            specialized_path = next(
                root / path
                for path, _ in materialized.outputs
                if "/FloatBinarySpecialized__artifact_" in path
            )
            kernel_path = root / Path(
                materialized.target.kernel_artifact
            ).with_suffix(".v")
            for source in (generated_path, specialized_path, kernel_path):
                subprocess.run(
                    [str(rocq), "compile", *loadpath, str(source)],
                    cwd=repository,
                    check=True,
                    capture_output=True,
                    text=True,
                    timeout=60,
                )
            self.assertTrue(
                (root / materialized.target.kernel_artifact).is_file()
            )


if __name__ == "__main__":
    unittest.main()
