from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from .cache_construction import CacheConstructionError
from .installations import InstallationReport, build_installation_report


INSTALLATION_CERTIFICATE_SCHEMA_VERSION = 1


@dataclass(frozen=True)
class CompareSelectorCertificate:
    target: str
    source_file: str
    install_call_line: int
    assignment_line: int
    function: str
    source_condition: str
    branch_taken: bool
    normalized_invariant: str
    accepted_selectors: tuple[str, ...]


@dataclass(frozen=True)
class InstallationCertificateReport:
    schema_version: int
    cpython_version: str
    commit: str
    compare_selector: CompareSelectorCertificate

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _compare_selector_certificate(
    report: InstallationReport,
) -> CompareSelectorCertificate:
    sites = tuple(
        site
        for site in report.sites
        if site.function == "_Py_Specialize_CompareOp"
        and "COMPARE_OP_STR" in site.target_candidates
    )
    if len(sites) != 1:
        raise CacheConstructionError(
            "expected exactly one COMPARE_OP_STR installation site"
        )
    site = sites[0]
    origins = tuple(
        provenance
        for provenance in site.target_provenance
        if provenance.target == "COMPARE_OP_STR"
    )
    if len(origins) != 1:
        raise CacheConstructionError(
            "expected exactly one COMPARE_OP_STR assignment origin"
        )
    origin = origins[0]
    selector_facts = tuple(
        fact
        for fact in origin.branch_facts
        if "cmp" in fact.condition and ("Py_EQ" in fact.condition or "Py_NE" in fact.condition)
    )
    expected_condition = "cmp != Py_EQ && cmp != Py_NE"
    if len(selector_facts) != 1:
        raise CacheConstructionError(
            "COMPARE_OP_STR selector branch is missing or ambiguous"
        )
    selector_fact = selector_facts[0]
    if selector_fact.condition != expected_condition or selector_fact.branch_taken:
        raise CacheConstructionError(
            "COMPARE_OP_STR selector branch no longer proves equality/inequality"
        )
    return CompareSelectorCertificate(
        target="COMPARE_OP_STR",
        source_file=site.source_file,
        install_call_line=site.source_line,
        assignment_line=origin.origin_line,
        function=site.function,
        source_condition=selector_fact.condition,
        branch_taken=selector_fact.branch_taken,
        normalized_invariant="comparison-is-eq-or-ne",
        accepted_selectors=("Py_EQ", "Py_NE"),
    )


def build_installation_certificate_report(
    cpython_root: Path,
) -> InstallationCertificateReport:
    installations = build_installation_report(cpython_root)
    return InstallationCertificateReport(
        schema_version=INSTALLATION_CERTIFICATE_SCHEMA_VERSION,
        cpython_version=installations.cpython_version,
        commit=installations.commit,
        compare_selector=_compare_selector_certificate(installations),
    )
