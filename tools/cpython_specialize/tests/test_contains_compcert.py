from __future__ import annotations

from dataclasses import replace
from functools import lru_cache
import json
import os
from pathlib import Path
import tempfile
import unittest

from tools.cpython_specialize.compact_long_c_verification import (
    _function_fragment,
)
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
from tools.cpython_specialize.contains_compcert import (
    _extract_route,
    supports_guard_selected_opaque_membership_call,
)
from tools.cpython_specialize.contains_op_component_construction import (
    build_contains_op_construction_report,
)
from tools.cpython_specialize.extractor import (
    analyze_cpython,
    extract_from_session,
)
from tools.cpython_specialize.generic_path_ir import (
    extract_contains_guard_directed_generic_path,
)
from tools.cpython_specialize.installations import build_installation_report
from tools.cpython_specialize.opaque_binary_call_compcert import (
    OPAQUE_BINARY_MEMBERSHIP_INT_OBSERVATION,
    validate_guard_selected_opaque_binary_call_clight_evidence,
)
from tools.cpython_specialize.templates import (
    build_proof_plan,
    instantiate_rocq,
)
from tools.cpython_specialize.templates.evidence import (
    contains_op_construction_evidence,
)


PROJECT_ROOT = Path(__file__).resolve().parents[3]
CURRENT_CPYTHON = Path(os.environ.get(
    "CPYTHON_ROOT",
    PROJECT_ROOT.parent / "cpython-3.15.0b4",
))


@lru_cache(maxsize=1)
def _current_source_inputs():
    session = analyze_cpython(CURRENT_CPYTHON)
    installations = build_installation_report(CURRENT_CPYTHON)
    report = build_contains_op_construction_report(CURRENT_CPYTHON)
    inputs = {}
    for name in ("CONTAINS_OP_DICT", "CONTAINS_OP_SET"):
        rule = extract_from_session(session, name)
        evidence = contains_op_construction_evidence(rule, report)
        path = extract_contains_guard_directed_generic_path(
            rule,
            CURRENT_CPYTHON,
            evidence,
            defer_action_agreement_to_c=True,
        )
        inputs[name] = (rule, evidence, path)
    return installations, report, inputs


class GuardSelectedOpaqueMembershipExtractionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        if not CURRENT_CPYTHON.is_dir():
            raise unittest.SkipTest("current CPython source tree is unavailable")
        cls.installations, cls.report, cls.inputs = _current_source_inputs()

    def test_common_leaf_is_discovered_without_opening_its_body(self) -> None:
        expected = {
            "CONTAINS_OP_DICT": ("dict_contains", "PyDict_Contains", 2),
            "CONTAINS_OP_SET": ("_PySet_Contains", "_PySet_Contains", 1),
        }
        for name, (leaf, entry, frontier_count) in expected.items():
            with self.subTest(name=name):
                rule, evidence, path = self.inputs[name]
                self.assertTrue(
                    supports_guard_selected_opaque_membership_call(
                        rule, evidence
                    )
                )
                self.assertEqual(
                    compcert_capability(
                        rule, construction_evidence=evidence
                    ),
                    "guard-selected-opaque-binary-call-observation",
                )
                route = _extract_route(
                    cpython_root=CURRENT_CPYTHON,
                    rule=rule,
                    evidence=evidence,
                    report=self.report,
                    generic_path=path,
                )
                self.assertEqual(route.selected_leaf, leaf)
                self.assertEqual(route.fast_entry_symbol, entry)
                self.assertEqual(
                    route.result_observation_kind,
                    OPAQUE_BINARY_MEMBERSHIP_INT_OBSERVATION,
                )
                self.assertEqual(
                    len(path.semantic_frontier), frontier_count
                )

                provider_file = (
                    "Objects/dictobject.c"
                    if name.endswith("DICT")
                    else "Objects/setobject.c"
                )
                _body, leaf_start, _leaf_end = _function_fragment(
                    (CURRENT_CPYTHON / provider_file).read_text(), leaf
                )
                self.assertFalse(any(
                    source_file == provider_file
                    and start <= leaf_start <= end
                    for _role, _symbol, source_file, start, end, _digest
                    in route.source_normalization_bindings
                ))

    def test_route_and_rule_mutations_fail_closed(self) -> None:
        rule, evidence, path = self.inputs["CONTAINS_OP_SET"]
        mutated_rule = replace(
            rule,
            fast_action=replace(
                rule.fast_action,
                body=rule.fast_action.body.replace(
                    "_PySet_Contains", "_PyOther_Contains"
                ),
            ),
        )
        self.assertFalse(
            supports_guard_selected_opaque_membership_call(
                mutated_rule, evidence
            )
        )

        mutated_report = replace(
            self.report,
            protocol_dispatch=replace(
                self.report.protocol_dispatch,
                set_slot_helper="missing_set_contains_wrapper",
            ),
        )
        with self.assertRaises(CompCertBridgeError):
            _extract_route(
                cpython_root=CURRENT_CPYTHON,
                rule=rule,
                evidence=evidence,
                report=mutated_report,
                generic_path=path,
            )


@unittest.skipUnless(
    os.environ.get("COMPCERT_CLIGHTGEN")
    and os.environ.get("COMPCERT_COQC"),
    "CompCert toolchain paths are not configured",
)
class GuardSelectedOpaqueMembershipKernelTests(unittest.TestCase):
    def test_dict_and_set_reach_top_kernel_without_helper_contract(self) -> None:
        if not CURRENT_CPYTHON.is_dir():
            self.skipTest("current CPython source tree is unavailable")
        installations, report, inputs = _current_source_inputs()
        toolchain = CompCertToolchain.discover(
            clightgen=Path(os.environ["COMPCERT_CLIGHTGEN"]),
            coqc=Path(os.environ["COMPCERT_COQC"]),
        )
        expected_contract_counts = {
            "CONTAINS_OP_DICT": 3,
            "CONTAINS_OP_SET": 2,
        }
        action_contract_ids: set[str] = set()
        for name, expected_count in expected_contract_counts.items():
            with self.subTest(name=name), tempfile.TemporaryDirectory() as temp:
                rule, construction, _path = inputs[name]
                output = Path(temp)
                bundle = build_guard_selected_compcert_evidence(
                    cpython_root=CURRENT_CPYTHON,
                    project_root=PROJECT_ROOT,
                    rule=rule,
                    installation_report=installations,
                    output_dir=output,
                    toolchain=toolchain,
                    construction_evidence=construction,
                    contains_op_report=report,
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
                self.assertEqual(
                    evidence.result_observation_kind,
                    OPAQUE_BINARY_MEMBERSHIP_INT_OBSERVATION,
                )
                normalized_c = (
                    output
                    / "generated"
                    / "GuardSelectedOpaqueBinaryCallClight.c"
                ).read_text()
                # One declaration plus one call in each wrapper; no copied
                # implementation body is present.
                self.assertEqual(
                    normalized_c.count(evidence.selected_leaf), 3
                )

                plan = build_proof_plan(
                    rule,
                    construction_evidence=construction,
                    source_root=CURRENT_CPYTHON,
                    compcert_evidence=evidence,
                    installation_report=installations,
                    helper_contracts=(),
                )
                self.assertEqual(len(plan.contracts), expected_count)
                source_contracts = tuple(
                    contract.source_contract for contract in plan.contracts
                )
                self.assertTrue(source_contracts[0].startswith(
                    "compcert-guard-selected-opaque-binary-call:"
                ))
                self.assertFalse(any(
                    source.startswith("trusted:uop:")
                    for source in source_contracts
                ))
                self.assertTrue(all(
                    contract.exclusions == plan.profile_exclusions
                    for contract in plan.contracts
                ))
                self.assertNotIn(
                    plan.contracts[0].contract_id, action_contract_ids
                )
                action_contract_ids.add(plan.contracts[0].contract_id)
                if name.endswith("SET"):
                    self.assertNotIn(
                        "membership helper contracts",
                        " ".join(
                            contract.provenance for contract in plan.contracts
                        ),
                    )

                generated = instantiate_rocq(
                    rule,
                    construction_evidence=construction,
                    installation_report=installations,
                    compcert_evidence=evidence,
                    helper_contracts=(),
                    generic_path_ir=bundle.generic_path,
                )
                self.assertIn(
                    "generated_retained_membership_postlude", generated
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
                    "guard-selected-opaque-binary-call-observation",
                )
                self.assertEqual(len(dependency["receipt_paths"]), 1)

                with self.assertRaises(CompCertBridgeError):
                    validate_guard_selected_opaque_binary_call_clight_evidence(
                        replace(evidence, selected_leaf="mutated_leaf")
                    )


if __name__ == "__main__":
    unittest.main()
