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
    GuardSelectedSequenceUnpackClightEvidence,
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
    _subscript_effect_index,
    extract_unpack_guard_directed_generic_path,
)
from tools.cpython_specialize.installations import build_installation_report
from tools.cpython_specialize.templates import build_proof_plan, instantiate_rocq
from tools.cpython_specialize.templates.contract_authority import (
    contract_authority_kind,
)
from tools.cpython_specialize.templates.evidence import (
    unpack_sequence_evidence,
)
from tools.cpython_specialize.templates.template_soundness import (
    TemplateSoundnessError,
    validate_generated_template_instantiation,
)
from tools.cpython_specialize.unpack_compcert import (
    _TUPLE_DYNAMIC,
    _regions,
    _unique_region,
    _validate_generic_source,
    _validate_iterator_source,
    _validate_stackref_ownership_sources,
    supports_guard_selected_sequence_unpack,
)
from tools.cpython_specialize.unpack_installation import (
    build_unpack_installation_report,
)


PROJECT_ROOT = Path(__file__).resolve().parents[3]
CURRENT_CPYTHON = Path(os.environ.get(
    "CPYTHON_ROOT",
    PROJECT_ROOT.parent / "cpython-3.15.0b4",
))


class GuardSelectedSequenceUnpackExtractionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        if not CURRENT_CPYTHON.is_dir():
            raise unittest.SkipTest("current CPython source tree is unavailable")
        cls.session = analyze_cpython(CURRENT_CPYTHON)
        cls.unpack_report = build_unpack_installation_report(CURRENT_CPYTHON)
        cls.index = _subscript_effect_index(CURRENT_CPYTHON)

    def _inputs(self, name: str):
        rule = extract_from_session(self.session, name)
        evidence = unpack_sequence_evidence(rule, self.unpack_report)
        return rule, evidence

    def test_capability_is_selected_from_exact_sequence_shape(self) -> None:
        for name in (
            "UNPACK_SEQUENCE_TUPLE",
            "UNPACK_SEQUENCE_LIST",
            "UNPACK_SEQUENCE_TWO_TUPLE",
        ):
            rule, evidence = self._inputs(name)
            self.assertTrue(
                supports_guard_selected_sequence_unpack(rule, evidence)
            )
            self.assertEqual(
                compcert_capability(rule, unpack_evidence=evidence),
                "guard-selected-sequence-unpack-observation",
            )
            path = extract_unpack_guard_directed_generic_path(
                rule,
                CURRENT_CPYTHON,
                evidence,
                defer_action_agreement_to_c=True,
            )
            self.assertTrue(path.resolved)
            self.assertEqual(path.semantic_frontier, ())
            self.assertEqual(
                path.diagnostics, ("relational-c-evidence-required",)
            )

    def test_fast_reverse_loop_mutation_fails_closed(self) -> None:
        rule, evidence = self._inputs("UNPACK_SEQUENCE_TUPLE")
        mutated = replace(
            rule,
            fast_action=replace(
                rule.fast_action,
                body=rule.fast_action.body.replace(
                    "items [ i ]", "items [ 0 ]", 1
                ),
            ),
        )
        self.assertFalse(
            supports_guard_selected_sequence_unpack(mutated, evidence)
        )

    def test_generic_predecrement_mutation_fails_closed(self) -> None:
        generic_uop = _unique_region(
            self.index, "_UNPACK_SEQUENCE", kind="op"
        )
        helper = _unique_region(
            self.index,
            "_PyEval_UnpackIterableStackRef",
            kind="function",
        )
        mutated = replace(
            helper,
            effects=tuple(
                effect
                for effect in helper.effects
                if not (
                    effect.kind == "write"
                    and effect.subject == "*"
                    and "--" in effect.value
                    and any(
                        "i < argcnt" in branch
                        for branch in effect.branch_conditions
                    )
                )
            ),
        )
        with self.assertRaises(CompCertBridgeError):
            _validate_generic_source(
                generic_uop,
                mutated,
                _unique_region(self.index, "PyObject_GetIter", kind="function"),
                _unique_region(self.index, "PyIter_Next", kind="function"),
                _unique_region(self.index, "iternext", kind="function"),
            )

    def test_iterator_storage_mutation_fails_closed(self) -> None:
        iterator_next = _unique_region(
            self.index, "tupleiter_next", kind="function"
        )
        mutated = replace(
            iterator_next,
            effects=tuple(
                effect
                for effect in iterator_next.effects
                if not (
                    effect.kind == "write"
                    and effect.subject == "item"
                    and "PyTuple_GET_ITEM" in effect.value
                )
            ),
        )
        with self.assertRaises(CompCertBridgeError):
            _validate_iterator_source(
                _TUPLE_DYNAMIC,
                _unique_region(self.index, "PyTuple_Type", kind="initializer"),
                _unique_region(self.index, "tuple_iter", kind="function"),
                _unique_region(
                    self.index, "PyTupleIter_Type", kind="initializer"
                ),
                mutated,
                None,
            )

    def test_stackref_ownership_provider_mutations_fail_closed(self) -> None:
        steal = _regions(
            self.index, "_PyStackRef_FromPyObjectSteal", kind="function"
        )
        new = _regions(
            self.index, "_PyStackRef_FromPyObjectNew", kind="function"
        )
        _validate_stackref_ownership_sources(steal, new)
        with self.assertRaises(CompCertBridgeError):
            _validate_stackref_ownership_sources(
                (replace(steal[0], effects=()), *steal[1:]),
                new,
            )
        with self.assertRaises(CompCertBridgeError):
            _validate_stackref_ownership_sources(
                steal,
                (replace(new[0], effects=()), *new[1:]),
            )


@unittest.skipUnless(
    os.environ.get("COMPCERT_CLIGHTGEN") and os.environ.get("COMPCERT_COQC"),
    "CompCert toolchain paths are required",
)
class GuardSelectedSequenceUnpackKernelTests(unittest.TestCase):
    def test_all_current_exact_sequence_shapes_reach_top_kernel(self) -> None:
        if not CURRENT_CPYTHON.is_dir():
            self.skipTest("current CPython source tree is unavailable")
        session = analyze_cpython(CURRENT_CPYTHON)
        installations = build_installation_report(CURRENT_CPYTHON)
        unpack_report = build_unpack_installation_report(CURRENT_CPYTHON)
        toolchain = CompCertToolchain.discover(
            clightgen=Path(os.environ["COMPCERT_CLIGHTGEN"]),
            coqc=Path(os.environ["COMPCERT_COQC"]),
        )
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for name in (
                "UNPACK_SEQUENCE_TUPLE",
                "UNPACK_SEQUENCE_LIST",
                "UNPACK_SEQUENCE_TWO_TUPLE",
            ):
                rule = extract_from_session(session, name)
                unpack = unpack_sequence_evidence(rule, unpack_report)
                output = root / name
                bundle = build_guard_selected_compcert_evidence(
                    cpython_root=CURRENT_CPYTHON,
                    project_root=PROJECT_ROOT,
                    rule=rule,
                    installation_report=installations,
                    output_dir=output,
                    toolchain=toolchain,
                    unpack_evidence=unpack,
                )
                evidence = bundle.evidence
                self.assertIsInstance(
                    evidence, GuardSelectedSequenceUnpackClightEvidence
                )
                assert isinstance(
                    evidence, GuardSelectedSequenceUnpackClightEvidence
                )
                self.assertIsNone(evidence.helper)
                self.assertEqual(bundle.generic_path.semantic_frontier, ())
                roles = {
                    role
                    for role, _symbol, _file, _start, _end, _hash
                    in evidence.source_normalization_bindings
                }
                self.assertTrue({
                    "fast-generated-stack-layout",
                    "generic-generated-stack-layout",
                    "container-iter-provider",
                    "iterator-next-provider",
                } <= roles)

                plan = build_proof_plan(
                    rule,
                    unpack_evidence=unpack,
                    source_root=CURRENT_CPYTHON,
                    compcert_evidence=evidence,
                    installation_report=installations,
                    helper_contracts=(),
                )
                self.assertEqual(len(plan.contracts), 1)
                self.assertTrue(plan.contracts[0].source_contract.startswith(
                    "compcert-guard-selected-sequence-unpack:"
                ))
                self.assertEqual(
                    contract_authority_kind(plan.contracts[0]),
                    "source-derived",
                )
                self.assertIn(
                    "allocation-failure", plan.contracts[0].exclusions
                )

                generated = instantiate_rocq(
                    rule,
                    unpack_evidence=unpack,
                    installation_report=installations,
                    compcert_evidence=evidence,
                    helper_contracts=(),
                    generic_path_ir=bundle.generic_path,
                )
                self.assertIn(evidence.rocq_relational_theorem, generated)
                self.assertIn(
                    "selected_sequence_runtime_profile_holds", generated
                )
                self.assertNotIn("generic_unpack", generated)
                self.assertNotIn("trusted:uop", generated)
                assert plan.template_id is not None
                with self.assertRaises(TemplateSoundnessError):
                    validate_generated_template_instantiation(
                        plan.template_id,
                        generated.replace(
                            evidence.rocq_relational_theorem,
                            "removed_sequence_unpack_relational_receipt",
                        ),
                        project_root=PROJECT_ROOT,
                    )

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
                    "guard-selected-sequence-unpack-observation",
                )
                self.assertEqual(len(dependency["receipt_paths"]), 1)
                self.assertEqual(
                    dependency["receipt_paths"][0][1],
                    evidence.rocq_relational_theorem,
                )


if __name__ == "__main__":
    unittest.main()
