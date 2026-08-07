from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from .extractor import (
    ExtractionError,
    ExtractionSession,
    analyze_cpython,
    extract_from_session,
)
from .installations import InstallationReport, build_installation_report
from .legacy_rocq_codegen import CodegenError, generate_legacy_rocq, has_legacy_rocq_backend
from .verification_status import known_verification_failure_region


COVERAGE_SCHEMA_VERSION = 4


@dataclass(frozen=True)
class CoverageEntry:
    name: str
    opcode: int
    family: str
    source_line: int
    extraction_status: str
    extraction_error: str | None
    guard_count: int | None
    runtime_effect_count: int | None
    fast_action_kind: str | None
    fast_uop: str | None
    fast_helper: str | None
    semantic_operation: str | None
    required_contract: str | None
    rocq_backend_status: str
    rocq_backend_error: str | None
    verification_status: str
    verification_evidence: str | None
    verification_reason: str | None


@dataclass(frozen=True)
class CoverageReport:
    schema_version: int
    cpython_version: str
    commit: str
    source_file: str
    total_specializations: int
    extractable: int
    extraction_unsupported: int
    rocq_backends_validated: int
    rocq_backends_rejected: int
    proofs_refuted: int
    proofs_open: int
    entries: tuple[CoverageEntry, ...]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _entry(
    session: ExtractionSession, installations: InstallationReport, name: str
) -> CoverageEntry:
    instruction = session.analysis.instructions[name]
    family = instruction.family.name
    opcode = session.analysis.opmap[name]
    source_line = instruction.where.line
    try:
        rule = extract_from_session(session, name)
    except ExtractionError as error:
        return CoverageEntry(
            name=name,
            opcode=opcode,
            family=family,
            source_line=source_line,
            extraction_status="unsupported",
            extraction_error=str(error),
            guard_count=None,
            runtime_effect_count=None,
            fast_action_kind=None,
            fast_uop=None,
            fast_helper=None,
            semantic_operation=None,
            required_contract=None,
            rocq_backend_status=(
                "not-applicable" if not has_legacy_rocq_backend(name) else "unreachable"
            ),
            rocq_backend_error=None,
            verification_status="extraction-unsupported",
            verification_evidence=None,
            verification_reason=str(error),
        )

    failure_region = known_verification_failure_region(name)
    if not has_legacy_rocq_backend(name):
        backend_status = "none"
        backend_error = None
        if failure_region is None:
            verification_status = "open"
            verification_evidence = None
            verification_reason = None
        else:
            verification_status = "refuted"
            verification_evidence = failure_region.counterexample_theorem
            verification_reason = failure_region.reason
    else:
        try:
            generate_legacy_rocq(rule, installations)
        except CodegenError as error:
            backend_status = "rejected"
            backend_error = str(error)
            verification_status = "backend-rejected"
            verification_evidence = None
            verification_reason = str(error)
        else:
            backend_status = "validated"
            backend_error = None
            verification_status = "proved"
            verification_evidence = "source-linked Rocq backend"
            verification_reason = None

    return CoverageEntry(
        name=name,
        opcode=opcode,
        family=family,
        source_line=source_line,
        extraction_status="ok",
        extraction_error=None,
        guard_count=len(rule.guards),
        runtime_effect_count=len(rule.runtime_effects),
        fast_action_kind=rule.fast_action.kind,
        fast_uop=rule.fast_action.uop,
        fast_helper=rule.fast_action.helper,
        semantic_operation=rule.fast_action.semantic_operation,
        required_contract=rule.fast_action.trusted_contract,
        rocq_backend_status=backend_status,
        rocq_backend_error=backend_error,
        verification_status=verification_status,
        verification_evidence=verification_evidence,
        verification_reason=verification_reason,
    )


def build_coverage_report(cpython_root: Path) -> CoverageReport:
    session = analyze_cpython(cpython_root)
    installations = build_installation_report(cpython_root)
    entries = tuple(
        _entry(session, installations, name)
        for name in session.specialization_names()
    )
    return CoverageReport(
        schema_version=COVERAGE_SCHEMA_VERSION,
        cpython_version=session.cpython_version,
        commit=session.commit,
        source_file="Python/bytecodes.c",
        total_specializations=len(entries),
        extractable=sum(entry.extraction_status == "ok" for entry in entries),
        extraction_unsupported=sum(
            entry.extraction_status == "unsupported" for entry in entries
        ),
        rocq_backends_validated=sum(
            entry.rocq_backend_status == "validated" for entry in entries
        ),
        rocq_backends_rejected=sum(
            entry.rocq_backend_status == "rejected" for entry in entries
        ),
        proofs_refuted=sum(
            entry.verification_status == "refuted" for entry in entries
        ),
        proofs_open=sum(
            entry.verification_status == "open" for entry in entries
        ),
        entries=entries,
    )
