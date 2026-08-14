from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import unittest

from tools.cpython_specialize.guard_repair_materialization import (
    GuardRepairMaterializationError,
    _replace_in_macro,
    _synthesize_adapter,
    _validate_patched_extraction,
    materialize_guard_repair,
    recommended_repair_ids,
    validate_guard_repair_manifest,
)
from tools.cpython_specialize.templates.manifest import canonical_json


PROJECT_ROOT = Path(__file__).resolve().parents[3]
BASELINE_ROOT = PROJECT_ROOT.parent / "cpython-callkw-315b4"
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


if __name__ == "__main__":
    unittest.main()
