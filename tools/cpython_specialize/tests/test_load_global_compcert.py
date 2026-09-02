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
    GuardSelectedLoadGlobalClightEvidence,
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
    extract_load_global_guard_directed_generic_path,
)
from tools.cpython_specialize.installations import build_installation_report
from tools.cpython_specialize.load_global_compcert import (
    supports_guard_selected_load_global,
    validate_guard_selected_load_global_clight_evidence,
    validate_guard_selected_load_global_macro_binding,
)
from tools.cpython_specialize.load_global_construction import (
    build_load_global_construction_report,
)
from tools.cpython_specialize.templates import build_proof_plan, instantiate_rocq
from tools.cpython_specialize.templates.evidence import (
    load_global_construction_evidence,
)


PROJECT_ROOT = Path(__file__).resolve().parents[3]
CURRENT_CPYTHON = Path(os.environ.get(
    "CPYTHON_ROOT",
    PROJECT_ROOT.parent / "cpython-3.15.0b4",
))
CASES = (
    (
        "LOAD_GLOBAL_MODULE",
        "globals-hit",
        "globals",
        "direct-action-with-tail",
    ),
    (
        "LOAD_GLOBAL_BUILTIN",
        "builtins-fallback",
        "builtins",
        "expanded-sequence",
    ),
)


class LoadGlobalCompCertExtractionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        if not CURRENT_CPYTHON.is_dir():
            raise unittest.SkipTest("current CPython source tree is unavailable")
        cls.session = analyze_cpython(CURRENT_CPYTHON)
        cls.report = build_load_global_construction_report(CURRENT_CPYTHON)

    @classmethod
    def _inputs(cls, name: str):
        rule = extract_from_session(cls.session, name)
        construction = load_global_construction_evidence(rule, cls.report)
        return rule, construction

    def test_two_profiles_select_one_common_capability(self) -> None:
        for name, variant, namespace, _realization in CASES:
            with self.subTest(name=name):
                rule, construction = self._inputs(name)
                self.assertEqual(construction.variant_id, variant)
                self.assertTrue(
                    supports_guard_selected_load_global(rule, construction)
                )
                self.assertEqual(
                    compcert_capability(
                        rule, construction_evidence=construction
                    ),
                    "guard-selected-load-global-observation",
                )
                path = extract_load_global_guard_directed_generic_path(
                    rule, CURRENT_CPYTHON, construction
                )
                self.assertEqual(path.value_domain, "load-global-source-slice")
                self.assertEqual((path.input_arity, path.output_arity), (0, 1))
                self.assertEqual(len(path.semantic_frontier), 2)
                self.assertFalse(any(
                    "generic global-lookup boundary" in item.contract_id
                    for item in path.semantic_frontier
                ))
                generic_steps = tuple(
                    step for step in path.steps
                    if step.kind == "generic-transition"
                )
                self.assertTrue(generic_steps)
                self.assertTrue(all(
                    step.source_span.start_line == step.source_span.end_line
                    for step in generic_steps
                ))
                selected_files = {
                    step.source_span.source_file for step in generic_steps
                }
                self.assertTrue({
                    "Python/bytecodes.c",
                    "Python/ceval.c",
                    "Objects/dictobject.c",
                } <= selected_files)
                self.assertEqual(
                    "builtins" if variant == "builtins-fallback" else "globals",
                    namespace,
                )

    def test_selected_generic_lookup_mutation_fails_closed(self) -> None:
        rule, construction = self._inputs("LOAD_GLOBAL_MODULE")
        relative = "Python/ceval.c"
        source = (CURRENT_CPYTHON / relative).read_text()
        selected = "_PyDict_LoadGlobalStackRef((PyDictObject *)globals,"
        self.assertIn(selected, source)
        with tempfile.TemporaryDirectory() as directory:
            mutated = Path(directory) / "ceval.c"
            mutated.write_text(source.replace(
                selected,
                "_PyDict_LoadGlobalStackRefChanged((PyDictObject *)globals,",
                1,
            ))
            with self.assertRaises(GenericPathExtractionError):
                extract_load_global_guard_directed_generic_path(
                    rule,
                    CURRENT_CPYTHON,
                    construction,
                    source_overrides={relative: mutated},
                )

    def test_unselected_mapping_branch_does_not_change_receipt(self) -> None:
        rule, construction = self._inputs("LOAD_GLOBAL_MODULE")
        baseline = extract_load_global_guard_directed_generic_path(
            rule, CURRENT_CPYTHON, construction
        )
        relative = "Python/ceval.c"
        source = (CURRENT_CPYTHON / relative).read_text()
        marker = "PyMapping_GetOptionalItem(globals, name, &res)"
        self.assertIn(marker, source)
        with tempfile.TemporaryDirectory() as directory:
            mutated = Path(directory) / "ceval.c"
            mutated.write_text(source.replace(
                marker,
                "PyMapping_GetOptionalItemUnselected(globals, name, &res)",
                1,
            ))
            current = extract_load_global_guard_directed_generic_path(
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
class LoadGlobalCompCertKernelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        if not CURRENT_CPYTHON.is_dir():
            return
        cls.session = analyze_cpython(CURRENT_CPYTHON)
        cls.report = build_load_global_construction_report(CURRENT_CPYTHON)
        cls.installations = build_installation_report(CURRENT_CPYTHON)
        cls.toolchain = CompCertToolchain.discover(
            clightgen=Path(os.environ["COMPCERT_CLIGHTGEN"]),
            coqc=Path(os.environ["COMPCERT_COQC"]),
        )

    def test_source_to_top_kernel_without_lookup_or_transition_contract(self) -> None:
        if not CURRENT_CPYTHON.is_dir():
            self.skipTest("current CPython source tree is unavailable")
        for name, variant, namespace, _realization in CASES:
            with self.subTest(name=name), tempfile.TemporaryDirectory() as directory:
                rule = extract_from_session(self.session, name)
                construction = load_global_construction_evidence(
                    rule, self.report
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
                    evidence, GuardSelectedLoadGlobalClightEvidence
                )
                assert isinstance(
                    evidence, GuardSelectedLoadGlobalClightEvidence
                )
                self.assertIsNone(evidence.helper)
                self.assertEqual(evidence.variant_id, variant)
                self.assertEqual(evidence.selected_namespace, namespace)
                self.assertEqual(evidence.macro_input_extent, (0, 0, 0))
                self.assertEqual(evidence.macro_output_extent, (1, 0, 1))
                self.assertEqual(len(bundle.generic_path.semantic_frontier), 2)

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
                        "compcert-guard-selected-load-global:"
                    )
                    for item in source_contracts
                ), 1)
                self.assertEqual(sum(
                    item.startswith("trusted-hybrid:")
                    for item in source_contracts
                ), 2)
                self.assertFalse(any(
                    item.startswith("trusted:uop:")
                    or item.startswith("trusted:macro:")
                    for item in source_contracts
                ))
                self.assertFalse(any(
                    "generic-ordered-lookup" in contract.semantic_boundary
                    for contract in plan.contracts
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
                self.assertIn("Definition selected_namespace", generated)
                self.assertIn(
                    "Definition lookup_normalization", generated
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
                    "observed_input_consumption observation = 0%nat",
                    generated,
                )
                self.assertIn(
                    "observed_primary_output_count observation = 1%nat",
                    generated,
                )
                self.assertNotIn("then extracted_specialized", generated)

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
                    "guard-selected-load-global-observation",
                )
                self.assertEqual(len(dependency["receipt_paths"]), 1)
                self.assertEqual(
                    dependency["receipt_paths"][0][1],
                    evidence.rocq_relational_theorem,
                )

                with self.assertRaises(CompCertBridgeError):
                    validate_guard_selected_load_global_clight_evidence(
                        replace(
                            evidence,
                            selected_namespace="mutated-namespace",
                        )
                    )
                mutated_rule = replace(
                    rule,
                    fast_action=replace(
                        rule.fast_action,
                        body=rule.fast_action.body.replace(
                            "FT_ATOMIC_LOAD_PTR_CONSUME",
                            "FT_ATOMIC_LOAD_PTR_RELAXED",
                            1,
                        ),
                    ),
                )
                with self.assertRaises(CompCertBridgeError):
                    validate_guard_selected_load_global_macro_binding(
                        mutated_rule, evidence
                    )


if __name__ == "__main__":
    unittest.main()
