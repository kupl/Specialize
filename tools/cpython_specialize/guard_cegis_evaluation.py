"""Quantitative, content-addressed evaluation of GuardIR/CEGIS reports."""

from __future__ import annotations

import ast
from collections import Counter
import hashlib
import json
from pathlib import Path
from typing import Any

from .guard_cegis import GUARD_CEGIS_SCHEMA_VERSION
from .guard_ir import (
    ATOMIC_PREDICATE_CONTRACT_SCHEMA_VERSION,
    GUARD_IR_SCHEMA_VERSION,
)
from .templates.manifest import canonical_json


GUARD_CEGIS_EVALUATION_SCHEMA_VERSION = 1


class GuardCEGISEvaluationError(RuntimeError):
    pass


def _digest(value: object) -> str:
    return hashlib.sha256(canonical_json(value).encode()).hexdigest()


def _counts(values: list[str]) -> dict[str, int]:
    return dict(sorted(Counter(values).items()))


def _candidate_generator_identity_audit(project_root: Path) -> dict[str, Any]:
    path = project_root / "tools/cpython_specialize/guard_ir.py"
    source = path.read_text()
    tree = ast.parse(source, filename=str(path))
    audited_fields = {"opcode", "family", "template_id", "uop"}
    violations: list[dict[str, object]] = []
    for node in ast.walk(tree):
        field: str | None = None
        owner: str | None = None
        if (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr == "get"
            and isinstance(node.func.value, ast.Name)
            and node.args
            and isinstance(node.args[0], ast.Constant)
            and isinstance(node.args[0].value, str)
        ):
            owner = node.func.value.id
            field = node.args[0].value
        elif (
            isinstance(node, ast.Subscript)
            and isinstance(node.value, ast.Name)
            and isinstance(node.slice, ast.Constant)
            and isinstance(node.slice.value, str)
        ):
            owner = node.value.id
            field = node.slice.value
        if owner in {"conjunct", "plan"} and field in audited_fields:
            violations.append(
                {"owner": owner, "field": field, "line": node.lineno}
            )
    return {
        "status": "passed" if not violations else "failed",
        "candidate_generator": path.relative_to(project_root).as_posix(),
        "candidate_generator_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "forbidden_identity_field_reads": violations,
        "audited_fields": sorted(audited_fields),
    }


def build_guard_cegis_evaluation(
    guard_report: dict[str, Any], *, project_root: Path
) -> dict[str, Any]:
    project_root = project_root.resolve()
    searches = guard_report.get("guard_cegis_searches")
    mutations = guard_report.get("mutations")
    recommendations = guard_report.get("safe_generalization_recommendations")
    if not isinstance(searches, list) or not isinstance(mutations, list):
        raise GuardCEGISEvaluationError("guard report lacks GuardIR/CEGIS data")
    if not isinstance(recommendations, list):
        raise GuardCEGISEvaluationError("guard report lacks maximal frontiers")

    contract_uses: list[str] = []
    candidate_kinds: list[str] = []
    lattice_shapes: list[str] = []
    multi_maximal = 0
    maximal_count = 0
    for search in searches:
        lattice = search.get("lattice")
        if not isinstance(lattice, dict):
            raise GuardCEGISEvaluationError("CEGIS search lacks a GuardIR lattice")
        relaxations = lattice.get("relaxations")
        if not isinstance(relaxations, list):
            raise GuardCEGISEvaluationError("GuardIR lattice is malformed")
        shape = [
            (
                item.get("mutation_kind"),
                (item.get("admission") or {}).get("kind"),
                tuple(item.get("removed_atoms", [])),
            )
            for item in relaxations
            if isinstance(item, dict)
        ]
        lattice_shapes.append(_digest(shape))
        for item in relaxations:
            if not isinstance(item, dict):
                continue
            candidate_kinds.append(str(item.get("mutation_kind")))
            contract_uses.extend(
                str(contract_id) for contract_id in item.get("contract_ids", [])
            )
        maximal = search.get("maximal_safe_candidate_ids", [])
        if isinstance(maximal, list):
            maximal_count += len(maximal)
            multi_maximal += len(maximal) > 1

    published = [
        candidate
        for group in recommendations
        if isinstance(group, dict)
        and group.get("finite_lattice_maximality_status") == "complete"
        for candidate in group.get("maximal_proven_relaxations", [])
        if isinstance(candidate, dict)
    ]
    adapter_kinds = [
        str(evidence.get("adapter_kind"))
        for mutation in mutations
        if isinstance(mutation, dict)
        and isinstance((evidence := mutation.get("evidence")), dict)
        and evidence.get("adapter_kind") is not None
    ]
    steps = [
        step
        for search in searches
        if isinstance(search, dict)
        for step in search.get("steps", [])
        if isinstance(step, dict)
    ]
    oracle_queries = sum(step.get("action") == "query-oracle" for step in steps)
    eliminated_queries = sum(
        step.get("action") == "eliminate-by-counterexample" for step in steps
    )
    audit = _candidate_generator_identity_audit(project_root)
    report: dict[str, Any] = {
        "schema_version": GUARD_CEGIS_EVALUATION_SCHEMA_VERSION,
        "evaluation_id": "",
        "guard_report_id": guard_report.get("report_id"),
        "guard_report_sha256": _digest(guard_report),
        "source_version": guard_report.get("source_version"),
        "source_commit": guard_report.get("source_commit"),
        "guard_ir_schema_version": GUARD_IR_SCHEMA_VERSION,
        "guard_cegis_schema_version": GUARD_CEGIS_SCHEMA_VERSION,
        "atomic_predicate_contract_schema_version": (
            ATOMIC_PREDICATE_CONTRACT_SCHEMA_VERSION
        ),
        "metrics": {
            "guard_conjuncts": guard_report.get("guard_conjunct_count"),
            "lattices": len(searches),
            "excluded_conjuncts": guard_report.get(
                "mutation_excluded_conjunct_count"
            ),
            "candidates": sum(
                len((search.get("lattice") or {}).get("relaxations", []))
                for search in searches
            ),
            "candidate_kinds": _counts(candidate_kinds),
            "atomic_contract_uses": _counts(contract_uses),
            "unique_lattice_shapes": len(set(lattice_shapes)),
            "complete_searches": sum(
                search.get("complete_for_finite_lattice") is True
                for search in searches
            ),
            "open_searches": sum(
                search.get("complete_for_finite_lattice") is False
                for search in searches
            ),
            "oracle_verdicts": _counts(
                str(mutation.get("status"))
                for mutation in mutations
                if isinstance(mutation, dict)
            ),
            "maximal_safe_candidates": maximal_count,
            "multi_maximal_frontiers": multi_maximal,
            "published_patch_candidates": len(published),
            "proof_oracle_adapter_kinds": len(set(adapter_kinds)),
            "oracle_queries": oracle_queries,
            "counterexample_eliminations": eliminated_queries,
            "query_avoidance_rate": (
                eliminated_queries / (oracle_queries + eliminated_queries)
                if oracle_queries + eliminated_queries
                else 0.0
            ),
        },
        "identity_independence_audit": audit,
        "completeness_scope": {
            "claim": (
                "all maximal safe relaxations in each finite, source-realizable "
                "GuardIR lattice whose oracle frontier is complete"
            ),
            "does_not_claim": [
                "completeness over arbitrary C predicates",
                "automatic invention of atomic predicate semantics",
                "runtime profitability",
                "support outside the declared observation profile",
            ],
        },
        "manual_semantic_boundaries": [
            "atomic predicate contracts and their source lowerings",
            "family-specific Rocq semantics and proof/refutation lemmas",
            "observation boundary and profile exclusions",
            "runtime performance and upstream review",
        ],
    }
    report["evaluation_id"] = _digest(report)
    validate_guard_cegis_evaluation(report, project_root=project_root)
    return report


def validate_guard_cegis_evaluation(
    report: dict[str, Any], *, project_root: Path
) -> None:
    if report.get("schema_version") != GUARD_CEGIS_EVALUATION_SCHEMA_VERSION:
        raise GuardCEGISEvaluationError("unsupported GuardIR evaluation schema")
    expected = dict(report)
    expected["evaluation_id"] = ""
    if report.get("evaluation_id") != _digest(expected):
        raise GuardCEGISEvaluationError("GuardIR evaluation identity mismatch")
    audit = report.get("identity_independence_audit")
    if not isinstance(audit, dict) or audit.get("status") != "passed":
        raise GuardCEGISEvaluationError("candidate identity-independence audit failed")
    current = _candidate_generator_identity_audit(project_root.resolve())
    if audit != current:
        raise GuardCEGISEvaluationError("candidate generator audit drift")
    metrics = report.get("metrics")
    if not isinstance(metrics, dict):
        raise GuardCEGISEvaluationError("GuardIR evaluation metrics are malformed")
    for key in (
        "guard_conjuncts",
        "lattices",
        "excluded_conjuncts",
        "candidates",
        "unique_lattice_shapes",
        "complete_searches",
        "open_searches",
        "maximal_safe_candidates",
        "multi_maximal_frontiers",
        "published_patch_candidates",
        "proof_oracle_adapter_kinds",
        "oracle_queries",
        "counterexample_eliminations",
    ):
        if not isinstance(metrics.get(key), int) or metrics[key] < 0:
            raise GuardCEGISEvaluationError(f"invalid GuardIR metric: {key}")
    rate = metrics.get("query_avoidance_rate")
    if not isinstance(rate, (int, float)) or not 0.0 <= rate <= 1.0:
        raise GuardCEGISEvaluationError("invalid GuardIR query avoidance rate")


def write_guard_cegis_evaluation(path: Path, report: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
