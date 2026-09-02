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
    GuardSelectedIndexedSequenceClightEvidence,
    GuardSelectedOpaqueBinaryCallClightEvidence,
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
    extract_subscript_guard_directed_generic_path,
)
from tools.cpython_specialize.installations import build_installation_report
from tools.cpython_specialize.subscript_compcert import (
    supports_guard_selected_opaque_binary_call,
    validate_guard_selected_opaque_binary_call_clight_evidence,
    validate_guard_selected_opaque_binary_call_macro_binding,
)
from tools.cpython_specialize.indexed_sequence_compcert import (
    INDEXED_COMPACT_ASCII_SOURCE_VARIANT,
    INDEXED_UNICODE_OWNERSHIP_PROJECTION,
    INDEXED_UNICODE_SOURCE_VARIANT,
    supports_guard_selected_indexed_sequence,
    validate_guard_selected_indexed_sequence_clight_evidence,
    validate_guard_selected_indexed_sequence_macro_binding,
)
from tools.cpython_specialize.templates import (
    build_proof_plan,
    instantiate_rocq,
)
from tools.cpython_specialize.templates.evidence import (
    generic_operation_evidence,
    subscript_evidence,
)


PROJECT_ROOT = Path(__file__).resolve().parents[3]
CURRENT_CPYTHON = Path(os.environ.get(
    "CPYTHON_ROOT",
    PROJECT_ROOT.parent / "cpython-3.15.0b4",
))
HELDOUT_CPYTHON = Path(os.environ.get(
    "CPYTHON_HELDOUT_ROOT",
    PROJECT_ROOT.parent / "cpython-fresh-3.14-8ece4da",
))


class GuardSelectedOpaqueBinaryCallExtractionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        if not CURRENT_CPYTHON.is_dir():
            raise unittest.SkipTest("current CPython source tree is unavailable")
        cls.session = analyze_cpython(CURRENT_CPYTHON)
        cls.installations = build_installation_report(CURRENT_CPYTHON)

    def _current_inputs(self, name: str = "BINARY_OP_SUBSCR_DICT"):
        rule = extract_from_session(
            self.session, name
        )
        generic = generic_operation_evidence(rule, self.installations)
        subscript = subscript_evidence(rule, self.installations)
        return rule, generic, subscript

    def test_exact_slice_route_uses_source_selected_common_leaf(self) -> None:
        rule, generic, subscript = self._current_inputs(
            "BINARY_OP_SUBSCR_LIST_SLICE"
        )
        self.assertTrue(
            supports_guard_selected_opaque_binary_call(rule, subscript)
        )
        self.assertEqual(
            compcert_capability(
                rule,
                generic_evidence=generic,
                subscript_evidence=subscript,
            ),
            "guard-selected-opaque-binary-call-observation",
        )
        path = extract_subscript_guard_directed_generic_path(
            rule,
            CURRENT_CPYTHON,
            subscript,
            defer_action_agreement_to_c=True,
        )
        self.assertEqual(path.semantic_frontier, ())
        self.assertEqual(
            path.diagnostics, ("relational-c-evidence-required",)
        )
        generic_files = {
            step.source_span.source_file
            for step in path.steps
            if step.kind == "generic-transition"
        }
        self.assertNotIn("Objects/listobject.c", generic_files)
        self.assertIn("Objects/abstract.c", generic_files)

    def test_exact_tuple_integer_uses_distinct_body_projection(self) -> None:
        rule, generic, subscript = self._current_inputs(
            "BINARY_OP_SUBSCR_TUPLE_INT"
        )
        self.assertEqual(subscript.variant_id, "tuple-int")
        self.assertTrue(
            supports_guard_selected_indexed_sequence(rule, subscript)
        )
        self.assertFalse(
            supports_guard_selected_opaque_binary_call(rule, subscript)
        )
        self.assertEqual(
            compcert_capability(
                rule,
                generic_evidence=generic,
                subscript_evidence=subscript,
            ),
            "guard-selected-indexed-sequence-observation",
        )
        path = extract_subscript_guard_directed_generic_path(
            rule,
            CURRENT_CPYTHON,
            subscript,
            defer_action_agreement_to_c=True,
        )
        self.assertEqual(path.semantic_frontier, ())
        self.assertEqual(
            path.diagnostics, ("relational-c-evidence-required",)
        )
        generic_files = {
            step.source_span.source_file
            for step in path.steps
            if step.kind == "generic-transition"
        }
        self.assertIn("Objects/abstract.c", generic_files)
        self.assertNotIn("Objects/tupleobject.c", generic_files)

    def test_exact_list_integer_uses_signed_index_projection(self) -> None:
        rule, generic, subscript = self._current_inputs(
            "BINARY_OP_SUBSCR_LIST_INT"
        )
        self.assertEqual(subscript.variant_id, "list-int")
        self.assertTrue(
            supports_guard_selected_indexed_sequence(rule, subscript)
        )
        self.assertFalse(
            supports_guard_selected_opaque_binary_call(rule, subscript)
        )
        self.assertEqual(
            compcert_capability(
                rule,
                generic_evidence=generic,
                subscript_evidence=subscript,
            ),
            "guard-selected-indexed-sequence-observation",
        )
        path = extract_subscript_guard_directed_generic_path(
            rule,
            CURRENT_CPYTHON,
            subscript,
            defer_action_agreement_to_c=True,
        )
        self.assertEqual(path.semantic_frontier, ())
        self.assertEqual(
            path.diagnostics, ("relational-c-evidence-required",)
        )
        generic_files = {
            step.source_span.source_file
            for step in path.steps
            if step.kind == "generic-transition"
        }
        self.assertIn("Objects/abstract.c", generic_files)
        self.assertNotIn("Objects/listobject.c", generic_files)

    def test_exact_unicode_integer_uses_ascii_singleton_projection(self) -> None:
        rule, generic, subscript = self._current_inputs(
            "BINARY_OP_SUBSCR_USTR_INT"
        )
        self.assertEqual(subscript.variant_id, "unicode-int")
        self.assertTrue(
            supports_guard_selected_indexed_sequence(rule, subscript)
        )
        self.assertFalse(
            supports_guard_selected_opaque_binary_call(rule, subscript)
        )
        self.assertEqual(
            compcert_capability(
                rule,
                generic_evidence=generic,
                subscript_evidence=subscript,
            ),
            "guard-selected-indexed-sequence-observation",
        )
        path = extract_subscript_guard_directed_generic_path(
            rule,
            CURRENT_CPYTHON,
            subscript,
            defer_action_agreement_to_c=True,
        )
        self.assertEqual(path.semantic_frontier, ())
        self.assertEqual(
            path.diagnostics, ("relational-c-evidence-required",)
        )
        generic_files = {
            step.source_span.source_file
            for step in path.steps
            if step.kind == "generic-transition"
        }
        self.assertIn("Objects/abstract.c", generic_files)
        self.assertNotIn("Objects/unicodeobject.c", generic_files)

    def test_compact_ascii_integer_uses_one_byte_projection(self) -> None:
        rule, generic, subscript = self._current_inputs(
            "BINARY_OP_SUBSCR_STR_INT"
        )
        self.assertEqual(subscript.variant_id, "compact-ascii-int")
        self.assertTrue(
            supports_guard_selected_indexed_sequence(rule, subscript)
        )
        self.assertFalse(
            supports_guard_selected_opaque_binary_call(rule, subscript)
        )
        self.assertEqual(
            compcert_capability(
                rule,
                generic_evidence=generic,
                subscript_evidence=subscript,
            ),
            "guard-selected-indexed-sequence-observation",
        )
        path = extract_subscript_guard_directed_generic_path(
            rule,
            CURRENT_CPYTHON,
            subscript,
            defer_action_agreement_to_c=True,
        )
        self.assertEqual(path.semantic_frontier, ())
        self.assertEqual(
            path.diagnostics, ("relational-c-evidence-required",)
        )
        mutated = replace(
            rule,
            fast_action=replace(
                rule.fast_action,
                body=rule.fast_action.body.replace(
                    "PyUnicode_1BYTE_DATA ( str ) [ index ]",
                    "PyUnicode_1BYTE_DATA ( str ) [ index + 1 ]",
                ),
            ),
        )
        self.assertFalse(
            supports_guard_selected_indexed_sequence(mutated, subscript)
        )

    def test_deferred_path_excludes_opaque_leaf_body(self) -> None:
        rule, generic, subscript = self._current_inputs()
        self.assertTrue(
            supports_guard_selected_opaque_binary_call(rule, subscript)
        )
        self.assertEqual(
            compcert_capability(
                rule,
                generic_evidence=generic,
                subscript_evidence=subscript,
            ),
            "guard-selected-opaque-binary-call-observation",
        )
        path = extract_subscript_guard_directed_generic_path(
            rule,
            CURRENT_CPYTHON,
            subscript,
            defer_action_agreement_to_c=True,
        )
        self.assertEqual(path.semantic_frontier, ())
        self.assertEqual(
            path.diagnostics, ("relational-c-evidence-required",)
        )
        generic_files = {
            step.source_span.source_file
            for step in path.steps
            if step.kind == "generic-transition"
        }
        self.assertNotIn("Objects/dictobject.c", generic_files)
        self.assertIn("Objects/abstract.c", generic_files)

    def test_slot_leaf_mutation_fails_closed(self) -> None:
        rule, _generic, subscript = self._current_inputs()
        mutated_action = replace(
            rule.fast_action,
            body=rule.fast_action.body.replace(
                "_PyDict_Subscript ( dict , sub )",
                "_PyOther_Subscript ( dict , sub )",
            ),
        )
        mutated = replace(rule, fast_action=mutated_action)
        self.assertFalse(
            supports_guard_selected_opaque_binary_call(mutated, subscript)
        )

    def test_heldout_consuming_dialect_is_not_overclaimed(self) -> None:
        if not HELDOUT_CPYTHON.is_dir():
            self.skipTest("held-out CPython 3.14 source tree is unavailable")
        session = analyze_cpython(HELDOUT_CPYTHON)
        installations = build_installation_report(HELDOUT_CPYTHON)
        rule = extract_from_session(session, "BINARY_OP_SUBSCR_DICT")
        generic = generic_operation_evidence(rule, installations)
        subscript = subscript_evidence(rule, installations)
        self.assertEqual(subscript.variant_id, "exact-dict-consuming")
        self.assertFalse(
            supports_guard_selected_opaque_binary_call(rule, subscript)
        )
        self.assertIsNone(
            compcert_capability(
                rule,
                generic_evidence=generic,
                subscript_evidence=subscript,
            )
        )


@unittest.skipUnless(
    os.environ.get("COMPCERT_CLIGHTGEN")
    and os.environ.get("COMPCERT_COQC"),
    "CompCert toolchain paths are not configured",
)
class GuardSelectedOpaqueBinaryCallKernelTests(unittest.TestCase):
    def test_current_source_to_top_kernel_and_receipt_dependency(self) -> None:
        if not CURRENT_CPYTHON.is_dir():
            self.skipTest("current CPython source tree is unavailable")
        session = analyze_cpython(CURRENT_CPYTHON)
        installations = build_installation_report(CURRENT_CPYTHON)
        rule = extract_from_session(session, "BINARY_OP_SUBSCR_DICT")
        generic = generic_operation_evidence(rule, installations)
        subscript = subscript_evidence(rule, installations)
        toolchain = CompCertToolchain.discover(
            clightgen=Path(os.environ["COMPCERT_CLIGHTGEN"]),
            coqc=Path(os.environ["COMPCERT_COQC"]),
        )
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            bundle = build_guard_selected_compcert_evidence(
                cpython_root=CURRENT_CPYTHON,
                project_root=PROJECT_ROOT,
                rule=rule,
                installation_report=installations,
                output_dir=output,
                toolchain=toolchain,
                generic_evidence=generic,
                subscript_evidence=subscript,
            )
            evidence = bundle.evidence
            self.assertIsInstance(
                evidence,
                GuardSelectedOpaqueBinaryCallClightEvidence,
            )
            assert isinstance(
                evidence,
                GuardSelectedOpaqueBinaryCallClightEvidence,
            )
            self.assertIsNone(evidence.helper)
            self.assertEqual(
                evidence.selected_leaf, "_PyDict_Subscript"
            )
            self.assertEqual(bundle.generic_path.semantic_frontier, ())

            plan = build_proof_plan(
                rule,
                generic_evidence=generic,
                subscript_evidence=subscript,
                source_root=CURRENT_CPYTHON,
                compcert_evidence=evidence,
                installation_report=installations,
                helper_contracts=(),
            )
            source_contracts = tuple(
                contract.source_contract for contract in plan.contracts
            )
            self.assertEqual(len(source_contracts), 1)
            self.assertTrue(source_contracts[0].startswith(
                "compcert-guard-selected-opaque-binary-call:"
            ))
            self.assertFalse(any(
                contract.startswith("trusted:")
                for contract in source_contracts
            ))

            generated = instantiate_rocq(
                rule,
                generic_evidence=generic,
                subscript_evidence=subscript,
                installation_report=installations,
                compcert_evidence=evidence,
                helper_contracts=(),
                generic_path_ir=bundle.generic_path,
            )
            self.assertIn(
                evidence.rocq_relational_theorem, generated
            )
            self.assertNotIn("generic_binary_subscr", generated)
            compiled = compile_compcert_specialization_artifact(
                project_root=PROJECT_ROOT,
                output_dir=output,
                rule=rule,
                generated_source=generated,
                toolchain=toolchain,
                rule_evidence=bundle,
            )
            self.assertTrue(compiled.kernel_path.is_file())
            assert compiled.receipt_dependency_path is not None
            dependency = json.loads(
                compiled.receipt_dependency_path.read_text()
            )
            self.assertEqual(
                dependency["capability"],
                "guard-selected-opaque-binary-call-observation",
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
                        "_PyDict_Subscript ( dict , sub )",
                        "_PyOther_Subscript ( dict , sub )",
                    ),
                ),
            )
            with self.assertRaises(CompCertBridgeError):
                validate_guard_selected_opaque_binary_call_macro_binding(
                    mutated, evidence
                )

    def test_exact_slice_wrappers_join_before_top_kernel(self) -> None:
        if not CURRENT_CPYTHON.is_dir():
            self.skipTest("current CPython source tree is unavailable")
        session = analyze_cpython(CURRENT_CPYTHON)
        installations = build_installation_report(CURRENT_CPYTHON)
        rule = extract_from_session(
            session, "BINARY_OP_SUBSCR_LIST_SLICE"
        )
        generic = generic_operation_evidence(rule, installations)
        subscript = subscript_evidence(rule, installations)
        toolchain = CompCertToolchain.discover(
            clightgen=Path(os.environ["COMPCERT_CLIGHTGEN"]),
            coqc=Path(os.environ["COMPCERT_COQC"]),
        )
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            bundle = build_guard_selected_compcert_evidence(
                cpython_root=CURRENT_CPYTHON,
                project_root=PROJECT_ROOT,
                rule=rule,
                installation_report=installations,
                output_dir=output,
                toolchain=toolchain,
                generic_evidence=generic,
                subscript_evidence=subscript,
            )
            evidence = bundle.evidence
            self.assertIsInstance(
                evidence,
                GuardSelectedOpaqueBinaryCallClightEvidence,
            )
            assert isinstance(
                evidence,
                GuardSelectedOpaqueBinaryCallClightEvidence,
            )
            self.assertIsNone(evidence.helper)
            self.assertEqual(evidence.selected_leaf, "list_slice_subscript")
            self.assertEqual(
                evidence.fast_entry_symbol, "_PyList_SliceSubscript"
            )
            roles = {
                role: symbol
                for role, symbol, _file, _start, _end, _hash
                in evidence.source_normalization_bindings
            }
            self.assertEqual(
                roles["generic-slot-provider"], "list_subscript"
            )
            self.assertEqual(
                roles["slice-index-predicate"], "_PyIndex_Check"
            )
            self.assertEqual(
                roles["slice-type-layout"], "PySlice_Type"
            )
            self.assertEqual(bundle.generic_path.semantic_frontier, ())
            stripped = replace(
                evidence,
                evidence_id="",
                source_normalization_bindings=tuple(
                    binding
                    for binding in evidence.source_normalization_bindings
                    if binding[0] != "slice-index-predicate"
                ),
            )
            stripped = replace(
                stripped,
                evidence_id=stripped.expected_evidence_id(),
            )
            with self.assertRaises(CompCertBridgeError):
                validate_guard_selected_opaque_binary_call_clight_evidence(
                    stripped
                )

            plan = build_proof_plan(
                rule,
                generic_evidence=generic,
                subscript_evidence=subscript,
                source_root=CURRENT_CPYTHON,
                compcert_evidence=evidence,
                installation_report=installations,
                helper_contracts=(),
            )
            source_contracts = tuple(
                contract.source_contract for contract in plan.contracts
            )
            self.assertEqual(len(source_contracts), 1)
            self.assertTrue(source_contracts[0].startswith(
                "compcert-guard-selected-opaque-binary-call:"
            ))
            self.assertFalse(any(
                contract.startswith("trusted:")
                for contract in source_contracts
            ))

            generated = instantiate_rocq(
                rule,
                generic_evidence=generic,
                subscript_evidence=subscript,
                installation_report=installations,
                compcert_evidence=evidence,
                helper_contracts=(),
                generic_path_ir=bundle.generic_path,
            )
            self.assertIn(evidence.rocq_relational_theorem, generated)
            self.assertIn("generated_retained_binary_postlude", generated)
            self.assertNotIn("generic_binary_subscr", generated)
            compiled = compile_compcert_specialization_artifact(
                project_root=PROJECT_ROOT,
                output_dir=output,
                rule=rule,
                generated_source=generated,
                toolchain=toolchain,
                rule_evidence=bundle,
            )
            self.assertTrue(compiled.kernel_path.is_file())
            assert compiled.receipt_dependency_path is not None
            dependency = json.loads(
                compiled.receipt_dependency_path.read_text()
            )
            self.assertEqual(
                dependency["capability"],
                "guard-selected-opaque-binary-call-observation",
            )
            self.assertEqual(len(dependency["receipt_paths"]), 1)

            mutated = replace(
                rule,
                fast_action=replace(
                    rule.fast_action,
                    body=rule.fast_action.body.replace(
                        "_PyList_SliceSubscript",
                        "_PyOther_SliceSubscript",
                    ),
                ),
            )
            with self.assertRaises(CompCertBridgeError):
                validate_guard_selected_opaque_binary_call_macro_binding(
                    mutated, evidence
                )

    def test_exact_tuple_integer_distinct_routes_reach_top_kernel(self) -> None:
        if not CURRENT_CPYTHON.is_dir():
            self.skipTest("current CPython source tree is unavailable")
        session = analyze_cpython(CURRENT_CPYTHON)
        installations = build_installation_report(CURRENT_CPYTHON)
        rule = extract_from_session(
            session, "BINARY_OP_SUBSCR_TUPLE_INT"
        )
        generic = generic_operation_evidence(rule, installations)
        subscript = subscript_evidence(rule, installations)
        toolchain = CompCertToolchain.discover(
            clightgen=Path(os.environ["COMPCERT_CLIGHTGEN"]),
            coqc=Path(os.environ["COMPCERT_COQC"]),
        )
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            bundle = build_guard_selected_compcert_evidence(
                cpython_root=CURRENT_CPYTHON,
                project_root=PROJECT_ROOT,
                rule=rule,
                installation_report=installations,
                output_dir=output,
                toolchain=toolchain,
                generic_evidence=generic,
                subscript_evidence=subscript,
            )
            evidence = bundle.evidence
            self.assertIsInstance(
                evidence,
                GuardSelectedIndexedSequenceClightEvidence,
            )
            assert isinstance(
                evidence,
                GuardSelectedIndexedSequenceClightEvidence,
            )
            self.assertIsNone(evidence.helper)
            self.assertEqual(evidence.fast_cell_reader, "PyTuple_GET_ITEM")
            self.assertEqual(evidence.generic_cell_reader, "tuple_item")
            self.assertNotEqual(
                evidence.fast_cell_reader, evidence.generic_cell_reader
            )
            roles = {
                role: symbol
                for role, symbol, _file, _start, _end, _hash
                in evidence.source_normalization_bindings
            }
            self.assertEqual(
                roles["long-as-ssize-compact"], "PyLong_AsSsize_t"
            )
            self.assertEqual(
                roles["generic-new-reference"], "_Py_NewRef"
            )
            self.assertEqual(
                evidence.generated_postlude_ir.fast.error_transfer,
                "no-action-error-transfer",
            )
            self.assertEqual(
                evidence.generated_postlude_ir.generic.error_transfer,
                "interpreter-error-unwind",
            )

            plan = build_proof_plan(
                rule,
                generic_evidence=generic,
                subscript_evidence=subscript,
                source_root=CURRENT_CPYTHON,
                compcert_evidence=evidence,
                installation_report=installations,
                helper_contracts=(),
            )
            source_contracts = tuple(
                contract.source_contract for contract in plan.contracts
            )
            self.assertEqual(len(source_contracts), 1)
            self.assertTrue(source_contracts[0].startswith(
                "compcert-guard-selected-indexed-sequence:"
            ))
            self.assertFalse(any(
                contract.startswith("trusted:")
                for contract in source_contracts
            ))

            generated = instantiate_rocq(
                rule,
                generic_evidence=generic,
                subscript_evidence=subscript,
                installation_report=installations,
                compcert_evidence=evidence,
                helper_contracts=(),
                generic_path_ir=bundle.generic_path,
            )
            self.assertIn(
                "generated_success_only_retained_binary_postlude",
                generated,
            )
            self.assertIn("Definition fast_cell_reader", generated)
            self.assertIn("Definition generic_cell_reader", generated)
            self.assertNotIn("Definition selected_opaque_c_leaf", generated)
            self.assertNotIn("generic_binary_subscr", generated)
            compiled = compile_compcert_specialization_artifact(
                project_root=PROJECT_ROOT,
                output_dir=output,
                rule=rule,
                generated_source=generated,
                toolchain=toolchain,
                rule_evidence=bundle,
            )
            self.assertTrue(compiled.kernel_path.is_file())
            assert compiled.receipt_dependency_path is not None
            dependency = json.loads(
                compiled.receipt_dependency_path.read_text()
            )
            self.assertEqual(
                dependency["capability"],
                "guard-selected-indexed-sequence-observation",
            )
            self.assertEqual(
                dependency["receipt_paths"][0][1],
                evidence.rocq_relational_theorem,
            )

            mutated_rule = replace(
                rule,
                fast_action=replace(
                    rule.fast_action,
                    body=rule.fast_action.body.replace(
                        "PyTuple_GET_ITEM ( tuple , index )",
                        "PyTuple_GET_OTHER_ITEM ( tuple , index )",
                    ),
                ),
            )
            with self.assertRaises(CompCertBridgeError):
                validate_guard_selected_indexed_sequence_macro_binding(
                    mutated_rule, evidence
                )

            mutated_guard_rule = replace(
                rule,
                guards=(
                    replace(
                        rule.guards[0],
                        predicate="_PyLong_CheckExactButNotCompact",
                    ),
                    *rule.guards[1:],
                ),
            )
            with self.assertRaises(CompCertBridgeError):
                validate_guard_selected_indexed_sequence_macro_binding(
                    mutated_guard_rule, evidence
                )

            stripped = replace(
                evidence,
                evidence_id="",
                source_normalization_bindings=tuple(
                    binding
                    for binding in evidence.source_normalization_bindings
                    if binding[0] != "long-as-ssize-compact"
                ),
            )
            stripped = replace(
                stripped,
                evidence_id=stripped.expected_evidence_id(),
            )
            with self.assertRaises(CompCertBridgeError):
                validate_guard_selected_indexed_sequence_clight_evidence(
                    stripped
                )

            mutated_postlude = replace(
                evidence.generated_postlude_ir,
                fast=replace(
                    evidence.generated_postlude_ir.fast,
                    error_transfer="interpreter-error-unwind",
                ),
            )
            mutated_receipt = replace(
                evidence,
                evidence_id="",
                generated_postlude_ir=mutated_postlude,
            )
            mutated_receipt = replace(
                mutated_receipt,
                evidence_id=mutated_receipt.expected_evidence_id(),
            )
            with self.assertRaises(CompCertBridgeError):
                validate_guard_selected_indexed_sequence_clight_evidence(
                    mutated_receipt
                )

    def test_exact_list_integer_distinct_routes_reach_top_kernel(self) -> None:
        if not CURRENT_CPYTHON.is_dir():
            self.skipTest("current CPython source tree is unavailable")
        session = analyze_cpython(CURRENT_CPYTHON)
        installations = build_installation_report(CURRENT_CPYTHON)
        rule = extract_from_session(session, "BINARY_OP_SUBSCR_LIST_INT")
        generic = generic_operation_evidence(rule, installations)
        subscript = subscript_evidence(rule, installations)
        toolchain = CompCertToolchain.discover(
            clightgen=Path(os.environ["COMPCERT_CLIGHTGEN"]),
            coqc=Path(os.environ["COMPCERT_COQC"]),
        )
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            bundle = build_guard_selected_compcert_evidence(
                cpython_root=CURRENT_CPYTHON,
                project_root=PROJECT_ROOT,
                rule=rule,
                installation_report=installations,
                output_dir=output,
                toolchain=toolchain,
                generic_evidence=generic,
                subscript_evidence=subscript,
            )
            evidence = bundle.evidence
            self.assertIsInstance(
                evidence,
                GuardSelectedIndexedSequenceClightEvidence,
            )
            assert isinstance(
                evidence,
                GuardSelectedIndexedSequenceClightEvidence,
            )
            self.assertIsNone(evidence.helper)
            self.assertEqual(evidence.fast_cell_reader, "PyList_GET_ITEM")
            self.assertEqual(evidence.generic_cell_reader, "list_item")
            self.assertIn("negative-length-wrap", evidence.index_projection_kind)
            roles = {
                role: symbol
                for role, symbol, _file, _start, _end, _hash
                in evidence.source_normalization_bindings
            }
            self.assertEqual(
                roles["configured-generic-cell-provider"],
                "list_get_item_ref",
            )
            self.assertIn("configured-provider-projection", roles)

            plan = build_proof_plan(
                rule,
                generic_evidence=generic,
                subscript_evidence=subscript,
                source_root=CURRENT_CPYTHON,
                compcert_evidence=evidence,
                installation_report=installations,
                helper_contracts=(),
            )
            self.assertEqual(len(plan.contracts), 1)
            self.assertTrue(plan.contracts[0].source_contract.startswith(
                "compcert-guard-selected-indexed-sequence:"
            ))

            generated = instantiate_rocq(
                rule,
                generic_evidence=generic,
                subscript_evidence=subscript,
                installation_report=installations,
                compcert_evidence=evidence,
                helper_contracts=(),
                generic_path_ir=bundle.generic_path,
            )
            self.assertIn(
                "generated_success_only_retained_binary_postlude",
                generated,
            )
            self.assertIn('"PyList_GET_ITEM"', generated)
            self.assertIn('"list_item"', generated)
            self.assertNotIn("Definition selected_opaque_c_leaf", generated)
            compiled = compile_compcert_specialization_artifact(
                project_root=PROJECT_ROOT,
                output_dir=output,
                rule=rule,
                generated_source=generated,
                toolchain=toolchain,
                rule_evidence=bundle,
            )
            self.assertTrue(compiled.kernel_path.is_file())

            mutated_rule = replace(
                rule,
                fast_action=replace(
                    rule.fast_action,
                    body=rule.fast_action.body.replace(
                        "index += PyList_GET_SIZE ( list )",
                        "index += PyList_GET_SIZE ( list ) + 1",
                    ),
                ),
            )
            with self.assertRaises(CompCertBridgeError):
                validate_guard_selected_indexed_sequence_macro_binding(
                    mutated_rule, evidence
                )

            stripped = replace(
                evidence,
                evidence_id="",
                source_normalization_bindings=tuple(
                    binding
                    for binding in evidence.source_normalization_bindings
                    if binding[0] != "configured-provider-projection"
                ),
            )
            stripped = replace(
                stripped,
                evidence_id=stripped.expected_evidence_id(),
            )
            with self.assertRaises(CompCertBridgeError):
                validate_guard_selected_indexed_sequence_clight_evidence(
                    stripped
                )

    def test_compact_ascii_one_byte_route_reaches_top_kernel(self) -> None:
        if not CURRENT_CPYTHON.is_dir():
            self.skipTest("current CPython source tree is unavailable")
        session = analyze_cpython(CURRENT_CPYTHON)
        installations = build_installation_report(CURRENT_CPYTHON)
        rule = extract_from_session(session, "BINARY_OP_SUBSCR_STR_INT")
        generic = generic_operation_evidence(rule, installations)
        subscript = subscript_evidence(rule, installations)
        toolchain = CompCertToolchain.discover(
            clightgen=Path(os.environ["COMPCERT_CLIGHTGEN"]),
            coqc=Path(os.environ["COMPCERT_COQC"]),
        )
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            bundle = build_guard_selected_compcert_evidence(
                cpython_root=CURRENT_CPYTHON,
                project_root=PROJECT_ROOT,
                rule=rule,
                installation_report=installations,
                output_dir=output,
                toolchain=toolchain,
                generic_evidence=generic,
                subscript_evidence=subscript,
            )
            evidence = bundle.evidence
            self.assertIsInstance(
                evidence,
                GuardSelectedIndexedSequenceClightEvidence,
            )
            assert isinstance(
                evidence,
                GuardSelectedIndexedSequenceClightEvidence,
            )
            self.assertEqual(
                evidence.source_variant,
                INDEXED_COMPACT_ASCII_SOURCE_VARIANT,
            )
            self.assertEqual(
                evidence.fast_cell_reader,
                "PyUnicode_1BYTE_DATA",
            )
            self.assertEqual(
                evidence.generic_cell_reader,
                "unicode_getitem",
            )
            roles = {
                role: symbol
                for role, symbol, _file, _start, _end, _hash
                in evidence.source_normalization_bindings
            }
            self.assertEqual(
                roles["compact-ascii-predicate"],
                "PyUnicode_IS_COMPACT_ASCII",
            )
            self.assertNotIn("fast-unicode-reader-inline", roles)
            self.assertEqual(
                roles["generic-unicode-reader-inline"],
                "PyUnicode_READ",
            )

            plan = build_proof_plan(
                rule,
                generic_evidence=generic,
                subscript_evidence=subscript,
                source_root=CURRENT_CPYTHON,
                compcert_evidence=evidence,
                installation_report=installations,
                helper_contracts=(),
            )
            self.assertEqual(len(plan.contracts), 1)
            self.assertTrue(plan.contracts[0].source_contract.startswith(
                "compcert-guard-selected-indexed-sequence:"
            ))

            generated = instantiate_rocq(
                rule,
                generic_evidence=generic,
                subscript_evidence=subscript,
                installation_report=installations,
                compcert_evidence=evidence,
                helper_contracts=(),
                generic_path_ir=bundle.generic_path,
            )
            self.assertIn("ASCII-singleton-borrow", generated)
            self.assertIn('"PyUnicode_1BYTE_DATA"', generated)
            self.assertNotIn("generic_binary_subscr", generated)
            compiled = compile_compcert_specialization_artifact(
                project_root=PROJECT_ROOT,
                output_dir=output,
                rule=rule,
                generated_source=generated,
                toolchain=toolchain,
                rule_evidence=bundle,
            )
            self.assertTrue(compiled.kernel_path.is_file())
            assert compiled.receipt_dependency_path is not None
            dependency = json.loads(
                compiled.receipt_dependency_path.read_text()
            )
            self.assertEqual(
                dependency["capability"],
                "guard-selected-indexed-sequence-observation",
            )
            self.assertEqual(
                dependency["receipt_paths"][0][1],
                evidence.rocq_relational_theorem,
            )

            stripped = replace(
                evidence,
                evidence_id="",
                source_normalization_bindings=tuple(
                    binding
                    for binding in evidence.source_normalization_bindings
                    if binding[0] != "compact-ascii-predicate"
                ),
            )
            stripped = replace(
                stripped,
                evidence_id=stripped.expected_evidence_id(),
            )
            with self.assertRaises(CompCertBridgeError):
                validate_guard_selected_indexed_sequence_clight_evidence(
                    stripped
                )

    def test_exact_unicode_ascii_distinct_routes_reach_top_kernel(self) -> None:
        if not CURRENT_CPYTHON.is_dir():
            self.skipTest("current CPython source tree is unavailable")
        session = analyze_cpython(CURRENT_CPYTHON)
        installations = build_installation_report(CURRENT_CPYTHON)
        rule = extract_from_session(session, "BINARY_OP_SUBSCR_USTR_INT")
        generic = generic_operation_evidence(rule, installations)
        subscript = subscript_evidence(rule, installations)
        toolchain = CompCertToolchain.discover(
            clightgen=Path(os.environ["COMPCERT_CLIGHTGEN"]),
            coqc=Path(os.environ["COMPCERT_COQC"]),
        )
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            bundle = build_guard_selected_compcert_evidence(
                cpython_root=CURRENT_CPYTHON,
                project_root=PROJECT_ROOT,
                rule=rule,
                installation_report=installations,
                output_dir=output,
                toolchain=toolchain,
                generic_evidence=generic,
                subscript_evidence=subscript,
            )
            evidence = bundle.evidence
            self.assertIsInstance(
                evidence,
                GuardSelectedIndexedSequenceClightEvidence,
            )
            assert isinstance(
                evidence,
                GuardSelectedIndexedSequenceClightEvidence,
            )
            self.assertIsNone(evidence.helper)
            self.assertEqual(
                evidence.source_variant,
                INDEXED_UNICODE_SOURCE_VARIANT,
            )
            self.assertEqual(
                evidence.ownership_projection_kind,
                INDEXED_UNICODE_OWNERSHIP_PROJECTION,
            )
            self.assertEqual(
                evidence.fast_cell_reader,
                "PyUnicode_READ_CHAR",
            )
            self.assertEqual(
                evidence.generic_cell_reader,
                "unicode_getitem",
            )
            roles = {
                role: symbol
                for role, symbol, _file, _start, _end, _hash
                in evidence.source_normalization_bindings
            }
            self.assertEqual(
                roles["fast-unicode-reader-inline"],
                "PyUnicode_READ_CHAR",
            )
            self.assertEqual(
                roles["generic-unicode-reader-inline"],
                "PyUnicode_READ",
            )
            self.assertEqual(
                roles["generic-unicode-char-provider"],
                "unicode_char",
            )
            self.assertEqual(
                roles["generic-latin1-wrapper"],
                "get_latin1_char",
            )
            self.assertEqual(
                roles["ascii-singleton-selector"],
                "_Py_LATIN1_CHR",
            )
            self.assertEqual(
                roles["ascii-singleton-array-layout"],
                "ascii[128]",
            )

            plan = build_proof_plan(
                rule,
                generic_evidence=generic,
                subscript_evidence=subscript,
                source_root=CURRENT_CPYTHON,
                compcert_evidence=evidence,
                installation_report=installations,
                helper_contracts=(),
            )
            source_contracts = tuple(
                contract.source_contract for contract in plan.contracts
            )
            self.assertEqual(len(source_contracts), 1)
            self.assertTrue(source_contracts[0].startswith(
                "compcert-guard-selected-indexed-sequence:"
            ))
            self.assertFalse(any(
                contract.startswith("trusted:")
                for contract in source_contracts
            ))

            generated = instantiate_rocq(
                rule,
                generic_evidence=generic,
                subscript_evidence=subscript,
                installation_report=installations,
                compcert_evidence=evidence,
                helper_contracts=(),
                generic_path_ir=bundle.generic_path,
            )
            self.assertIn(
                "generated_success_only_retained_binary_postlude",
                generated,
            )
            self.assertIn("ASCII-singleton-borrow", generated)
            self.assertIn('"PyUnicode_READ_CHAR"', generated)
            self.assertIn('"unicode_getitem"', generated)
            self.assertNotIn(
                "Definition selected_opaque_c_leaf",
                generated,
            )
            self.assertNotIn("generic_binary_subscr", generated)
            compiled = compile_compcert_specialization_artifact(
                project_root=PROJECT_ROOT,
                output_dir=output,
                rule=rule,
                generated_source=generated,
                toolchain=toolchain,
                rule_evidence=bundle,
            )
            self.assertTrue(compiled.kernel_path.is_file())

            mutated_reader = replace(
                rule,
                fast_action=replace(
                    rule.fast_action,
                    body=rule.fast_action.body.replace(
                        "PyUnicode_READ_CHAR ( str , index )",
                        "PyUnicode_READ_OTHER ( str , index )",
                    ),
                ),
            )
            with self.assertRaises(CompCertBridgeError):
                validate_guard_selected_indexed_sequence_macro_binding(
                    mutated_reader,
                    evidence,
                )

            mutated_guard = replace(
                rule,
                guards=(
                    *rule.guards[:-1],
                    replace(
                        rule.guards[-1],
                        condition=(
                            "Py_ARRAY_LENGTH ( _Py_SINGLETON ( strings ) "
                            ". ascii ) <= c + 1"
                        ),
                    ),
                ),
            )
            with self.assertRaises(CompCertBridgeError):
                validate_guard_selected_indexed_sequence_macro_binding(
                    mutated_guard,
                    evidence,
                )

            stripped = replace(
                evidence,
                evidence_id="",
                source_normalization_bindings=tuple(
                    binding
                    for binding in evidence.source_normalization_bindings
                    if binding[0] != "ascii-singleton-selector"
                ),
            )
            stripped = replace(
                stripped,
                evidence_id=stripped.expected_evidence_id(),
            )
            with self.assertRaises(CompCertBridgeError):
                validate_guard_selected_indexed_sequence_clight_evidence(
                    stripped
                )


if __name__ == "__main__":
    unittest.main()
