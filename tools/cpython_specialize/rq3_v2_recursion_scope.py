"""Derived recursion/state-only scope for the frozen broad v2.1 run."""

from __future__ import annotations

from copy import deepcopy
from typing import Any

from .rq3_guard_repair_evaluation import _digest
from .rq3_guard_repair_v2_generalization import (
    validate_rq3_v21_generalization_evaluation,
)


RQ3_V2_RECURSION_SCOPE_SCHEMA_VERSION = 1
RQ3_V2_RECURSION_SCOPE_CORPUS_ID = (
    "cpython-3.15-rq3-v2-recursion-scope.v1"
)
RQ3_V21_PARENT_ID = (
    "a741d6d8e5ea9f1a7813116c9a7965d03d3ff00815ce9906a10103fabb74cfe1"
)


class RQ3V2RecursionScopeError(ValueError):
    pass


def _identity(report: dict[str, Any]) -> str:
    payload = dict(report)
    payload.pop("evaluation_id", None)
    return _digest(payload)


def build_rq3_v2_recursion_scope(
    broad_v21_report: dict[str, Any],
) -> dict[str, Any]:
    """Derive the original recursion/state objective from the broad run."""

    validate_rq3_v21_generalization_evaluation(broad_v21_report)
    if broad_v21_report.get("evaluation_id") != RQ3_V21_PARENT_ID:
        raise RQ3V2RecursionScopeError(
            "recursion scope parent is not the frozen v2.1 run"
        )
    cases = [
        deepcopy(case)
        for case in broad_v21_report["cases"]
        if case.get("fault_class") == "recursion-limit-guard-deletion"
    ]
    if len(cases) != 2:
        raise RQ3V2RecursionScopeError(
            "recursion scope must contain exactly two held-out cases"
        )
    artifact_paths = {
        str(candidate["patch_artifact"])
        for case in cases
        for candidate in case["candidates"]
        if candidate.get("patch_published")
    }
    parent_artifacts = {
        str(artifact["path"]): artifact
        for artifact in broad_v21_report["artifacts"]
    }
    if set(parent_artifacts) != artifact_paths:
        raise RQ3V2RecursionScopeError(
            "broad v2.1 artifacts are not exactly the recursion repairs"
        )
    artifacts = [
        {
            **deepcopy(parent_artifacts[path]),
            "parent_report_path": path,
            "resolved_relative_path": (
                "../rq3_guard_repair_v2_generalization/" + path
            ),
        }
        for path in sorted(artifact_paths)
    ]
    report: dict[str, Any] = {
        "schema_version": RQ3_V2_RECURSION_SCOPE_SCHEMA_VERSION,
        "evaluation_id": "",
        "study_label": "RQ3-v2-recursion-state-scope",
        "corpus_id": RQ3_V2_RECURSION_SCOPE_CORPUS_ID,
        "source_version": broad_v21_report.get("source_version"),
        "source_commit": broad_v21_report.get("source_commit"),
        "scope_contract": {
            "included_fault_class": "recursion-limit-guard-deletion",
            "basis": (
                "the original v2 objective was recursion/state guard placement"
            ),
            "reporting_timing": (
                "post-run derived view of an immutable broader held-out report"
            ),
            "excluded_from_primary_scope": "PEP-523 guard deletion",
            "excluded_results_preserved_in_parent": True,
        },
        "inputs": {
            "broad_v21_evaluation_id": broad_v21_report["evaluation_id"],
            "broad_v21_corpus_id": broad_v21_report["corpus_id"],
        },
        "cases": cases,
        "metrics": {
            "target_count": len(cases),
            "unique_macro_count": len({case["opcode"] for case in cases}),
            "detection_count": sum(bool(case["detected"]) for case in cases),
            "negative_witness_count": sum(
                bool(case["negative_witness_validation"])
                and all(
                    witness["status"] == "passed"
                    for witness in case["negative_witness_validation"]
                )
                for case in cases
            ),
            "diagnosis_count": sum(
                bool(case["diagnosis_correct"]) for case in cases
            ),
            "candidate_generation_count": sum(
                case["candidate_count"] > 0 for case in cases
            ),
            "proof_repair_count": sum(
                case["repair_resolution"] == "proof-replayed-repair"
                for case in cases
            ),
            "exact_source_recovery_count": sum(
                bool(case["exact_source_recovery"]) for case in cases
            ),
            "human_intervention_count": sum(
                bool(case["human_intervention_required"]) for case in cases
            ),
            "source_position_count": sum(
                len(case["source_positions"]) for case in cases
            ),
            "candidate_count": sum(
                int(case["candidate_count"]) for case in cases
            ),
            "published_patch_count": len(artifacts),
        },
        "artifacts": artifacts,
        "claims": {
            "supported": (
                "recursion/state-scope recovery on two new held-out macros"
            ),
            "not_supported": [
                "general repair of PEP-523 guards",
                "arbitrary guard repair",
                "new Rocq theorem synthesis",
                "runtime or performance correctness",
            ],
        },
    }
    report["evaluation_id"] = _identity(report)
    validate_rq3_v2_recursion_scope(report)
    return report


def validate_rq3_v2_recursion_scope(report: dict[str, Any]) -> None:
    if report.get("schema_version") != RQ3_V2_RECURSION_SCOPE_SCHEMA_VERSION:
        raise RQ3V2RecursionScopeError("unsupported recursion scope schema")
    if report.get("corpus_id") != RQ3_V2_RECURSION_SCOPE_CORPUS_ID:
        raise RQ3V2RecursionScopeError("recursion scope corpus mismatch")
    if report.get("evaluation_id") != _identity(report):
        raise RQ3V2RecursionScopeError("recursion scope identity mismatch")
    inputs = report.get("inputs")
    if (
        not isinstance(inputs, dict)
        or inputs.get("broad_v21_evaluation_id") != RQ3_V21_PARENT_ID
    ):
        raise RQ3V2RecursionScopeError("recursion scope parent mismatch")
    scope = report.get("scope_contract")
    if (
        not isinstance(scope, dict)
        or scope.get("excluded_results_preserved_in_parent") is not True
        or scope.get("included_fault_class")
        != "recursion-limit-guard-deletion"
    ):
        raise RQ3V2RecursionScopeError("recursion scope contract mismatch")
    cases = report.get("cases")
    if not isinstance(cases, list) or len(cases) != 2:
        raise RQ3V2RecursionScopeError("recursion scope cases malformed")
    if any(
        case.get("fault_class") != "recursion-limit-guard-deletion"
        for case in cases
    ):
        raise RQ3V2RecursionScopeError("out-of-scope case included")
    metrics = report.get("metrics")
    if not isinstance(metrics, dict):
        raise RQ3V2RecursionScopeError("recursion scope metrics missing")
    expected = {
        "target_count": 2,
        "unique_macro_count": len({case["opcode"] for case in cases}),
        "detection_count": sum(bool(case["detected"]) for case in cases),
        "negative_witness_count": sum(
            bool(case["negative_witness_validation"])
            and all(
                witness["status"] == "passed"
                for witness in case["negative_witness_validation"]
            )
            for case in cases
        ),
        "diagnosis_count": sum(
            bool(case["diagnosis_correct"]) for case in cases
        ),
        "candidate_generation_count": sum(
            case["candidate_count"] > 0 for case in cases
        ),
        "proof_repair_count": sum(
            case["repair_resolution"] == "proof-replayed-repair"
            for case in cases
        ),
        "exact_source_recovery_count": sum(
            bool(case["exact_source_recovery"]) for case in cases
        ),
        "human_intervention_count": sum(
            bool(case["human_intervention_required"]) for case in cases
        ),
        "source_position_count": sum(
            len(case["source_positions"]) for case in cases
        ),
        "candidate_count": sum(
            int(case["candidate_count"]) for case in cases
        ),
    }
    for key, value in expected.items():
        if metrics.get(key) != value:
            raise RQ3V2RecursionScopeError(
                f"recursion scope {key} metric mismatch"
            )
    artifacts = report.get("artifacts")
    published = sum(
        bool(candidate["patch_published"])
        for case in cases
        for candidate in case["candidates"]
    )
    if (
        not isinstance(artifacts, list)
        or len(artifacts) != published
        or metrics.get("published_patch_count") != published
    ):
        raise RQ3V2RecursionScopeError("recursion scope artifacts mismatch")
