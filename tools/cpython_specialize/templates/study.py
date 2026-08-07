"""Auditable research-evaluation tables for specialization proof runs."""

from __future__ import annotations

from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import subprocess
from typing import Mapping, Sequence

from .manifest import canonical_json, sha256_file, sha256_text
from .mutation_evaluation import (
    MutationEvaluationError,
    validate_mutation_evaluation,
)


AUDIT_ORACLE_SCHEMA_VERSION = 1
STUDY_REPORT_SCHEMA_VERSION = 2


class StudyError(RuntimeError):
    pass


def _object(value: object, label: str) -> dict[str, object]:
    if not isinstance(value, dict):
        raise StudyError(f"{label} must be a JSON object")
    return value


def _array(value: object, label: str) -> list[object]:
    if not isinstance(value, list):
        raise StudyError(f"{label} must be a JSON array")
    return value


def _identity(record: Mapping[str, object], key: str) -> str:
    payload = dict(record)
    payload.pop(key, None)
    return sha256_text(canonical_json(payload))


def _git_head(root: Path) -> str:
    try:
        completed = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=root,
            check=True,
            capture_output=True,
            text=True,
        )
    except (OSError, subprocess.SubprocessError) as error:
        raise StudyError(f"cannot identify audited CPython checkout: {error}") from error
    return completed.stdout.strip()


def source_span_sha256(
    cpython_root: Path, source_file: str, start_line: int, end_line: int
) -> str:
    if start_line <= 0 or end_line < start_line:
        raise StudyError(
            f"invalid source span {source_file}:{start_line}-{end_line}"
        )
    path = cpython_root / source_file
    if not path.is_file():
        raise StudyError(f"audited source file is missing: {source_file}")
    lines = path.read_bytes().splitlines(keepends=True)
    if end_line > len(lines):
        raise StudyError(
            f"audited source span exceeds {source_file}: {end_line}>{len(lines)}"
        )
    content = b"".join(lines[start_line - 1 : end_line])
    return hashlib.sha256(content).hexdigest()


def build_manual_audit(
    *,
    oracle: Mapping[str, object],
    report: Mapping[str, object],
    cpython_root: Path,
) -> dict[str, object]:
    if oracle.get("schema_version") != AUDIT_ORACLE_SCHEMA_VERSION:
        raise StudyError("unsupported manual-audit oracle schema")
    manifest = _object(report.get("run_manifest"), "report run_manifest")
    source_commit = _git_head(cpython_root)
    if manifest.get("source_commit") != source_commit:
        raise StudyError("audit checkout differs from held-out report commit")
    if oracle.get("source_commit") != source_commit:
        raise StudyError("manual-audit oracle differs from checkout commit")
    plans = {
        str(_object(value, "plan").get("opcode")): _object(value, "plan")
        for value in _array(report.get("plans"), "report plans")
    }
    results: list[dict[str, object]] = []
    seen: set[str] = set()
    for index, value in enumerate(_array(oracle.get("entries"), "audit entries")):
        entry = _object(value, f"audit entries[{index}]")
        opcode = entry.get("opcode")
        if not isinstance(opcode, str) or not opcode:
            raise StudyError(f"audit entries[{index}] lacks opcode")
        if opcode in seen:
            raise StudyError(f"manual audit contains duplicate opcode {opcode}")
        seen.add(opcode)
        plan = plans.get(opcode)
        if plan is None:
            raise StudyError(f"manual audit opcode is absent from report: {opcode}")
        source_file = entry.get("source_file")
        start_line = entry.get("start_line")
        end_line = entry.get("end_line")
        if not isinstance(source_file, str):
            raise StudyError(f"manual audit {opcode} lacks source_file")
        if not isinstance(start_line, int) or not isinstance(end_line, int):
            raise StudyError(f"manual audit {opcode} lacks an integer source span")
        actual_span_hash = source_span_sha256(
            cpython_root, source_file, start_line, end_line
        )
        if entry.get("source_span_sha256") != actual_span_hash:
            raise StudyError(f"manual audit source span drifted for {opcode}")
        verdict = entry.get("source_nsir_fidelity")
        if verdict not in {"passed", "failed"}:
            raise StudyError(f"manual audit {opcode} has no reviewed fidelity verdict")
        expected = _object(entry.get("expected_status"), f"{opcode} expected_status")
        observed = {
            key: plan.get(key)
            for key in (
                "extraction_status",
                "match_status",
                "proof_status",
                "trust_status",
            )
        }
        status_matches = all(observed.get(key) == value for key, value in expected.items())
        if plan.get("extraction_status") == "ok":
            source_line = plan.get("source_line")
            if not isinstance(source_line, int) or not (
                start_line <= source_line <= end_line
            ):
                raise StudyError(
                    f"manual audit span does not cover extracted rule line for {opcode}"
                )
        checks = _array(entry.get("fact_checks"), f"{opcode} fact_checks")
        if not checks:
            raise StudyError(f"manual audit {opcode} has no source/NSIR fact checks")
        for check_index, check_value in enumerate(checks):
            check = _object(check_value, f"{opcode} fact_checks[{check_index}]")
            for key in ("source_fact", "nsir_field", "verdict"):
                if not isinstance(check.get(key), str) or not check.get(key):
                    raise StudyError(f"manual audit {opcode} fact check lacks {key}")
            if check.get("verdict") not in {"passed", "failed"}:
                raise StudyError(f"manual audit {opcode} fact check is unreviewed")
        results.append(
            {
                "opcode": opcode,
                "source_file": source_file,
                "start_line": start_line,
                "end_line": end_line,
                "source_span_sha256": actual_span_hash,
                "source_nsir_fidelity": verdict,
                "expected_status": expected,
                "observed_status": observed,
                "status_matches_oracle": status_matches,
                "fact_checks": checks,
                "notes": entry.get("notes"),
            }
        )
    fidelity_passed = sum(
        result["source_nsir_fidelity"] == "passed" for result in results
    )
    status_matches = sum(result["status_matches_oracle"] is True for result in results)
    fact_checks = [
        _object(check, "fact check")
        for result in results
        for check in _array(result["fact_checks"], "fact checks")
    ]
    fact_passed = sum(check.get("verdict") == "passed" for check in fact_checks)
    audit: dict[str, object] = {
        "schema_version": AUDIT_ORACLE_SCHEMA_VERSION,
        "audit_id": "",
        "source_version": manifest.get("source_version"),
        "source_commit": source_commit,
        "sample_method": oracle.get("sample_method"),
        "auditor": oracle.get("auditor"),
        "entry_count": len(results),
        "metrics": {
            "source_nsir_fidelity_passed": fidelity_passed,
            "source_nsir_fidelity_rate": (
                fidelity_passed / len(results) if results else None
            ),
            "triage_status_matches": status_matches,
            "triage_accuracy": status_matches / len(results) if results else None,
            "fact_checks": len(fact_checks),
            "fact_checks_passed": fact_passed,
            "fact_provenance_audit_rate": (
                fact_passed / len(fact_checks) if fact_checks else None
            ),
        },
        "entries": results,
    }
    audit["audit_id"] = _identity(audit, "audit_id")
    return audit


def build_failure_taxonomy(report: Mapping[str, object]) -> dict[str, object]:
    plans = [_object(value, "plan") for value in _array(report.get("plans"), "plans")]
    statuses: Counter[tuple[str, str, str, str]] = Counter()
    provider_failures: Counter[str] = Counter()
    templates: Counter[str] = Counter()
    for plan in plans:
        statuses[
            (
                str(plan.get("extraction_status")),
                str(plan.get("match_status")),
                str(plan.get("proof_status")),
                str(plan.get("trust_status")),
            )
        ] += 1
        if plan.get("template_id") is not None:
            templates[str(plan.get("template_id"))] += 1
        if plan.get("extraction_status") == "extraction-failure":
            diagnostics = _array(plan.get("diagnostics"), "plan diagnostics")
            text = str(diagnostics[0]) if diagnostics else "missing-diagnostic"
            match = re.search(r"evidence provider ([a-z0-9-]+) failed", text)
            provider_failures[match.group(1) if match else "unclassified"] += 1
    return {
        "total": len(plans),
        "status_cross_tab": [
            {
                "extraction_status": key[0],
                "match_status": key[1],
                "proof_status": key[2],
                "trust_status": key[3],
                "count": count,
            }
            for key, count in sorted(statuses.items())
        ],
        "extraction_failures_by_provider": dict(sorted(provider_failures.items())),
        "matched_rules_by_template": dict(sorted(templates.items())),
    }


def build_adaptation_effort(
    *,
    freezes: Sequence[Mapping[str, object]],
    effort_ledger: Mapping[str, object],
) -> dict[str, object]:
    by_id = {
        str(freeze.get("freeze_id")): freeze
        for freeze in freezes
        if isinstance(freeze.get("freeze_id"), str)
    }
    ledger = _object(effort_ledger.get("entries"), "effort ledger entries")
    rows: list[dict[str, object]] = []
    for freeze in freezes:
        kind = freeze.get("adaptation_kind")
        if not isinstance(kind, str):
            continue
        freeze_id = str(freeze.get("freeze_id"))
        parent = by_id.get(str(freeze.get("parent_freeze_id")))
        entry_value = ledger.get(freeze_id, {})
        entry = _object(entry_value, f"effort ledger {freeze_id}")
        changed_files = _array(freeze.get("changed_files"), "changed_files")
        human_minutes = entry.get("human_minutes")
        if human_minutes is not None and (
            not isinstance(human_minutes, int) or human_minutes < 0
        ):
            raise StudyError(f"invalid human_minutes for freeze {freeze_id}")
        changed_loc = entry.get("changed_loc")
        if changed_loc is not None and (
            not isinstance(changed_loc, int) or changed_loc < 0
        ):
            raise StudyError(f"invalid changed_loc for freeze {freeze_id}")
        rows.append(
            {
                "freeze_id": freeze_id,
                "parent_freeze_id": freeze.get("parent_freeze_id"),
                "adaptation_kind": kind,
                "summary": freeze.get("adaptation_summary"),
                "changed_file_count": len(changed_files),
                "changed_files": changed_files,
                "template_count_delta": (
                    None
                    if parent is None
                    else int(freeze.get("template_count", 0))
                    - int(parent.get("template_count", 0))
                ),
                "selected_contract_count_delta": (
                    None
                    if parent is None
                    else int(freeze.get("selected_contract_count", 0))
                    - int(parent.get("selected_contract_count", 0))
                ),
                "human_minutes": human_minutes,
                "human_time_status": (
                    "recorded" if human_minutes is not None else "not-recorded"
                ),
                "changed_loc": changed_loc,
                "loc_status": (
                    "recorded" if changed_loc is not None else "not-recorded"
                ),
                "notes": entry.get("notes"),
            }
        )
    return {
        "adaptation_count": len(rows),
        "human_time_recorded_count": sum(
            row["human_time_status"] == "recorded" for row in rows
        ),
        "loc_recorded_count": sum(
            row["loc_status"] == "recorded" for row in rows
        ),
        "rows": rows,
    }


def build_study_report(
    *,
    held_out_report: Mapping[str, object],
    held_out_report_path: Path,
    evaluation: Mapping[str, object],
    evaluation_path: Path,
    manual_audit: Mapping[str, object],
    mutation_evaluation: dict[str, object],
    mutation_evaluation_path: Path,
    freezes: Sequence[Mapping[str, object]],
    effort_ledger: Mapping[str, object],
) -> dict[str, object]:
    if evaluation.get("held_out_report_sha256") != sha256_file(held_out_report_path):
        raise StudyError("evaluation does not bind the selected held-out report")
    try:
        validate_mutation_evaluation(mutation_evaluation)
    except MutationEvaluationError as error:
        raise StudyError(str(error)) from error
    mutation_sha256 = sha256_file(mutation_evaluation_path)
    report: dict[str, object] = {
        "schema_version": STUDY_REPORT_SCHEMA_VERSION,
        "study_id": "",
        "held_out_report": held_out_report_path.name,
        "held_out_report_sha256": sha256_file(held_out_report_path),
        "evaluation": evaluation_path.name,
        "evaluation_sha256": sha256_file(evaluation_path),
        "source_version": _object(
            held_out_report.get("run_manifest"), "run_manifest"
        ).get("source_version"),
        "source_commit": _object(
            held_out_report.get("run_manifest"), "run_manifest"
        ).get("source_commit"),
        "taxonomy": build_failure_taxonomy(held_out_report),
        "manual_audit": dict(manual_audit),
        "adaptation_effort": build_adaptation_effort(
            freezes=freezes, effort_ledger=effort_ledger
        ),
        "mutation_evaluation": {
            "artifact": mutation_evaluation_path.name,
            "artifact_sha256": mutation_sha256,
            "evaluation_id": mutation_evaluation.get("evaluation_id"),
            "source_version": mutation_evaluation.get("source_version"),
            "source_commit": mutation_evaluation.get("source_commit"),
            "mutant_count": mutation_evaluation.get("mutant_count"),
            "baseline": mutation_evaluation.get("baseline"),
        },
        "ablation": mutation_evaluation.get("ablations"),
        "limitations": [
            "retrospective human time is reported as not-recorded, never estimated",
            "mutation results measure pre-kernel admission, not Rocq proof soundness",
            "the mutation corpus is representative rather than exhaustive",
            "an assisted evaluation cannot be relabelled as zero-touch",
        ],
    }
    report["study_id"] = _identity(report, "study_id")
    return report
