from __future__ import annotations

import copy
import unittest

from tools.cpython_specialize.version_migration import (
    VersionMigrationError,
    build_version_migration_report,
    validate_version_migration_report,
)


def _report(version: str, commit: str, plans: list[dict[str, object]]) -> dict[str, object]:
    return {
        "total": len(plans),
        "run_manifest": {
            "source_version": version,
            "source_commit": commit,
            "run_id": version,
            "kernel_check_requested": version == "3.16.0a0",
        },
        "plans": plans,
    }


class VersionMigrationTests(unittest.TestCase):
    def test_classifies_reuse_drift_and_kernel_result(self) -> None:
        baseline = _report(
            "3.15.0b4",
            "a" * 40,
            [
                {
                    "opcode": "SAME",
                    "template_id": "t1",
                    "nsir_fingerprint": "n1",
                    "proof_status": "proved",
                },
                {
                    "opcode": "DRIFT",
                    "template_id": "t2",
                    "nsir_fingerprint": "n2",
                    "proof_status": "proved",
                },
                {
                    "opcode": "OLD",
                    "template_id": "t3",
                    "nsir_fingerprint": "n3",
                    "proof_status": "proved",
                },
            ],
        )
        candidate = _report(
            "3.16.0a0",
            "b" * 40,
            [
                {
                    "opcode": "SAME",
                    "template_id": "t1",
                    "nsir_fingerprint": "n1",
                    "extraction_status": "ok",
                    "match_status": "unique",
                    "proof_status": "proved",
                    "diagnostics": [],
                },
                {
                    "opcode": "DRIFT",
                    "template_id": None,
                    "nsir_fingerprint": "changed",
                    "extraction_status": "ok",
                    "match_status": "unsupported-pattern",
                    "proof_status": "not-run",
                    "diagnostics": ["t2: frame action changed"],
                },
                {
                    "opcode": "NEW",
                    "template_id": "t4",
                    "nsir_fingerprint": "n4",
                    "extraction_status": "ok",
                    "match_status": "unique",
                    "proof_status": "proved",
                    "diagnostics": [],
                },
            ],
        )

        report = build_version_migration_report(baseline, candidate)
        validate_version_migration_report(report)

        self.assertEqual(report["summary"]["common"], 2)
        self.assertEqual(report["summary"]["added"], 1)
        self.assertEqual(report["summary"]["removed"], 1)
        self.assertEqual(report["summary"]["same_template"], 1)
        self.assertEqual(report["summary"]["kernel_proved"], 1)
        by_opcode = {item["opcode"]: item for item in report["rules"]}
        self.assertEqual(by_opcode["SAME"]["classification"], "automatically-reproved")
        self.assertEqual(by_opcode["DRIFT"]["classification"], "template-update-required")
        self.assertEqual(by_opcode["DRIFT"]["diagnostics"], ["t2: frame action changed"])

    def test_identity_detects_tampering(self) -> None:
        plan = {
            "opcode": "X",
            "template_id": "t",
            "nsir_fingerprint": "n",
            "proof_status": "proved",
            "extraction_status": "ok",
            "match_status": "unique",
            "diagnostics": [],
        }
        report = build_version_migration_report(
            _report("3.15", "a" * 40, [plan]),
            _report("3.16", "b" * 40, [plan]),
        )
        tampered = copy.deepcopy(report)
        tampered["summary"]["kernel_proved"] = 0
        with self.assertRaises(VersionMigrationError):
            validate_version_migration_report(tampered)


if __name__ == "__main__":
    unittest.main()
