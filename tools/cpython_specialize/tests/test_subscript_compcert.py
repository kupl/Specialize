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
    validate_guard_selected_opaque_binary_call_macro_binding,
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

    def _current_inputs(self):
        rule = extract_from_session(
            self.session, "BINARY_OP_SUBSCR_DICT"
        )
        generic = generic_operation_evidence(rule, self.installations)
        subscript = subscript_evidence(rule, self.installations)
        return rule, generic, subscript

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


if __name__ == "__main__":
    unittest.main()
