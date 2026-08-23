from __future__ import annotations

import os
import subprocess
import tempfile
import unittest
from pathlib import Path

from tools.cpython_specialize.extractor import analyze_cpython, extract_from_session
from tools.cpython_specialize.contains_op_construction import (
    build_contains_op_construction_report,
)
from tools.cpython_specialize.control_flow_construction import (
    build_control_flow_construction_report,
)
from tools.cpython_specialize.call_capability_construction import (
    build_builtin_fast_call_construction_report,
    build_fixed_purpose_one_arg_call_construction_report,
    build_method_descriptor_call_construction_report,
    build_non_python_general_call_construction_report,
    build_one_arg_builtin_class_call_construction_report,
    build_python_frame_call_construction_report,
)
from tools.cpython_specialize.call_purpose_construction import (
    build_call_purpose_construction_report,
)
from tools.cpython_specialize.call_alloc_init_construction import (
    build_call_alloc_init_construction_report,
)
from tools.cpython_specialize.call_kw_capability_construction import (
    build_bound_method_call_kw_construction_report,
    build_non_python_call_kw_construction_report,
    build_python_frame_call_kw_construction_report,
)
from tools.cpython_specialize.call_ex_construction import (
    build_call_ex_construction_report,
)
from tools.cpython_specialize.binary_extend_construction import (
    build_binary_extend_construction_report,
)
from tools.cpython_specialize.generic_path_ir import (
    GenericPathExtractionError,
    extract_guard_directed_generic_path,
)
from tools.cpython_specialize.for_iter_construction import (
    build_for_iter_construction_report,
)
from tools.cpython_specialize.get_iter_construction import (
    build_get_iter_construction_report,
)
from tools.cpython_specialize.installations import build_installation_report
from tools.cpython_specialize.load_super_attr_construction import (
    build_load_super_attr_construction_report,
)
from tools.cpython_specialize.cache_construction import (
    build_cache_construction_report,
)
from tools.cpython_specialize.load_method_construction import (
    build_load_method_construction_report,
)
from tools.cpython_specialize.load_class_construction import (
    build_load_class_construction_report,
)
from tools.cpython_specialize.send_construction import (
    build_send_construction_report,
)
from tools.cpython_specialize.store_subscr_construction import (
    build_store_subscr_construction_report,
)
from tools.cpython_specialize.subscript_getitem_construction import (
    build_subscript_getitem_construction_report,
)
from tools.cpython_specialize.store_attr_construction import (
    build_store_attr_construction_report,
)
from tools.cpython_specialize.to_bool_construction import (
    build_to_bool_always_true_construction_report,
)
from tools.cpython_specialize.unicode_add_construction import (
    build_unicode_add_construction_report,
)
from tools.cpython_specialize.unpack_installation import (
    build_unpack_installation_report,
)
from tools.cpython_specialize.templates import build_proof_plan, instantiate_rocq
from tools.cpython_specialize.templates.evidence import generic_operation_evidence
from tools.cpython_specialize.templates.evidence import (
    contains_op_construction_evidence,
    control_transfer_construction_evidence,
    call_builtin_construction_evidence,
    call_frame_construction_evidence,
    call_fixed_purpose_construction_evidence,
    call_method_descriptor_construction_evidence,
    call_non_python_construction_evidence,
    call_purpose_construction_evidence,
    call_alloc_init_construction_evidence,
    call_extended_construction_evidence,
    binary_extend_construction_evidence,
    comparison_evidence,
    for_iter_construction_evidence,
    get_iter_construction_evidence,
    getitem_construction_evidence,
    load_super_attr_construction_evidence,
    load_attr_construction_evidence,
    load_attr_callable_construction_evidence,
    load_attr_method_construction_evidence,
    load_attr_class_construction_evidence,
    send_construction_evidence,
    store_attr_construction_evidence,
    store_subscr_construction_evidence,
    subscript_evidence,
    truthiness_evidence,
    always_true_construction_evidence,
    unpack_sequence_evidence,
    unicode_add_construction_evidence,
)
from tools.cpython_specialize.version_invalidation import (
    build_version_invalidation_report,
)
from tools.cpython_specialize.versioned_property import (
    build_versioned_property_report,
)


class GenericPathIRTests(unittest.TestCase):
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
        cls.installations = build_installation_report(cls.cpython_root)

    def _rule_and_selectors(self, name: str):
        rule = extract_from_session(self.session, name)
        evidence = generic_operation_evidence(rule, self.installations)
        return rule, evidence.switch_cases

    def _override(self, relative: str, transform) -> tuple[tempfile.TemporaryDirectory, Path]:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        source = (self.cpython_root / relative).read_text(errors="surrogateescape")
        changed = transform(source)
        self.assertNotEqual(source, changed)
        path = Path(temporary.name) / Path(relative).name
        path.write_text(changed, errors="surrogateescape")
        return temporary, path

    def test_numeric_binary_paths_derive_operation_from_leaf_c_expression(self) -> None:
        expected = {
            "BINARY_OP_ADD_INT": ("add", "exact-compact-int"),
            "BINARY_OP_MULTIPLY_INT": ("multiply", "exact-compact-int"),
            "BINARY_OP_SUBTRACT_INT": ("subtract", "exact-compact-int"),
            "BINARY_OP_ADD_FLOAT": ("add", "exact-float"),
            "BINARY_OP_MULTIPLY_FLOAT": ("multiply", "exact-float"),
            "BINARY_OP_SUBTRACT_FLOAT": ("subtract", "exact-float"),
        }
        for name, (operation, domain) in expected.items():
            with self.subTest(name=name):
                rule, selectors = self._rule_and_selectors(name)
                path = extract_guard_directed_generic_path(
                    rule, self.cpython_root, selectors
                )
                self.assertEqual(path.semantic_operation, operation)
                self.assertEqual(path.value_domain, domain)
                self.assertTrue(path.resolved)
                self.assertEqual(path.input_arity, 2)
                self.assertEqual(path.output_arity, 1)
                self.assertIn(
                    "primitive-transition",
                    {step.kind for step in path.steps},
                )

    def test_selector_provider_mutation_fails_closed(self) -> None:
        rule, selectors = self._rule_and_selectors("BINARY_OP_ADD_INT")
        _temporary, override = self._override(
            "Python/ceval.c",
            lambda text: text.replace(
                "[NB_ADD] = PyNumber_Add,",
                "[NB_ADD] = PyNumber_Subtract,",
                1,
            ),
        )
        with self.assertRaisesRegex(
            GenericPathExtractionError,
            "selector routes disagree",
        ):
            extract_guard_directed_generic_path(
                rule,
                self.cpython_root,
                selectors,
                source_overrides={"Python/ceval.c": override},
            )

    def test_type_slot_mutation_changes_derived_generic_operation(self) -> None:
        rule, selectors = self._rule_and_selectors("BINARY_OP_ADD_INT")
        _temporary, override = self._override(
            "Objects/longobject.c",
            lambda text: text.replace(
                "long_add_method,            /*nb_add*/",
                "long_sub_method,            /*nb_add*/",
                1,
            ),
        )
        path = extract_guard_directed_generic_path(
            rule,
            self.cpython_root,
            selectors,
            source_overrides={"Objects/longobject.c": override},
        )
        self.assertEqual(path.semantic_operation, "subtract")

    def test_unknown_call_on_selected_compact_branch_fails_closed(self) -> None:
        rule, selectors = self._rule_and_selectors("BINARY_OP_ADD_INT")
        _temporary, override = self._override(
            "Objects/longobject.c",
            lambda text: text.replace(
                "if (_PyLong_BothAreCompact(a, b)) {\n"
                "        stwodigits z = medium_value(a) + medium_value(b);",
                "if (_PyLong_BothAreCompact(a, b)) {\n"
                "        mystery_generic_effect(a, b);\n"
                "        stwodigits z = medium_value(a) + medium_value(b);",
                1,
            ),
        )
        with self.assertRaisesRegex(
            GenericPathExtractionError,
            "unresolved call: mystery_generic_effect",
        ):
            extract_guard_directed_generic_path(
                rule,
                self.cpython_root,
                selectors,
                source_overrides={"Objects/longobject.c": override},
            )

    def test_store_subscr_source_slices_bind_generic_evidence(self) -> None:
        rule = extract_from_session(self.session, "STORE_SUBSCR_DICT")
        report = build_store_subscr_construction_report(self.cpython_root)
        evidence = store_subscr_construction_evidence(rule, report)
        plan = build_proof_plan(
            rule,
            construction_evidence=evidence,
            source_root=self.cpython_root,
            installation_report=self.installations,
        )
        self.assertIsNotNone(plan.generic_path_ir)
        assert plan.generic_path_ir is not None
        self.assertEqual(
            plan.generic_path_ir.semantic_operation,
            "alias-visible-item-assignment",
        )
        generated = instantiate_rocq(
            rule,
            installation_report=self.installations,
            construction_evidence=evidence,
            generic_path_ir=plan.generic_path_ir,
        )
        self.assertIn("generic_path_binding_sha256", generated)

        repository = Path(__file__).resolve().parents[3]
        rocq = repository / "_opam/bin/rocq"
        if not rocq.is_file():
            self.skipTest("local Rocq kernel is unavailable")
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "GuardDirectedStoreSubscr.v"
            source.write_text(generated)
            result = subprocess.run(
                [
                    str(rocq),
                    "compile",
                    "-Q", "CRIS/itreeS", "ITreeS",
                    "-Q", "CRIS/theories", "CRIS",
                    "-Q", "CRIS/library", "CRIS",
                    "-Q", "CRIS/extract", "CRIS",
                    "-Q", "sequential", "CRIS",
                    str(source),
                ],
                cwd=repository,
                check=False,
                capture_output=True,
                text=True,
                timeout=120,
            )
            self.assertEqual(
                result.returncode,
                0,
                msg=f"STORE_SUBSCR source-path kernel failure:\n{result.stdout}\n{result.stderr}",
            )

    def test_contains_source_slices_bind_generic_evidence(self) -> None:
        rule = extract_from_session(self.session, "CONTAINS_OP_DICT")
        report = build_contains_op_construction_report(self.cpython_root)
        evidence = contains_op_construction_evidence(rule, report)
        plan = build_proof_plan(
            rule,
            construction_evidence=evidence,
            source_root=self.cpython_root,
            installation_report=self.installations,
        )
        self.assertIsNotNone(plan.generic_path_ir)
        assert plan.generic_path_ir is not None
        self.assertEqual(
            plan.generic_path_ir.semantic_operation,
            "membership-with-protocol-effects",
        )
        generated = instantiate_rocq(
            rule,
            installation_report=self.installations,
            construction_evidence=evidence,
            generic_path_ir=plan.generic_path_ir,
        )
        self.assertIn("generic_path_binding_sha256", generated)

        repository = Path(__file__).resolve().parents[3]
        rocq = repository / "_opam/bin/rocq"
        if not rocq.is_file():
            self.skipTest("local Rocq kernel is unavailable")
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "GuardDirectedContains.v"
            source.write_text(generated)
            result = subprocess.run(
                [
                    str(rocq),
                    "compile",
                    "-Q", "CRIS/itreeS", "ITreeS",
                    "-Q", "CRIS/theories", "CRIS",
                    "-Q", "CRIS/library", "CRIS",
                    "-Q", "CRIS/extract", "CRIS",
                    "-Q", "sequential", "CRIS",
                    str(source),
                ],
                cwd=repository,
                check=False,
                capture_output=True,
                text=True,
                timeout=120,
            )
            self.assertEqual(
                result.returncode,
                0,
                msg=f"CONTAINS_OP source-path kernel failure:\n{result.stdout}\n{result.stderr}",
            )

    def test_for_iter_relational_slice_binds_generic_evidence(self) -> None:
        rule = extract_from_session(self.session, "FOR_ITER_LIST")
        report = build_for_iter_construction_report(self.cpython_root)
        evidence = for_iter_construction_evidence(rule, report)
        plan = build_proof_plan(
            rule,
            construction_evidence=evidence,
            source_root=self.cpython_root,
            installation_report=self.installations,
        )
        self.assertIsNotNone(plan.generic_path_ir)
        assert plan.generic_path_ir is not None
        self.assertEqual(
            plan.generic_path_ir.semantic_operation,
            "tagged-marker-iteration-dispatch",
        )
        self.assertEqual(
            {step.kind for step in plan.generic_path_ir.steps},
            {"generic-specialized-relation"},
        )
        generated = instantiate_rocq(
            rule,
            installation_report=self.installations,
            construction_evidence=evidence,
            generic_path_ir=plan.generic_path_ir,
        )
        self.assertIn("generic_path_binding_sha256", generated)

        repository = Path(__file__).resolve().parents[3]
        rocq = repository / "_opam/bin/rocq"
        if not rocq.is_file():
            self.skipTest("local Rocq kernel is unavailable")
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "GuardDirectedForIter.v"
            source.write_text(generated)
            result = subprocess.run(
                [
                    str(rocq),
                    "compile",
                    "-Q", "CRIS/itreeS", "ITreeS",
                    "-Q", "CRIS/theories", "CRIS",
                    "-Q", "CRIS/library", "CRIS",
                    "-Q", "CRIS/extract", "CRIS",
                    "-Q", "sequential", "CRIS",
                    str(source),
                ],
                cwd=repository,
                check=False,
                capture_output=True,
                text=True,
                timeout=120,
            )
            self.assertEqual(
                result.returncode,
                0,
                msg=(
                    "FOR_ITER source-path kernel failure:\n"
                    f"{result.stdout}\n{result.stderr}"
                ),
            )

    def test_send_source_slices_bind_generic_evidence(self) -> None:
        rule = extract_from_session(self.session, "SEND_VIRTUAL")
        report = build_send_construction_report(self.cpython_root)
        evidence = send_construction_evidence(rule, report)
        plan = build_proof_plan(
            rule,
            construction_evidence=evidence,
            source_root=self.cpython_root,
            installation_report=self.installations,
        )
        self.assertIsNotNone(plan.generic_path_ir)
        assert plan.generic_path_ir is not None
        self.assertEqual(
            plan.generic_path_ir.semantic_operation,
            "ordered-send-dispatch",
        )
        generated = instantiate_rocq(
            rule,
            installation_report=self.installations,
            construction_evidence=evidence,
            generic_path_ir=plan.generic_path_ir,
        )
        self.assertIn("generic_path_binding_sha256", generated)

        repository = Path(__file__).resolve().parents[3]
        rocq = repository / "_opam/bin/rocq"
        if not rocq.is_file():
            self.skipTest("local Rocq kernel is unavailable")
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "GuardDirectedSend.v"
            source.write_text(generated)
            result = subprocess.run(
                [
                    str(rocq),
                    "compile",
                    "-Q", "CRIS/itreeS", "ITreeS",
                    "-Q", "CRIS/theories", "CRIS",
                    "-Q", "CRIS/library", "CRIS",
                    "-Q", "CRIS/extract", "CRIS",
                    "-Q", "sequential", "CRIS",
                    str(source),
                ],
                cwd=repository,
                check=False,
                capture_output=True,
                text=True,
                timeout=120,
            )
            self.assertEqual(
                result.returncode,
                0,
                msg=(
                    "SEND source-path kernel failure:\n"
                    f"{result.stdout}\n{result.stderr}"
                ),
            )

    def test_control_relational_slices_bind_generic_evidence(self) -> None:
        report = build_control_flow_construction_report(self.cpython_root)
        generated_by_name = {}
        for name, expected_operation in (
            ("JUMP_BACKWARD_NO_JIT", "backward-control-transfer"),
            ("RESUME_CHECK", "resume-maintenance-check"),
        ):
            with self.subTest(name=name):
                rule = extract_from_session(self.session, name)
                evidence = control_transfer_construction_evidence(rule, report)
                plan = build_proof_plan(
                    rule,
                    construction_evidence=evidence,
                    source_root=self.cpython_root,
                    installation_report=self.installations,
                )
                self.assertIsNotNone(plan.generic_path_ir)
                assert plan.generic_path_ir is not None
                self.assertEqual(
                    plan.generic_path_ir.semantic_operation,
                    expected_operation,
                )
                generated = instantiate_rocq(
                    rule,
                    installation_report=self.installations,
                    construction_evidence=evidence,
                    generic_path_ir=plan.generic_path_ir,
                )
                self.assertIn("generic_path_binding_sha256", generated)
                generated_by_name[name] = generated

        repository = Path(__file__).resolve().parents[3]
        rocq = repository / "_opam/bin/rocq"
        if not rocq.is_file():
            self.skipTest("local Rocq kernel is unavailable")
        with tempfile.TemporaryDirectory() as directory:
            for name, generated in generated_by_name.items():
                source = Path(directory) / f"GuardDirected{name}.v"
                source.write_text(generated)
                result = subprocess.run(
                    [
                        str(rocq),
                        "compile",
                        "-Q", "CRIS/itreeS", "ITreeS",
                        "-Q", "CRIS/theories", "CRIS",
                        "-Q", "CRIS/library", "CRIS",
                        "-Q", "CRIS/extract", "CRIS",
                        "-Q", "sequential", "CRIS",
                        str(source),
                    ],
                    cwd=repository,
                    check=False,
                    capture_output=True,
                    text=True,
                    timeout=120,
                )
                self.assertEqual(
                    result.returncode,
                    0,
                    msg=(
                        f"{name} source-path kernel failure:\n"
                        f"{result.stdout}\n{result.stderr}"
                    ),
                )

    def test_load_super_attr_source_context_binds_generic_evidence(
        self,
    ) -> None:
        report = build_load_super_attr_construction_report(self.cpython_root)
        generated_by_name = {}
        for name in ("LOAD_SUPER_ATTR_ATTR", "LOAD_SUPER_ATTR_METHOD"):
            with self.subTest(name=name):
                rule = extract_from_session(self.session, name)
                evidence = load_super_attr_construction_evidence(rule, report)
                plan = build_proof_plan(
                    rule,
                    construction_evidence=evidence,
                    source_root=self.cpython_root,
                    installation_report=self.installations,
                )
                self.assertIsNotNone(plan.generic_path_ir)
                assert plan.generic_path_ir is not None
                self.assertEqual(
                    plan.generic_path_ir.semantic_operation,
                    "super-attribute-lookup-with-descriptor-and-call-effects",
                )
                generated = instantiate_rocq(
                    rule,
                    installation_report=self.installations,
                    construction_evidence=evidence,
                    generic_path_ir=plan.generic_path_ir,
                )
                self.assertIn("generic_path_binding_sha256", generated)
                generated_by_name[name] = generated

        repository = Path(__file__).resolve().parents[3]
        rocq = repository / "_opam/bin/rocq"
        if not rocq.is_file():
            self.skipTest("local Rocq kernel is unavailable")
        with tempfile.TemporaryDirectory() as directory:
            for name, generated in generated_by_name.items():
                source = Path(directory) / f"GuardDirected{name}.v"
                source.write_text(generated)
                result = subprocess.run(
                    [
                        str(rocq),
                        "compile",
                        "-Q", "CRIS/itreeS", "ITreeS",
                        "-Q", "CRIS/theories", "CRIS",
                        "-Q", "CRIS/library", "CRIS",
                        "-Q", "CRIS/extract", "CRIS",
                        "-Q", "sequential", "CRIS",
                        str(source),
                    ],
                    cwd=repository,
                    check=False,
                    capture_output=True,
                    text=True,
                    timeout=120,
                )
                self.assertEqual(
                    result.returncode,
                    0,
                    msg=(
                        f"{name} source-path kernel failure:\n"
                        f"{result.stdout}\n{result.stderr}"
                    ),
                )

    def test_store_attr_source_context_binds_generic_evidence(self) -> None:
        report = build_store_attr_construction_report(self.cpython_root)
        invalidation = build_version_invalidation_report(self.cpython_root)
        generated_by_name = {}
        for name in (
            "STORE_ATTR_INSTANCE_VALUE",
            "STORE_ATTR_SLOT",
            "STORE_ATTR_WITH_HINT",
        ):
            with self.subTest(name=name):
                rule = extract_from_session(self.session, name)
                evidence = store_attr_construction_evidence(
                    rule, report, invalidation
                )
                plan = build_proof_plan(
                    rule,
                    construction_evidence=evidence,
                    source_root=self.cpython_root,
                    installation_report=self.installations,
                )
                self.assertIsNotNone(plan.generic_path_ir)
                assert plan.generic_path_ir is not None
                self.assertEqual(
                    plan.generic_path_ir.semantic_operation,
                    "attribute-store-with-descriptor-and-mutation-effects",
                )
                generated = instantiate_rocq(
                    rule,
                    installation_report=self.installations,
                    construction_evidence=evidence,
                    generic_path_ir=plan.generic_path_ir,
                )
                self.assertIn("generic_path_binding_sha256", generated)
                generated_by_name[name] = generated

        repository = Path(__file__).resolve().parents[3]
        rocq = repository / "_opam/bin/rocq"
        if not rocq.is_file():
            self.skipTest("local Rocq kernel is unavailable")
        with tempfile.TemporaryDirectory() as directory:
            for name, generated in generated_by_name.items():
                source = Path(directory) / f"GuardDirected{name}.v"
                source.write_text(generated)
                result = subprocess.run(
                    [
                        str(rocq),
                        "compile",
                        "-Q", "CRIS/itreeS", "ITreeS",
                        "-Q", "CRIS/theories", "CRIS",
                        "-Q", "CRIS/library", "CRIS",
                        "-Q", "CRIS/extract", "CRIS",
                        "-Q", "sequential", "CRIS",
                        str(source),
                    ],
                    cwd=repository,
                    check=False,
                    capture_output=True,
                    text=True,
                    timeout=120,
                )
                self.assertEqual(
                    result.returncode,
                    0,
                    msg=(
                        f"{name} source-path kernel failure:\n"
                        f"{result.stdout}\n{result.stderr}"
                    ),
                )

    def test_python_call_source_context_binds_generic_evidence(self) -> None:
        report = build_python_frame_call_construction_report(self.cpython_root)
        generated_by_name = {}
        for name in (
            "CALL_PY_EXACT_ARGS",
            "CALL_BOUND_METHOD_EXACT_ARGS",
            "CALL_PY_GENERAL",
            "CALL_BOUND_METHOD_GENERAL",
        ):
            with self.subTest(name=name):
                rule = extract_from_session(self.session, name)
                evidence = call_frame_construction_evidence(rule, report)
                plan = build_proof_plan(
                    rule,
                    construction_evidence=evidence,
                    source_root=self.cpython_root,
                    installation_report=self.installations,
                )
                self.assertIsNotNone(plan.generic_path_ir)
                assert plan.generic_path_ir is not None
                self.assertEqual(
                    plan.generic_path_ir.semantic_operation,
                    "python-call-with-frame-and-exception-effects",
                )
                generated = instantiate_rocq(
                    rule,
                    installation_report=self.installations,
                    construction_evidence=evidence,
                    generic_path_ir=plan.generic_path_ir,
                )
                self.assertIn("generic_path_binding_sha256", generated)
                generated_by_name[name] = generated

        repository = Path(__file__).resolve().parents[3]
        rocq = repository / "_opam/bin/rocq"
        if not rocq.is_file():
            self.skipTest("local Rocq kernel is unavailable")
        with tempfile.TemporaryDirectory() as directory:
            for name, generated in generated_by_name.items():
                source = Path(directory) / f"GuardDirected{name}.v"
                source.write_text(generated)
                result = subprocess.run(
                    [
                        str(rocq),
                        "compile",
                        "-Q", "CRIS/itreeS", "ITreeS",
                        "-Q", "CRIS/theories", "CRIS",
                        "-Q", "CRIS/library", "CRIS",
                        "-Q", "CRIS/extract", "CRIS",
                        "-Q", "sequential", "CRIS",
                        str(source),
                    ],
                    cwd=repository,
                    check=False,
                    capture_output=True,
                    text=True,
                    timeout=120,
                )
                self.assertEqual(
                    result.returncode,
                    0,
                    msg=(
                        f"{name} source-path kernel failure:\n"
                        f"{result.stdout}\n{result.stderr}"
                    ),
                )

    def test_one_arg_and_fixed_call_source_paths_bind_generic_evidence(
        self,
    ) -> None:
        one_arg = build_one_arg_builtin_class_call_construction_report(
            self.cpython_root
        )
        fixed = build_fixed_purpose_one_arg_call_construction_report(
            self.cpython_root
        )
        generated_by_name = {}
        cases = (
            ("CALL_TYPE_1", one_arg,
             "exact-builtin-class-one-arg-direct-call"),
            ("CALL_STR_1", one_arg,
             "exact-builtin-class-one-arg-direct-call"),
            ("CALL_TUPLE_1", one_arg,
             "exact-builtin-class-one-arg-direct-call"),
            ("CALL_BUILTIN_O", fixed,
             "fixed-purpose-native-one-arg-call"),
            ("CALL_LEN", fixed,
             "fixed-purpose-native-one-arg-call"),
        )
        for name, report, operation in cases:
            with self.subTest(name=name):
                rule = extract_from_session(self.session, name)
                evidence = call_fixed_purpose_construction_evidence(
                    rule, report
                )
                plan = build_proof_plan(
                    rule,
                    construction_evidence=evidence,
                    source_root=self.cpython_root,
                    installation_report=self.installations,
                )
                self.assertIsNotNone(plan.generic_path_ir)
                assert plan.generic_path_ir is not None
                self.assertEqual(
                    plan.generic_path_ir.semantic_operation, operation
                )
                generated = instantiate_rocq(
                    rule,
                    installation_report=self.installations,
                    construction_evidence=evidence,
                    generic_path_ir=plan.generic_path_ir,
                )
                self.assertIn("generic_path_binding_sha256", generated)
                generated_by_name[name] = generated

        repository = Path(__file__).resolve().parents[3]
        rocq = repository / "_opam/bin/rocq"
        if not rocq.is_file():
            self.skipTest("local Rocq kernel is unavailable")
        with tempfile.TemporaryDirectory() as directory:
            for name, generated in generated_by_name.items():
                source = Path(directory) / f"GuardDirected{name}.v"
                source.write_text(generated)
                result = subprocess.run(
                    [
                        str(rocq),
                        "compile",
                        "-Q", "CRIS/itreeS", "ITreeS",
                        "-Q", "CRIS/theories", "CRIS",
                        "-Q", "CRIS/library", "CRIS",
                        "-Q", "CRIS/extract", "CRIS",
                        "-Q", "sequential", "CRIS",
                        str(source),
                    ],
                    cwd=repository,
                    check=False,
                    capture_output=True,
                    text=True,
                    timeout=120,
                )
                self.assertEqual(
                    result.returncode,
                    0,
                    msg=(
                        f"{name} source-path kernel failure:\n"
                        f"{result.stdout}\n{result.stderr}"
                    ),
                )

    def test_direct_call_source_paths_bind_generic_evidence(self) -> None:
        non_python = build_non_python_general_call_construction_report(
            self.cpython_root
        )
        builtin = build_builtin_fast_call_construction_report(self.cpython_root)
        descriptor = build_method_descriptor_call_construction_report(
            self.cpython_root
        )
        cases = (
            (
                "CALL_NON_PY_GENERAL",
                non_python,
                call_non_python_construction_evidence,
                "non-python-call-with-vectorcall-and-periodic-effects",
            ),
            (
                "CALL_BUILTIN_FAST",
                builtin,
                call_builtin_construction_evidence,
                "exact-cfunction-direct-call-with-periodic-effects",
            ),
            (
                "CALL_BUILTIN_FAST_WITH_KEYWORDS",
                builtin,
                call_builtin_construction_evidence,
                "exact-cfunction-direct-call-with-periodic-effects",
            ),
            (
                "CALL_METHOD_DESCRIPTOR_FAST",
                descriptor,
                call_method_descriptor_construction_evidence,
                "exact-method-descriptor-direct-call-with-periodic-effects",
            ),
            (
                "CALL_METHOD_DESCRIPTOR_FAST_WITH_KEYWORDS",
                descriptor,
                call_method_descriptor_construction_evidence,
                "exact-method-descriptor-direct-call-with-periodic-effects",
            ),
            (
                "CALL_METHOD_DESCRIPTOR_NOARGS",
                descriptor,
                call_method_descriptor_construction_evidence,
                "exact-method-descriptor-direct-call-with-periodic-effects",
            ),
            (
                "CALL_METHOD_DESCRIPTOR_O",
                descriptor,
                call_method_descriptor_construction_evidence,
                "exact-method-descriptor-direct-call-with-periodic-effects",
            ),
        )
        generated_by_name = {}
        for name, report, evidence_builder, operation in cases:
            with self.subTest(name=name):
                rule = extract_from_session(self.session, name)
                evidence = evidence_builder(rule, report)
                plan = build_proof_plan(
                    rule,
                    construction_evidence=evidence,
                    source_root=self.cpython_root,
                    installation_report=self.installations,
                )
                self.assertIsNotNone(plan.generic_path_ir)
                assert plan.generic_path_ir is not None
                self.assertEqual(
                    plan.generic_path_ir.semantic_operation, operation
                )
                generated = instantiate_rocq(
                    rule,
                    installation_report=self.installations,
                    construction_evidence=evidence,
                    generic_path_ir=plan.generic_path_ir,
                )
                self.assertIn("generic_path_binding_sha256", generated)
                generated_by_name[name] = generated

        repository = Path(__file__).resolve().parents[3]
        rocq = repository / "_opam/bin/rocq"
        if not rocq.is_file():
            self.skipTest("local Rocq kernel is unavailable")
        with tempfile.TemporaryDirectory() as directory:
            for name, generated in generated_by_name.items():
                source = Path(directory) / f"GuardDirected{name}.v"
                source.write_text(generated)
                result = subprocess.run(
                    [
                        str(rocq),
                        "compile",
                        "-Q", "CRIS/itreeS", "ITreeS",
                        "-Q", "CRIS/theories", "CRIS",
                        "-Q", "CRIS/library", "CRIS",
                        "-Q", "CRIS/extract", "CRIS",
                        "-Q", "sequential", "CRIS",
                        str(source),
                    ],
                    cwd=repository,
                    check=False,
                    capture_output=True,
                    text=True,
                    timeout=120,
                )
                self.assertEqual(
                    result.returncode,
                    0,
                    msg=(
                        f"{name} source-path kernel failure:\n"
                        f"{result.stdout}\n{result.stderr}"
                    ),
                )

    def test_observable_call_source_paths_bind_generic_evidence(
        self,
    ) -> None:
        report = build_call_purpose_construction_report(self.cpython_root)
        generated_by_name = {}
        for name in (
            "CALL_BUILTIN_CLASS",
            "CALL_ISINSTANCE",
            "CALL_LIST_APPEND",
        ):
            with self.subTest(name=name):
                rule = extract_from_session(self.session, name)
                evidence = call_purpose_construction_evidence(rule, report)
                plan = build_proof_plan(
                    rule,
                    construction_evidence=evidence,
                    source_root=self.cpython_root,
                    installation_report=self.installations,
                )
                self.assertIsNotNone(plan.generic_path_ir)
                assert plan.generic_path_ir is not None
                self.assertEqual(
                    plan.generic_path_ir.semantic_operation,
                    "fixed-purpose-call-with-heap-and-periodic-effects",
                )
                generated = instantiate_rocq(
                    rule,
                    installation_report=self.installations,
                    construction_evidence=evidence,
                    generic_path_ir=plan.generic_path_ir,
                )
                self.assertIn("generic_path_binding_sha256", generated)
                generated_by_name[name] = generated

        repository = Path(__file__).resolve().parents[3]
        rocq = repository / "_opam/bin/rocq"
        if not rocq.is_file():
            self.skipTest("local Rocq kernel is unavailable")
        with tempfile.TemporaryDirectory() as directory:
            for name, generated in generated_by_name.items():
                source = Path(directory) / f"GuardDirected{name}.v"
                source.write_text(generated)
                result = subprocess.run(
                    [
                        str(rocq),
                        "compile",
                        "-Q", "CRIS/itreeS", "ITreeS",
                        "-Q", "CRIS/theories", "CRIS",
                        "-Q", "CRIS/library", "CRIS",
                        "-Q", "CRIS/extract", "CRIS",
                        "-Q", "sequential", "CRIS",
                        str(source),
                    ],
                    cwd=repository,
                    check=False,
                    capture_output=True,
                    text=True,
                    timeout=120,
                )
                self.assertEqual(
                    result.returncode,
                    0,
                    msg=(
                        f"{name} source-path kernel failure:\n"
                        f"{result.stdout}\n{result.stderr}"
                    ),
                )

    def test_alloc_init_source_path_binds_generic_evidence(self) -> None:
        name = "CALL_ALLOC_AND_ENTER_INIT"
        report = build_call_alloc_init_construction_report(self.cpython_root)
        rule = extract_from_session(self.session, name)
        evidence = call_alloc_init_construction_evidence(rule, report)
        plan = build_proof_plan(
            rule,
            construction_evidence=evidence,
            source_root=self.cpython_root,
            installation_report=self.installations,
        )
        self.assertIsNotNone(plan.generic_path_ir)
        assert plan.generic_path_ir is not None
        self.assertEqual(
            plan.generic_path_ir.semantic_operation,
            "class-call-with-init-frame-and-cleanup-effects",
        )
        generated = instantiate_rocq(
            rule,
            installation_report=self.installations,
            construction_evidence=evidence,
            generic_path_ir=plan.generic_path_ir,
        )
        self.assertIn("generic_path_binding_sha256", generated)

        repository = Path(__file__).resolve().parents[3]
        rocq = repository / "_opam/bin/rocq"
        if not rocq.is_file():
            self.skipTest("local Rocq kernel is unavailable")
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / f"GuardDirected{name}.v"
            source.write_text(generated)
            result = subprocess.run(
                [
                    str(rocq),
                    "compile",
                    "-Q", "CRIS/itreeS", "ITreeS",
                    "-Q", "CRIS/theories", "CRIS",
                    "-Q", "CRIS/library", "CRIS",
                    "-Q", "CRIS/extract", "CRIS",
                    "-Q", "sequential", "CRIS",
                    str(source),
                ],
                cwd=repository,
                check=False,
                capture_output=True,
                text=True,
                timeout=120,
            )
            self.assertEqual(
                result.returncode,
                0,
                msg=(
                    f"{name} source-path kernel failure:\n"
                    f"{result.stdout}\n{result.stderr}"
                ),
            )

    def test_keyword_and_extended_call_source_paths_bind_generic_evidence(
        self,
    ) -> None:
        kw_python = build_python_frame_call_kw_construction_report(
            self.cpython_root
        )
        kw_bound = build_bound_method_call_kw_construction_report(
            self.cpython_root
        )
        kw_non_python = build_non_python_call_kw_construction_report(
            self.cpython_root
        )
        call_ex = build_call_ex_construction_report(self.cpython_root)
        cases = (
            (
                "CALL_KW_PY",
                {"call_kw_report": kw_python},
                "python-keyword-call-with-frame-and-exception-effects",
            ),
            (
                "CALL_KW_BOUND_METHOD",
                {"call_kw_report": kw_bound},
                "python-keyword-call-with-frame-and-exception-effects",
            ),
            (
                "CALL_KW_NON_PY",
                {"call_kw_report": kw_non_python},
                "non-python-keyword-call-with-vectorcall-and-periodic-effects",
            ),
            (
                "CALL_EX_NON_PY_GENERAL",
                {"call_ex_report": call_ex},
                "non-python-extended-call-with-tuple-and-periodic-effects",
            ),
            (
                "CALL_EX_PY",
                {"call_ex_report": call_ex},
                "python-extended-call-with-frame-and-exception-effects",
            ),
        )
        generated_by_name = {}
        for name, reports, operation in cases:
            with self.subTest(name=name):
                rule = extract_from_session(self.session, name)
                evidence = call_extended_construction_evidence(rule, **reports)
                plan = build_proof_plan(
                    rule,
                    construction_evidence=evidence,
                    source_root=self.cpython_root,
                    installation_report=self.installations,
                )
                self.assertIsNotNone(plan.generic_path_ir)
                assert plan.generic_path_ir is not None
                self.assertEqual(
                    plan.generic_path_ir.semantic_operation, operation
                )
                generated = instantiate_rocq(
                    rule,
                    installation_report=self.installations,
                    construction_evidence=evidence,
                    generic_path_ir=plan.generic_path_ir,
                )
                self.assertIn("generic_path_binding_sha256", generated)
                generated_by_name[name] = generated

        repository = Path(__file__).resolve().parents[3]
        rocq = repository / "_opam/bin/rocq"
        if not rocq.is_file():
            self.skipTest("local Rocq kernel is unavailable")
        with tempfile.TemporaryDirectory() as directory:
            for name, generated in generated_by_name.items():
                source = Path(directory) / f"GuardDirected{name}.v"
                source.write_text(generated)
                result = subprocess.run(
                    [
                        str(rocq),
                        "compile",
                        "-Q", "CRIS/itreeS", "ITreeS",
                        "-Q", "CRIS/theories", "CRIS",
                        "-Q", "CRIS/library", "CRIS",
                        "-Q", "CRIS/extract", "CRIS",
                        "-Q", "sequential", "CRIS",
                        str(source),
                    ],
                    cwd=repository,
                    check=False,
                    capture_output=True,
                    text=True,
                    timeout=120,
                )
                self.assertEqual(
                    result.returncode,
                    0,
                    msg=(
                        f"{name} source-path kernel failure:\n"
                        f"{result.stdout}\n{result.stderr}"
                    ),
                )

    def test_get_iter_source_paths_bind_generic_evidence(self) -> None:
        report = build_get_iter_construction_report(self.cpython_root)
        generated_by_name = {}
        for name in ("GET_ITER_SELF", "GET_ITER_VIRTUAL"):
            with self.subTest(name=name):
                rule = extract_from_session(self.session, name)
                evidence = get_iter_construction_evidence(rule, report)
                plan = build_proof_plan(
                    rule,
                    construction_evidence=evidence,
                    source_root=self.cpython_root,
                    installation_report=self.installations,
                )
                self.assertIsNotNone(plan.generic_path_ir)
                assert plan.generic_path_ir is not None
                self.assertEqual(
                    plan.generic_path_ir.semantic_operation,
                    "ordered-get-iter-dispatch",
                )
                generated = instantiate_rocq(
                    rule,
                    installation_report=self.installations,
                    construction_evidence=evidence,
                    generic_path_ir=plan.generic_path_ir,
                )
                self.assertIn("generic_path_binding_sha256", generated)
                generated_by_name[name] = generated

        repository = Path(__file__).resolve().parents[3]
        rocq = repository / "_opam/bin/rocq"
        if not rocq.is_file():
            self.skipTest("local Rocq kernel is unavailable")
        with tempfile.TemporaryDirectory() as directory:
            for name, generated in generated_by_name.items():
                source = Path(directory) / f"GuardDirected{name}.v"
                source.write_text(generated)
                result = subprocess.run(
                    [
                        str(rocq),
                        "compile",
                        "-Q", "CRIS/itreeS", "ITreeS",
                        "-Q", "CRIS/theories", "CRIS",
                        "-Q", "CRIS/library", "CRIS",
                        "-Q", "CRIS/extract", "CRIS",
                        "-Q", "sequential", "CRIS",
                        str(source),
                    ],
                    cwd=repository,
                    check=False,
                    capture_output=True,
                    text=True,
                    timeout=120,
                )
                self.assertEqual(
                    result.returncode,
                    0,
                    msg=(
                        f"{name} source-path kernel failure:\n"
                        f"{result.stdout}\n{result.stderr}"
                    ),
                )

    def test_unicode_add_source_paths_bind_generic_evidence(self) -> None:
        report = build_unicode_add_construction_report(self.cpython_root)
        expected = {
            "BINARY_OP_ADD_UNICODE": "unicode-add-value-observation",
            "BINARY_OP_INPLACE_ADD_UNICODE": (
                "unicode-inplace-add-store-observation"
            ),
        }
        generated_by_name = {}
        for name, operation in expected.items():
            with self.subTest(name=name):
                rule = extract_from_session(self.session, name)
                evidence = unicode_add_construction_evidence(rule, report)
                plan = build_proof_plan(
                    rule,
                    construction_evidence=evidence,
                    source_root=self.cpython_root,
                    installation_report=self.installations,
                )
                self.assertIsNotNone(plan.generic_path_ir)
                assert plan.generic_path_ir is not None
                self.assertEqual(
                    plan.generic_path_ir.semantic_operation, operation
                )
                generated = instantiate_rocq(
                    rule,
                    installation_report=self.installations,
                    construction_evidence=evidence,
                    generic_path_ir=plan.generic_path_ir,
                )
                self.assertIn("generic_path_binding_sha256", generated)
                generated_by_name[name] = generated

        repository = Path(__file__).resolve().parents[3]
        rocq = repository / "_opam/bin/rocq"
        if not rocq.is_file():
            self.skipTest("local Rocq kernel is unavailable")
        with tempfile.TemporaryDirectory() as directory:
            for name, generated in generated_by_name.items():
                source = Path(directory) / f"GuardDirected{name}.v"
                source.write_text(generated)
                result = subprocess.run(
                    [
                        str(rocq),
                        "compile",
                        "-Q", "CRIS/itreeS", "ITreeS",
                        "-Q", "CRIS/theories", "CRIS",
                        "-Q", "CRIS/library", "CRIS",
                        "-Q", "CRIS/extract", "CRIS",
                        "-Q", "sequential", "CRIS",
                        str(source),
                    ],
                    cwd=repository,
                    check=False,
                    capture_output=True,
                    text=True,
                    timeout=120,
                )
                self.assertEqual(
                    result.returncode,
                    0,
                    msg=(
                        f"{name} source-path kernel failure:\n"
                        f"{result.stdout}\n{result.stderr}"
                    ),
                )

    def test_binary_extend_source_path_binds_generic_evidence(self) -> None:
        report = build_binary_extend_construction_report(self.cpython_root)
        rule = extract_from_session(self.session, "BINARY_OP_EXTEND")
        evidence = binary_extend_construction_evidence(rule, report)
        plan = build_proof_plan(
            rule,
            construction_evidence=evidence,
            source_root=self.cpython_root,
            installation_report=self.installations,
        )
        self.assertIsNotNone(plan.generic_path_ir)
        assert plan.generic_path_ir is not None
        self.assertEqual(
            plan.generic_path_ir.semantic_operation,
            "descriptor-dispatched-binary-operation",
        )
        generated = instantiate_rocq(
            rule,
            installation_report=self.installations,
            construction_evidence=evidence,
            generic_path_ir=plan.generic_path_ir,
        )
        self.assertIn("generic_path_binding_sha256", generated)

        repository = Path(__file__).resolve().parents[3]
        rocq = repository / "_opam/bin/rocq"
        if not rocq.is_file():
            self.skipTest("local Rocq kernel is unavailable")
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "GuardDirectedBinaryOpExtend.v"
            source.write_text(generated)
            result = subprocess.run(
                [
                    str(rocq),
                    "compile",
                    "-Q", "CRIS/itreeS", "ITreeS",
                    "-Q", "CRIS/theories", "CRIS",
                    "-Q", "CRIS/library", "CRIS",
                    "-Q", "CRIS/extract", "CRIS",
                    "-Q", "sequential", "CRIS",
                    str(source),
                ],
                cwd=repository,
                check=False,
                capture_output=True,
                text=True,
                timeout=120,
            )
            self.assertEqual(
                result.returncode,
                0,
                msg=(
                    "BINARY_OP_EXTEND source-path kernel failure:\n"
                    f"{result.stdout}\n{result.stderr}"
                ),
            )

    def test_exact_truth_source_paths_bind_generic_evidence(self) -> None:
        names = (
            "TO_BOOL_BOOL",
            "TO_BOOL_INT",
            "TO_BOOL_LIST",
            "TO_BOOL_NONE",
            "TO_BOOL_STR",
        )
        generated_by_name = {}
        for name in names:
            with self.subTest(name=name):
                rule = extract_from_session(self.session, name)
                evidence = truthiness_evidence(rule, self.installations)
                plan = build_proof_plan(
                    rule,
                    truth_evidence=evidence,
                    source_root=self.cpython_root,
                    installation_report=self.installations,
                )
                self.assertIsNotNone(plan.generic_path_ir)
                assert plan.generic_path_ir is not None
                self.assertEqual(
                    plan.generic_path_ir.semantic_operation, "truth-test"
                )
                generated = instantiate_rocq(
                    rule,
                    installation_report=self.installations,
                    truth_evidence=evidence,
                    generic_path_ir=plan.generic_path_ir,
                )
                self.assertIn("generic_path_binding_sha256", generated)
                generated_by_name[name] = generated

        repository = Path(__file__).resolve().parents[3]
        rocq = repository / "_opam/bin/rocq"
        if not rocq.is_file():
            self.skipTest("local Rocq kernel is unavailable")
        with tempfile.TemporaryDirectory() as directory:
            for name, generated in generated_by_name.items():
                source = Path(directory) / f"GuardDirected{name}.v"
                source.write_text(generated)
                result = subprocess.run(
                    [
                        str(rocq),
                        "compile",
                        "-Q", "CRIS/itreeS", "ITreeS",
                        "-Q", "CRIS/theories", "CRIS",
                        "-Q", "CRIS/library", "CRIS",
                        "-Q", "CRIS/extract", "CRIS",
                        "-Q", "sequential", "CRIS",
                        str(source),
                    ],
                    cwd=repository,
                    check=False,
                    capture_output=True,
                    text=True,
                    timeout=120,
                )
                self.assertEqual(
                    result.returncode,
                    0,
                    msg=(
                        f"{name} source-path kernel failure:\n"
                        f"{result.stdout}\n{result.stderr}"
                    ),
                )

    def test_always_true_source_path_binds_generic_evidence(self) -> None:
        rule = extract_from_session(self.session, "TO_BOOL_ALWAYS_TRUE")
        report = build_to_bool_always_true_construction_report(
            self.cpython_root
        )
        evidence = always_true_construction_evidence(rule, report)
        plan = build_proof_plan(
            rule,
            construction_evidence=evidence,
            source_root=self.cpython_root,
            installation_report=self.installations,
        )
        self.assertIsNotNone(plan.generic_path_ir)
        assert plan.generic_path_ir is not None
        self.assertEqual(
            plan.generic_path_ir.semantic_operation,
            "truthiness-with-user-code-effects",
        )
        generated = instantiate_rocq(
            rule,
            installation_report=self.installations,
            construction_evidence=evidence,
            generic_path_ir=plan.generic_path_ir,
        )
        self.assertIn("generic_path_binding_sha256", generated)

        repository = Path(__file__).resolve().parents[3]
        rocq = repository / "_opam/bin/rocq"
        if not rocq.is_file():
            self.skipTest("local Rocq kernel is unavailable")
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "GuardDirectedToBoolAlwaysTrue.v"
            source.write_text(generated)
            result = subprocess.run(
                [
                    str(rocq),
                    "compile",
                    "-Q", "CRIS/itreeS", "ITreeS",
                    "-Q", "CRIS/theories", "CRIS",
                    "-Q", "CRIS/library", "CRIS",
                    "-Q", "CRIS/extract", "CRIS",
                    "-Q", "sequential", "CRIS",
                    str(source),
                ],
                cwd=repository,
                check=False,
                capture_output=True,
                text=True,
                timeout=120,
            )
            self.assertEqual(
                result.returncode,
                0,
                msg=(
                    "TO_BOOL_ALWAYS_TRUE source-path kernel failure:\n"
                    f"{result.stdout}\n{result.stderr}"
                ),
            )

    def test_exact_comparison_source_paths_bind_generic_evidence(
        self,
    ) -> None:
        names = (
            "COMPARE_OP_INT",
            "COMPARE_OP_FLOAT",
            "COMPARE_OP_STR",
        )
        generated_by_name = {}
        for name in names:
            with self.subTest(name=name):
                rule = extract_from_session(self.session, name)
                evidence = comparison_evidence(rule, self.installations)
                plan = build_proof_plan(
                    rule,
                    comparison_evidence=evidence,
                    source_root=self.cpython_root,
                    installation_report=self.installations,
                )
                self.assertIsNotNone(plan.generic_path_ir)
                assert plan.generic_path_ir is not None
                self.assertEqual(
                    plan.generic_path_ir.semantic_operation, "compare"
                )
                generated = instantiate_rocq(
                    rule,
                    installation_report=self.installations,
                    comparison_evidence=evidence,
                    generic_path_ir=plan.generic_path_ir,
                )
                self.assertIn("generic_path_binding_sha256", generated)
                self.assertIn(
                    "extracted_installed_dispatch input =\n"
                    "        generic_compare (extracted_installed_state input)",
                    generated,
                )
                generated_by_name[name] = generated

        repository = Path(__file__).resolve().parents[3]
        rocq = repository / "_opam/bin/rocq"
        if not rocq.is_file():
            self.skipTest("local Rocq kernel is unavailable")
        with tempfile.TemporaryDirectory() as directory:
            for name, generated in generated_by_name.items():
                source = Path(directory) / f"GuardDirected{name}.v"
                source.write_text(generated)
                result = subprocess.run(
                    [
                        str(rocq),
                        "compile",
                        "-Q", "CRIS/itreeS", "ITreeS",
                        "-Q", "CRIS/theories", "CRIS",
                        "-Q", "CRIS/library", "CRIS",
                        "-Q", "CRIS/extract", "CRIS",
                        "-Q", "sequential", "CRIS",
                        str(source),
                    ],
                    cwd=repository,
                    check=False,
                    capture_output=True,
                    text=True,
                    timeout=120,
                )
                self.assertEqual(
                    result.returncode,
                    0,
                    msg=(
                        f"{name} source-path kernel failure:\n"
                        f"{result.stdout}\n{result.stderr}"
                    ),
                )

    def test_unpack_source_paths_bind_generic_evidence(self) -> None:
        report = build_unpack_installation_report(self.cpython_root)
        names = (
            "UNPACK_SEQUENCE_TUPLE",
            "UNPACK_SEQUENCE_LIST",
            "UNPACK_SEQUENCE_TWO_TUPLE",
        )
        generated_by_name = {}
        for name in names:
            with self.subTest(name=name):
                rule = extract_from_session(self.session, name)
                evidence = unpack_sequence_evidence(rule, report)
                plan = build_proof_plan(
                    rule,
                    unpack_evidence=evidence,
                    source_root=self.cpython_root,
                    installation_report=self.installations,
                )
                self.assertIsNotNone(plan.generic_path_ir)
                assert plan.generic_path_ir is not None
                self.assertEqual(
                    plan.generic_path_ir.semantic_operation, "unpack"
                )
                generated = instantiate_rocq(
                    rule,
                    installation_report=self.installations,
                    unpack_evidence=evidence,
                    generic_path_ir=plan.generic_path_ir,
                )
                self.assertIn("generic_path_binding_sha256", generated)
                generated_by_name[name] = generated

        repository = Path(__file__).resolve().parents[3]
        rocq = repository / "_opam/bin/rocq"
        if not rocq.is_file():
            self.skipTest("local Rocq kernel is unavailable")
        with tempfile.TemporaryDirectory() as directory:
            for name, generated in generated_by_name.items():
                source = Path(directory) / f"GuardDirected{name}.v"
                source.write_text(generated)
                result = subprocess.run(
                    [
                        str(rocq),
                        "compile",
                        "-Q", "CRIS/itreeS", "ITreeS",
                        "-Q", "CRIS/theories", "CRIS",
                        "-Q", "CRIS/library", "CRIS",
                        "-Q", "CRIS/extract", "CRIS",
                        "-Q", "sequential", "CRIS",
                        str(source),
                    ],
                    cwd=repository,
                    check=False,
                    capture_output=True,
                    text=True,
                    timeout=120,
                )
                self.assertEqual(
                    result.returncode,
                    0,
                    msg=(
                        f"{name} source-path kernel failure:\n"
                        f"{result.stdout}\n{result.stderr}"
                    ),
                )

    def test_direct_subscript_source_paths_bind_generic_evidence(
        self,
    ) -> None:
        names = (
            "BINARY_OP_SUBSCR_LIST_INT",
            "BINARY_OP_SUBSCR_LIST_SLICE",
            "BINARY_OP_SUBSCR_STR_INT",
            "BINARY_OP_SUBSCR_USTR_INT",
            "BINARY_OP_SUBSCR_TUPLE_INT",
            "BINARY_OP_SUBSCR_DICT",
        )
        generated_by_name = {}
        for name in names:
            with self.subTest(name=name):
                rule = extract_from_session(self.session, name)
                evidence = subscript_evidence(rule, self.installations)
                plan = build_proof_plan(
                    rule,
                    subscript_evidence=evidence,
                    source_root=self.cpython_root,
                    installation_report=self.installations,
                )
                self.assertIsNotNone(plan.generic_path_ir)
                assert plan.generic_path_ir is not None
                self.assertEqual(
                    plan.generic_path_ir.semantic_operation, "subscript"
                )
                generated = instantiate_rocq(
                    rule,
                    installation_report=self.installations,
                    subscript_evidence=evidence,
                    generic_path_ir=plan.generic_path_ir,
                )
                self.assertIn("generic_path_binding_sha256", generated)
                generated_by_name[name] = generated

        repository = Path(__file__).resolve().parents[3]
        rocq = repository / "_opam/bin/rocq"
        if not rocq.is_file():
            self.skipTest("local Rocq kernel is unavailable")
        with tempfile.TemporaryDirectory() as directory:
            for name, generated in generated_by_name.items():
                source = Path(directory) / f"GuardDirected{name}.v"
                source.write_text(generated)
                result = subprocess.run(
                    [
                        str(rocq),
                        "compile",
                        "-Q", "CRIS/itreeS", "ITreeS",
                        "-Q", "CRIS/theories", "CRIS",
                        "-Q", "CRIS/library", "CRIS",
                        "-Q", "CRIS/extract", "CRIS",
                        "-Q", "sequential", "CRIS",
                        str(source),
                    ],
                    cwd=repository,
                    check=False,
                    capture_output=True,
                    text=True,
                    timeout=120,
                )
                self.assertEqual(
                    result.returncode,
                    0,
                    msg=(
                        f"{name} source-path kernel failure:\n"
                        f"{result.stdout}\n{result.stderr}"
                    ),
                )

    def test_hybrid_getitem_source_path_binds_generic_evidence(
        self,
    ) -> None:
        rule = extract_from_session(self.session, "BINARY_OP_SUBSCR_GETITEM")
        report = build_subscript_getitem_construction_report(self.cpython_root)
        evidence = getitem_construction_evidence(rule, report)
        plan = build_proof_plan(
            rule,
            construction_evidence=evidence,
            source_root=self.cpython_root,
            installation_report=self.installations,
        )
        self.assertIsNotNone(plan.generic_path_ir)
        assert plan.generic_path_ir is not None
        self.assertEqual(plan.generic_path_ir.semantic_operation, "subscript")
        generated = instantiate_rocq(
            rule,
            installation_report=self.installations,
            construction_evidence=evidence,
            generic_path_ir=plan.generic_path_ir,
        )
        self.assertIn("generic_path_binding_sha256", generated)

        repository = Path(__file__).resolve().parents[3]
        rocq = repository / "_opam/bin/rocq"
        if not rocq.is_file():
            self.skipTest("local Rocq kernel is unavailable")
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "GuardDirectedBinaryOpSubscrGetitem.v"
            source.write_text(generated)
            result = subprocess.run(
                [
                    str(rocq),
                    "compile",
                    "-Q", "CRIS/itreeS", "ITreeS",
                    "-Q", "CRIS/theories", "CRIS",
                    "-Q", "CRIS/library", "CRIS",
                    "-Q", "CRIS/extract", "CRIS",
                    "-Q", "sequential", "CRIS",
                    str(source),
                ],
                cwd=repository,
                check=False,
                capture_output=True,
                text=True,
                timeout=120,
            )
            self.assertEqual(
                result.returncode,
                0,
                msg=(
                    "BINARY_OP_SUBSCR_GETITEM source-path kernel failure:\n"
                    f"{result.stdout}\n{result.stderr}"
                ),
            )

    def test_load_attr_source_paths_bind_generic_evidence(self) -> None:
        invalidation = build_version_invalidation_report(self.cpython_root)
        groups = (
            (
                (
                    "LOAD_ATTR_INSTANCE_VALUE",
                    "LOAD_ATTR_SLOT",
                    "LOAD_ATTR_WITH_HINT",
                    "LOAD_ATTR_MODULE",
                ),
                build_versioned_property_report(self.cpython_root),
                load_attr_construction_evidence,
            ),
            (
                (
                    "LOAD_ATTR_PROPERTY",
                    "LOAD_ATTR_GETATTRIBUTE_OVERRIDDEN",
                ),
                build_cache_construction_report(self.cpython_root),
                load_attr_callable_construction_evidence,
            ),
            (
                (
                    "LOAD_ATTR_METHOD_WITH_VALUES",
                    "LOAD_ATTR_NONDESCRIPTOR_WITH_VALUES",
                    "LOAD_ATTR_METHOD_NO_DICT",
                    "LOAD_ATTR_NONDESCRIPTOR_NO_DICT",
                    "LOAD_ATTR_METHOD_LAZY_DICT",
                ),
                build_load_method_construction_report(self.cpython_root),
                load_attr_method_construction_evidence,
            ),
            (
                (
                    "LOAD_ATTR_CLASS",
                    "LOAD_ATTR_CLASS_WITH_METACLASS_CHECK",
                ),
                build_load_class_construction_report(self.cpython_root),
                load_attr_class_construction_evidence,
            ),
        )
        generated_by_name = {}
        for names, report, evidence_builder in groups:
            for name in names:
                with self.subTest(name=name):
                    rule = extract_from_session(self.session, name)
                    evidence = evidence_builder(rule, report, invalidation)
                    plan = build_proof_plan(
                        rule,
                        construction_evidence=evidence,
                        source_root=self.cpython_root,
                        installation_report=self.installations,
                    )
                    self.assertIsNotNone(plan.generic_path_ir)
                    assert plan.generic_path_ir is not None
                    self.assertEqual(
                        plan.generic_path_ir.value_domain,
                        "load-attr-source-slice",
                    )
                    generated = instantiate_rocq(
                        rule,
                        installation_report=self.installations,
                        construction_evidence=evidence,
                        generic_path_ir=plan.generic_path_ir,
                    )
                    self.assertIn("generic_path_binding_sha256", generated)
                    generated_by_name[name] = generated

        repository = Path(__file__).resolve().parents[3]
        rocq = repository / "_opam/bin/rocq"
        if not rocq.is_file():
            self.skipTest("local Rocq kernel is unavailable")
        with tempfile.TemporaryDirectory() as directory:
            for name, generated in generated_by_name.items():
                source = Path(directory) / f"GuardDirected{name}.v"
                source.write_text(generated)
                result = subprocess.run(
                    [
                        str(rocq),
                        "compile",
                        "-Q", "CRIS/itreeS", "ITreeS",
                        "-Q", "CRIS/theories", "CRIS",
                        "-Q", "CRIS/library", "CRIS",
                        "-Q", "CRIS/extract", "CRIS",
                        "-Q", "sequential", "CRIS",
                        str(source),
                    ],
                    cwd=repository,
                    check=False,
                    capture_output=True,
                    text=True,
                    timeout=120,
                )
                self.assertEqual(
                    result.returncode,
                    0,
                    msg=(
                        f"{name} source-path kernel failure:\n"
                        f"{result.stdout}\n{result.stderr}"
                    ),
                )


if __name__ == "__main__":
    unittest.main()
