from __future__ import annotations

from dataclasses import dataclass

from ..extractor import ExtractionSession


DISCOVERY_SCHEMA_VERSION = 1


@dataclass(frozen=True)
class DiscoveryInventory:
    """Auditable accounting for the source-to-report discovery boundary."""

    schema_version: int
    status: str
    selection_mode: str
    source_version: str
    source_commit: str
    discovered: tuple[str, ...]
    selected: tuple[str, ...]
    reported: tuple[str, ...]
    diagnostic: str | None = None

    @property
    def missing_selected(self) -> tuple[str, ...]:
        reported = set(self.reported)
        return tuple(name for name in self.selected if name not in reported)

    @property
    def unexpected_reported(self) -> tuple[str, ...]:
        selected = set(self.selected)
        return tuple(name for name in self.reported if name not in selected)

    @property
    def duplicate_reported(self) -> tuple[str, ...]:
        seen: set[str] = set()
        duplicates: list[str] = []
        for name in self.reported:
            if name in seen and name not in duplicates:
                duplicates.append(name)
            seen.add(name)
        return tuple(duplicates)

    @property
    def selection_complete(self) -> bool:
        return (
            self.status == "ok"
            and not self.missing_selected
            and not self.unexpected_reported
            and not self.duplicate_reported
            and len(self.reported) == len(self.selected)
        )

    @property
    def source_complete(self) -> bool:
        return (
            self.selection_mode == "all-discovered"
            and self.selection_complete
            and self.selected == self.discovered
        )

    def to_dict(self) -> dict[str, object]:
        return {
            "schema_version": self.schema_version,
            "status": self.status,
            "selection_mode": self.selection_mode,
            "source_version": self.source_version,
            "source_commit": self.source_commit,
            "discovered_total": len(self.discovered),
            "selected_total": len(self.selected),
            "reported_total": len(self.reported),
            "selection_complete": self.selection_complete,
            "source_complete": self.source_complete,
            "discovered": list(self.discovered),
            "selected": list(self.selected),
            "reported": list(self.reported),
            "missing_selected": list(self.missing_selected),
            "unexpected_reported": list(self.unexpected_reported),
            "duplicate_reported": list(self.duplicate_reported),
            "diagnostic": self.diagnostic,
        }


def discovered_selection(
    session: ExtractionSession,
) -> tuple[str, ...]:
    """Return every specialization family member found by CPython's analyzer."""

    return session.specialization_names()


def inventory_for(
    session: ExtractionSession,
    *,
    selection_mode: str,
    selected: tuple[str, ...],
    reported: tuple[str, ...],
) -> DiscoveryInventory:
    return DiscoveryInventory(
        schema_version=DISCOVERY_SCHEMA_VERSION,
        status="ok",
        selection_mode=selection_mode,
        source_version=session.cpython_version,
        source_commit=session.commit,
        discovered=session.specialization_names(),
        selected=selected,
        reported=reported,
    )


def failed_inventory(
    *, selection_mode: str, selected: tuple[str, ...], diagnostic: str
) -> DiscoveryInventory:
    return DiscoveryInventory(
        schema_version=DISCOVERY_SCHEMA_VERSION,
        status="extraction-failure",
        selection_mode=selection_mode,
        source_version="",
        source_commit="",
        discovered=(),
        selected=selected,
        reported=selected,
        diagnostic=diagnostic,
    )
