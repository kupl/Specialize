from __future__ import annotations

from copy import deepcopy
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
import unittest

from tools.cpython_specialize.guard_repair_materialization import (
    GuardRepairMaterializationError,
    _replace_in_macro,
    _synthesize_adapter,
    _validate_patched_extraction,
    certify_frame_transfer_recursion_guard_repair,
    materialize_guard_repair,
    preflight_inline_exit_guard_insertion,
    recommended_repair_ids,
    validate_guard_repair_manifest,
)
from tools.cpython_specialize.compcert_bridge import (
    frame_transfer_recursion_guard_proposal,
)
from tools.cpython_specialize.extractor import (
    analyze_cpython,
    extract_from_session,
)
from tools.cpython_specialize.guard_condition_semantics import (
    bind_guard_condition_semantics,
    validate_guard_condition_semantic_binding,
)
from tools.cpython_specialize.templates.manifest import canonical_json
from tools.cpython_specialize.templates.normalize import normalize_rule


PROJECT_ROOT = Path(__file__).resolve().parents[3]
BASELINE_ROOT = PROJECT_ROOT.parent / "cpython-callkw-315b4"
GET_ITER_ROOT = PROJECT_ROOT.parent / "cpython-3.15.0b4"
GUARD_REPORT = (
    PROJECT_ROOT
    / "tools/cpython_specialize/generated/evaluation/CPython315GuardAdequacyMinimality.json"
)


def _content_id(value: dict[str, object], field: str) -> str:
    payload = dict(value)
    payload.pop(field, None)
    return sha256(canonical_json(payload).encode()).hexdigest()


@unittest.skipUnless(BASELINE_ROOT.is_dir(), "CPython 3.15 baseline checkout unavailable")
class GuardRepairMaterializationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = json.loads(GUARD_REPORT.read_text())

    def test_materializes_every_recommended_repair(self) -> None:
        ids = recommended_repair_ids(self.report)
        self.assertEqual(len(ids), 2)
        observed: dict[str, str] = {}
        for repair_id in ids:
            manifest, patch = materialize_guard_repair(
                self.report, repair_id, BASELINE_ROOT, project_root=PROJECT_ROOT
            )
            validate_guard_repair_manifest(manifest, patch=patch)
            observed[str(manifest["opcode"])] = patch
            self.assertEqual(manifest["source"]["touched_files"], ["Python/bytecodes.c"])
            self.assertFalse(manifest["upstream_ready"])
        self.assertIn(
            "+            _CHECK_RECURSION_REMAINING +\n             _CHECK_PEP_523 +",
            observed["CALL_EX_PY"],
        )
        self.assertIn(
            "+            _CHECK_RECURSION_REMAINING +\n             _CHECK_PEP_523 +",
            observed["CALL_KW_BOUND_METHOD"],
        )

    def test_malformed_recommendation_fails_closed(self) -> None:
        changed = deepcopy(self.report)
        changed["guard_strengthening_recommendations"].append({})
        with self.assertRaisesRegex(
            GuardRepairMaterializationError, "recommendation id is malformed"
        ):
            recommended_repair_ids(changed)

    def test_proof_source_tampering_fails_closed(self) -> None:
        changed = deepcopy(self.report)
        candidate = changed["guard_strengthening_candidates"][0]
        candidate["evidence"]["source_sha256"] = "0" * 64
        candidate["evidence"]["evidence_id"] = _content_id(
            candidate["evidence"], "evidence_id"
        )
        changed["report_id"] = _content_id(changed, "report_id")
        with self.assertRaisesRegex(
            GuardRepairMaterializationError, "proof source hash mismatch"
        ):
            materialize_guard_repair(
                changed,
                candidate["repair_id"],
                BASELINE_ROOT,
                project_root=PROJECT_ROOT,
            )

    def test_report_candidate_tampering_fails_before_source_synthesis(self) -> None:
        changed = deepcopy(self.report)
        changed["guard_strengthening_candidates"][0]["opcode"] = "FOR_ITER_GEN"
        repair_id = changed["guard_strengthening_candidates"][0]["repair_id"]
        with self.assertRaisesRegex(
            GuardRepairMaterializationError,
            "guard analysis report identity mismatch",
        ):
            materialize_guard_repair(
                changed,
                repair_id,
                BASELINE_ROOT,
                project_root=PROJECT_ROOT,
            )

    def test_synthesizes_unregistered_frame_entry_opcode_from_ir(self) -> None:
        candidate = {
            "adapter_kind": "synthetic-frame-entry-guard-strengthening",
            "opcode": "FOR_ITER_GEN",
            "added_source_guard": {
                "uop": "_CHECK_RECURSION_REMAINING",
                "exit_condition": "tstate -> py_recursion_remaining <= 1",
                "success_predicate": "1 < py_recursion_remaining",
                "placement": "before-python-frame-transfer",
            },
        }
        adapter = _synthesize_adapter(BASELINE_ROOT, candidate)
        self.assertEqual(adapter.anchor_uop, "_FOR_ITER_GEN_FRAME")
        self.assertEqual(adapter.transfer_uop, "_PUSH_FRAME")
        self.assertEqual(
            adapter.synthesis_strategy,
            "extracted-recursion-transfer-dataflow",
        )
        source = (BASELINE_ROOT / adapter.source_file).read_text()
        changed = _replace_in_macro(source, adapter)
        self.assertIn(
            "            _CHECK_RECURSION_REMAINING +\n"
            "            _FOR_ITER_GEN_FRAME +",
            changed,
        )
        postcondition = _validate_patched_extraction(
            BASELINE_ROOT, changed, candidate, adapter
        )
        self.assertEqual(postcondition["anchor_uop"], "_FOR_ITER_GEN_FRAME")
        self.assertEqual(postcondition["transfer_uop"], "_PUSH_FRAME")

    def test_discovers_for_iter_gen_recursion_mismatch_from_counter_ir(
        self,
    ) -> None:
        rule = extract_from_session(
            analyze_cpython(BASELINE_ROOT), "FOR_ITER_GEN"
        )
        diagnosis = frame_transfer_recursion_guard_proposal(
            BASELINE_ROOT, rule
        )
        self.assertEqual(diagnosis["status"], "missing-source-guard")
        self.assertEqual(
            diagnosis["witness"],
            {
                "py_recursion_remaining": 0,
                "generic_observation": "RecursionError",
                "specialized_observation": "generator-continuation",
            },
        )
        self.assertEqual(
            diagnosis["proposal"]["added_source_guard"],
            {
                "uop": "_CHECK_RECURSION_REMAINING",
                "exit_condition":
                    "tstate -> py_recursion_remaining <= 1",
                "placement": "before-python-frame-transfer",
            },
        )
        self.assertFalse(diagnosis["opcode_lookup_table_used"])

    def test_discovers_send_gen_recursion_mismatch_from_counter_ir(
        self,
    ) -> None:
        rule = extract_from_session(
            analyze_cpython(BASELINE_ROOT), "SEND_GEN"
        )
        diagnosis = frame_transfer_recursion_guard_proposal(
            BASELINE_ROOT, rule
        )
        self.assertEqual(diagnosis["status"], "missing-source-guard")
        self.assertEqual(diagnosis["proposal"]["added_source_guard"], {
            "uop": "_CHECK_RECURSION_REMAINING",
            "exit_condition": "tstate -> py_recursion_remaining <= 1",
            "placement": "before-python-frame-transfer",
        })
        candidate = diagnosis["proposal"]
        adapter = _synthesize_adapter(BASELINE_ROOT, candidate)
        self.assertEqual(adapter.anchor_uop, "_SEND_GEN_FRAME")
        self.assertEqual(adapter.transfer_uop, "_PUSH_FRAME")
        self.assertEqual(
            adapter.synthesis_strategy,
            "extracted-recursion-transfer-dataflow",
        )
        self.assertFalse(diagnosis["opcode_lookup_table_used"])

    def test_certifies_source_derived_for_iter_gen_recursion_repair(
        self,
    ) -> None:
        manifest, patch = certify_frame_transfer_recursion_guard_repair(
            BASELINE_ROOT,
            opcode="FOR_ITER_GEN",
            project_root=PROJECT_ROOT,
        )
        validate_guard_repair_manifest(manifest, patch=patch)
        self.assertEqual(
            manifest["proof"]["theorem"],
            "CPythonFrameTransferRecursion."
            "guarded_fast_generic_agreement",
        )
        self.assertEqual(
            manifest["source_synthesis"]["anchor_uop"],
            "_FOR_ITER_GEN_FRAME",
        )
        self.assertFalse(
            manifest["source_synthesis"]["opcode_lookup_table_used"]
        )
        self.assertIn(
            "+            _CHECK_RECURSION_REMAINING +\n"
            "             _FOR_ITER_GEN_FRAME +",
            patch,
        )

    def test_certifies_source_derived_send_gen_recursion_repair(
        self,
    ) -> None:
        manifest, patch = certify_frame_transfer_recursion_guard_repair(
            BASELINE_ROOT,
            opcode="SEND_GEN",
            project_root=PROJECT_ROOT,
        )
        validate_guard_repair_manifest(manifest, patch=patch)
        self.assertEqual(
            manifest["adapter_kind"],
            "source-derived-frame-transfer-recursion",
        )
        self.assertEqual(
            manifest["source_synthesis"]["anchor_uop"],
            "_SEND_GEN_FRAME",
        )
        self.assertEqual(
            manifest["source_synthesis"]["transfer_uop"],
            "_PUSH_FRAME",
        )
        self.assertFalse(
            manifest["source_synthesis"]["opcode_lookup_table_used"]
        )
        self.assertIn(
            "+            _CHECK_RECURSION_REMAINING +\n"
            "             _SEND_GEN_FRAME +",
            patch,
        )

    def test_unknown_placement_contract_fails_closed(self) -> None:
        candidate = {
            "adapter_kind": "synthetic-frame-entry-guard-strengthening",
            "opcode": "FOR_ITER_GEN",
            "added_source_guard": {
                "uop": "_CHECK_RECURSION_REMAINING",
                "exit_condition": "tstate -> py_recursion_remaining <= 1",
                "placement": "wherever-it-looks-right",
            },
        }
        with self.assertRaisesRegex(
            GuardRepairMaterializationError,
            "unsupported guard placement contract",
        ):
            _synthesize_adapter(BASELINE_ROOT, candidate)


@unittest.skipUnless(
    GET_ITER_ROOT.is_dir(), "CPython 3.15 GET_ITER checkout unavailable"
)
class InlineExitGuardMaterializationTests(unittest.TestCase):
    def test_recursion_threshold_has_family_neutral_guard_semantics(
        self,
    ) -> None:
        binding = bind_guard_condition_semantics(
            "tstate -> py_recursion_remaining <= 1", "DEOPT_IF"
        )
        self.assertIsNotNone(binding)
        assert binding is not None
        self.assertEqual(binding.semantic_kind, "recursion-budget")
        self.assertEqual(binding.successful_relation, "greater-than-one")
        validate_guard_condition_semantic_binding(
            "tstate -> py_recursion_remaining <= 1",
            "DEOPT_IF",
            binding,
        )

    def test_member_nullness_is_bound_by_successful_guard_path(self) -> None:
        absent = bind_guard_condition_semantics(
            "tp -> _tp_iteritem != NULL", "EXIT_IF"
        )
        present = bind_guard_condition_semantics(
            "tp -> _tp_iteritem == NULL", "EXIT_IF"
        )
        self.assertIsNotNone(absent)
        self.assertIsNotNone(present)
        assert absent is not None and present is not None
        self.assertEqual(
            absent.semantic_kind, "virtual-iteritem-slot-absent"
        )
        self.assertEqual(present.semantic_kind, "virtual-iteritem-slot")
        validate_guard_condition_semantic_binding(
            "tp -> _tp_iteritem != NULL", "EXIT_IF", absent
        )
        self.assertIsNone(
            bind_guard_condition_semantics(
                "tp -> unknown_slot != NULL", "EXIT_IF"
            )
        )

    def test_inline_exit_repair_is_reextracted_without_opcode_adapter(self) -> None:
        before = (GET_ITER_ROOT / "Python/bytecodes.c").read_bytes()
        result = preflight_inline_exit_guard_insertion(
            GET_ITER_ROOT,
            opcode="GET_ITER_SELF",
            anchor_condition="tp -> tp_iter != PyObject_SelfIter",
            added_condition="tp -> _tp_iteritem != NULL",
        )
        self.assertEqual(
            (GET_ITER_ROOT / "Python/bytecodes.c").read_bytes(), before
        )
        self.assertEqual(
            result.manifest["status"], "source-preflight-reextracted"
        )
        self.assertFalse(result.manifest["opcode_lookup_table_used"])
        self.assertEqual(
            result.manifest["condition_semantic_id"],
            "cpython.guard.virtual-iteritem-slot-absent.v1",
        )
        self.assertIn(
            "+            EXIT_IF(tp->_tp_iteritem != NULL);",
            result.patch,
        )
        self.assertEqual(
            tuple(guard.condition for guard in result.patched_rule.guards),
            (
                "tp -> _tp_iteritem != NULL",
                "tp -> tp_iter != PyObject_SelfIter",
            ),
        )

    def test_direct_guard_semantic_binding_drift_fails_closed(self) -> None:
        result = preflight_inline_exit_guard_insertion(
            GET_ITER_ROOT,
            opcode="GET_ITER_SELF",
            anchor_condition="tp -> tp_iter != PyObject_SelfIter",
            added_condition="tp -> _tp_iteritem != NULL",
        )
        guard = result.patched_rule.guards[0]
        changed = replace(
            result.patched_rule,
            guards=(
                replace(guard, condition_semantic_sha256="0" * 64),
                *result.patched_rule.guards[1:],
            ),
        )
        normalized = normalize_rule(changed)
        self.assertEqual(
            normalized.guards[0].semantic_kind,
            "condition-semantic-binding-mismatch",
        )

        missing = replace(
            result.patched_rule,
            guards=(
                replace(
                    guard,
                    condition_semantic_id=None,
                    condition_semantic_sha256=None,
                ),
                *result.patched_rule.guards[1:],
            ),
        )
        normalized_missing = normalize_rule(missing)
        self.assertEqual(
            normalized_missing.guards[0].semantic_kind,
            "condition-semantic-binding-missing",
        )


if __name__ == "__main__":
    unittest.main()
