from __future__ import annotations

from copy import deepcopy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from ci.cpython_fresh_pipeline import (
    EXPECTED_SUMMARY,
    REPAIRED_EXPECTED_SUMMARY,
    FreshPipelineError,
    _clear_content_addressed_artifacts,
    _restore_generated_files,
    _snapshot_generated_files,
    validate_fresh_report,
    validate_compact_long_c_verification_inventory,
    validate_repaired_guard_audit,
    validate_structural_proof_inventory,
)


class FreshPipelineTests(unittest.TestCase):
    _BOUNDARY = (
        "trusted:medium_value+medium_from_stwodigits/"
        "object-representation-allocation-and-null-exit"
    )

    def _receipt(
        self,
        helper: str,
        operation: str,
        operator: str,
    ) -> dict[str, object]:
        payload: dict[str, object] = {
            "schema_version": 2,
            "helper": helper,
            "operation": operation,
            "c_operator": operator,
            "source_file": "Objects/longobject.c",
            "source_start_line": 100,
            "source_end_line": 104,
            "source_body_sha256": "1" * 64,
            "representation_file": "Include/cpython/longintrepr.h",
            "representation_sha256": "2" * 64,
            "configuration_file": "pyconfig.h.in",
            "pyconfig_sha256": "3" * 64,
            "pyport_sha256": "4" * 64,
            "digit_bits": 30,
            "stwodigits_c_type": "int64_t",
            "c_syntax_checker": "clang fixture",
            "c_syntax_check_status": "passed",
            "rocq_source": (
                "sequential/cpython_common/CompactLongCArithmetic.v"
            ),
            "rocq_source_sha256": "5" * 64,
            "rocq_arithmetic_theorem": (
                f"CompactLongCArithmetic."
                f"{operation}_denotes_mathematical_operation"
            ),
            "rocq_no_overflow_theorem": (
                f"CompactLongCArithmetic.{operation}_fits_stwodigits"
            ),
            "remaining_trusted_boundary": self._BOUNDARY,
            "verification_mode": "complete-compact-arithmetic-fragment",
            "verified_domain": "exact-compact-int",
            "source_dependencies": [],
            "frontier_contracts": ["medium_value", "medium_from_stwodigits"],
        }
        receipt_id = hashlib.sha256(
            json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest()
        return {"receipt_id": receipt_id, **payload}

    def _report(self) -> dict[str, object]:
        plans = [
            {
                "opcode": f"RULE_{index}",
                "template_id": "structural.example.v1",
                "claim_kind": "refinement",
            }
            for index in range(91)
        ]
        compact = (
            ("BINARY_OP_ADD_INT", "add", "_PyCompactLong_Add", "+"),
            (
                "BINARY_OP_MULTIPLY_INT",
                "multiply",
                "_PyCompactLong_Multiply",
                "*",
            ),
            (
                "BINARY_OP_SUBTRACT_INT",
                "subtract",
                "_PyCompactLong_Subtract",
                "-",
            ),
        )
        receipts = []
        for index, (opcode, operation, helper, operator) in enumerate(compact):
            receipt = self._receipt(helper, operation, operator)
            receipts.append(receipt)
            plans[index]["opcode"] = opcode
            plans[index]["contracts"] = [
                {
                    "contract_id": (
                        "cpython.integer-helper-source-boundary."
                        f"{operation}.v1"
                    ),
                    "source_contract": self._BOUNDARY,
                    "semantic_boundary": (
                        "integer-helper-complete-compact-arithmetic-fragment"
                    ),
                    "provenance": f"receipt {receipt['receipt_id']}",
                }
            ]
        verification = {
            "schema_version": 2,
            "status": "passed",
            "receipts": receipts,
            "verified_helper_count": 3,
            "requested_helpers": sorted(item[2] for item in compact),
            "remaining_trusted_boundaries": [self._BOUNDARY],
        }
        verification_hash = hashlib.sha256(
            json.dumps(
                verification, sort_keys=True, separators=(",", ":")
            ).encode()
        ).hexdigest()
        return {
            "schema_version": 12,
            "run_manifest": {
                "source_version": "3.15.0b4",
                "source_commit": "pinned",
            },
            "template_soundness": {
                "entries": [
                    {
                        "template_id": "structural.example.v1",
                        "soundness_kind": "structural-parameterized",
                        "validation_status": "valid",
                    }
                ]
            },
            "evidence_providers": [
                {
                    "provider_id": "integer-helper-c-verification",
                    "status": "passed",
                }
            ],
            "c_helper_verification": verification,
            "tcb_inventory": {
                "components": [
                    {
                        "component_id": (
                            "integer-helper-c-translation-validator"
                        ),
                        "category": "source-translation-validator",
                        "content_sha256": verification_hash,
                    }
                ],
            },
            "plans": plans,
            **deepcopy(EXPECTED_SUMMARY),
        }

    def test_expected_fresh_summary_is_accepted(self) -> None:
        summary = validate_fresh_report(
            self._report(),
            expected_version="3.15.0b4",
            expected_commit="pinned",
        )
        self.assertEqual(summary, EXPECTED_SUMMARY)

    def test_unsupported_rule_fails_closed(self) -> None:
        report = self._report()
        report["match_status"] = {"unique": 90, "unsupported-pattern": 1}
        with self.assertRaisesRegex(FreshPipelineError, "match_status"):
            validate_fresh_report(
                report,
                expected_version="3.15.0b4",
                expected_commit="pinned",
            )

    def test_repaired_summary_requires_all_proofs(self) -> None:
        report = self._report()
        report["proof_status"] = {"proved": 91}
        summary = validate_fresh_report(
            report,
            expected_version="3.15.0b4",
            expected_commit="pinned",
            expected_summary=REPAIRED_EXPECTED_SUMMARY,
        )
        self.assertEqual(summary, REPAIRED_EXPECTED_SUMMARY)

    def test_missing_compact_long_receipt_fails_closed(self) -> None:
        report = self._report()
        report["c_helper_verification"]["receipts"].pop()
        with self.assertRaisesRegex(FreshPipelineError, "incomplete"):
            validate_compact_long_c_verification_inventory(report)

    def test_tampered_compact_long_receipt_fails_closed(self) -> None:
        report = self._report()
        report["c_helper_verification"]["receipts"][0][
            "source_body_sha256"
        ] = "0" * 64
        with self.assertRaisesRegex(FreshPipelineError, "invalid"):
            validate_compact_long_c_verification_inventory(report)

    def test_legacy_compact_helper_trust_fails_closed(self) -> None:
        report = self._report()
        report["plans"][0]["contracts"][0][
            "source_contract"
        ] = "trusted:_PyCompactLong_Add"
        with self.assertRaisesRegex(FreshPipelineError, "legacy monolithic"):
            validate_compact_long_c_verification_inventory(report)

    def test_repaired_summary_rejects_failure_regions(self) -> None:
        with self.assertRaisesRegex(FreshPipelineError, "proof_status"):
            validate_fresh_report(
                self._report(),
                expected_version="3.15.0b4",
                expected_commit="pinned",
                expected_summary=REPAIRED_EXPECTED_SUMMARY,
            )

    def test_generic_obligation_lifting_fails_structural_gate(self) -> None:
        report = self._report()
        report["template_soundness"]["entries"][0][
            "soundness_kind"
        ] = "generic-obligation-lifting"
        with self.assertRaisesRegex(
            FreshPipelineError, "expected structural-parameterized"
        ):
            validate_structural_proof_inventory(report)

    def test_baseline_refutation_is_explicitly_classified(self) -> None:
        report = self._report()
        report["plans"][0].update(
            {
                "opcode": "CALL_EX_PY",
                "template_id": "refutation.example.v1",
                "claim_kind": "refinement-refutation",
            }
        )
        report["template_soundness"]["entries"].append(
            {
                "template_id": "refutation.example.v1",
                "soundness_kind": "generated-refutation",
                "validation_status": "valid",
            }
        )
        counts = validate_structural_proof_inventory(report)
        self.assertEqual(counts["structural-parameterized"], 90)
        self.assertEqual(counts["generated-refutation"], 1)

    def test_missing_failure_witness_fails_closed(self) -> None:
        report = self._report()
        report["proof_status"] = {"proved": 89, "not-run": 2}
        with self.assertRaisesRegex(FreshPipelineError, "proof_status"):
            validate_fresh_report(
                report,
                expected_version="3.15.0b4",
                expected_commit="pinned",
            )

    def test_repaired_guard_audit_requires_exhaustive_kernel_conclusions(
        self,
    ) -> None:
        mutations = [
            {"profile_conditional": index < 14}
            for index in range(282)
        ]
        audit = {
            "kernel_check_requested": True,
            "original_guard_status": {
                "guard-sufficient": 89,
                "guard-unavailable": 2,
            },
            "mutation_count": 282,
            "mutation_status": {
                "guard-necessary": 250,
                "safe-relaxation": 20,
                "guard-equivalent": 12,
            },
            "open_obligation_reasons": {},
            "guard_strengthening_candidate_count": 0,
            "guard_repair_mutation_count": 0,
            "mutations": mutations,
        }
        summary = validate_repaired_guard_audit(audit)
        self.assertEqual(summary["mutation_count"], 282)
        self.assertEqual(summary["profile_conditional_count"], 14)

        audit["mutation_status"] = {
            "guard-necessary": 281,
            "open-obligation": 1,
        }
        audit["open_obligation_reasons"] = {"solver-gap": 1}
        with self.assertRaisesRegex(
            FreshPipelineError, "nonconclusive mutations"
        ):
            validate_repaired_guard_audit(audit)

    def test_generated_snapshot_restores_overwrites_and_removes_new_cache(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            project_root = Path(temporary)
            generated = project_root / "sequential" / "family" / "generated"
            generated.mkdir(parents=True)
            existing = generated / "Rule__artifact_0123456789abcdef0123.v"
            existing.write_text("original\n")
            before = _snapshot_generated_files(project_root)

            existing.write_text("overwritten\n")
            created = generated / "New__artifact_abcdef0123456789abcd.vo"
            created.write_bytes(b"cache")
            unrelated = generated / "notes.txt"
            unrelated.write_text("keep\n")

            _restore_generated_files(project_root, before)

            self.assertEqual(existing.read_text(), "original\n")
            self.assertFalse(created.exists())
            self.assertEqual(unrelated.read_text(), "keep\n")

    def test_generated_snapshot_restores_rocq_build_metadata(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            project_root = Path(temporary)
            (project_root / "sequential").mkdir()
            dependency_file = project_root / ".Makefile.coq.d"
            dependency_file.write_text("original dependencies\n")
            before = _snapshot_generated_files(project_root)

            dependency_file.write_text("fresh-run dependencies\n")
            generated_project = project_root / "_CoqProject"
            generated_project.write_text("temporary project\n")

            _restore_generated_files(project_root, before)

            self.assertEqual(
                dependency_file.read_text(), "original dependencies\n"
            )
            self.assertFalse(generated_project.exists())

    def test_fresh_cache_clear_removes_only_content_addressed_artifacts(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            project_root = Path(temporary)
            generated = project_root / "sequential" / "family" / "generated"
            generated.mkdir(parents=True)
            source = generated / "Rule__artifact_0123456789abcdef0123.v"
            cache = generated / "Rule__artifact_0123456789abcdef0123.vo"
            canonical = generated / "Canonical.v"
            source.write_text("generated\n")
            cache.write_bytes(b"cache")
            canonical.write_text("keep\n")

            _clear_content_addressed_artifacts(project_root)

            self.assertFalse(source.exists())
            self.assertFalse(cache.exists())
            self.assertEqual(canonical.read_text(), "keep\n")


if __name__ == "__main__":
    unittest.main()
