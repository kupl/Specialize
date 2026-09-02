from __future__ import annotations

from dataclasses import replace
import json
import os
from pathlib import Path
import shutil
import tempfile
import unittest

from tools.cpython_specialize.compcert_bridge import (
    GUARD_SELECTED_NORMALIZED_BINARY_POSTLUDE_PROFILE,
    CompCertBridgeError,
    CompCertToolchain,
    GuardSelectedNormalizedBinaryClightEvidence,
)
from tools.cpython_specialize.compcert_evidence_factory import (
    build_guard_selected_compcert_evidence,
    compile_compcert_specialization_artifact,
    compcert_capability,
)
from tools.cpython_specialize.comparison_compcert import (
    COMPARISON_RECURSION_RESOURCE_PRECONDITION,
    _extract_selector_cases,
    _require_source_shapes,
    _unique_region,
    supports_guard_selected_normalized_binary,
    validate_guard_selected_normalized_binary_macro_binding,
)
from tools.cpython_specialize.extractor import (
    analyze_cpython,
    extract_from_session,
)
from tools.cpython_specialize.generated_tier1_ir import (
    GENERATED_SUCCESS_ONLY_MIXED_BINARY_POSTLUDE_KIND,
    GeneratedTier1IRError,
    extract_generated_tier1_binary_postlude,
)
from tools.cpython_specialize.generic_path_ir import _comparison_effect_index
from tools.cpython_specialize.installations import build_installation_report
from tools.cpython_specialize.templates import build_proof_plan, instantiate_rocq
from tools.cpython_specialize.templates.contract_authority import (
    contract_authority_kind,
)
from tools.cpython_specialize.templates.evidence import comparison_evidence
from tools.cpython_specialize.templates.template_soundness import (
    TemplateSoundnessError,
    validate_generated_template_instantiation,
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


class GuardSelectedComparisonExtractionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        if not CURRENT_CPYTHON.is_dir():
            raise unittest.SkipTest("current CPython source tree is unavailable")
        cls.session = analyze_cpython(CURRENT_CPYTHON)
        cls.installations = build_installation_report(CURRENT_CPYTHON)

    def _inputs(self, name: str = "COMPARE_OP_INT"):
        rule = extract_from_session(self.session, name)
        return rule, comparison_evidence(rule, self.installations)

    def test_capability_is_selected_from_retained_comparison_shape(self) -> None:
        for name in (
            "COMPARE_OP_INT",
            "COMPARE_OP_FLOAT",
            "COMPARE_OP_STR",
        ):
            rule, evidence = self._inputs(name)
            self.assertTrue(
                supports_guard_selected_normalized_binary(rule, evidence)
            )
            self.assertEqual(
                compcert_capability(rule, comparison_evidence=evidence),
                "guard-selected-normalized-binary-observation",
            )

    def test_float_fast_action_mutation_fails_closed(self) -> None:
        rule, evidence = self._inputs("COMPARE_OP_FLOAT")
        mutated = replace(
            rule,
            fast_action=replace(
                rule.fast_action,
                body=rule.fast_action.body.replace(
                    "PyFloat_AS_DOUBLE", "BROKEN_FLOAT_READ", 1
                ),
            ),
        )
        self.assertFalse(
                supports_guard_selected_normalized_binary(
                    mutated, evidence
                )
        )

    def test_fast_action_mutation_fails_closed(self) -> None:
        rule, evidence = self._inputs()
        mutated = replace(
            rule,
            fast_action=replace(
                rule.fast_action,
                body=rule.fast_action.body.replace(
                    "COMPARISON_BIT", "BROKEN_COMPARISON_BIT", 1
                ),
            ),
        )
        self.assertFalse(
            supports_guard_selected_normalized_binary(mutated, evidence)
        )

    def test_heldout_consuming_dialect_is_not_overclaimed(self) -> None:
        if not HELDOUT_CPYTHON.is_dir():
            self.skipTest("held-out CPython source tree is unavailable")
        session = analyze_cpython(HELDOUT_CPYTHON)
        installations = build_installation_report(HELDOUT_CPYTHON)
        for name in (
            "COMPARE_OP_INT",
            "COMPARE_OP_FLOAT",
            "COMPARE_OP_STR",
        ):
            rule = extract_from_session(session, name)
            evidence = comparison_evidence(rule, installations)
            self.assertEqual(len(rule.fast_action.outputs), 1)
            self.assertFalse(
                supports_guard_selected_normalized_binary(rule, evidence)
            )
            self.assertIsNone(
                compcert_capability(rule, comparison_evidence=evidence)
            )

    def test_selector_encoding_mutation_fails_closed(self) -> None:
        cases, _bindings = _extract_selector_cases(CURRENT_CPYTHON)
        self.assertEqual(tuple(value for value, _ in cases), tuple(range(6)))
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for relative in (
                "Include/object.h",
                "Include/internal/pycore_code.h",
                "Python/codegen.c",
            ):
                destination = root / relative
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(CURRENT_CPYTHON / relative, destination)
            header = root / "Include/internal/pycore_code.h"
            source = header.read_text()
            changed = source.replace(
                "#define COMPARISON_BIT(x, y) "
                "(1 << (2 * ((x) >= (y)) + ((x) <= (y))))",
                "#define COMPARISON_BIT(x, y) (1 << 0)",
                1,
            )
            self.assertNotEqual(source, changed)
            header.write_text(changed)
            with self.assertRaises(CompCertBridgeError):
                _extract_selector_cases(root)

    def test_float_generic_operator_mutation_fails_closed(self) -> None:
        index = _comparison_effect_index(CURRENT_CPYTHON)
        regions = {
            "action": _unique_region(index, "_COMPARE_OP_FLOAT", kind="op"),
            "generic_uop": _unique_region(index, "_COMPARE_OP", kind="op"),
            "wrapper": _unique_region(
                index, "PyObject_RichCompare", kind="function"
            ),
            "dispatcher": _unique_region(
                index, "do_richcompare", kind="function"
            ),
            "type_region": _unique_region(
                index, "PyFloat_Type", kind="initializer"
            ),
            "richcompare": _unique_region(
                index, "float_richcompare", kind="function"
            ),
            "truth_helper": _unique_region(
                index, "PyObject_IsTrue", kind="function"
            ),
            "specialize_function": _unique_region(
                index, "specialize", kind="function"
            ),
            "set_opcode_function": _unique_region(
                index, "set_opcode", kind="function"
            ),
        }
        source_files = {
            region.span.source_file for region in regions.values()
        }
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for relative in source_files:
                destination = root / relative
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(CURRENT_CPYTHON / relative, destination)
            float_source = root / "Objects/floatobject.c"
            source = float_source.read_text()
            changed = source.replace(
                "case Py_LT:\n        r = i < j;",
                "case Py_LT:\n        r = i <= j;",
                1,
            )
            self.assertNotEqual(source, changed)
            float_source.write_text(changed)
            with self.assertRaises(CompCertBridgeError):
                _require_source_shapes(
                    root,
                    installation_domain="exact-float",
                    comparison_leaf=None,
                    fast_equality_wrapper=None,
                    equality_leaf_source=None,
                    **regions,
                )

    def test_string_shared_equality_mutation_fails_closed(self) -> None:
        index = _comparison_effect_index(CURRENT_CPYTHON)
        regions = {
            "action": _unique_region(index, "_COMPARE_OP_STR", kind="op"),
            "generic_uop": _unique_region(index, "_COMPARE_OP", kind="op"),
            "wrapper": _unique_region(
                index, "PyObject_RichCompare", kind="function"
            ),
            "dispatcher": _unique_region(
                index, "do_richcompare", kind="function"
            ),
            "type_region": _unique_region(
                index, "PyUnicode_Type", kind="initializer"
            ),
            "richcompare": _unique_region(
                index, "PyUnicode_RichCompare", kind="function"
            ),
            "fast_equality_wrapper": _unique_region(
                index, "_PyUnicode_Equal", kind="function"
            ),
            "truth_helper": _unique_region(
                index, "PyObject_IsTrue", kind="function"
            ),
            "specialize_function": _unique_region(
                index, "specialize", kind="function"
            ),
            "set_opcode_function": _unique_region(
                index, "set_opcode", kind="function"
            ),
        }
        source_files = {
            region.span.source_file for region in regions.values()
        }
        source_files.add("Objects/stringlib/eq.h")
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for relative in source_files:
                destination = root / relative
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(CURRENT_CPYTHON / relative, destination)
            unicode_source = root / "Objects/unicodeobject.c"
            source = unicode_source.read_text()
            changed = source.replace(
                "return unicode_eq(str1, str2);",
                "return !unicode_eq(str1, str2);",
                1,
            )
            self.assertNotEqual(source, changed)
            unicode_source.write_text(changed)
            with self.assertRaises(CompCertBridgeError):
                _require_source_shapes(
                    root,
                    installation_domain="exact-string",
                    comparison_leaf=None,
                    equality_leaf_source=(
                        root / "Objects/stringlib/eq.h"
                    ).read_text(),
                    **regions,
                )

    def test_two_generic_error_checks_share_one_observable_edge(self) -> None:
        rule, _evidence = self._inputs()
        generated = extract_generated_tier1_binary_postlude(
            cpython_root=CURRENT_CPYTHON,
            fast_target=rule.name,
            generic_target=rule.deopt.target,
            fast_action_marker=rule.fast_action.uop,
            generic_action_marker="_" + rule.deopt.target,
            canonical_kind=GENERATED_SUCCESS_ONLY_MIXED_BINARY_POSTLUDE_KIND,
            canonical_profile=(
                GUARD_SELECTED_NORMALIZED_BINARY_POSTLUDE_PROFILE
            ),
        )
        self.assertEqual(
            generated.generic.error_transfer,
            "action-pop-two-before-interpreter-error-unwind",
        )
        source = (CURRENT_CPYTHON / "Python/generated_cases.c.h").read_text()
        start = source.index("TARGET(COMPARE_OP) {")
        end = source.index("\n        TARGET(", start + 1)
        target = source[start:end]
        last_jump = target.rfind("JUMP_TO_LABEL(error);")
        self.assertGreater(last_jump, 0)
        changed_target = (
            target[:last_jump]
            + "JUMP_TO_LABEL(other_error);"
            + target[last_jump + len("JUMP_TO_LABEL(error);"):]
        )
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            generated_path = root / "Python/generated_cases.c.h"
            generated_path.parent.mkdir(parents=True)
            generated_path.write_text(
                source[:start] + changed_target + source[end:]
            )
            with self.assertRaises(GeneratedTier1IRError):
                extract_generated_tier1_binary_postlude(
                    cpython_root=root,
                    fast_target=rule.name,
                    generic_target=rule.deopt.target,
                    fast_action_marker=rule.fast_action.uop,
                    generic_action_marker="_" + rule.deopt.target,
                    canonical_kind=(
                        GENERATED_SUCCESS_ONLY_MIXED_BINARY_POSTLUDE_KIND
                    ),
                    canonical_profile=(
                        GUARD_SELECTED_NORMALIZED_BINARY_POSTLUDE_PROFILE
                    ),
                )


@unittest.skipUnless(
    os.environ.get("COMPCERT_CLIGHTGEN") and os.environ.get("COMPCERT_COQC"),
    "CompCert/Rocq integration toolchain is not configured",
)
class GuardSelectedComparisonKernelTests(unittest.TestCase):
    def test_current_source_reaches_top_kernel_without_helper_contract(self) -> None:
        if not CURRENT_CPYTHON.is_dir():
            self.skipTest("current CPython source tree is unavailable")
        session = analyze_cpython(CURRENT_CPYTHON)
        installations = build_installation_report(CURRENT_CPYTHON)
        rule = extract_from_session(session, "COMPARE_OP_INT")
        compare = comparison_evidence(rule, installations)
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
                comparison_evidence=compare,
            )
            evidence = bundle.evidence
            self.assertIsInstance(
                evidence, GuardSelectedNormalizedBinaryClightEvidence
            )
            assert isinstance(
                evidence, GuardSelectedNormalizedBinaryClightEvidence
            )
            self.assertIsNone(evidence.helper)
            self.assertEqual(
                evidence.resource_preconditions,
                (COMPARISON_RECURSION_RESOURCE_PRECONDITION,),
            )
            self.assertEqual(
                tuple(value for value, _ in evidence.selector_cases),
                tuple(range(6)),
            )
            source_roles = {
                role for role, _symbol, _file, _start, _end, _hash
                in evidence.source_normalization_bindings
            }
            self.assertIn(
                "specialization-opcode-install-wrapper", source_roles
            )
            self.assertIn(
                "specialization-opcode-only-write", source_roles
            )
            self.assertEqual(
                tuple(
                    item.contract_id
                    for item in bundle.generic_path.semantic_frontier
                ),
                (COMPARISON_RECURSION_RESOURCE_PRECONDITION,),
            )

            plan = build_proof_plan(
                rule,
                comparison_evidence=compare,
                source_root=CURRENT_CPYTHON,
                compcert_evidence=evidence,
                installation_report=installations,
                helper_contracts=(),
            )
            source_contracts = tuple(
                contract.source_contract for contract in plan.contracts
            )
            self.assertEqual(len(source_contracts), 2)
            self.assertEqual(
                sum(contract.startswith(
                    "compcert-guard-selected-normalized-binary:"
                ) for contract in source_contracts),
                1,
            )
            self.assertEqual(
                sum(contract.startswith("trusted-hybrid:")
                    for contract in source_contracts),
                1,
            )
            self.assertEqual(
                {
                    contract_authority_kind(contract)
                    for contract in plan.contracts
                },
                {"source-derived", "reviewed-observation-frontier"},
            )

            generated = instantiate_rocq(
                rule,
                comparison_evidence=compare,
                installation_report=installations,
                compcert_evidence=evidence,
                helper_contracts=(),
                generic_path_ir=bundle.generic_path,
            )
            self.assertIn(evidence.rocq_relational_theorem, generated)
            self.assertIn(
                "selected_generic_resource_precondition_holds", generated
            )
            self.assertIn(
                "generated_success_only_mixed_binary_postlude", generated
            )
            self.assertNotIn("generic_compare", generated)
            assert plan.template_id is not None
            with self.assertRaises(TemplateSoundnessError):
                validate_generated_template_instantiation(
                    plan.template_id,
                    generated.replace(
                        evidence.rocq_relational_theorem,
                        "removed_comparison_relational_receipt",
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
                "guard-selected-normalized-binary-observation",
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
                        "COMPARISON_BIT", "BROKEN_COMPARISON_BIT", 1
                    ),
                ),
            )
            with self.assertRaises(CompCertBridgeError):
                validate_guard_selected_normalized_binary_macro_binding(
                    mutated, evidence
                )

    def test_current_float_source_reaches_top_kernel_without_uop_contract(
        self,
    ) -> None:
        if not CURRENT_CPYTHON.is_dir():
            self.skipTest("current CPython source tree is unavailable")
        session = analyze_cpython(CURRENT_CPYTHON)
        installations = build_installation_report(CURRENT_CPYTHON)
        rule = extract_from_session(session, "COMPARE_OP_FLOAT")
        compare = comparison_evidence(rule, installations)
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
                comparison_evidence=compare,
            )
            evidence = bundle.evidence
            self.assertIsInstance(
                evidence, GuardSelectedNormalizedBinaryClightEvidence
            )
            assert isinstance(
                evidence, GuardSelectedNormalizedBinaryClightEvidence
            )
            self.assertIn("exact-float", evidence.source_variant)
            source_roles = {
                role for role, _symbol, _file, _start, _end, _hash
                in evidence.source_normalization_bindings
            }
            self.assertIn("exact-float-type", source_roles)
            self.assertIn("exact-float-richcompare", source_roles)
            self.assertNotIn("compact-int-compare-branch", source_roles)

            plan = build_proof_plan(
                rule,
                comparison_evidence=compare,
                source_root=CURRENT_CPYTHON,
                compcert_evidence=evidence,
                installation_report=installations,
                helper_contracts=(),
            )
            self.assertEqual(len(plan.contracts), 2)
            self.assertEqual(
                {
                    contract_authority_kind(contract)
                    for contract in plan.contracts
                },
                {"source-derived", "reviewed-observation-frontier"},
            )
            generated = instantiate_rocq(
                rule,
                comparison_evidence=compare,
                installation_report=installations,
                compcert_evidence=evidence,
                helper_contracts=(),
                generic_path_ir=bundle.generic_path,
            )
            self.assertIn(evidence.rocq_relational_theorem, generated)
            self.assertNotIn("generic_compare", generated)
            compiled = compile_compcert_specialization_artifact(
                project_root=PROJECT_ROOT,
                output_dir=output,
                rule=rule,
                generated_source=generated,
                toolchain=toolchain,
                rule_evidence=bundle,
            )
            self.assertTrue(compiled.kernel_path.is_file())

    def test_current_string_source_reaches_top_kernel_without_uop_contract(
        self,
    ) -> None:
        if not CURRENT_CPYTHON.is_dir():
            self.skipTest("current CPython source tree is unavailable")
        session = analyze_cpython(CURRENT_CPYTHON)
        installations = build_installation_report(CURRENT_CPYTHON)
        rule = extract_from_session(session, "COMPARE_OP_STR")
        compare = comparison_evidence(rule, installations)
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
                comparison_evidence=compare,
            )
            evidence = bundle.evidence
            self.assertIsInstance(
                evidence, GuardSelectedNormalizedBinaryClightEvidence
            )
            assert isinstance(
                evidence, GuardSelectedNormalizedBinaryClightEvidence
            )
            self.assertIn("exact-string", evidence.source_variant)
            self.assertEqual(
                tuple(value for value, _ in evidence.selector_cases),
                (2, 3),
            )
            source_roles = {
                role for role, _symbol, _file, _start, _end, _hash
                in evidence.source_normalization_bindings
            }
            self.assertTrue({
                "exact-string-type",
                "exact-string-richcompare",
                "fast-string-equality-wrapper",
                "shared-unicode-equality-leaf",
            } <= source_roles)

            plan = build_proof_plan(
                rule,
                comparison_evidence=compare,
                source_root=CURRENT_CPYTHON,
                compcert_evidence=evidence,
                installation_report=installations,
                helper_contracts=(),
            )
            self.assertEqual(len(plan.contracts), 2)
            self.assertEqual(
                {
                    contract_authority_kind(contract)
                    for contract in plan.contracts
                },
                {"source-derived", "reviewed-observation-frontier"},
            )
            generated = instantiate_rocq(
                rule,
                comparison_evidence=compare,
                installation_report=installations,
                compcert_evidence=evidence,
                helper_contracts=(),
                generic_path_ir=bundle.generic_path,
            )
            self.assertIn(evidence.rocq_relational_theorem, generated)
            self.assertNotIn("generic_compare", generated)
            compiled = compile_compcert_specialization_artifact(
                project_root=PROJECT_ROOT,
                output_dir=output,
                rule=rule,
                generated_source=generated,
                toolchain=toolchain,
                rule_evidence=bundle,
            )
            self.assertTrue(compiled.kernel_path.is_file())


if __name__ == "__main__":
    unittest.main()
