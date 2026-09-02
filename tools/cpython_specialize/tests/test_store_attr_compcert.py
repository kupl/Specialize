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
    GuardSelectedStoreAttrClightEvidence,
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
    extract_store_attr_guard_directed_generic_path,
)
from tools.cpython_specialize.installations import build_installation_report
from tools.cpython_specialize.store_attr_compcert import (
    store_attr_observable_mismatch,
    supports_guard_selected_store_attr,
    validate_guard_selected_store_attr_clight_evidence,
    validate_guard_selected_store_attr_macro_binding,
)
from tools.cpython_specialize.store_attr_component_construction import (
    build_store_attr_construction_report,
)
from tools.cpython_specialize.templates import build_proof_plan, instantiate_rocq
from tools.cpython_specialize.templates.evidence import (
    store_attr_construction_evidence,
)
from tools.cpython_specialize.version_invalidation import (
    build_version_invalidation_report,
)


PROJECT_ROOT = Path(__file__).resolve().parents[3]
CURRENT_CPYTHON = Path(os.environ.get(
    "CPYTHON_ROOT",
    PROJECT_ROOT.parent / "cpython-3.15.0b4",
))
SOUND_CASES = (
    (
        "STORE_ATTR_SLOT",
        "object-slot",
        "same-selected-member-cell+same-new-object",
        "no-python-visible-mutation-event",
    ),
    (
        "STORE_ATTR_INSTANCE_VALUE",
        "managed-inline",
        "same-selected-inline-cell+same-new-object",
        "same-old-null-conditional-insertion-order-event",
    ),
)


class StoreAttrCompCertExtractionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        if not CURRENT_CPYTHON.is_dir():
            raise unittest.SkipTest("current CPython source tree is unavailable")
        cls.session = analyze_cpython(CURRENT_CPYTHON)
        cls.report = build_store_attr_construction_report(CURRENT_CPYTHON)
        cls.invalidation = build_version_invalidation_report(CURRENT_CPYTHON)

    @classmethod
    def _inputs(cls, name: str):
        rule = extract_from_session(cls.session, name)
        construction = store_attr_construction_evidence(
            rule, cls.report, cls.invalidation
        )
        return rule, construction

    def test_slot_and_inline_select_one_source_shaped_capability(self) -> None:
        for name, variant, _mutation, _event in SOUND_CASES:
            with self.subTest(name=name):
                rule, construction = self._inputs(name)
                self.assertEqual(construction.variant_id, variant)
                self.assertTrue(
                    supports_guard_selected_store_attr(rule, construction)
                )
                self.assertEqual(
                    compcert_capability(
                        rule, construction_evidence=construction
                    ),
                    "guard-selected-store-attr-observation",
                )
                path = extract_store_attr_guard_directed_generic_path(
                    rule, CURRENT_CPYTHON, construction
                )
                self.assertEqual(path.value_domain, "store-attr-source-slice")
                self.assertEqual((path.input_arity, path.output_arity), (2, 1))
                self.assertEqual(len(path.semantic_frontier), 3)
                generic_steps = tuple(
                    step for step in path.steps
                    if step.kind == "generic-transition"
                )
                self.assertTrue(generic_steps)
                self.assertTrue(all(
                    step.source_span.start_line == step.source_span.end_line
                    for step in generic_steps
                ))

    def test_materialized_dict_hint_fails_closed_on_observable_event(self) -> None:
        rule, construction = self._inputs("STORE_ATTR_WITH_HINT")
        self.assertEqual(construction.variant_id, "materialized-dict-hint")
        self.assertFalse(
            supports_guard_selected_store_attr(rule, construction)
        )
        self.assertIsNone(
            compcert_capability(rule, construction_evidence=construction)
        )
        mismatch = store_attr_observable_mismatch(rule, construction)
        self.assertIsNotNone(mismatch)
        assert mismatch is not None
        self.assertIn("unconditional", mismatch)
        self.assertIn("old_value != value", mismatch)
        with self.assertRaisesRegex(
            GenericPathExtractionError,
            "observable dictionary-notification mismatch",
        ):
            extract_store_attr_guard_directed_generic_path(
                rule, CURRENT_CPYTHON, construction
            )

    def test_selected_generic_cell_store_mutation_fails_closed(self) -> None:
        rule, construction = self._inputs("STORE_ATTR_SLOT")
        relative = "Python/structmember.c"
        source = (CURRENT_CPYTHON / relative).read_text()
        selected = (
            "FT_ATOMIC_STORE_PTR_RELEASE(*(PyObject **)addr, Py_XNewRef(v));"
        )
        self.assertIn(selected, source)
        with tempfile.TemporaryDirectory() as directory:
            mutated = Path(directory) / "structmember.c"
            mutated.write_text(source.replace(
                selected,
                "FT_ATOMIC_STORE_PTR_RELAXED(*(PyObject **)addr, Py_XNewRef(v));",
                1,
            ))
            with self.assertRaises(GenericPathExtractionError):
                extract_store_attr_guard_directed_generic_path(
                    rule,
                    CURRENT_CPYTHON,
                    construction,
                    source_overrides={relative: mutated},
                )

    def test_unselected_inline_branch_does_not_change_slot_receipt(self) -> None:
        rule, construction = self._inputs("STORE_ATTR_SLOT")
        baseline = extract_store_attr_guard_directed_generic_path(
            rule, CURRENT_CPYTHON, construction
        )
        relative = "Objects/object.c"
        source = (CURRENT_CPYTHON / relative).read_text()
        marker = "_PyObject_StoreInstanceAttribute(obj, name, value)"
        self.assertIn(marker, source)
        with tempfile.TemporaryDirectory() as directory:
            mutated = Path(directory) / "object.c"
            mutated.write_text(source.replace(
                marker,
                "_PyObject_StoreInstanceAttributeUnselected(obj, name, value)",
                1,
            ))
            current = extract_store_attr_guard_directed_generic_path(
                rule,
                CURRENT_CPYTHON,
                construction,
                source_overrides={relative: mutated},
            )
        self.assertEqual(current.semantic_sha256, baseline.semantic_sha256)
        self.assertEqual(current.binding_sha256, baseline.binding_sha256)


@unittest.skipUnless(
    os.environ.get("COMPCERT_CLIGHTGEN")
    and os.environ.get("COMPCERT_COQC"),
    "CompCert toolchain paths are not configured",
)
class StoreAttrCompCertKernelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        if not CURRENT_CPYTHON.is_dir():
            return
        cls.session = analyze_cpython(CURRENT_CPYTHON)
        cls.report = build_store_attr_construction_report(CURRENT_CPYTHON)
        cls.invalidation = build_version_invalidation_report(CURRENT_CPYTHON)
        cls.installations = build_installation_report(CURRENT_CPYTHON)
        cls.toolchain = CompCertToolchain.discover(
            clightgen=Path(os.environ["COMPCERT_CLIGHTGEN"]),
            coqc=Path(os.environ["COMPCERT_COQC"]),
        )

    def test_source_to_top_kernel_without_whole_transition_contract(self) -> None:
        if not CURRENT_CPYTHON.is_dir():
            self.skipTest("current CPython source tree is unavailable")
        for name, variant, mutation, event in SOUND_CASES:
            with self.subTest(name=name), tempfile.TemporaryDirectory() as directory:
                rule = extract_from_session(self.session, name)
                construction = store_attr_construction_evidence(
                    rule, self.report, self.invalidation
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
                    evidence, GuardSelectedStoreAttrClightEvidence
                )
                assert isinstance(
                    evidence, GuardSelectedStoreAttrClightEvidence
                )
                self.assertIsNone(evidence.helper)
                self.assertEqual(evidence.variant_id, variant)
                self.assertEqual(evidence.mutation_normalization, mutation)
                self.assertEqual(evidence.event_observation, event)
                self.assertEqual(evidence.macro_input_extent, (2, 0, 0))
                self.assertEqual(evidence.macro_output_extent, (0, 0, 0))
                self.assertEqual(len(bundle.generic_path.semantic_frontier), 3)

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
                        "compcert-guard-selected-store-attr:"
                    )
                    for item in source_contracts
                ), 1)
                self.assertEqual(sum(
                    item.startswith("trusted-hybrid:")
                    for item in source_contracts
                ), 3)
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
                self.assertIn(
                    "Definition selected_source_profile", generated
                )
                self.assertIn(
                    "Definition mutation_normalization", generated
                )
                self.assertIn(
                    "Theorem extracted_selected_action_execution_agreement",
                    generated,
                )
                self.assertIn(
                    "Theorem extracted_guarded_refinement", generated
                )
                self.assertIn("opaque_generic_outside_guard", generated)
                self.assertIn(
                    "observed_input_consumption observation = 2%nat",
                    generated,
                )
                self.assertIn(
                    "observed_primary_output_count observation = 0%nat",
                    generated,
                )
                self.assertNotIn(
                    "then extracted_specialized", generated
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
                    "guard-selected-store-attr-observation",
                )
                self.assertEqual(len(dependency["receipt_paths"]), 1)
                self.assertEqual(
                    dependency["receipt_paths"][0][1],
                    evidence.rocq_relational_theorem,
                )

                mutated_evidence = replace(
                    evidence,
                    event_observation="mutated-observation",
                )
                with self.assertRaises(CompCertBridgeError):
                    validate_guard_selected_store_attr_clight_evidence(
                        mutated_evidence
                    )
                mutated_rule = replace(
                    rule,
                    fast_action=replace(
                        rule.fast_action,
                        body=rule.fast_action.body.replace(
                            "FT_ATOMIC_STORE_PTR_RELEASE",
                            "FT_ATOMIC_STORE_PTR_RELAXED",
                            1,
                        ),
                    ),
                )
                with self.assertRaises(CompCertBridgeError):
                    validate_guard_selected_store_attr_macro_binding(
                        mutated_rule, evidence
                    )


if __name__ == "__main__":
    unittest.main()
