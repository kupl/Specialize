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
    GuardSelectedStoreSubscrClightEvidence,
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
from tools.cpython_specialize.generated_tier1_ir import (
    GeneratedTier1IRError,
    extract_generated_tier1_store_subscr_postlude,
)
from tools.cpython_specialize.generic_path_ir import (
    extract_store_subscr_guard_directed_generic_path,
)
from tools.cpython_specialize.installations import build_installation_report
from tools.cpython_specialize.store_subscr_compcert import (
    STORE_SUBSCR_SELECTED_LEAF,
    supports_guard_selected_store_subscr,
    validate_guard_selected_store_subscr_macro_binding,
)
from tools.cpython_specialize.store_subscr_component_construction import (
    build_store_subscr_construction_report,
)
from tools.cpython_specialize.templates import build_proof_plan, instantiate_rocq
from tools.cpython_specialize.templates.evidence import (
    store_subscr_construction_evidence,
)


PROJECT_ROOT = Path(__file__).resolve().parents[3]
CURRENT_CPYTHON = Path(os.environ.get(
    "CPYTHON_ROOT",
    PROJECT_ROOT.parent / "cpython-3.15.0b4",
))


class StoreSubscrCompCertExtractionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        if not CURRENT_CPYTHON.is_dir():
            raise unittest.SkipTest("current CPython source tree is unavailable")
        cls.session = analyze_cpython(CURRENT_CPYTHON)
        cls.report = build_store_subscr_construction_report(CURRENT_CPYTHON)

    def _inputs(self, name: str = "STORE_SUBSCR_DICT"):
        rule = extract_from_session(self.session, name)
        evidence = store_subscr_construction_evidence(rule, self.report)
        return rule, evidence

    def test_dict_route_removes_only_whole_transition_frontier(self) -> None:
        rule, evidence = self._inputs()
        self.assertTrue(
            supports_guard_selected_store_subscr(rule, evidence)
        )
        self.assertEqual(
            compcert_capability(rule, construction_evidence=evidence),
            "guard-selected-store-subscr-observation",
        )
        path = extract_store_subscr_guard_directed_generic_path(
            rule,
            CURRENT_CPYTHON,
            evidence,
            defer_action_agreement_to_c=True,
        )
        self.assertEqual(
            path.diagnostics, ("relational-c-evidence-required",)
        )
        self.assertEqual(len(path.semantic_frontier), 2)
        frontiers = tuple(item.contract_id for item in path.semantic_frontier)
        self.assertTrue(any("reference ownership" in item for item in frontiers))
        self.assertTrue(any("outside the current profile" in item for item in frontiers))
        self.assertFalse(any("same mutation" in item for item in frontiers))

    def test_list_mutation_uses_the_common_store_capability(self) -> None:
        rule, evidence = self._inputs("STORE_SUBSCR_LIST_INT")
        self.assertTrue(
            supports_guard_selected_store_subscr(rule, evidence)
        )
        self.assertEqual(
            compcert_capability(rule, construction_evidence=evidence),
            "guard-selected-store-subscr-observation",
        )
        path = extract_store_subscr_guard_directed_generic_path(
            rule,
            CURRENT_CPYTHON,
            evidence,
            defer_action_agreement_to_c=True,
        )
        self.assertEqual(path.diagnostics, ("relational-c-evidence-required",))
        self.assertEqual(len(path.semantic_frontier), 2)
        self.assertFalse(any(
            "direct atomic slot replacement" in item.contract_id
            for item in path.semantic_frontier
        ))

        postlude = extract_generated_tier1_store_subscr_postlude(
            cpython_root=CURRENT_CPYTHON,
            fast_target="STORE_SUBSCR_LIST_INT",
            generic_target="STORE_SUBSCR",
            fast_action_marker="_STORE_SUBSCR_LIST_INT",
            generic_action_marker="_STORE_SUBSCR",
            consuming_leaf=None,
            canonical_profile="test-list-store",
            fast_cleanup_realization=(
                "steal-value-plus-close-index-container"
            ),
        )
        self.assertIsNone(postlude.fast.error_stack_delta)
        self.assertEqual(postlude.fast.guard_deopt_count, 4)
        self.assertTrue(postlude.fast.guard_deopt_before_action)
        self.assertEqual(postlude.generic.error_stack_delta, -3)

    def test_generated_postlude_fails_closed_on_stack_delta_mutation(self) -> None:
        source = (CURRENT_CPYTHON / "Python/generated_cases.c.h").read_text()
        marker = "TARGET(STORE_SUBSCR_DICT)"
        start = source.index(marker)
        end = source.index("TARGET(STORE_SUBSCR_LIST_INT)", start)
        target = source[start:end]
        self.assertIn("stack_pointer += -3", target)
        mutated_target = target.replace(
            "stack_pointer += -3", "stack_pointer += -2", 1
        )
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            generated = root / "Python/generated_cases.c.h"
            generated.parent.mkdir(parents=True)
            generated.write_text(source[:start] + mutated_target + source[end:])
            with self.assertRaises(GeneratedTier1IRError):
                extract_generated_tier1_store_subscr_postlude(
                    cpython_root=root,
                    fast_target="STORE_SUBSCR_DICT",
                    generic_target="STORE_SUBSCR",
                    fast_action_marker="_STORE_SUBSCR_DICT",
                    generic_action_marker="_STORE_SUBSCR",
                    consuming_leaf=STORE_SUBSCR_SELECTED_LEAF,
                    canonical_profile="mutation-test",
                )


@unittest.skipUnless(
    os.environ.get("COMPCERT_CLIGHTGEN")
    and os.environ.get("COMPCERT_COQC"),
    "CompCert toolchain paths are not configured",
)
class StoreSubscrCompCertKernelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        if not CURRENT_CPYTHON.is_dir():
            return
        cls.session = analyze_cpython(CURRENT_CPYTHON)
        cls.installations = build_installation_report(CURRENT_CPYTHON)
        cls.construction_report = build_store_subscr_construction_report(
            CURRENT_CPYTHON
        )
        cls.toolchain = CompCertToolchain.discover(
            clightgen=Path(os.environ["COMPCERT_CLIGHTGEN"]),
            coqc=Path(os.environ["COMPCERT_COQC"]),
        )

    def test_source_to_top_kernel_and_receipt_dependency(self) -> None:
        if not CURRENT_CPYTHON.is_dir():
            self.skipTest("current CPython source tree is unavailable")
        rule = extract_from_session(self.session, "STORE_SUBSCR_DICT")
        construction = store_subscr_construction_evidence(
            rule,
            self.construction_report,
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
                evidence, GuardSelectedStoreSubscrClightEvidence
            )
            assert isinstance(
                evidence, GuardSelectedStoreSubscrClightEvidence
            )
            self.assertIsNone(evidence.helper)
            self.assertEqual(evidence.selected_leaf, STORE_SUBSCR_SELECTED_LEAF)
            self.assertEqual(len(bundle.generic_path.semantic_frontier), 2)
            self.assertEqual(
                evidence.generated_postlude_ir.fast.logical_input_consumption,
                3,
            )
            self.assertEqual(
                evidence.generated_postlude_ir.generic.logical_output_count,
                0,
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
            self.assertEqual(len(source_contracts), 3)
            self.assertEqual(
                sum(item.startswith(
                    "compcert-guard-selected-store-subscr:"
                ) for item in source_contracts),
                1,
            )
            self.assertEqual(
                sum(item.startswith("trusted-hybrid:") for item in source_contracts),
                2,
            )
            self.assertFalse(any(
                item.startswith("trusted:uop:") for item in source_contracts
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
            self.assertIn("GeneratedStoreSubscrPostludeReceipt", generated)
            self.assertNotIn("generic_store_subscr", generated)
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
                "guard-selected-store-subscr-observation",
            )
            self.assertEqual(len(dependency["receipt_paths"]), 1)
            self.assertEqual(
                dependency["receipt_paths"][0][1],
                evidence.rocq_relational_theorem,
            )

            mutated = replace(
                rule,
                fast_action=replace(
                    rule.fast_action,
                    body=rule.fast_action.body.replace(
                        STORE_SUBSCR_SELECTED_LEAF,
                        "_PyDict_SetItem_Take3",
                    ),
                ),
            )
            with self.assertRaises(CompCertBridgeError):
                validate_guard_selected_store_subscr_macro_binding(
                    mutated, evidence
                )

    def test_list_source_to_top_kernel_without_helper_contract(self) -> None:
        if not CURRENT_CPYTHON.is_dir():
            self.skipTest("current CPython source tree is unavailable")
        rule = extract_from_session(self.session, "STORE_SUBSCR_LIST_INT")
        construction = store_subscr_construction_evidence(
            rule, self.construction_report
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
                evidence, GuardSelectedStoreSubscrClightEvidence
            )
            assert isinstance(
                evidence, GuardSelectedStoreSubscrClightEvidence
            )
            self.assertIsNone(evidence.helper)
            self.assertIsNone(evidence.selected_leaf)
            self.assertEqual(
                evidence.source_observation_kind,
                "guard-selected-indexed-cell-store",
            )
            self.assertEqual(
                evidence.generated_postlude_ir.fast.guard_deopt_count, 4
            )
            self.assertIsNone(
                evidence.generated_postlude_ir.fast.error_stack_delta
            )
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
            self.assertEqual(
                sum(item.startswith(
                    "compcert-guard-selected-store-subscr:"
                ) for item in source_contracts),
                1,
            )
            self.assertFalse(any(
                item.startswith("trusted:uop:") for item in source_contracts
            ))

            generated = instantiate_rocq(
                rule,
                construction_evidence=construction,
                installation_report=self.installations,
                compcert_evidence=evidence,
                helper_contracts=(),
                generic_path_ir=bundle.generic_path,
            )
            self.assertIn("Module StoreSubscrListIntExtracted", generated)
            self.assertIn("fast_error_stack_delta : option Z", generated)
            self.assertNotIn("generic_store_subscr", generated)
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
                "guard-selected-store-subscr-observation",
            )
            self.assertEqual(len(dependency["receipt_paths"]), 1)

            mutated = replace(
                rule,
                fast_action=replace(
                    rule.fast_action,
                    body=rule.fast_action.body.replace(
                        "_PyList_ITEMS ( list ) [ index ]",
                        "_PyList_ITEMS ( list ) [ index + 1 ]",
                    ),
                ),
            )
            with self.assertRaises(CompCertBridgeError):
                validate_guard_selected_store_subscr_macro_binding(
                    mutated, evidence
                )
