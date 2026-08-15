"""Common counterexample-guided search over a finite :mod:`guard_ir` lattice.

The search engine is intentionally unaware of CPython opcode and family
identities.  Its oracle may be backed by any family-specific Rocq model, but
the search, counterexample propagation, and maximal-safe frontier are shared.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import hashlib
import json
from typing import Callable, Mapping

from .guard_ir import GuardLattice, GuardRelaxation


GUARD_CEGIS_SCHEMA_VERSION = 1


class OracleVerdict(str, Enum):
    SAFE = "safe"
    REFUTED = "refuted"
    EQUIVALENT = "equivalent"
    OPEN = "open"


@dataclass(frozen=True)
class GuardOracleResult:
    verdict: OracleVerdict
    evidence_id: str | None = None
    witness_id: str | None = None
    payload: Mapping[str, object] | None = None


@dataclass(frozen=True)
class GuardCEGISStep:
    ordinal: int
    candidate_id: str
    action: str
    verdict: OracleVerdict
    evidence_id: str | None
    witness_id: str | None
    inferred_from_candidate_id: str | None = None

    def to_dict(self) -> dict[str, object]:
        return {
            "ordinal": self.ordinal,
            "candidate_id": self.candidate_id,
            "action": self.action,
            "verdict": self.verdict.value,
            "evidence_id": self.evidence_id,
            "witness_id": self.witness_id,
            "inferred_from_candidate_id": self.inferred_from_candidate_id,
        }


@dataclass(frozen=True)
class GuardCEGISResult:
    status: str
    steps: tuple[GuardCEGISStep, ...]
    maximal_safe_candidate_ids: tuple[str, ...]
    refuted_candidate_ids: tuple[str, ...]
    equivalent_candidate_ids: tuple[str, ...]
    open_candidate_ids: tuple[str, ...]
    candidate_results: Mapping[str, GuardOracleResult]
    complete_for_finite_lattice: bool

    @property
    def search_id(self) -> str:
        payload = {
            "schema_version": GUARD_CEGIS_SCHEMA_VERSION,
            "status": self.status,
            "steps": [step.to_dict() for step in self.steps],
            "maximal_safe_candidate_ids": self.maximal_safe_candidate_ids,
            "refuted_candidate_ids": self.refuted_candidate_ids,
            "equivalent_candidate_ids": self.equivalent_candidate_ids,
            "open_candidate_ids": self.open_candidate_ids,
            "complete_for_finite_lattice": self.complete_for_finite_lattice,
        }
        return hashlib.sha256(
            json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest()

    def to_dict(self) -> dict[str, object]:
        return {
            "schema_version": GUARD_CEGIS_SCHEMA_VERSION,
            "search_id": self.search_id,
            "status": self.status,
            "steps": [step.to_dict() for step in self.steps],
            "maximal_safe_candidate_ids": list(
                self.maximal_safe_candidate_ids
            ),
            "refuted_candidate_ids": list(self.refuted_candidate_ids),
            "equivalent_candidate_ids": list(
                self.equivalent_candidate_ids
            ),
            "open_candidate_ids": list(self.open_candidate_ids),
            "complete_for_finite_lattice": self.complete_for_finite_lattice,
        }


GuardOracle = Callable[[GuardRelaxation], GuardOracleResult]


def _candidate_id(candidate: GuardRelaxation) -> str:
    return candidate.semantic_sha256


def _narrow_first(lattice: GuardLattice) -> tuple[GuardRelaxation, ...]:
    """Topologically prefer candidates nearest the original guard.

    A refutation of a narrow candidate supplies a witness for every broader
    admission predicate, allowing the CEGIS loop to eliminate that upper cone.
    Stable semantic hashes break ties between incomparable candidates.
    """

    candidates = lattice.relaxations
    broader_counts = {
        _candidate_id(candidate): sum(
            lattice.broader_than(other, candidate)
            for other in candidates
            if other is not candidate
        )
        for candidate in candidates
    }
    return tuple(
        sorted(
            candidates,
            key=lambda item: (
                -broader_counts[_candidate_id(item)],
                _candidate_id(item),
            ),
        )
    )


def search_guard_lattice(
    lattice: GuardLattice,
    oracle: GuardOracle,
    *,
    require_direct_evidence: bool = False,
) -> GuardCEGISResult:
    """Search all maximal safe relaxations in ``lattice``.

    When a kernel-backed counterexample refutes candidate ``g``, every
    strictly broader candidate admits the same state.  Those candidates can
    therefore be eliminated without asking the family oracle again.  Set
    ``require_direct_evidence`` when a report needs a direct per-candidate
    artifact; the engine still records counterexample propagation but calls
    the oracle for every candidate.

    ``OPEN`` is never treated as unsafe and never prunes the lattice.
    Consequently ``complete_for_finite_lattice`` is false whenever an open
    candidate could dominate the returned safe frontier.
    """

    ordered = _narrow_first(lattice)
    by_id = {_candidate_id(candidate): candidate for candidate in ordered}
    results: dict[str, GuardOracleResult] = {}
    inferred_from: dict[str, str] = {}
    steps: list[GuardCEGISStep] = []

    for candidate in ordered:
        candidate_id = _candidate_id(candidate)
        source_id = inferred_from.get(candidate_id)
        if source_id is not None and not require_direct_evidence:
            source = results[source_id]
            inferred = GuardOracleResult(
                OracleVerdict.REFUTED,
                evidence_id=source.evidence_id,
                witness_id=source.witness_id,
                payload={
                    "inference": "counterexample-upward-closure",
                    "source_candidate_id": source_id,
                },
            )
            results[candidate_id] = inferred
            steps.append(
                GuardCEGISStep(
                    len(steps),
                    candidate_id,
                    "eliminate-by-counterexample",
                    inferred.verdict,
                    inferred.evidence_id,
                    inferred.witness_id,
                    source_id,
                )
            )
            continue

        result = oracle(candidate)
        results[candidate_id] = result
        steps.append(
            GuardCEGISStep(
                len(steps),
                candidate_id,
                "query-oracle",
                result.verdict,
                result.evidence_id,
                result.witness_id,
                source_id,
            )
        )
        if result.verdict is OracleVerdict.REFUTED and result.witness_id:
            for other_id, other in by_id.items():
                if other_id in results:
                    continue
                if lattice.broader_than(other, candidate):
                    inferred_from.setdefault(other_id, candidate_id)

    safe = tuple(
        by_id[candidate_id]
        for candidate_id, result in results.items()
        if result.verdict is OracleVerdict.SAFE
    )
    maximal_safe = tuple(
        _candidate_id(candidate) for candidate in lattice.maximal(safe)
    )
    refuted = tuple(
        sorted(
            candidate_id
            for candidate_id, result in results.items()
            if result.verdict is OracleVerdict.REFUTED
        )
    )
    equivalent = tuple(
        sorted(
            candidate_id
            for candidate_id, result in results.items()
            if result.verdict is OracleVerdict.EQUIVALENT
        )
    )
    opened = tuple(
        sorted(
            candidate_id
            for candidate_id, result in results.items()
            if result.verdict is OracleVerdict.OPEN
        )
    )
    # An open candidate matters only if it is not known narrower than a safe
    # candidate.  Such an open node might itself be safe and dominate the
    # reported frontier, so maximality is deliberately reported incomplete.
    complete = not any(
        not any(
            lattice.broader_than(safe_candidate, by_id[open_id])
            or safe_candidate.admission == by_id[open_id].admission
            for safe_candidate in safe
        )
        for open_id in opened
    )
    status = (
        "complete"
        if complete
        else "open-obligation"
        if opened
        else "no-safe-relaxation"
    )
    return GuardCEGISResult(
        status,
        tuple(steps),
        tuple(sorted(maximal_safe)),
        refuted,
        equivalent,
        opened,
        results,
        complete,
    )
