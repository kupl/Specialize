"""Auditable completion table for specialization RQ1 and RQ2.

The historical first runs remain immutable.  This evaluator binds those
zero-touch measurements to the latest assisted reports, their strict-replay
receipts, and the exhaustive guard analysis reports.  It does not rerun the
expensive kernels itself; it verifies the content-addressed evidence produced
by those authoritative commands.
"""

from __future__ import annotations

from collections import Counter
import json
from pathlib import Path
import string
from typing import Any

from .guard_ab_evaluation import (
    GuardABEvaluationError,
    validate_guard_ab_evaluation,
    validate_guard_patch_manifest,
)
from .guard_analysis import validate_guard_analysis_report
from .templates.manifest import (
    _implementation_hash,
    canonical_json,
    sha256_file,
    sha256_text,
)


RESEARCH_EVALUATION_SCHEMA_VERSION = 2


class ResearchEvaluationError(RuntimeError):
    pass


def _digest(value: object) -> str:
    return sha256_text(canonical_json(value))


def _is_sha256(value: object) -> bool:
    return (
        isinstance(value, str)
        and len(value) == 64
        and all(character in string.hexdigits for character in value)
    )


def _identity(value: dict[str, Any]) -> str:
    payload = dict(value)
    payload.pop("evaluation_id", None)
    return _digest(payload)


def _resolve(project_root: Path, value: str) -> Path:
    path = Path(value)
    return path if path.is_absolute() else project_root / path


def _load_bound(project_root: Path, value: str) -> tuple[dict[str, Any], str]:
    path = _resolve(project_root, value)
    try:
        payload = json.loads(path.read_text())
    except (OSError, json.JSONDecodeError) as error:
        raise ResearchEvaluationError(f"cannot read {value}: {error}") from error
    if not isinstance(payload, dict):
        raise ResearchEvaluationError(f"{value} is not a JSON object")
    return payload, sha256_file(path)


def _load_text_bound(project_root: Path, value: str) -> tuple[str, str]:
    path = _resolve(project_root, value)
    try:
        payload = path.read_text()
    except OSError as error:
        raise ResearchEvaluationError(f"cannot read {value}: {error}") from error
    return payload, sha256_file(path)


def _report_status_taxonomy(report: dict[str, Any]) -> dict[str, Any]:
    return {
        "extraction_status": report.get("extraction_status", {}),
        "match_status": report.get("match_status", {}),
        "proof_status": report.get("proof_status", {}),
        "trust_status": report.get("trust_status", {}),
    }


def _reuse_evidence(
    development: dict[str, Any], held_out: dict[str, Any]
) -> list[dict[str, Any]]:
    development_plans = {
        plan.get("opcode"): plan for plan in development.get("plans", [])
    }
    evidence: list[dict[str, Any]] = []
    for plan in held_out.get("plans", []):
        prior = development_plans.get(plan.get("opcode"))
        if not prior:
            continue
        if prior.get("proof_status") != "proved" or plan.get("proof_status") != "proved":
            continue
        if prior.get("template_id") != plan.get("template_id"):
            continue
        if prior.get("rocq_backend") != plan.get("rocq_backend"):
            continue
        if prior.get("obligations") != plan.get("obligations"):
            continue
        item = {
            "opcode": plan.get("opcode"),
            "template_id": plan.get("template_id"),
            "rocq_backend": plan.get("rocq_backend"),
            "obligations": plan.get("obligations"),
            "development_theorem": prior.get("positive_refinement_theorem"),
            "held_out_theorem": plan.get("positive_refinement_theorem"),
            "development_artifact": prior.get("generated_kernel_artifact"),
            "development_artifact_sha256": prior.get(
                "generated_kernel_artifact_sha256"
            ),
            "held_out_artifact": plan.get("generated_kernel_artifact"),
            "held_out_artifact_sha256": plan.get(
                "generated_kernel_artifact_sha256"
            ),
            "development_dependency_path": prior.get("kernel_dependency_path"),
            "development_dependency_path_sha256": prior.get(
                "kernel_dependency_path_sha256"
            ),
            "held_out_dependency_path": plan.get("kernel_dependency_path"),
            "held_out_dependency_path_sha256": plan.get(
                "kernel_dependency_path_sha256"
            ),
        }
        item["reuse_evidence_id"] = _digest(item)
        evidence.append(item)
    return evidence


def _validate_replay_receipt(
    receipt: dict[str, Any],
    report: dict[str, Any],
    report_hash: str,
    implementation_hash: str,
) -> None:
    if receipt.get("status") != "verified":
        raise ResearchEvaluationError("strict replay receipt is not verified")
    run_id = report.get("run_manifest", {}).get("run_id")
    receipt_run_id = receipt.get("run_id") or receipt.get("guard_analysis_report_id")
    report_id = report.get("report_id")
    if receipt_run_id not in {run_id, report_id}:
        raise ResearchEvaluationError("strict replay receipt identity mismatch")
    if receipt.get("report_sha256") != report_hash:
        raise ResearchEvaluationError("strict replay receipt report hash mismatch")
    report_implementation_hash = report.get("proof_implementation_sha256")
    if report_implementation_hash is None:
        report_implementation_hash = report.get("run_manifest", {}).get(
            "proof_implementation_sha256"
        )
    if receipt.get("proof_implementation_sha256") != report_implementation_hash:
        raise ResearchEvaluationError(
            "strict replay receipt implementation hash mismatch"
        )
    if report_implementation_hash != implementation_hash:
        raise ResearchEvaluationError(
            "strict replay evidence is not from the current verifier implementation"
        )
    payload = dict(receipt)
    result_id = payload.pop("result_id", None)
    payload["result_id"] = ""
    if result_id != _digest(payload):
        raise ResearchEvaluationError("strict replay receipt digest mismatch")


def _rq1_row(
    *,
    project_root: Path,
    development: dict[str, Any],
    config: dict[str, Any],
    implementation_hash: str,
) -> dict[str, Any]:
    zero, zero_hash = _load_bound(project_root, config["zero_touch_evaluation"])
    final_eval, final_eval_hash = _load_bound(
        project_root, config["final_evaluation"]
    )
    final_report, final_report_hash = _load_bound(
        project_root, config["final_report"]
    )
    freeze, freeze_hash = _load_bound(project_root, config["final_freeze"])
    replay, replay_hash = _load_bound(project_root, config["replay_result"])

    metrics = zero.get("metrics", {})
    if zero.get("first_run") is not True or zero.get("adaptation_kind") != "zero-touch":
        raise ResearchEvaluationError("RQ1 input is not an immutable zero-touch first run")
    if zero.get("registry_modified_since_freeze") is not False:
        raise ResearchEvaluationError("RQ1 zero-touch registry changed after freeze")
    if metrics.get("discovery_complete") is not True:
        raise ResearchEvaluationError("RQ1 zero-touch discovery is incomplete")
    if final_eval.get("held_out_source_commit") != zero.get(
        "held_out_source_commit"
    ):
        raise ResearchEvaluationError("RQ1 final lineage changed held-out source")
    if final_eval.get("held_out_report_sha256") != final_report_hash:
        raise ResearchEvaluationError("RQ1 final evaluation/report hash mismatch")
    if final_eval.get("freeze_id") != freeze.get("freeze_id"):
        raise ResearchEvaluationError("RQ1 final evaluation/freeze identity mismatch")
    if freeze.get("proof_implementation_sha256") != implementation_hash:
        raise ResearchEvaluationError("RQ1 final freeze is not from current verifier")
    _validate_replay_receipt(
        replay, final_report, final_report_hash, implementation_hash
    )

    changed_files = freeze.get("changed_files", [])
    reuse = _reuse_evidence(development, final_report)
    artifact_hash_complete = all(
        _is_sha256(item.get(key))
        for item in reuse
        for key in (
            "development_artifact_sha256",
            "held_out_artifact_sha256",
            "development_dependency_path_sha256",
            "held_out_dependency_path_sha256",
        )
    )
    row = {
        "label": config["label"],
        "source_version": zero.get("held_out_source_version"),
        "source_commit": zero.get("held_out_source_commit"),
        "zero_touch_evaluation": config["zero_touch_evaluation"],
        "zero_touch_evaluation_sha256": zero_hash,
        "zero_touch_evaluation_id": zero.get("evaluation_id"),
        "final_evaluation": config["final_evaluation"],
        "final_evaluation_sha256": final_eval_hash,
        "final_evaluation_id": final_eval.get("evaluation_id"),
        "final_report": config["final_report"],
        "final_report_sha256": final_report_hash,
        "final_run_id": final_report.get("run_manifest", {}).get("run_id"),
        "final_freeze": config["final_freeze"],
        "final_freeze_sha256": freeze_hash,
        "final_freeze_id": freeze.get("freeze_id"),
        "strict_replay": config["replay_result"],
        "strict_replay_sha256": replay_hash,
        "strict_replay_result_id": replay.get("result_id"),
        "discovered": metrics.get("held_out_discovered"),
        "reported": metrics.get("held_out_reported"),
        "discovery_complete": metrics.get("discovery_complete"),
        "changed_new_denominator": metrics.get(
            "eligible_changed_or_new_denominator"
        ),
        "zero_touch_proved": metrics.get("zero_touch_proved_count"),
        "zero_touch_proof_rate": metrics.get("zero_touch_proof_rate"),
        "zero_touch_failure_regions": metrics.get(
            "zero_touch_failure_region_count"
        ),
        "zero_touch_taxonomy": {
            "extraction_status": metrics.get("extraction_status"),
            "match_status": metrics.get("match_status"),
            "proof_status": metrics.get("proof_status"),
            "trust_status": metrics.get("trust_status"),
        },
        "final_taxonomy": _report_status_taxonomy(final_report),
        "adaptation_kind": final_eval.get("adaptation_kind"),
        "adaptation_summary": freeze.get("adaptation_summary"),
        "adaptation_changed_files": changed_files,
        "adaptation_changed_file_count": len(changed_files),
        "human_minutes": None,
        "human_time_measurement": "not-recorded-contemporaneously",
        "theorem_dependency_reuse_count": len(reuse),
        "theorem_dependency_artifact_hash_complete": artifact_hash_complete,
        "theorem_dependency_reuse": reuse,
    }
    row["row_id"] = _digest(row)
    return row


def _rq2_row(
    project_root: Path, config: dict[str, Any], implementation_hash: str
) -> dict[str, Any]:
    guard, guard_hash = _load_bound(project_root, config["guard_report"])
    errors = validate_guard_analysis_report(guard, project_root=project_root)
    if errors:
        raise ResearchEvaluationError(
            f"invalid guard analysis {config['label']}: {'; '.join(errors)}"
        )
    replay, replay_hash = _load_bound(project_root, config["replay_result"])
    _validate_replay_receipt(replay, guard, guard_hash, implementation_hash)
    evidence = [
        mutation
        for mutation in guard.get("mutations", [])
        if isinstance(mutation.get("evidence"), dict)
        and mutation["evidence"].get("kernel_status") == "passed"
    ]
    families = sorted(
        {
            "pure-binary"
            if mutation.get("template_id") == "pure.exact-compact-int-binary.v1"
            else "cache-version"
            if str(mutation.get("template_id", "")).startswith("load-attr.")
            else "descriptor-call"
            if str(mutation.get("template_id", "")).startswith("call.")
            else "other"
            for mutation in evidence
        }
    )
    row = {
        "label": config["label"],
        "source_version": guard.get("source_version"),
        "source_commit": guard.get("source_commit"),
        "guard_report": config["guard_report"],
        "guard_report_sha256": guard_hash,
        "guard_report_id": guard.get("report_id"),
        "strict_replay": config["replay_result"],
        "strict_replay_sha256": replay_hash,
        "strict_replay_result_id": replay.get("result_id"),
        "rules_total": guard.get("rules_total"),
        "rules_with_guard_nsir": guard.get("rules_with_guard_nsir"),
        "rules_without_guard_nsir": guard.get("rules_without_guard_nsir"),
        "guard_conjunct_count": guard.get("guard_conjunct_count"),
        "mutation_count": guard.get("mutation_count"),
        "mutation_coverage": guard.get("mutation_coverage"),
        "original_guard_status": guard.get("original_guard_status"),
        "mutation_status": guard.get("mutation_status"),
        "runtime_status": guard.get("runtime_status"),
        "original_runtime_status": guard.get("original_runtime_status"),
        "runtime_confirmed_bug_count": guard.get(
            "runtime_confirmed_bug_count"
        ),
        "false_acceptance_count": guard.get("false_acceptance_count"),
        "kernel_evidence_count": len(evidence),
        "kernel_evidence_families": families,
    }
    row["row_id"] = _digest(row)
    return row


def _maximal_safe_relaxations(
    guard: dict[str, Any],
) -> dict[str, dict[str, Any]]:
    result: dict[str, dict[str, Any]] = {}
    recommendations = guard.get("safe_generalization_recommendations")
    if not isinstance(recommendations, list):
        raise ResearchEvaluationError(
            "guard report lacks maximal safe-relaxation recommendations"
        )
    for recommendation in recommendations:
        variants = (
            recommendation.get("maximal_proven_relaxations")
            if isinstance(recommendation, dict)
            else None
        )
        if not isinstance(variants, list) or not variants:
            raise ResearchEvaluationError(
                "safe-relaxation recommendation lacks a maximal variant"
            )
        for variant in variants:
            mutation_id = variant.get("mutation_id") if isinstance(variant, dict) else None
            if not _is_sha256(mutation_id):
                raise ResearchEvaluationError(
                    "maximal safe-relaxation has an invalid mutation id"
                )
            if mutation_id in result:
                raise ResearchEvaluationError(
                    f"duplicate maximal safe-relaxation {mutation_id}"
                )
            result[str(mutation_id)] = variant
    if len(result) != guard.get("safe_generalization_count"):
        raise ResearchEvaluationError(
            "maximal safe-relaxation count differs from guard report summary"
        )
    return result


def _performance_classification(ratios: dict[str, Any]) -> str:
    values = list(ratios.values())
    if not values or any(
        not isinstance(value, (int, float))
        or isinstance(value, bool)
        or value <= 0
        for value in values
    ):
        raise ResearchEvaluationError("A/B performance ratios are malformed")
    if all(value <= 1.0 for value in values):
        return "measurement-no-slowdown-observed"
    if all(value > 1.0 for value in values):
        return "measurement-slowdown-observed"
    return "measurement-mixed"


def _safe_relaxation_runtime_row(
    project_root: Path, config: dict[str, Any]
) -> dict[str, Any]:
    guard, guard_hash = _load_bound(project_root, config["guard_report"])
    errors = validate_guard_analysis_report(guard, project_root=project_root)
    if errors:
        raise ResearchEvaluationError(
            "invalid runtime-validation guard report: " + "; ".join(errors)
        )
    expected = _maximal_safe_relaxations(guard)
    guard_mutations: dict[str, dict[str, Any]] = {}
    for mutation in guard.get("mutations", []):
        mutation_id = mutation.get("mutation_id") if isinstance(mutation, dict) else None
        if mutation_id in expected:
            if mutation_id in guard_mutations:
                raise ResearchEvaluationError(
                    f"duplicate guard mutation {mutation_id}"
                )
            guard_mutations[str(mutation_id)] = mutation
    if set(guard_mutations) != set(expected):
        raise ResearchEvaluationError(
            "maximal safe-relaxation is missing from the mutation inventory"
        )

    entries_config = config.get("entries")
    if not isinstance(entries_config, list) or not entries_config:
        raise ResearchEvaluationError("safe-relaxation runtime evidence is empty")
    entries: list[dict[str, Any]] = []
    observed: set[str] = set()
    for entry_config in entries_config:
        if not isinstance(entry_config, dict):
            raise ResearchEvaluationError("runtime evidence entry is not an object")
        manifest_path = entry_config.get("patch_manifest")
        patch_path = entry_config.get("patch")
        evaluation_path = entry_config.get("ab_evaluation")
        if not all(isinstance(value, str) and value for value in (
            manifest_path, patch_path, evaluation_path
        )):
            raise ResearchEvaluationError("runtime evidence entry has missing paths")
        manifest, manifest_hash = _load_bound(project_root, manifest_path)
        patch_text, patch_hash = _load_text_bound(project_root, patch_path)
        evaluation, evaluation_hash = _load_bound(project_root, evaluation_path)
        try:
            validate_guard_patch_manifest(manifest, patch=patch_text)
            validate_guard_ab_evaluation(evaluation, manifest=manifest)
        except GuardABEvaluationError as error:
            raise ResearchEvaluationError(
                f"invalid safe-relaxation runtime evidence: {error}"
            ) from error

        mutation_id = manifest.get("mutation_id")
        if mutation_id in observed:
            raise ResearchEvaluationError(
                f"duplicate A/B mutation coverage {mutation_id}"
            )
        if mutation_id not in expected:
            raise ResearchEvaluationError(
                f"A/B evidence is not a maximal safe relaxation: {mutation_id}"
            )
        mutation = guard_mutations[str(mutation_id)]
        evidence = mutation.get("evidence")
        proof = manifest.get("proof")
        if (
            manifest.get("guard_report_id") != guard.get("report_id")
            or manifest.get("source_commit") != guard.get("source_commit")
            or mutation.get("status") != "safe-relaxation"
            or not isinstance(evidence, dict)
            or evidence.get("kernel_status") != "passed"
            or not isinstance(proof, dict)
            or proof.get("status") != "safe-relaxation"
            or proof.get("evidence_id") != evidence.get("evidence_id")
            or proof.get("theorem") != evidence.get("theorem")
            or proof.get("kernel_artifact_sha256")
            != evidence.get("kernel_artifact_sha256")
            or manifest.get("realized_predicate")
            != {
                "original": mutation.get("original_predicate"),
                "mutated": mutation.get("mutated_predicate"),
            }
        ):
            raise ResearchEvaluationError(
                f"A/B evidence is not bound to guard proof {mutation_id}"
            )
        if (
            evaluation.get("status")
            != "behavior-preserved-fast-path-extended"
            or evaluation.get("bug_classification") is not False
            or evaluation.get("upstream_ready") is not False
            or evaluation.get("observation_equivalence", {}).get("status")
            != "passed"
        ):
            raise ResearchEvaluationError(
                f"A/B guard-quality outcome is invalid for {mutation_id}"
            )
        ratios = evaluation.get("performance", {}).get("patched_over_baseline")
        if not isinstance(ratios, dict):
            raise ResearchEvaluationError("A/B performance ratios are missing")
        observed.add(str(mutation_id))
        row = {
            "mutation_id": mutation_id,
            "opcode": manifest.get("opcode"),
            "adapter_id": manifest.get("adapter_id"),
            "theorem": proof.get("theorem"),
            "patch_manifest": manifest_path,
            "patch_manifest_sha256": manifest_hash,
            "patch": patch_path,
            "patch_sha256": patch_hash,
            "materialization_id": manifest.get("materialization_id"),
            "ab_evaluation": evaluation_path,
            "ab_evaluation_sha256": evaluation_hash,
            "ab_evaluation_id": evaluation.get("evaluation_id"),
            "path_evidence_kind": evaluation.get("path_evidence", {}).get(
                "evidence_kind"
            ),
            "new_domain": evaluation.get("path_evidence", {}).get("new_domain"),
            "observation_equivalence": "passed",
            "bug_classification": False,
            "upstream_ready": False,
            "performance_interpretation": evaluation.get("performance", {}).get(
                "interpretation"
            ),
            "performance_classification": _performance_classification(ratios),
            "patched_over_baseline": ratios,
        }
        row["row_id"] = _digest(row)
        entries.append(row)

    missing = sorted(set(expected) - observed)
    extra = sorted(observed - set(expected))
    if missing or extra:
        raise ResearchEvaluationError(
            "safe-relaxation A/B coverage mismatch: "
            f"missing={missing}, extra={extra}"
        )
    entries.sort(key=lambda item: str(item["mutation_id"]))
    row = {
        "label": config["label"],
        "source_version": guard.get("source_version"),
        "source_commit": guard.get("source_commit"),
        "guard_report": config["guard_report"],
        "guard_report_sha256": guard_hash,
        "guard_report_id": guard.get("report_id"),
        "maximal_safe_relaxation_count": len(expected),
        "runtime_validated_count": len(entries),
        "coverage": 1.0 if expected else None,
        "semantic_safe_count": len(entries),
        "bug_classification_count": 0,
        "automatic_upstream_recommendation_count": 0,
        "performance_classification": dict(
            Counter(entry["performance_classification"] for entry in entries)
        ),
        "entries": entries,
    }
    row["row_id"] = _digest(row)
    return row


def build_research_evaluation(
    config_path: Path, *, project_root: Path
) -> dict[str, Any]:
    project_root = project_root.resolve()
    config, config_hash = _load_bound(project_root, str(config_path))
    if config.get("schema_version") != 2:
        raise ResearchEvaluationError("unsupported research input schema")
    development, development_hash = _load_bound(
        project_root, config["development_report"]
    )
    implementation_hash = _implementation_hash(project_root)
    rq1 = [
        _rq1_row(
            project_root=project_root,
            development=development,
            config=row,
            implementation_hash=implementation_hash,
        )
        for row in config.get("rq1", [])
    ]
    rq2 = [
        _rq2_row(project_root, row, implementation_hash)
        for row in config.get("rq2", [])
    ]
    safe_relaxation_runtime = _safe_relaxation_runtime_row(
        project_root, config["safe_relaxation_runtime_validation"]
    )

    required_families = {"pure-binary", "cache-version", "descriptor-call"}
    observed_families = {
        family for row in rq2 for family in row["kernel_evidence_families"]
    }
    completion = {
        "rq1_two_unseen_updates": len(rq1) >= 2,
        "rq1_all_discovery_complete": all(row["discovery_complete"] for row in rq1),
        "rq1_taxonomy_recorded": all(
            all(row["zero_touch_taxonomy"].get(axis) is not None for axis in (
                "extraction_status", "match_status", "proof_status", "trust_status"
            ))
            for row in rq1
        ),
        "rq1_adaptation_effort_recorded": all(
            row["adaptation_summary"]
            and isinstance(row["adaptation_changed_files"], list)
            for row in rq1
        ),
        "rq1_theorem_dependency_hashes": all(
            row["theorem_dependency_reuse_count"] > 0
            and row["theorem_dependency_artifact_hash_complete"]
            for row in rq1
        ),
        "rq1_strict_replay_preserved": all(row["strict_replay_result_id"] for row in rq1),
        "rq2_three_revision_analyses": len(rq2) >= 3,
        "rq2_exhaustive_mutation_coverage": all(
            row["rules_total"] > 0
            and row["guard_conjunct_count"] > 0
            and row["mutation_coverage"] == 1.0
            # One conjunct can have several sound generalization candidates
            # (for example, exactness relaxation and conjunct deletion).
            # validate_guard_analysis_report has already checked that every
            # distinct conjunct is represented and that mutation_count is the
            # exact length of the mutation inventory.
            and row["mutation_count"] >= row["guard_conjunct_count"]
            for row in rq2
        ),
        "rq2_kernel_evidence_three_families": required_families.issubset(
            observed_families
        ),
        "rq2_false_acceptance_zero": all(
            row["false_acceptance_count"] == 0 for row in rq2
        ),
        "rq2_formal_runtime_axes_separate": all(
            row["original_runtime_status"] is not None
            and row["runtime_status"] is not None
            for row in rq2
        ),
        "rq2_strict_replay_preserved": all(row["strict_replay_result_id"] for row in rq2),
        "rq2_safe_relaxation_runtime_coverage_exact": (
            safe_relaxation_runtime["maximal_safe_relaxation_count"] > 0
            and safe_relaxation_runtime["coverage"] == 1.0
            and safe_relaxation_runtime["runtime_validated_count"]
            == safe_relaxation_runtime["maximal_safe_relaxation_count"]
        ),
        "rq2_safe_relaxation_observations_preserved": (
            safe_relaxation_runtime["semantic_safe_count"]
            == safe_relaxation_runtime["runtime_validated_count"]
        ),
        "rq2_guard_quality_axes_separate": (
            safe_relaxation_runtime["bug_classification_count"] == 0
            and safe_relaxation_runtime[
                "automatic_upstream_recommendation_count"
            ] == 0
            and bool(safe_relaxation_runtime["performance_classification"])
        ),
    }
    evaluation: dict[str, Any] = {
        "schema_version": RESEARCH_EVALUATION_SCHEMA_VERSION,
        "evaluation_id": "",
        "config": str(config_path),
        "config_sha256": config_hash,
        "development_report": config["development_report"],
        "development_report_sha256": development_hash,
        "proof_implementation_sha256": implementation_hash,
        "rq1": rq1,
        "rq2": rq2,
        "safe_relaxation_runtime_validation": safe_relaxation_runtime,
        "completion": completion,
        "all_completion_conditions_met": all(completion.values()),
    }
    evaluation["evaluation_id"] = _identity(evaluation)
    return evaluation


def write_research_evaluation(path: Path, evaluation: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(evaluation, indent=2, sort_keys=True) + "\n")
