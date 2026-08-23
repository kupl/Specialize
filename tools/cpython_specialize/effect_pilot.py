"""End-to-end typed-effect pilot for the historical CALL and LOAD scope."""

from __future__ import annotations

from collections import Counter
from dataclasses import asdict
from hashlib import sha256
import json
from pathlib import Path
import tempfile
from typing import Any, Iterable, Mapping

from .effect_certificates import (
    CertificateArtifact,
    compile_certificate,
    validate_certificate,
)
from .effect_ir import EffectKind, SourceEffectSummary, digest
from .effect_lowering import (
    build_helper_effect_catalog,
    construction_index,
    lower_specialization_effects,
)
from .effect_repair import (
    patched_source_text,
    render_guard_patch,
    source_predicate_catalog,
    synthesize_repairs,
)
from .effect_solver import (
    SolverResult,
    SolverStatus,
    base_query,
    cache_base_query,
    guard_deletion_queries,
    solve,
    validate_result,
)
from .extractor import (
    analyze_cpython,
    analyze_cpython_source_file,
    extract_from_session,
)
from .templates.manifest import canonical_json


EFFECT_PILOT_SCHEMA_VERSION = 1
EFFECT_PILOT_ID = "negative-template-free-multifamily.v1"

# These labels define the pre-refactor generality experiment scope. They live
# in the orchestration envelope and are never passed to ``effect_solver``.
# Selection is independently checked against the required typed effects below.
FRAME_SCOPE = (
    "CALL_EX_PY",
    "CALL_KW_BOUND_METHOD",
    "CALL_KW_PY",
)
LOOKUP_SCOPE = (
    "LOAD_ATTR_CLASS",
    "LOAD_ATTR_CLASS_WITH_METACLASS_CHECK",
    "LOAD_ATTR_GETATTRIBUTE_OVERRIDDEN",
    "LOAD_ATTR_INSTANCE_VALUE",
    "LOAD_ATTR_METHOD_LAZY_DICT",
    "LOAD_ATTR_METHOD_NO_DICT",
    "LOAD_ATTR_METHOD_WITH_VALUES",
    "LOAD_ATTR_MODULE",
    "LOAD_ATTR_NONDESCRIPTOR_NO_DICT",
    "LOAD_ATTR_NONDESCRIPTOR_WITH_VALUES",
    "LOAD_ATTR_PROPERTY",
    "LOAD_ATTR_SLOT",
    "LOAD_ATTR_WITH_HINT",
    "LOAD_GLOBAL_MODULE",
    "LOAD_GLOBAL_BUILTIN",
    "LOAD_SUPER_ATTR_ATTR",
    "LOAD_SUPER_ATTR_METHOD",
)


class EffectPilotError(RuntimeError):
    pass


def _identity(report: Mapping[str, Any]) -> str:
    payload = dict(report)
    payload.pop("report_id", None)
    return digest(payload)


def _write_report(path: Path, report: dict[str, Any]) -> None:
    report["report_id"] = _identity(report)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")


def _sha256_file(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def audit_discovery_engine(project_root: Path) -> dict[str, Any]:
    solver = project_root / "tools/cpython_specialize/effect_solver.py"
    text = solver.read_text()
    forbidden = (
        "CALL_EX_PY",
        "CALL_KW_BOUND_METHOD",
        "call.frame-entry-missing-recursion-guard.v1",
        "_CHECK_RECURSION_REMAINING",
        "recursion_remaining",
        "verification_status",
        "failure_plan",
    )
    matches = [item for item in forbidden if item in text]
    if matches:
        raise EffectPilotError(
            "sealed discovery engine contains forbidden prior knowledge: "
            + ", ".join(matches)
        )
    return {
        "solver_path": str(solver.relative_to(project_root)),
        "solver_sha256": _sha256_file(solver),
        "forbidden_identity_matches": matches,
        "status": "passed",
    }


def _kind_set(summary: SourceEffectSummary) -> set[EffectKind]:
    return {
        effect.kind
        for group in (
            summary.problem.generic,
            summary.problem.specialized,
            summary.problem.installer,
            summary.problem.mutation,
        )
        for effect in group
    }


def _check_scope(summary: SourceEffectSummary, track: str) -> None:
    kinds = _kind_set(summary)
    if track == "frame":
        required = {
            EffectKind.COUNTER_ADD,
            EffectKind.CONDITIONAL_RAISE,
            EffectKind.UNCHECKED_TRANSITION,
            EffectKind.OBSERVABLE,
        }
    else:
        required = {
            EffectKind.LOOKUP,
            EffectKind.OBSERVABLE,
        }
        if not ({EffectKind.CACHE_READ, EffectKind.DESCRIPTOR_ROUTE} & kinds):
            raise EffectPilotError(
                f"{summary.label}: lookup target lacks cached/descriptor effect"
            )
    missing = required - kinds
    if missing:
        raise EffectPilotError(
            f"{summary.label}: effect-derived scope check failed: "
            + ", ".join(sorted(item.value for item in missing))
        )


def _result_entry(
    summary: SourceEffectSummary,
    result: SolverResult,
    *,
    query_kind: str,
    removed_guard_relation: str | None,
    validation_errors: tuple[str, ...],
) -> dict[str, Any]:
    return {
        "label": summary.label,
        "track": "frame" if summary.label in FRAME_SCOPE else "lookup-cache",
        "problem_id": summary.problem.problem_id,
        "query_kind": query_kind,
        "removed_guard_relation": removed_guard_relation,
        "result": result.to_dict(),
        "independent_validation_status": (
            "passed" if not validation_errors else "failed"
        ),
        "independent_validation_errors": list(validation_errors),
        "legacy_negative_schema_cross_reference": (
            "known-schema-refutation"
            if summary.label in FRAME_SCOPE[:2] and query_kind == "base"
            else "none"
        ),
        "reported_origin": result.classification,
    }


def _compile(
    result: SolverResult,
    *,
    project_root: Path,
    certificate_dir: Path,
) -> CertificateArtifact:
    return compile_certificate(
        result,
        project_root=project_root,
        output_path=certificate_dir / f"EffectCert_{result.query_id[:20]}.v",
    )


def _clear_certificate_outputs(certificate_dir: Path) -> None:
    """Remove only this generator's content-addressed prior outputs."""

    certificate_dir.mkdir(parents=True, exist_ok=True)
    for pattern in ("EffectCert_*", ".EffectCert_*.aux"):
        for path in certificate_dir.glob(pattern):
            if path.is_file():
                path.unlink()


def build_effect_pilot(
    *,
    project_root: Path,
    cpython_root: Path,
    generated_dir: Path,
    output_dir: Path,
    certificate_dir: Path,
) -> dict[str, Path]:
    project_root = project_root.resolve()
    _clear_certificate_outputs(certificate_dir)
    session = analyze_cpython(cpython_root)
    restored_session = analyze_cpython(cpython_root)
    helper_catalog = build_helper_effect_catalog(cpython_root)
    constructions = construction_index(generated_dir, session.commit)
    predicate_catalog = source_predicate_catalog(session)
    engine_audit = audit_discovery_engine(project_root)

    summaries: list[SourceEffectSummary] = []
    results: list[dict[str, Any]] = []
    certificates: list[dict[str, Any]] = []
    repairs: list[dict[str, Any]] = []
    query_count = 0
    mutation_count = 0
    mutation_witness_count = 0

    for track, labels in (("frame", FRAME_SCOPE), ("lookup-cache", LOOKUP_SCOPE)):
        for label in labels:
            rule = extract_from_session(session, label)
            summary = lower_specialization_effects(
                session,
                rule,
                generated_dir=generated_dir,
                construction_index=constructions,
                helper_catalog=helper_catalog,
            )
            _check_scope(summary, track)
            summaries.append(summary)
            if track == "frame":
                queries = [base_query(summary.problem)]
            else:
                queries = []
                if any(
                    effect.kind == EffectKind.CONDITIONAL_RAISE
                    for effect in summary.problem.generic
                ):
                    queries.append(base_query(summary.problem))
                queries.append(cache_base_query(summary.problem))
                queries.extend(guard_deletion_queries(summary.problem))
            for query in queries:
                query_count += 1
                if query.kind == "guard-deletion":
                    mutation_count += 1
                result = solve(summary.problem, query)
                validation_errors = validate_result(summary.problem, query, result)
                if validation_errors:
                    raise EffectPilotError(
                        f"{label}: result validation failed: "
                        + "; ".join(validation_errors)
                    )
                if query.kind == "guard-deletion" and result.status == SolverStatus.SAT:
                    mutation_witness_count += 1
                entry = _result_entry(
                    summary, result,
                    query_kind=query.kind,
                    removed_guard_relation=query.removed_guard_relation,
                    validation_errors=validation_errors,
                )
                results.append(entry)
                if result.status in {SolverStatus.SAT, SolverStatus.UNSAT}:
                    certificate = _compile(
                        result,
                        project_root=project_root,
                        certificate_dir=certificate_dir,
                    )
                    certificate_errors = validate_certificate(
                        certificate, project_root=project_root
                    )
                    if certificate_errors:
                        raise EffectPilotError(
                            f"{label}: certificate validation failed: "
                            + "; ".join(certificate_errors)
                        )
                    certificates.append(
                        {
                            "label": label,
                            **certificate.to_dict(),
                            "validation_status": "passed",
                        }
                    )

                if query.kind == "guard-deletion" and result.status == SolverStatus.SAT:
                    candidates = synthesize_repairs(
                        summary.problem, query, result, predicate_catalog
                    )
                    if not candidates:
                        raise EffectPilotError(
                            f"{label}: deleted guard has no repair candidate"
                        )
                    candidate = candidates[0]
                    restored_rule = extract_from_session(restored_session, label)
                    restored_summary = lower_specialization_effects(
                        restored_session,
                        restored_rule,
                        generated_dir=generated_dir,
                        construction_index=constructions,
                        helper_catalog=helper_catalog,
                    )
                    restored_query = cache_base_query(restored_summary.problem)
                    restored_result = solve(restored_summary.problem, restored_query)
                    restored_errors = validate_result(
                        restored_summary.problem,
                        restored_query,
                        restored_result,
                    )
                    if restored_result.status != SolverStatus.UNSAT or restored_errors:
                        raise EffectPilotError(
                            f"{label}: restored cache guard is not validated UNSAT"
                        )
                    repairs.append(
                        {
                            "label": label,
                            "original_query_id": query.query_id,
                            "original_model": result.model,
                            "candidate": candidate.to_dict(),
                            "materialization": "restore-source-derived-runtime-guard",
                            "patch_path": None,
                            "patch_sha256": None,
                            "reextracted_problem_id": restored_summary.problem.problem_id,
                            "reextracted_status": restored_result.status.value,
                            "reextracted_validation_status": "passed",
                            "reconstructed_certificate_query_id": restored_result.query_id,
                        }
                    )
                    continue

                if query.kind != "base" or result.status != SolverStatus.SAT:
                    continue
                candidates = synthesize_repairs(
                    summary.problem, query, result, predicate_catalog
                )
                if not candidates:
                    raise EffectPilotError(f"{label}: no repair candidate synthesized")
                candidate = candidates[0]
                if not candidate.prefix_effect_safe:
                    raise EffectPilotError(f"{label}: repair is not prefix-effect-safe")
                patch = render_guard_patch(cpython_root, rule, candidate)
                if not patch:
                    raise EffectPilotError(f"{label}: repair patch is empty")
                patch_path = output_dir / "patches" / f"{label}.patch"
                patch_path.parent.mkdir(parents=True, exist_ok=True)
                patch_path.write_text(patch)
                with tempfile.TemporaryDirectory(prefix="cris-effect-pilot-") as temp:
                    source = Path(temp) / "bytecodes.c"
                    source.write_text(patched_source_text(cpython_root, rule, candidate))
                    repaired_session = analyze_cpython_source_file(cpython_root, source)
                    repaired_rule = extract_from_session(repaired_session, label)
                    repaired_summary = lower_specialization_effects(
                        repaired_session,
                        repaired_rule,
                        generated_dir=generated_dir,
                        construction_index=constructions,
                        helper_catalog=helper_catalog,
                    )
                    repaired_query = base_query(repaired_summary.problem)
                    repaired_result = solve(repaired_summary.problem, repaired_query)
                    repaired_errors = validate_result(
                        repaired_summary.problem, repaired_query, repaired_result
                    )
                    if repaired_result.status != SolverStatus.UNSAT or repaired_errors:
                        raise EffectPilotError(
                            f"{label}: re-extracted repair is not independently validated UNSAT"
                        )
                    repaired_certificate = _compile(
                        repaired_result,
                        project_root=project_root,
                        certificate_dir=certificate_dir,
                    )
                    certificate_errors = validate_certificate(
                        repaired_certificate, project_root=project_root
                    )
                    if certificate_errors:
                        raise EffectPilotError(
                            f"{label}: repaired certificate failed validation"
                        )
                certificates.append(
                    {
                        "label": label,
                        "repair_certificate": True,
                        **repaired_certificate.to_dict(),
                        "validation_status": "passed",
                    }
                )
                repairs.append(
                    {
                        "label": label,
                        "original_query_id": query.query_id,
                        "original_model": result.model,
                        "candidate": candidate.to_dict(),
                        "patch_path": str(patch_path),
                        "patch_sha256": _sha256_file(patch_path),
                        "reextracted_problem_id": repaired_summary.problem.problem_id,
                        "reextracted_status": repaired_result.status.value,
                        "reextracted_validation_status": "passed",
                        "reconstructed_certificate_query_id": repaired_result.query_id,
                    }
                )

    frame_base = {
        entry["label"]: entry["result"]["status"]
        for entry in results
        if entry["track"] == "frame" and entry["query_kind"] == "base"
    }
    expected_frame = {
        FRAME_SCOPE[0]: "sat",
        FRAME_SCOPE[1]: "sat",
        FRAME_SCOPE[2]: "unsat",
    }
    if frame_base != expected_frame:
        raise EffectPilotError(
            f"frame pilot outcomes drifted: {frame_base!r} != {expected_frame!r}"
        )

    common = {
        "schema_version": EFFECT_PILOT_SCHEMA_VERSION,
        "pilot_id": EFFECT_PILOT_ID,
        "source_version": session.cpython_version,
        "source_commit": session.commit,
        "engine_audit": engine_audit,
        "helper_catalog": [
            {
                "extractor_key": entry.extractor_key,
                "semantic_sha256": entry.semantic_sha256,
                "source": asdict(entry.source),
            }
            for entry in helper_catalog
        ],
    }
    summary_path = output_dir / "CPython315EffectSummaries.json"
    solver_path = output_dir / "CPython315EffectSolverResults.json"
    provenance_path = output_dir / "CPython315EffectProvenanceLedger.json"
    certificate_path = output_dir / "CPython315EffectCertificates.json"
    repair_path = output_dir / "CPython315EffectRepairs.json"
    _write_report(
        summary_path,
        {
            **common,
            "report_id": "",
            "artifact_kind": "source-derived-effect-summaries",
            "summaries": [summary.to_dict() for summary in summaries],
            "counts": {"frame": len(FRAME_SCOPE), "lookup_cache": len(LOOKUP_SCOPE)},
        },
    )
    _write_report(
        solver_path,
        {
            **common,
            "report_id": "",
            "artifact_kind": "solver-results-and-concrete-models",
            "results": results,
            "metrics": {
                "query_count": query_count,
                "status_counts": dict(sorted(Counter(
                    entry["result"]["status"] for entry in results
                ).items())),
                "guard_deletion_mutation_count": mutation_count,
                "guard_deletion_witness_count": mutation_witness_count,
                "guard_deletion_witness_rate": (
                    mutation_witness_count / mutation_count if mutation_count else 0.0
                ),
                "known_schema_cross_reference_count": sum(
                    entry["legacy_negative_schema_cross_reference"]
                    == "known-schema-refutation"
                    for entry in results
                ),
                "synthesized_refutation_count": sum(
                    entry["reported_origin"] == "synthesized-refutation"
                    for entry in results
                ),
            },
        },
    )
    _write_report(
        provenance_path,
        {
            **common,
            "report_id": "",
            "artifact_kind": "cache-guard-provenance-and-assumption-ledger",
            "entries": [
                {
                    "label": summary.label,
                    "problem_id": summary.problem.problem_id,
                    "construction_inputs": list(summary.construction_inputs),
                    "provenance": [asdict(edge) for edge in summary.problem.provenance],
                    "assumptions": [asdict(item) for item in summary.problem.assumptions],
                }
                for summary in summaries
            ],
            "classification_counts": dict(sorted(Counter(
                assumption.classification.value
                for summary in summaries
                for assumption in summary.problem.assumptions
            ).items())),
        },
    )
    _write_report(
        certificate_path,
        {
            **common,
            "report_id": "",
            "artifact_kind": "rocq-witness-and-refinement-certificates",
            "certificates": certificates,
            "kernel_pass_count": sum(
                item["kernel_check_status"] == "passed" for item in certificates
            ),
        },
    )
    _write_report(
        repair_path,
        {
            **common,
            "report_id": "",
            "artifact_kind": "repair-reextraction-results",
            "repairs": repairs,
        },
    )
    return {
        "summaries": summary_path,
        "solver_results": solver_path,
        "provenance": provenance_path,
        "certificates": certificate_path,
        "repairs": repair_path,
    }


def validate_report(path: Path) -> tuple[str, ...]:
    errors: list[str] = []
    try:
        report = json.loads(path.read_text())
    except (OSError, json.JSONDecodeError) as error:
        return (f"report unreadable: {error}",)
    if report.get("schema_version") != EFFECT_PILOT_SCHEMA_VERSION:
        errors.append("effect pilot schema mismatch")
    if report.get("pilot_id") != EFFECT_PILOT_ID:
        errors.append("effect pilot identity mismatch")
    if report.get("report_id") != _identity(report):
        errors.append("effect pilot report hash mismatch")
    audit = report.get("engine_audit")
    if not isinstance(audit, dict) or audit.get("status") != "passed":
        errors.append("sealed engine audit is absent")
    return tuple(errors)
