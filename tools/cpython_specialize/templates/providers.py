from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable


PROVIDER_STATUS_SCHEMA_VERSION = 2
PROVIDER_STATUSES = frozenset({"passed", "failed"})
FAMILY_WIDE_CAPABILITY = "family-wide"


@dataclass(frozen=True)
class EvidenceProviderStatus:
    schema_version: int
    provider_id: str
    consumer_families: tuple[str, ...]
    consumer_capabilities: tuple[str, ...]
    status: str
    diagnostic: str | None = None
    exception_type: str | None = None

    @classmethod
    def passed(
        cls,
        provider_id: str,
        consumer_families: Iterable[str],
        consumer_capabilities: Iterable[str] = (FAMILY_WIDE_CAPABILITY,),
    ) -> "EvidenceProviderStatus":
        return cls(
            schema_version=PROVIDER_STATUS_SCHEMA_VERSION,
            provider_id=provider_id,
            consumer_families=tuple(sorted(set(consumer_families))),
            consumer_capabilities=tuple(
                sorted(set(consumer_capabilities))
            ),
            status="passed",
        )

    @classmethod
    def failed(
        cls,
        provider_id: str,
        consumer_families: Iterable[str],
        error: BaseException,
        consumer_capabilities: Iterable[str] = (FAMILY_WIDE_CAPABILITY,),
    ) -> "EvidenceProviderStatus":
        return cls(
            schema_version=PROVIDER_STATUS_SCHEMA_VERSION,
            provider_id=provider_id,
            consumer_families=tuple(sorted(set(consumer_families))),
            consumer_capabilities=tuple(
                sorted(set(consumer_capabilities))
            ),
            status="failed",
            diagnostic=str(error),
            exception_type=type(error).__name__,
        )

    def to_dict(self) -> dict[str, object]:
        return {
            "schema_version": self.schema_version,
            "provider_id": self.provider_id,
            "consumer_families": list(self.consumer_families),
            "consumer_capabilities": list(self.consumer_capabilities),
            "status": self.status,
            "diagnostic": self.diagnostic,
            "exception_type": self.exception_type,
        }


def provider_status_errors(
    statuses: Iterable[EvidenceProviderStatus],
) -> tuple[str, ...]:
    statuses = tuple(statuses)
    errors: list[str] = []
    identities = [status.provider_id for status in statuses]
    if len(set(identities)) != len(identities):
        errors.append("provider ledger contains duplicate provider identities")
    if identities != sorted(identities):
        errors.append("provider ledger is not sorted by provider identity")
    for item in statuses:
        prefix = f"provider {item.provider_id}:"
        if item.schema_version != PROVIDER_STATUS_SCHEMA_VERSION:
            errors.append(f"{prefix} unsupported status schema")
        if not item.provider_id:
            errors.append("provider identity must not be empty")
        if not item.consumer_families:
            errors.append(f"{prefix} has no structural consumers")
        if item.consumer_families != tuple(sorted(set(item.consumer_families))):
            errors.append(f"{prefix} consumers are not unique and sorted")
        if not item.consumer_capabilities:
            errors.append(f"{prefix} has no evidence capabilities")
        if item.consumer_capabilities != tuple(
            sorted(set(item.consumer_capabilities))
        ):
            errors.append(
                f"{prefix} capabilities are not unique and sorted"
            )
        if item.status not in PROVIDER_STATUSES:
            errors.append(f"{prefix} unknown status {item.status!r}")
        if item.status == "passed":
            if item.diagnostic is not None or item.exception_type is not None:
                errors.append(f"{prefix} passed status carries a failure")
        elif not item.diagnostic or not item.exception_type:
            errors.append(f"{prefix} failed status omits its diagnostic")
    return tuple(errors)
