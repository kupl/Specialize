from __future__ import annotations

import json
import os
from pathlib import Path
import shutil
import tempfile
import unittest

from tools.cpython_specialize.call_ex_construction import (
    build_call_ex_construction_report,
)
from tools.cpython_specialize.compcert_bridge import (
    CompCertBridgeError,
    CompCertToolchain,
    GuardSelectedNonPythonCallClightEvidence,
    build_guard_selected_non_python_call_clight_evidence,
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
    extract_construction_guard_directed_generic_path,
)
from tools.cpython_specialize.installations import build_installation_report
from tools.cpython_specialize.templates import build_proof_plan, instantiate_rocq
from tools.cpython_specialize.templates.evidence import (
    call_extended_construction_evidence,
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


class CallExNonPyCompCertTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        if not CURRENT_CPYTHON.is_dir():
            raise unittest.SkipTest("current CPython source tree is unavailable")
        cls.session = analyze_cpython(CURRENT_CPYTHON)
        cls.rule = extract_from_session(cls.session, "CALL_EX_NON_PY_GENERAL")
        cls.report = build_call_ex_construction_report(CURRENT_CPYTHON)
        cls.construction = call_extended_construction_evidence(
            cls.rule, call_ex_report=cls.report
        )
        cls.generic_path = extract_construction_guard_directed_generic_path(
            cls.rule, CURRENT_CPYTHON, cls.construction
        )
        cls.installations = build_installation_report(CURRENT_CPYTHON)
        cls.toolchain = (
            CompCertToolchain.discover(
                clightgen=Path(os.environ["COMPCERT_CLIGHTGEN"]),
                coqc=Path(os.environ["COMPCERT_COQC"]),
            )
            if HAS_COMPCERT else None
        )

    def test_source_shape_selects_extended_object_call_capability(self) -> None:
        self.assertEqual(
            self.construction.evidence_kind,
            "non-python-extended-direct-call",
        )
        self.assertEqual(
            self.construction.variant_id,
            "extended-non-python-direct",
        )
        self.assertEqual(
            compcert_capability(
                self.rule,
                construction_evidence=self.construction,
            ),
            "guard-selected-non-python-call-observation",
        )

    @unittest.skipUnless(HAS_COMPCERT, "CompCert toolchain is not configured")
    def test_source_to_top_kernel_replaces_whole_transition_contract(self) -> None:
        assert self.toolchain is not None
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            bundle = build_guard_selected_compcert_evidence(
                cpython_root=CURRENT_CPYTHON,
                project_root=PROJECT_ROOT,
                rule=self.rule,
                installation_report=self.installations,
                output_dir=output,
                toolchain=self.toolchain,
                construction_evidence=self.construction,
            )
            evidence = bundle.evidence
            self.assertIsInstance(
                evidence, GuardSelectedNonPythonCallClightEvidence
            )
            assert isinstance(
                evidence, GuardSelectedNonPythonCallClightEvidence
            )
            self.assertEqual(
                evidence.variant_id, "extended-non-python-direct"
            )
            self.assertEqual(
                evidence.periodic_shape, "direct-provider-error-check"
            )
            self.assertEqual(
                len(evidence.discharged_frontier_contracts), 2
            )
            self.assertEqual(len(evidence.frontier_contracts), 1)
            route_symbols = {
                item[1] for item in evidence.generic_route_source_bindings
            }
            self.assertTrue({
                "call-ex-generic-dispatch",
                "_MAKE_CALLARGS_A_TUPLE",
                "_CALL_FUNCTION_EX_NON_PY_GENERAL",
                "_DO_CALL_FUNCTION_EX.instrumentation-selector",
                "_DO_CALL_FUNCTION_EX.python-inline-selector",
                "_DO_CALL_FUNCTION_EX.common-cleanup",
            } <= route_symbols)

            plan = build_proof_plan(
                self.rule,
                construction_evidence=self.construction,
                source_root=CURRENT_CPYTHON,
                compcert_evidence=evidence,
                installation_report=self.installations,
                helper_contracts=(),
            )
            source_contracts = tuple(
                contract.source_contract for contract in plan.contracts
            )
            self.assertEqual(len(source_contracts), 2)
            self.assertEqual(
                sum(item.startswith(
                    "compcert-guard-selected-non-python-call:"
                ) for item in source_contracts),
                1,
            )
            self.assertEqual(
                sum(item.startswith("trusted-hybrid:")
                    for item in source_contracts),
                1,
            )
            self.assertFalse(any(
                item.startswith("trusted:macro:")
                for item in source_contracts
            ))

            generated = instantiate_rocq(
                self.rule,
                construction_evidence=self.construction,
                installation_report=self.installations,
                compcert_evidence=evidence,
                helper_contracts=(),
                generic_path_ir=bundle.generic_path,
            )
            self.assertIn("Module CallExNonPyGeneralExtracted", generated)
            self.assertIn(evidence.rocq_relational_theorem, generated)
            self.assertIn("ClightBigstep.exec_stmt", generated)
            self.assertNotIn("generic_call_ex", generated)
            compiled = compile_compcert_specialization_artifact(
                project_root=PROJECT_ROOT,
                output_dir=output,
                rule=self.rule,
                generated_source=generated,
                toolchain=self.toolchain,
                rule_evidence=bundle,
            )
            self.assertTrue(compiled.specialization_kernel_path.is_file())
            assert compiled.receipt_dependency_path is not None
            dependency = json.loads(
                compiled.receipt_dependency_path.read_text()
            )
            self.assertEqual(
                dependency["capability"],
                "guard-selected-non-python-call-observation",
            )
            self.assertEqual(len(dependency["receipt_paths"]), 1)

    def _source_copy(self, root: Path) -> None:
        files = {
            "Python/bytecodes.c",
            *(
                step.source_span.source_file
                for step in self.generic_path.steps
            ),
        }
        for relative in files:
            destination = root / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(CURRENT_CPYTHON / relative, destination)

    @unittest.skipUnless(HAS_COMPCERT, "CompCert toolchain is not configured")
    def test_selected_object_call_mutation_fails_closed(self) -> None:
        assert self.toolchain is not None
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self._source_copy(root)
            bytecodes = root / "Python/bytecodes.c"
            source = bytecodes.read_text()
            action_start = source.index("op(_DO_CALL_FUNCTION_EX")
            old = "result_o = PyObject_Call(func, callargs, kwargs);"
            instrumentation_call = source.index(old, action_start)
            mutation = source.index(
                old, instrumentation_call + len(old)
            )
            bytecodes.write_text(
                source[:mutation]
                + "result_o = PyObject_CallDifferent(func, callargs, kwargs);"
                + source[mutation + len(old):]
            )
            with self.assertRaises(CompCertBridgeError):
                build_guard_selected_non_python_call_clight_evidence(
                    cpython_root=root,
                    project_root=PROJECT_ROOT,
                    rule=self.rule,
                    construction_evidence=self.construction,
                    generic_path=self.generic_path,
                    output_dir=root / "evidence",
                    toolchain=self.toolchain,
                )

    @unittest.skipUnless(HAS_COMPCERT, "CompCert toolchain is not configured")
    def test_unselected_instrumentation_call_is_not_a_dependency(self) -> None:
        assert self.toolchain is not None
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self._source_copy(root)
            bytecodes = root / "Python/bytecodes.c"
            source = bytecodes.read_text()
            action_start = source.index("op(_DO_CALL_FUNCTION_EX")
            old = "result_o = PyObject_Call(func, callargs, kwargs);"
            mutation = source.index(old, action_start)
            bytecodes.write_text(
                source[:mutation]
                + "result_o = PyInstrumentedCallDifferent("
                "func, callargs, kwargs);"
                + source[mutation + len(old):]
            )
            evidence = build_guard_selected_non_python_call_clight_evidence(
                cpython_root=root,
                project_root=PROJECT_ROOT,
                rule=self.rule,
                construction_evidence=self.construction,
                generic_path=self.generic_path,
                output_dir=root / "evidence",
                toolchain=self.toolchain,
            )
            self.assertEqual(
                evidence.variant_id, "extended-non-python-direct"
            )

    @unittest.skipUnless(HAS_COMPCERT, "CompCert toolchain is not configured")
    def test_unselected_python_frame_body_is_not_a_dependency(self) -> None:
        assert self.toolchain is not None
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self._source_copy(root)
            bytecodes = root / "Python/bytecodes.c"
            source = bytecodes.read_text()
            action_start = source.index("op(_DO_CALL_FUNCTION_EX")
            old = "_PyEvalFramePushAndInit_Ex("
            mutation = source.index(old, action_start)
            bytecodes.write_text(
                source[:mutation]
                + "_PyUnselectedFramePushAndInit_Ex("
                + source[mutation + len(old):]
            )
            evidence = build_guard_selected_non_python_call_clight_evidence(
                cpython_root=root,
                project_root=PROJECT_ROOT,
                rule=self.rule,
                construction_evidence=self.construction,
                generic_path=self.generic_path,
                output_dir=root / "evidence",
                toolchain=self.toolchain,
            )
            self.assertEqual(
                evidence.variant_id, "extended-non-python-direct"
            )


if __name__ == "__main__":
    unittest.main()
