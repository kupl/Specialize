from __future__ import annotations

from dataclasses import replace
import json
import os
from pathlib import Path
import shutil
import tempfile
import unittest

from tools.cpython_specialize.compcert_bridge import (
    CompCertBridgeError,
    CompCertToolchain,
    GuardSelectedLoadAttrClightEvidence,
)
from tools.cpython_specialize.compcert_evidence_factory import (
    build_guard_selected_compcert_evidence,
    compile_compcert_specialization_artifact,
    compcert_capability,
)
from tools.cpython_specialize.extractor import (
    analyze_cpython,
    extract_from_session,
)
from tools.cpython_specialize.generic_path_ir import (
    GenericPathExtractionError,
    extract_load_attr_guard_directed_generic_path,
)
from tools.cpython_specialize.installations import build_installation_report
from tools.cpython_specialize.load_class_construction import (
    build_load_class_construction_report,
)
from tools.cpython_specialize.load_method_construction import (
    build_load_method_construction_report,
)
from tools.cpython_specialize.load_attr_compcert import (
    supports_guard_selected_load_attr,
    validate_guard_selected_load_attr_macro_binding,
)
from tools.cpython_specialize.templates import build_proof_plan, instantiate_rocq
from tools.cpython_specialize.templates.evidence import (
    load_attr_class_construction_evidence,
    load_attr_construction_evidence,
    load_attr_method_construction_evidence,
)
from tools.cpython_specialize.version_invalidation import (
    build_version_invalidation_report,
)
from tools.cpython_specialize.versioned_property import (
    build_versioned_property_report,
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
DIRECT_CASES = (
    ("LOAD_ATTR_INSTANCE_VALUE", "inline-values", "inline-values"),
    ("LOAD_ATTR_SLOT", "object-slot", "object-slot"),
    (
        "LOAD_ATTR_WITH_HINT",
        "materialized-dict-hint",
        "materialized-dict-hint",
    ),
)
METHOD_CASES = (
    (
        "LOAD_ATTR_METHOD_WITH_VALUES",
        "method-with-values-type-version-only",
        "retain-owner-as-self",
        (2, 0, 0),
        3,
    ),
    (
        "LOAD_ATTR_NONDESCRIPTOR_WITH_VALUES",
        "nondescriptor-with-values-type-version-only",
        "close-owner-without-self",
        (1, 0, 0),
        3,
    ),
    (
        "LOAD_ATTR_METHOD_NO_DICT",
        "method-no-dict",
        "retain-owner-as-self",
        (2, 0, 0),
        2,
    ),
    (
        "LOAD_ATTR_NONDESCRIPTOR_NO_DICT",
        "nondescriptor-no-dict",
        "close-owner-without-self",
        (1, 0, 0),
        2,
    ),
    (
        "LOAD_ATTR_METHOD_LAZY_DICT",
        "method-lazy-dict",
        "retain-owner-as-self",
        (2, 0, 0),
        3,
    ),
)
CLASS_CASES = (
    ("LOAD_ATTR_CLASS", "immutable-metaclass", "uop"),
    (
        "LOAD_ATTR_CLASS_WITH_METACLASS_CHECK",
        "versioned-metaclass",
        "macro",
    ),
)


class LoadAttrCompCertExtractionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        if not CURRENT_CPYTHON.is_dir():
            raise unittest.SkipTest("current CPython source tree is unavailable")
        cls.session = analyze_cpython(CURRENT_CPYTHON)
        cls.invalidation = build_version_invalidation_report(CURRENT_CPYTHON)
        cls.method_report = build_load_method_construction_report(
            CURRENT_CPYTHON
        )
        cls.class_report = build_load_class_construction_report(
            CURRENT_CPYTHON
        )

    @classmethod
    def _inputs(cls, name: str, group: str):
        rule = extract_from_session(cls.session, name)
        report = build_versioned_property_report(
            CURRENT_CPYTHON, construction_groups=(group,)
        )
        construction = load_attr_construction_evidence(
            rule, report, cls.invalidation
        )
        return rule, construction

    @classmethod
    def _method_inputs(cls, name: str):
        rule = extract_from_session(cls.session, name)
        construction = load_attr_method_construction_evidence(
            rule, cls.method_report, cls.invalidation
        )
        return rule, construction

    @classmethod
    def _class_inputs(cls, name: str):
        rule = extract_from_session(cls.session, name)
        construction = load_attr_class_construction_evidence(
            rule, cls.class_report, cls.invalidation
        )
        return rule, construction

    def test_three_direct_profiles_select_one_common_capability(self) -> None:
        for name, group, variant in DIRECT_CASES:
            with self.subTest(name=name):
                rule, construction = self._inputs(name, group)
                self.assertEqual(construction.variant_id, variant)
                self.assertTrue(
                    supports_guard_selected_load_attr(rule, construction)
                )
                self.assertEqual(
                    compcert_capability(
                        rule, construction_evidence=construction
                    ),
                    "guard-selected-load-attr-observation",
                )
                path = extract_load_attr_guard_directed_generic_path(
                    rule, CURRENT_CPYTHON, construction
                )
                self.assertEqual(path.value_domain, "load-attr-source-slice")
                self.assertEqual((path.input_arity, path.output_arity), (1, 2))
                self.assertEqual(len(path.semantic_frontier), 1)
                generic_steps = tuple(
                    step for step in path.steps
                    if step.kind == "generic-transition"
                )
                self.assertTrue(generic_steps)
                # The selected source receipt consists of statement lines,
                # not complete generic functions.
                self.assertTrue(all(
                    step.source_span.start_line == step.source_span.end_line
                    for step in generic_steps
                ))

    def test_module_profile_selects_the_same_observable_capability(self) -> None:
        rule, construction = self._inputs("LOAD_ATTR_MODULE", "module-dict")
        self.assertIn(
            construction.variant_id,
            {"module-dict", "module-dict-getattr-absence"},
        )
        self.assertEqual(len(construction.remaining_contracts), 1)
        self.assertTrue(
            supports_guard_selected_load_attr(rule, construction)
        )
        self.assertEqual(
            compcert_capability(rule, construction_evidence=construction),
            "guard-selected-load-attr-observation",
        )
        path = extract_load_attr_guard_directed_generic_path(
            rule, CURRENT_CPYTHON, construction
        )
        self.assertEqual(path.value_domain, "load-attr-source-slice")
        self.assertEqual((path.input_arity, path.output_arity), (1, 2))
        self.assertEqual(len(path.semantic_frontier), 1)
        generic_steps = tuple(
            step for step in path.steps
            if step.kind == "generic-transition"
        )
        self.assertTrue(generic_steps)
        self.assertTrue(all(
            step.source_span.start_line == step.source_span.end_line
            for step in generic_steps
        ))

    def test_five_method_profiles_select_the_same_capability(self) -> None:
        for name, variant, owner_transition, output_extent, frontier_count in (
            METHOD_CASES
        ):
            with self.subTest(name=name):
                rule, construction = self._method_inputs(name)
                self.assertEqual(construction.variant_id, variant)
                self.assertEqual(
                    len(construction.remaining_contracts), frontier_count
                )
                self.assertTrue(
                    supports_guard_selected_load_attr(rule, construction)
                )
                self.assertEqual(
                    compcert_capability(
                        rule, construction_evidence=construction
                    ),
                    "guard-selected-load-attr-observation",
                )
                path = extract_load_attr_guard_directed_generic_path(
                    rule, CURRENT_CPYTHON, construction
                )
                self.assertEqual(path.value_domain, "load-attr-source-slice")
                self.assertEqual(path.input_arity, 1)
                self.assertEqual(
                    path.output_arity, output_extent[0]
                )
                self.assertEqual(len(path.semantic_frontier), 1)
                self.assertIn(
                    owner_transition,
                    {
                        "retain-owner-as-self",
                        "close-owner-without-self",
                    },
                )
                generic_steps = tuple(
                    step for step in path.steps
                    if step.kind == "generic-transition"
                )
                self.assertTrue(generic_steps)
                self.assertTrue(all(
                    step.source_span.start_line == step.source_span.end_line
                    for step in generic_steps
                ))

    def test_two_class_profiles_select_the_same_capability(self) -> None:
        for name, variant, action_kind in CLASS_CASES:
            with self.subTest(name=name):
                rule, construction = self._class_inputs(name)
                self.assertEqual(construction.variant_id, variant)
                self.assertEqual(rule.fast_action.kind, action_kind)
                self.assertEqual(len(construction.remaining_contracts), 3)
                self.assertTrue(
                    supports_guard_selected_load_attr(rule, construction)
                )
                self.assertEqual(
                    compcert_capability(
                        rule, construction_evidence=construction
                    ),
                    "guard-selected-load-attr-observation",
                )
                path = extract_load_attr_guard_directed_generic_path(
                    rule, CURRENT_CPYTHON, construction
                )
                self.assertEqual(path.value_domain, "load-attr-source-slice")
                self.assertEqual((path.input_arity, path.output_arity), (1, 1))
                self.assertEqual(len(path.semantic_frontier), 1)
                generic_steps = tuple(
                    step for step in path.steps
                    if step.kind == "generic-transition"
                )
                self.assertTrue(generic_steps)
                self.assertTrue(all(
                    step.source_span.start_line == step.source_span.end_line
                    for step in generic_steps
                ))

    def _source_override(self, root: Path, relative: str) -> Path:
        destination = root / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(CURRENT_CPYTHON / relative, destination)
        return destination

    def test_unselected_method_branch_is_not_a_generic_dependency(self) -> None:
        rule, construction = self._inputs(
            "LOAD_ATTR_INSTANCE_VALUE", "inline-values"
        )
        original = extract_load_attr_guard_directed_generic_path(
            rule, CURRENT_CPYTHON, construction
        )
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            bytecodes = self._source_override(root, "Python/bytecodes.c")
            source = bytecodes.read_text()
            old = "_Py_LoadAttr_StackRefSteal(tstate, owner, name, self_or_null)"
            self.assertEqual(source.count(old), 1)
            bytecodes.write_text(source.replace(
                old,
                "_Py_LoadAttr_StackRefStealDifferent("
                "tstate, owner, name, self_or_null)",
                1,
            ))
            mutated = extract_load_attr_guard_directed_generic_path(
                rule,
                CURRENT_CPYTHON,
                construction,
                source_overrides={"Python/bytecodes.c": bytecodes},
            )
            self.assertEqual(mutated.semantic_sha256, original.semantic_sha256)
            self.assertEqual(mutated.binding_sha256, original.binding_sha256)

    def test_unselected_ordinary_branch_is_not_a_method_dependency(self) -> None:
        rule, construction = self._method_inputs(
            "LOAD_ATTR_METHOD_NO_DICT"
        )
        original = extract_load_attr_guard_directed_generic_path(
            rule, CURRENT_CPYTHON, construction
        )
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            bytecodes = self._source_override(root, "Python/bytecodes.c")
            source = bytecodes.read_text()
            old = (
                "_PyObject_GetAttrStackRef("
                "PyStackRef_AsPyObjectBorrow(owner), name)"
            )
            self.assertEqual(source.count(old), 1)
            bytecodes.write_text(source.replace(
                old,
                "_PyObject_GetAttrStackRefDifferent("
                "PyStackRef_AsPyObjectBorrow(owner), name)",
                1,
            ))
            mutated = extract_load_attr_guard_directed_generic_path(
                rule,
                CURRENT_CPYTHON,
                construction,
                source_overrides={"Python/bytecodes.c": bytecodes},
            )
            self.assertEqual(mutated.semantic_sha256, original.semantic_sha256)
            self.assertEqual(mutated.binding_sha256, original.binding_sha256)

    def test_selected_ordinary_provider_mutation_fails_closed(self) -> None:
        rule, construction = self._inputs(
            "LOAD_ATTR_INSTANCE_VALUE", "inline-values"
        )
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            object_source = self._source_override(root, "Objects/object.c")
            source = object_source.read_text()
            old = "result = (*tp->tp_getattro)(v, name);"
            marker = "_PyObject_GetAttrStackRef(PyObject *v, PyObject *name)"
            start = source.index(marker)
            mutation = source.index(old, start)
            object_source.write_text(
                source[:mutation]
                + "result = (*tp->tp_getattro_different)(v, name);"
                + source[mutation + len(old):]
            )
            with self.assertRaises(GenericPathExtractionError):
                extract_load_attr_guard_directed_generic_path(
                    rule,
                    CURRENT_CPYTHON,
                    construction,
                    source_overrides={"Objects/object.c": object_source},
                )

    def test_selected_method_provider_mutation_fails_closed(self) -> None:
        rule, construction = self._method_inputs(
            "LOAD_ATTR_METHOD_NO_DICT"
        )
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            object_source = self._source_override(root, "Objects/object.c")
            source = object_source.read_text()
            old = "_PyType_LookupStackRefAndVersion(tp, name, method);"
            marker = "_PyObject_GetMethodStackRef(PyThreadState *ts"
            start = source.index(marker)
            mutation = source.index(old, start)
            object_source.write_text(
                source[:mutation]
                + "_PyType_LookupStackRefAndVersionDifferent("
                "tp, name, method);"
                + source[mutation + len(old):]
            )
            with self.assertRaises(GenericPathExtractionError):
                extract_load_attr_guard_directed_generic_path(
                    rule,
                    CURRENT_CPYTHON,
                    construction,
                    source_overrides={"Objects/object.c": object_source},
                )

    def test_selected_class_provider_mutation_fails_closed(self) -> None:
        rule, construction = self._class_inputs("LOAD_ATTR_CLASS")
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            type_source = self._source_override(root, "Objects/typeobject.c")
            source = type_source.read_text()
            old = (
                "_PyType_LookupStackRefAndVersion("
                "type, name, &attribute_ref.ref);"
            )
            marker = "_Py_type_getattro_stackref(PyTypeObject *type"
            start = source.index(marker)
            mutation = source.index(old, start)
            type_source.write_text(
                source[:mutation]
                + "_PyType_LookupStackRefAndVersionDifferent("
                "type, name, &attribute_ref.ref);"
                + source[mutation + len(old):]
            )
            with self.assertRaises(GenericPathExtractionError):
                extract_load_attr_guard_directed_generic_path(
                    rule,
                    CURRENT_CPYTHON,
                    construction,
                    source_overrides={"Objects/typeobject.c": type_source},
                )

    def test_unselected_module_getattr_branch_is_not_a_dependency(self) -> None:
        rule, construction = self._inputs("LOAD_ATTR_MODULE", "module-dict")
        original = extract_load_attr_guard_directed_generic_path(
            rule, CURRENT_CPYTHON, construction
        )
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            module_source = self._source_override(
                root, "Objects/moduleobject.c"
            )
            source = module_source.read_text()
            old = "PyObject *result = PyObject_CallOneArg(getattr, name);"
            marker = "_Py_module_getattro_impl(PyModuleObject *m"
            start = source.index(marker)
            mutation = source.index(old, start)
            module_source.write_text(
                source[:mutation]
                + "PyObject *result = PyObject_CallOneArgDifferent("
                "getattr, name);"
                + source[mutation + len(old):]
            )
            mutated = extract_load_attr_guard_directed_generic_path(
                rule,
                CURRENT_CPYTHON,
                construction,
                source_overrides={"Objects/moduleobject.c": module_source},
            )
            self.assertEqual(mutated.semantic_sha256, original.semantic_sha256)
            self.assertEqual(mutated.binding_sha256, original.binding_sha256)

    def test_selected_module_dict_lookup_mutation_fails_closed(self) -> None:
        rule, construction = self._inputs("LOAD_ATTR_MODULE", "module-dict")
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            object_source = self._source_override(root, "Objects/object.c")
            source = object_source.read_text()
            old = "int rc = PyDict_GetItemRef(dict, name, &res);"
            marker = "_PyObject_GenericGetAttrWithDict(PyObject *obj"
            start = source.index(marker)
            mutation = source.index(old, start)
            object_source.write_text(
                source[:mutation]
                + "int rc = PyDict_GetItemRefDifferent(dict, name, &res);"
                + source[mutation + len(old):]
            )
            with self.assertRaises(GenericPathExtractionError):
                extract_load_attr_guard_directed_generic_path(
                    rule,
                    CURRENT_CPYTHON,
                    construction,
                    source_overrides={"Objects/object.c": object_source},
                )


@unittest.skipUnless(
    HAS_COMPCERT,
    "CompCert toolchain paths are not configured",
)
class LoadAttrCompCertKernelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        if not CURRENT_CPYTHON.is_dir():
            raise unittest.SkipTest("current CPython source tree is unavailable")
        cls.session = analyze_cpython(CURRENT_CPYTHON)
        cls.installations = build_installation_report(CURRENT_CPYTHON)
        cls.invalidation = build_version_invalidation_report(CURRENT_CPYTHON)
        cls.method_report = build_load_method_construction_report(
            CURRENT_CPYTHON
        )
        cls.class_report = build_load_class_construction_report(
            CURRENT_CPYTHON
        )
        cls.toolchain = CompCertToolchain.discover(
            clightgen=Path(os.environ["COMPCERT_CLIGHTGEN"]),
            coqc=Path(os.environ["COMPCERT_COQC"]),
        )

    def test_eight_profiles_reach_top_kernel_without_whole_contract(self) -> None:
        cases = (
            *(
                (
                    name,
                    "direct",
                    group,
                    variant,
                    "close-owner-after-selected-cell+conditional-null-tail",
                    (1, 0, 1),
                    2,
                )
                for name, group, variant in DIRECT_CASES
            ),
            *(
                (
                    name,
                    "method",
                    None,
                    variant,
                    owner_transition,
                    output_extent,
                    frontier_count,
                )
                for (
                    name,
                    variant,
                    owner_transition,
                    output_extent,
                    frontier_count,
                ) in METHOD_CASES
            ),
        )
        for (
            name,
            case_kind,
            group,
            variant,
            owner_transition,
            output_extent,
            frontier_count,
        ) in cases:
            with self.subTest(name=name), tempfile.TemporaryDirectory() as directory:
                rule = extract_from_session(self.session, name)
                if case_kind == "direct":
                    assert group is not None
                    construction = load_attr_construction_evidence(
                        rule,
                        build_versioned_property_report(
                            CURRENT_CPYTHON, construction_groups=(group,)
                        ),
                        self.invalidation,
                    )
                else:
                    construction = load_attr_method_construction_evidence(
                        rule, self.method_report, self.invalidation
                    )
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
                    evidence, GuardSelectedLoadAttrClightEvidence
                )
                assert isinstance(
                    evidence, GuardSelectedLoadAttrClightEvidence
                )
                self.assertEqual(evidence.variant_id, variant)
                self.assertEqual(
                    evidence.owner_transition, owner_transition
                )
                self.assertEqual(
                    evidence.macro_input_extent, (1, 0, 0)
                )
                self.assertEqual(
                    evidence.macro_output_extent, output_extent
                )
                slice_source = (
                    output / "generated/GuardSelectedLoadAttrClight.c"
                ).read_text()
                if owner_transition == "retain-owner-as-self":
                    self.assertIn(
                        "_CRISObservedRetainedSelf(owner);",
                        slice_source,
                    )
                else:
                    self.assertNotIn(
                        "_CRISObservedRetainedSelf", slice_source
                    )
                    self.assertNotIn(
                        "_CRISObservedOwnerConsumed", slice_source
                    )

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
                self.assertEqual(
                    len(source_contracts), 1 + frontier_count
                )
                self.assertEqual(sum(
                    item.startswith(
                        "compcert-guard-selected-load-attr:"
                    )
                    for item in source_contracts
                ), 1)
                self.assertEqual(sum(
                    item.startswith("trusted-hybrid:")
                    for item in source_contracts
                ), frontier_count)
                self.assertFalse(any(
                    item.startswith("trusted:uop:")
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
                self.assertIn("Definition selected_macro", generated)
                self.assertNotIn(
                    "then extracted_specialized input", generated
                )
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
                    "guard-selected-load-attr-observation",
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
                    validate_guard_selected_load_attr_macro_binding(
                        mutated, evidence
                    )

    def test_two_class_profiles_reach_top_kernel_without_whole_contract(
        self,
    ) -> None:
        for name, variant, action_kind in CLASS_CASES:
            with (
                self.subTest(name=name),
                tempfile.TemporaryDirectory() as directory,
            ):
                rule = extract_from_session(self.session, name)
                construction = load_attr_class_construction_evidence(
                    rule, self.class_report, self.invalidation
                )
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
                    evidence, GuardSelectedLoadAttrClightEvidence
                )
                assert isinstance(
                    evidence, GuardSelectedLoadAttrClightEvidence
                )
                self.assertEqual(rule.fast_action.kind, action_kind)
                self.assertEqual(evidence.variant_id, variant)
                self.assertEqual(evidence.fast_entry_symbol, "_LOAD_ATTR_CLASS")
                self.assertEqual(
                    evidence.owner_transition,
                    "close-owner-after-cached-class-descriptor+"
                    "conditional-null-tail",
                )
                self.assertEqual(evidence.macro_input_extent, (1, 0, 0))
                self.assertEqual(evidence.macro_output_extent, (1, 0, 1))
                self.assertEqual(len(evidence.retained_frontier_contracts), 3)
                self.assertEqual(
                    (bundle.generic_path.input_arity,
                     bundle.generic_path.output_arity),
                    (1, 1),
                )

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
                self.assertEqual(len(source_contracts), 4)
                self.assertEqual(sum(
                    item.startswith(
                        "compcert-guard-selected-load-attr:"
                    )
                    for item in source_contracts
                ), 1)
                self.assertEqual(sum(
                    item.startswith("trusted-hybrid:")
                    for item in source_contracts
                ), 3)
                self.assertFalse(any(
                    item.startswith(("trusted:uop:", "trusted:macro:"))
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
                self.assertIn("Definition selected_macro", generated)
                self.assertNotIn(
                    "then extracted_specialized input", generated
                )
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
                    "guard-selected-load-attr-observation",
                )
                self.assertEqual(len(dependency["receipt_paths"]), 1)

                if action_kind == "macro":
                    mutated_parts = tuple(
                        replace(
                            part,
                            body_text=part.body_text + " mutation",
                            body_sha256="0" * 64,
                        )
                        if getattr(part, "name", None) == "_LOAD_ATTR_CLASS"
                        else part
                        for part in rule.parts
                    )
                    mutated = replace(rule, parts=mutated_parts)
                else:
                    mutated = replace(
                        rule,
                        fast_action=replace(
                            rule.fast_action,
                            body=rule.fast_action.body + " /* mutation */",
                        ),
                    )
                with self.assertRaises(CompCertBridgeError):
                    validate_guard_selected_load_attr_macro_binding(
                        mutated, evidence
                    )

    def test_module_profile_reaches_top_kernel_without_whole_contract(self) -> None:
        rule = extract_from_session(self.session, "LOAD_ATTR_MODULE")
        construction = load_attr_construction_evidence(
            rule,
            build_versioned_property_report(
                CURRENT_CPYTHON, construction_groups=("module-dict",)
            ),
            self.invalidation,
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
                evidence, GuardSelectedLoadAttrClightEvidence
            )
            assert isinstance(
                evidence, GuardSelectedLoadAttrClightEvidence
            )
            self.assertIn(
                evidence.variant_id,
                {"module-dict", "module-dict-getattr-absence"},
            )
            self.assertEqual(evidence.macro_input_extent, (1, 0, 0))
            self.assertEqual(evidence.macro_output_extent, (1, 0, 1))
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
                item.startswith("compcert-guard-selected-load-attr:")
                for item in source_contracts
            ), 1)
            self.assertEqual(sum(
                item.startswith("trusted-hybrid:")
                for item in source_contracts
            ), 1)
            self.assertFalse(any(
                item.startswith("trusted:uop:")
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
                "guard-selected-load-attr-observation",
            )
            self.assertEqual(len(dependency["receipt_paths"]), 1)
