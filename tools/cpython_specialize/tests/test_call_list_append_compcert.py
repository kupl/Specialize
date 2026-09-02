from __future__ import annotations

import json
import os
from pathlib import Path
import shutil
import tempfile
import unittest

from tools.cpython_specialize.call_purpose_construction import (
    build_call_purpose_construction_report,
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
    call_purpose_construction_evidence,
)


PROJECT_ROOT = Path(__file__).resolve().parents[3]
CURRENT_CPYTHON = Path(os.environ.get(
    "CPYTHON_ROOT",
    PROJECT_ROOT.parent / "cpython-3.15.0b4",
))


class CallListAppendCompCertExtractionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        if not CURRENT_CPYTHON.is_dir():
            raise unittest.SkipTest("current CPython source tree is unavailable")
        cls.session = analyze_cpython(CURRENT_CPYTHON)
        cls.rule = extract_from_session(cls.session, "CALL_LIST_APPEND")
        cls.report = build_call_purpose_construction_report(CURRENT_CPYTHON)
        cls.construction = call_purpose_construction_evidence(
            cls.rule, cls.report
        )

    def test_source_shape_selects_list_heap_observation_capability(self) -> None:
        self.assertEqual(
            self.construction.variant_id,
            "observable-list-append",
        )
        self.assertEqual(
            compcert_capability(
                self.rule,
                construction_evidence=self.construction,
            ),
            "guard-selected-non-python-call-observation",
        )
        path = extract_construction_guard_directed_generic_path(
            self.rule,
            CURRENT_CPYTHON,
            self.construction,
        )
        selected_lines = {
            (step.source_span.source_file, step.source_span.start_line)
            for step in path.steps
            if step.kind == "generic-transition"
        }
        self.assertIn(("Python/bytecodes.c", 4382), selected_lines)
        self.assertFalse(any(
            source == "Python/bytecodes.c" and 4394 <= line <= 4410
            for source, line in selected_lines
        ))


@unittest.skipUnless(
    os.environ.get("COMPCERT_CLIGHTGEN")
    and os.environ.get("COMPCERT_COQC"),
    "CompCert toolchain paths are not configured",
)
class CallListAppendCompCertKernelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        if not CURRENT_CPYTHON.is_dir():
            raise unittest.SkipTest("current CPython source tree is unavailable")
        cls.session = analyze_cpython(CURRENT_CPYTHON)
        cls.rule = extract_from_session(cls.session, "CALL_LIST_APPEND")
        cls.report = build_call_purpose_construction_report(CURRENT_CPYTHON)
        cls.construction = call_purpose_construction_evidence(
            cls.rule, cls.report
        )
        cls.installations = build_installation_report(CURRENT_CPYTHON)
        cls.generic_path = extract_construction_guard_directed_generic_path(
            cls.rule, CURRENT_CPYTHON, cls.construction
        )
        cls.toolchain = CompCertToolchain.discover(
            clightgen=Path(os.environ["COMPCERT_CLIGHTGEN"]),
            coqc=Path(os.environ["COMPCERT_COQC"]),
        )

    def test_source_to_top_kernel_replaces_helper_and_heap_contracts(self) -> None:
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
            self.assertEqual(evidence.variant_id, "observable-list-append")
            self.assertEqual(
                evidence.discharged_frontier_contracts,
                (
                    "direct helper completion equals generic "
                    "instrumentation-aware vectorcall completion",
                    "CALL_LIST_APPEND completion preserves the same "
                    "observable heap mutation and exception",
                ),
            )
            self.assertEqual(len(evidence.frontier_contracts), 3)
            self.assertEqual(
                evidence.periodic_shape,
                "generic-only-quiescent-profile",
            )
            self.assertIn(
                "list-heap-projected-memory",
                evidence.source_projection_kind,
            )
            route_symbols = {
                item[1] for item in evidence.generic_route_source_bindings
            }
            self.assertTrue({
                "PyObject_Vectorcall",
                "_PyObject_VectorcallTstate",
                "_PyVectorcall_FunctionInline",
                "PyDescr_NewMethod",
                "method_vectorcall_O",
                "list_append",
                "list_append_impl",
                "_PyList_AppendTakeRef",
                "_PyList_AppendTakeRefListResize",
                "Py_RETURN_NONE",
                "PyStackRef_None",
                "pycore_init_builtins",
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
            self.assertEqual(len(source_contracts), 4)
            self.assertEqual(
                sum(item.startswith(
                    "compcert-guard-selected-non-python-call:"
                ) for item in source_contracts),
                1,
            )
            self.assertEqual(
                sum(item.startswith("trusted-hybrid:")
                    for item in source_contracts),
                3,
            )
            self.assertFalse(any(
                item.startswith("trusted:uop:") for item in source_contracts
            ))

            generated = instantiate_rocq(
                self.rule,
                construction_evidence=self.construction,
                installation_report=self.installations,
                compcert_evidence=evidence,
                helper_contracts=(),
                generic_path_ir=bundle.generic_path,
            )
            self.assertIn("Module CallListAppendExtracted", generated)
            self.assertIn(evidence.rocq_relational_theorem, generated)
            self.assertIn("ClightBigstep.exec_stmt", generated)
            self.assertNotIn("generic_purpose_call", generated)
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
            "Python/ceval.c",
            "Objects/call.c",
            "Include/internal/pycore_call.h",
            "Objects/descrobject.c",
            "Include/cpython/abstract.h",
            "Include/internal/pycore_ceval.h",
            "Objects/clinic/listobject.c.h",
            "Objects/listobject.c",
            "Include/internal/pycore_list.h",
            "Include/object.h",
            "Include/internal/pycore_stackref.h",
            "Python/pylifecycle.c",
            *(
                step.source_span.source_file
                for step in self.generic_path.steps
            ),
        }
        for relative in files:
            destination = root / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(CURRENT_CPYTHON / relative, destination)

    def test_selected_shared_leaf_mutation_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self._source_copy(root)
            listobject = root / "Objects/listobject.c"
            source = listobject.read_text()
            old = "_PyList_AppendTakeRef(self, Py_NewRef(object)) < 0"
            self.assertIn(old, source)
            listobject.write_text(source.replace(
                old,
                "_PyList_AppendOther(self, Py_NewRef(object)) < 0",
                1,
            ))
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

    def test_selected_heap_mutation_shape_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self._source_copy(root)
            header = root / "Include/internal/pycore_list.h"
            source = header.read_text()
            old = "Py_SET_SIZE(self, len + 1);"
            self.assertIn(old, source)
            header.write_text(source.replace(
                old,
                "Py_SET_SIZE(self, len + 2);",
                1,
            ))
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

    def test_unselected_python_frame_body_is_not_parsed(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self._source_copy(root)
            bytecodes = root / "Python/bytecodes.c"
            source = bytecodes.read_text()
            old = "new_frame = _PyEvalFramePushAndInit("
            action_start = source.index("op(_DO_CALL")
            mutation = source.index(old, action_start)
            bytecodes.write_text(
                source[:mutation]
                + "new_frame = _PyUnselectedFramePushAndInit("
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
            self.assertEqual(evidence.variant_id, "observable-list-append")


if __name__ == "__main__":
    unittest.main()
