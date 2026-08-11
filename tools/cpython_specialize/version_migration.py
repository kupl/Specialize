"""Compare specialization-proof coverage across CPython source versions."""

from __future__ import annotations

from collections import Counter
from hashlib import sha256
import json
from typing import Any


MIGRATION_REPORT_SCHEMA_VERSION = 1


class VersionMigrationError(ValueError):
    """Raised when proof reports cannot be compared safely."""


def _canonical_json(value: object) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"))


def _identity(value: dict[str, Any]) -> str:
    payload = dict(value)
    payload.pop("migration_id", None)
    return sha256(_canonical_json(payload).encode()).hexdigest()


def _plans(report: dict[str, Any], *, label: str) -> dict[str, dict[str, Any]]:
    raw = report.get("plans")
    if not isinstance(raw, list):
        raise VersionMigrationError(f"{label} report has no plans")
    indexed: dict[str, dict[str, Any]] = {}
    for plan in raw:
        if not isinstance(plan, dict) or not isinstance(plan.get("opcode"), str):
            raise VersionMigrationError(f"{label} report has a malformed plan")
        opcode = plan["opcode"]
        if opcode in indexed:
            raise VersionMigrationError(f"{label} report repeats opcode {opcode}")
        indexed[opcode] = plan
    if report.get("total") != len(indexed):
        raise VersionMigrationError(f"{label} report total does not match plans")
    return indexed


def _source_identity(report: dict[str, Any], *, label: str) -> dict[str, Any]:
    manifest = report.get("run_manifest")
    if not isinstance(manifest, dict):
        raise VersionMigrationError(f"{label} report has no run manifest")
    version = manifest.get("source_version")
    commit = manifest.get("source_commit")
    if not isinstance(version, str) or not isinstance(commit, str):
        raise VersionMigrationError(f"{label} report has no source identity")
    return {
        "version": version,
        "commit": commit,
        "run_id": manifest.get("run_id"),
        "kernel_check_requested": manifest.get("kernel_check_requested") is True,
    }


def _relevant_diagnostics(
    baseline: dict[str, Any], candidate: dict[str, Any]
) -> list[str]:
    template_id = baseline.get("template_id")
    diagnostics = candidate.get("diagnostics")
    if not isinstance(diagnostics, list):
        return []
    text = [item for item in diagnostics if isinstance(item, str)]
    if isinstance(template_id, str):
        relevant = [item for item in text if item.startswith(f"{template_id}:")]
        if relevant:
            return relevant
    return text[-3:]


def _classification(
    baseline: dict[str, Any], candidate: dict[str, Any]
) -> str:
    if candidate.get("extraction_status") != "ok":
        return "candidate-extraction-failed"
    if candidate.get("match_status") != "unique":
        return "template-update-required"
    if candidate.get("template_id") != baseline.get("template_id"):
        return "template-changed"
    proof_status = candidate.get("proof_status")
    if proof_status == "proved":
        return "automatically-reproved"
    if proof_status == "verification-failure-region":
        return "automatic-counterexample"
    if proof_status == "open-obligation":
        return "template-reused-kernel-pending"
    return "kernel-not-proved"


def build_version_migration_report(
    baseline_report: dict[str, Any], candidate_report: dict[str, Any]
) -> dict[str, Any]:
    """Build a proof/source migration audit from two template reports."""

    baseline = _plans(baseline_report, label="baseline")
    candidate = _plans(candidate_report, label="candidate")
    baseline_source = _source_identity(baseline_report, label="baseline")
    candidate_source = _source_identity(candidate_report, label="candidate")

    baseline_names = set(baseline)
    candidate_names = set(candidate)
    common_names = sorted(baseline_names & candidate_names)
    rules: list[dict[str, Any]] = []
    for opcode in common_names:
        old = baseline[opcode]
        new = candidate[opcode]
        same_template = (
            isinstance(old.get("template_id"), str)
            and new.get("template_id") == old.get("template_id")
        )
        same_nsir = (
            isinstance(old.get("nsir_fingerprint"), str)
            and new.get("nsir_fingerprint") == old.get("nsir_fingerprint")
        )
        rules.append(
            {
                "opcode": opcode,
                "classification": _classification(old, new),
                "baseline_template_id": old.get("template_id"),
                "candidate_template_id": new.get("template_id"),
                "same_template": same_template,
                "same_nsir_fingerprint": same_nsir,
                "baseline_proof_status": old.get("proof_status"),
                "candidate_extraction_status": new.get("extraction_status"),
                "candidate_match_status": new.get("match_status"),
                "candidate_proof_status": new.get("proof_status"),
                "diagnostics": _relevant_diagnostics(old, new),
            }
        )

    classifications = Counter(rule["classification"] for rule in rules)
    same_template_count = sum(rule["same_template"] for rule in rules)
    same_nsir_count = sum(rule["same_nsir_fingerprint"] for rule in rules)
    kernel_proved_count = sum(
        rule["candidate_proof_status"] == "proved" for rule in rules
    )
    denominator = len(candidate)
    report: dict[str, Any] = {
        "schema_version": MIGRATION_REPORT_SCHEMA_VERSION,
        "migration_id": "",
        "inputs": {
            "baseline_report_sha256": sha256(
                _canonical_json(baseline_report).encode()
            ).hexdigest(),
            "candidate_report_sha256": sha256(
                _canonical_json(candidate_report).encode()
            ).hexdigest(),
        },
        "baseline": baseline_source,
        "candidate": candidate_source,
        "summary": {
            "baseline_total": len(baseline),
            "candidate_total": denominator,
            "common": len(common_names),
            "added": len(candidate_names - baseline_names),
            "removed": len(baseline_names - candidate_names),
            "same_template": same_template_count,
            "same_nsir_fingerprint": same_nsir_count,
            "kernel_proved": kernel_proved_count,
            "template_reuse_rate": (
                same_template_count / denominator if denominator else 0.0
            ),
            "unchanged_nsir_rate": same_nsir_count / denominator if denominator else 0.0,
            "automatic_proof_rate": (
                kernel_proved_count / denominator if denominator else 0.0
            ),
            "classifications": dict(sorted(classifications.items())),
        },
        "added_opcodes": sorted(candidate_names - baseline_names),
        "removed_opcodes": sorted(baseline_names - candidate_names),
        "rules": rules,
        "interpretation": {
            "same_nsir_fingerprint": (
                "The normalized source obligation is unchanged; source hashes and "
                "the generated proof instance are still refreshed."
            ),
            "same_template": (
                "The reusable theorem family matched the candidate source. This is "
                "not a proof until the candidate-generated Rocq artifact passes the kernel."
            ),
            "template_update_required": (
                "The source was extracted, but changed actions, control effects, or "
                "construction evidence no longer satisfy the old matcher."
            ),
        },
    }
    report["migration_id"] = _identity(report)
    return report


def validate_version_migration_report(report: dict[str, Any]) -> None:
    if report.get("schema_version") != MIGRATION_REPORT_SCHEMA_VERSION:
        raise VersionMigrationError("unsupported migration-report schema")
    migration_id = report.get("migration_id")
    if not isinstance(migration_id, str) or migration_id != _identity(report):
        raise VersionMigrationError("migration-report identity mismatch")
    inputs = report.get("inputs")
    if not isinstance(inputs, dict) or any(
        not isinstance(inputs.get(key), str) or len(str(inputs.get(key))) != 64
        for key in ("baseline_report_sha256", "candidate_report_sha256")
    ):
        raise VersionMigrationError("migration input binding is malformed")
    summary = report.get("summary")
    rules = report.get("rules")
    if not isinstance(summary, dict) or not isinstance(rules, list):
        raise VersionMigrationError("migration report is malformed")
    if summary.get("common") != len(rules):
        raise VersionMigrationError("migration common count does not match rules")
