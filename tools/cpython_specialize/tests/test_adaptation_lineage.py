from __future__ import annotations

import json
import tempfile
from pathlib import Path
import unittest

from tools.cpython_specialize.templates.evaluation import (
    build_held_out_evaluation,
    held_out_evaluation_errors,
)


def _report(run: str, semantic: str) -> dict[str, object]:
    return {
        "run_manifest": {
            "run_id": run,
            "source_version": run,
            "source_commit": run * 8,
        },
        "discovery": {"source_complete": True, "discovered_total": 1},
        "plans": [
            {
                "opcode": "RULE",
                "nsir_fingerprint": semantic,
                "template_bindings": [],
                "contracts": [],
                "claim_kind": "conditional-contextual-refinement",
                "positive_proof_binding": {
                    "nsir_semantic_sha256": semantic
                },
                "extraction_status": "ok",
                "match_status": "unique",
                "proof_status": "proved",
                "trust_status": "trusted-contracts-used",
                "kernel_check_status": "passed",
            }
        ],
    }


class AdaptationLineageTests(unittest.TestCase):
    def test_assisted_proof_is_not_relabelled_zero_touch(self) -> None:
        development = _report("development", "old")
        held_out = _report("heldout", "new")
        freeze = {
            "freeze_id": "adapted-freeze",
            "original_freeze_id": "original-freeze",
            "parent_evaluation_id": "first-failure",
            "adaptation_kind": "extractor-assisted",
        }
        with tempfile.TemporaryDirectory() as temporary:
            report_path = Path(temporary) / "held-out.json"
            report_path.write_text(json.dumps(held_out))
            evaluation = build_held_out_evaluation(
                freeze=freeze,
                development_report=development,
                held_out_report=held_out,
                held_out_report_path=report_path,
                pipeline_exit_code=0,
            )

        metrics = evaluation["metrics"]
        cohorts = evaluation["cohorts"]
        assert isinstance(metrics, dict)
        assert isinstance(cohorts, dict)
        self.assertFalse(evaluation["first_run"])
        self.assertEqual(evaluation["parent_evaluation_id"], "first-failure")
        self.assertEqual(evaluation["original_freeze_id"], "original-freeze")
        self.assertEqual(metrics["zero_touch_denominator"], None)
        self.assertEqual(metrics["zero_touch_proved_count"], 0)
        self.assertEqual(metrics["zero_touch_proof_rate"], None)
        self.assertEqual(metrics["assisted_proved_count"], 1)
        self.assertEqual(metrics["assisted_proof_rate"], 1.0)
        self.assertEqual(cohorts["zero_touch_proved"], [])
        self.assertEqual(cohorts["assisted_proved"], ["RULE"])
        self.assertEqual(held_out_evaluation_errors(evaluation, freeze), ())


if __name__ == "__main__":
    unittest.main()
