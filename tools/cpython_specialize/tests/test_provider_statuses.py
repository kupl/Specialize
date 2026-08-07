from __future__ import annotations

import unittest

from tools.cpython_specialize.templates.providers import (
    EvidenceProviderStatus,
    PROVIDER_STATUS_SCHEMA_VERSION,
    provider_status_errors,
)


class EvidenceProviderStatusTests(unittest.TestCase):
    def test_passed_and_failed_statuses_are_canonical(self) -> None:
        passed = EvidenceProviderStatus.passed(
            "binary-evidence", ("BINARY_OP", "BINARY_OP")
        )
        failed = EvidenceProviderStatus.failed(
            "control-flow", ("RESUME", "JUMP_BACKWARD"), ValueError("drift")
        )
        self.assertEqual(passed.consumer_families, ("BINARY_OP",))
        self.assertEqual(passed.consumer_capabilities, ("family-wide",))
        self.assertEqual(
            failed.consumer_families, ("JUMP_BACKWARD", "RESUME")
        )
        self.assertEqual(failed.exception_type, "ValueError")
        self.assertEqual(failed.diagnostic, "drift")
        self.assertEqual(
            provider_status_errors((passed, failed)),
            (),
        )

    def test_ledger_rejects_duplicate_or_unsorted_provider_ids(self) -> None:
        second = EvidenceProviderStatus.passed("z-provider", ("SEND",))
        first = EvidenceProviderStatus.passed("a-provider", ("BINARY_OP",))
        errors = provider_status_errors((second, first, first))
        self.assertIn(
            "provider ledger contains duplicate provider identities", errors
        )
        self.assertIn("provider ledger is not sorted by provider identity", errors)

    def test_passed_status_cannot_carry_failure_diagnostic(self) -> None:
        malformed = EvidenceProviderStatus(
            schema_version=PROVIDER_STATUS_SCHEMA_VERSION,
            provider_id="bad-provider",
            consumer_families=("BINARY_OP",),
            consumer_capabilities=("family-wide",),
            status="passed",
            diagnostic="hidden failure",
            exception_type="ValueError",
        )
        self.assertIn(
            "provider bad-provider: passed status carries a failure",
            provider_status_errors((malformed,)),
        )

    def test_capability_consumers_are_canonical_and_required(self) -> None:
        scoped = EvidenceProviderStatus.failed(
            "load-attr-method-construction",
            ("LOAD_ATTR",),
            ValueError("drift"),
            consumer_capabilities=(
                "load-attr-method",
                "load-attr-method",
            ),
        )
        self.assertEqual(
            scoped.consumer_capabilities,
            ("load-attr-method",),
        )
        malformed = EvidenceProviderStatus(
            schema_version=PROVIDER_STATUS_SCHEMA_VERSION,
            provider_id="missing-capability",
            consumer_families=("LOAD_ATTR",),
            consumer_capabilities=(),
            status="failed",
            diagnostic="drift",
            exception_type="ValueError",
        )
        self.assertIn(
            "provider missing-capability: has no evidence capabilities",
            provider_status_errors((malformed,)),
        )


if __name__ == "__main__":
    unittest.main()
