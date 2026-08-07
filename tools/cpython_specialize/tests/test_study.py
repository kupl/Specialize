from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from tools.cpython_specialize.templates.study import (
    StudyError,
    build_adaptation_effort,
    build_failure_taxonomy,
    build_manual_audit,
    source_span_sha256,
)


class StudyReportTests(unittest.TestCase):
    def _report(self) -> dict[str, object]:
        return {
            "run_manifest": {
                "source_version": "3.test",
                "source_commit": "a" * 40,
            },
            "plans": [
                {
                    "opcode": "RULE_OK",
                    "source_line": 2,
                    "extraction_status": "ok",
                    "match_status": "unique",
                    "proof_status": "proved",
                    "trust_status": "trusted-contracts-used",
                    "template_id": "family.v1",
                    "diagnostics": [],
                },
                {
                    "opcode": "RULE_FAILED",
                    "source_line": 0,
                    "extraction_status": "extraction-failure",
                    "match_status": "not-run",
                    "proof_status": "not-run",
                    "trust_status": "not-applicable",
                    "template_id": None,
                    "diagnostics": [
                        "evidence provider load-attr-construction failed: drift"
                    ],
                },
            ],
        }

    def test_manual_audit_binds_source_span_and_status(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "Python/bytecodes.c"
            source.parent.mkdir()
            source.write_text("before\nmacro(RULE_OK) = _GUARD + _FAST;\nafter\n")
            oracle = {
                "schema_version": 1,
                "source_commit": "a" * 40,
                "sample_method": "fixture",
                "auditor": "test",
                "entries": [
                    {
                        "opcode": "RULE_OK",
                        "source_file": "Python/bytecodes.c",
                        "start_line": 1,
                        "end_line": 3,
                        "source_span_sha256": source_span_sha256(
                            root, "Python/bytecodes.c", 1, 3
                        ),
                        "source_nsir_fidelity": "passed",
                        "expected_status": {
                            "extraction_status": "ok",
                            "match_status": "unique",
                            "proof_status": "proved",
                        },
                        "fact_checks": [
                            {
                                "source_fact": "exact guard precedes action",
                                "nsir_field": "guards[0]",
                                "verdict": "passed",
                            }
                        ],
                    }
                ],
            }
            with patch(
                "tools.cpython_specialize.templates.study._git_head",
                return_value="a" * 40,
            ):
                audit = build_manual_audit(
                    oracle=oracle,
                    report=self._report(),
                    cpython_root=root,
                )
            self.assertEqual(audit["metrics"]["triage_accuracy"], 1.0)
            self.assertEqual(
                audit["metrics"]["fact_provenance_audit_rate"], 1.0
            )

            oracle["entries"][0]["source_span_sha256"] = "0" * 64
            with patch(
                "tools.cpython_specialize.templates.study._git_head",
                return_value="a" * 40,
            ):
                with self.assertRaisesRegex(StudyError, "source span drifted"):
                    build_manual_audit(
                        oracle=oracle,
                        report=self._report(),
                        cpython_root=root,
                    )

    def test_taxonomy_preserves_provider_failure_and_cross_tab(self) -> None:
        taxonomy = build_failure_taxonomy(self._report())
        self.assertEqual(taxonomy["total"], 2)
        self.assertEqual(
            taxonomy["extraction_failures_by_provider"],
            {"load-attr-construction": 1},
        )
        self.assertEqual(taxonomy["matched_rules_by_template"], {"family.v1": 1})

    def test_effort_never_invents_missing_human_time(self) -> None:
        parent = {
            "freeze_id": "parent",
            "template_count": 4,
            "selected_contract_count": 2,
        }
        child = {
            "freeze_id": "child",
            "parent_freeze_id": "parent",
            "adaptation_kind": "template-assisted",
            "adaptation_summary": "add family",
            "changed_files": ["a.py", "b.v"],
            "template_count": 5,
            "selected_contract_count": 3,
        }
        effort = build_adaptation_effort(
            freezes=(parent, child), effort_ledger={"entries": {}}
        )
        row = effort["rows"][0]
        self.assertEqual(row["template_count_delta"], 1)
        self.assertEqual(row["selected_contract_count_delta"], 1)
        self.assertIsNone(row["human_minutes"])
        self.assertEqual(row["human_time_status"], "not-recorded")
        self.assertIsNone(row["changed_loc"])
        self.assertEqual(row["loc_status"], "not-recorded")


if __name__ == "__main__":
    unittest.main()
