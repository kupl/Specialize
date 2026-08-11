"""Post-held-out RQ3 v2 follow-up: enumerate state-guard placements."""

from __future__ import annotations

from dataclasses import asdict
import json
from pathlib import Path
from typing import Any

from .guard_repair_materialization import validate_guard_report_identity
from .ir import UopPart
from .rq3_guard_repair_evaluation import (
    RQ3GuardRepairEvaluationError,
    _RepairCandidate,
    _candidate,
    _diagnose,
    _digest,
    _digest_bytes,
    _evaluate_candidate,
    _extract_rule,
    _guard_catalog,
    _insert_guard,
    _negative_witnesses,
    _positive_plan,
    _rule_hash,
)
from .rq3_guard_repair_expanded_evaluation import (
    _HELDOUT_TARGETS,
    _delete_guard_from_macro,
    _macro_source_anchors,
    validate_rq3_expanded_evaluation,
)
from .templates.source_mutation_evaluation import (
    validate_source_mutation_evaluation,
)


RQ3_V2_SCHEMA_VERSION = 1
RQ3_V2_CORPUS_ID = "cpython-3.15-rq3-state-placement-followup.v1"
RQ3_V2_GRAMMAR_ID = "state-guard-source-position-enumeration.v2"
RQ3_V1_FROZEN_EVALUATION_ID = (
    "12a6079b3b909df6d0a55783b05199a259854536c5e7c681bf88f360247be5a1"
)
RQ3_V2_TARGET_ID = "recursion-call-alloc-enter-init"


class RQ3GuardRepairV2Error(RQ3GuardRepairEvaluationError):
    pass


def _identity(report: dict[str, Any]) -> str:
    payload = dict(report)
    payload.pop("evaluation_id", None)
    return _digest(payload)


def _target_site() -> Any:
    matches = [
        site for site in _HELDOUT_TARGETS if site.site_id == RQ3_V2_TARGET_ID
    ]
    if len(matches) != 1:
        raise RQ3GuardRepairV2Error("v2 follow-up target changed")
    return matches[0]


def _state_position_candidates(
    *,
    mutated_source: str,
    mutated_source_sha256: str,
    session: Any,
    rule: Any,
    diagnosis: dict[str, Any],
) -> list[_RepairCandidate]:
    """Enumerate matching state guards at every mutated-macro uop boundary."""

    counters = set(diagnosis["basis"]["unguarded_decremented_counters"])
    existing = {
        part.name for part in rule.parts if isinstance(part, UopPart)
    }
    catalog = [
        entry
        for entry in _guard_catalog(session)
        if entry["uop"] not in existing
        and any(counter in entry["condition"] for counter in counters)
    ]
    catalog.sort(key=lambda entry: str(entry["uop"]))
    anchors = _macro_source_anchors(mutated_source, rule.name)
    result: list[_RepairCandidate] = []
    for entry in catalog:
        for anchor in anchors:
            try:
                repaired = _insert_guard(
                    mutated_source, rule.name, entry["uop"], anchor
                )
            except RQ3GuardRepairEvaluationError:
                continue
            generation = {
                "grammar_rule": "enumerate-existing-state-guard-placements",
                "method": (
                    "negative-witness-counter-to-guard-catalog-and-source-position-enumeration"
                ),
                "guard_uop": entry["uop"],
                "guard_condition": entry["condition"],
                "placement": f"before-uop:{anchor}",
                "anchor_uop": anchor,
                "guard_catalog_candidates": len(catalog),
                "placement_candidates": len(anchors),
                "original_source_consulted": False,
                "mutation_diff_consulted": False,
                "deleted_guard_uop_consulted": False,
                "positive_proof_binding_consulted": False,
            }
            result.append(
                _candidate(
                    mutated_source_sha256=mutated_source_sha256,
                    mutation_kind="enumerate-existing-state-guard-placements",
                    generation=generation,
                    repaired_source=repaired,
                )
            )
    return sorted(result, key=lambda candidate: candidate.candidate_id)


def build_rq3_guard_repair_v2_evaluation(
    cpython_root: Path,
    project_root: Path,
    source_mutation_report: dict[str, Any],
    guard_report: dict[str, Any],
    proof_inventory: dict[str, Any],
    frozen_v1_report: dict[str, Any],
) -> tuple[dict[str, Any], dict[str, str]]:
    """Run the post-held-out v2 repair on the single v1 open case."""

    cpython_root = cpython_root.resolve()
    project_root = project_root.resolve()
    validate_source_mutation_evaluation(source_mutation_report)
    validate_guard_report_identity(guard_report)
    validate_rq3_expanded_evaluation(frozen_v1_report)
    if frozen_v1_report.get("evaluation_id") != RQ3_V1_FROZEN_EVALUATION_ID:
        raise RQ3GuardRepairV2Error("v2 predecessor is not the frozen v1 run")
    predecessor = [
        case
        for case in frozen_v1_report["cases"]
        if case.get("mutation_id") == RQ3_V2_TARGET_ID
    ]
    if (
        len(predecessor) != 1
        or predecessor[0].get("partition") != "held-out"
        or predecessor[0].get("repair_resolution") != "open"
        or predecessor[0].get("candidate_count") != 0
    ):
        raise RQ3GuardRepairV2Error("v2 target was not the frozen v1 failure")
    serialized_inventory = (
        json.dumps(proof_inventory, indent=2, sort_keys=True) + "\n"
    ).encode()
    if _digest_bytes(serialized_inventory) != guard_report.get(
        "input_report_sha256"
    ):
        raise RQ3GuardRepairV2Error(
            "v2 guard report is not bound to proof inventory"
        )

    site = _target_site()
    source_path = cpython_root / site.source_file
    original_source = source_path.read_text()
    mutated_source = _delete_guard_from_macro(
        original_source, site.opcode, site.deleted_guard_uop
    )
    mutated_sha = _digest_bytes(mutated_source.encode())
    witnesses, witness_validation = _negative_witnesses(
        site, guard_report, project_root
    )
    session, mutated_rule = _extract_rule(
        cpython_root, mutated_source, site.opcode
    )
    plan = _positive_plan(proof_inventory, site.opcode)
    binding = plan["positive_proof_binding"]
    mutated_rule_sha = _rule_hash(mutated_rule)
    diagnosis = _diagnose(mutated_rule, witnesses)
    candidates = _state_position_candidates(
        mutated_source=mutated_source,
        mutated_source_sha256=mutated_sha,
        session=session,
        rule=mutated_rule,
        diagnosis=diagnosis,
    )

    evaluated: list[dict[str, Any]] = []
    artifacts: dict[str, str] = {}
    for candidate in candidates:
        result, patch = _evaluate_candidate(
            candidate,
            spec=site,
            mutated_source=mutated_source,
            original_source=original_source,
            cpython_root=cpython_root,
            project_root=project_root,
            plan=plan,
        )
        if patch is not None:
            name = f"repairs/{site.site_id}.{candidate.candidate_id[:12]}.patch"
            artifacts[name] = patch
            result["patch_artifact"] = name
            result["patch_sha256"] = _digest_bytes(patch.encode())
        else:
            result["patch_artifact"] = None
            result["patch_sha256"] = None
        evaluated.append(result)
    evaluated.sort(key=lambda candidate: str(candidate["candidate_id"]))
    proof_passed = [
        candidate
        for candidate in evaluated
        if candidate["proof_replay"]["status"] == "passed"
    ]
    target = {
        "mutation_id": site.site_id,
        "opcode": site.opcode,
        "source_file": site.source_file,
        "fault_class": site.fault_class,
        "study_partition": "post-heldout-followup-development",
        "predecessor_v1_outcome": {
            "repair_resolution": predecessor[0]["repair_resolution"],
            "candidate_count": predecessor[0]["candidate_count"],
        },
        "mutated_source_sha256": mutated_sha,
        "mutated_rule_sha256": mutated_rule_sha,
        "detected": mutated_rule_sha != binding.get("source_rule_sha256"),
        "negative_witness_inputs": witnesses,
        "negative_witness_validation": witness_validation,
        "diagnosis": diagnosis,
        "diagnosis_correct": diagnosis["kind"] == site.expected_diagnosis,
        "source_position_anchors": _macro_source_anchors(
            mutated_source, site.opcode
        ),
        "candidate_count": len(evaluated),
        "candidates": evaluated,
        "proof_passed_candidate_count": len(proof_passed),
        "repair_resolution": (
            "proof-replayed-repair"
            if len(proof_passed) == 1
            else "ambiguous-proof-repair"
            if len(proof_passed) > 1
            else "open"
        ),
        "exact_source_recovery": (
            len(proof_passed) == 1
            and bool(proof_passed[0]["exact_source_recovery"])
        ),
        "human_intervention_required": len(proof_passed) != 1,
    }
    artifact_manifest = [
        {
            "path": path,
            "sha256": _digest_bytes(content.encode()),
            "kind": "frozen-proof-bound-c-patch",
        }
        for path, content in sorted(artifacts.items())
    ]
    report: dict[str, Any] = {
        "schema_version": RQ3_V2_SCHEMA_VERSION,
        "evaluation_id": "",
        "study_label": "RQ3-state-placement-v2-followup",
        "study_partition": "post-heldout-followup-development",
        "corpus_id": RQ3_V2_CORPUS_ID,
        "repair_grammar_id": RQ3_V2_GRAMMAR_ID,
        "source_version": guard_report.get("source_version"),
        "source_commit": guard_report.get("source_commit"),
        "inputs": {
            "frozen_v1_evaluation_id": frozen_v1_report["evaluation_id"],
            "source_mutation_evaluation_id": source_mutation_report.get(
                "evaluation_id"
            ),
            "guard_report_id": guard_report.get("report_id"),
            "proof_inventory_file_sha256": _digest_bytes(
                serialized_inventory
            ),
        },
        "information_separation": {
            "repair_generator_allowed": [
                "mutated source",
                "raw extracted rule",
                "negative-witness counter names",
                "existing guard uop catalog from mutated source",
                "mutated macro uop boundaries",
            ],
            "repair_generator_withheld": [
                "original source",
                "injected source diff",
                "deleted guard uop identity",
                "positive proof binding",
            ],
            "grading_and_proof_gate_only": [
                "original source exact equality",
                "positive proof binding",
            ],
        },
        "target_spec": asdict(site),
        "case": target,
        "metrics": {
            "target_count": 1,
            "placement_count": len(target["source_position_anchors"]),
            "candidate_count": len(evaluated),
            "proof_passed_candidate_count": len(proof_passed),
            "published_patch_count": len(artifacts),
            "exact_source_recovery_count": int(
                bool(target["exact_source_recovery"])
            ),
            "human_intervention_count": int(
                bool(target["human_intervention_required"])
            ),
        },
        "artifacts": artifact_manifest,
        "claims": {
            "supported": (
                "post-heldout v2 repair of the one known v1 open state-guard case"
            ),
            "not_supported": [
                "unbiased held-out performance for grammar v2",
                "arbitrary state-guard repair",
                "new Rocq theorem synthesis",
                "runtime or performance correctness",
            ],
        },
    }
    report["evaluation_id"] = _identity(report)
    validate_rq3_guard_repair_v2_evaluation(report)
    return report, artifacts


def validate_rq3_guard_repair_v2_evaluation(
    report: dict[str, Any],
) -> None:
    if report.get("schema_version") != RQ3_V2_SCHEMA_VERSION:
        raise RQ3GuardRepairV2Error("unsupported RQ3 v2 schema")
    if report.get("corpus_id") != RQ3_V2_CORPUS_ID:
        raise RQ3GuardRepairV2Error("RQ3 v2 corpus id mismatch")
    if report.get("repair_grammar_id") != RQ3_V2_GRAMMAR_ID:
        raise RQ3GuardRepairV2Error("RQ3 v2 grammar id mismatch")
    if report.get("study_partition") != "post-heldout-followup-development":
        raise RQ3GuardRepairV2Error("RQ3 v2 study partition mismatch")
    if report.get("evaluation_id") != _identity(report):
        raise RQ3GuardRepairV2Error("RQ3 v2 report identity mismatch")
    inputs = report.get("inputs")
    if (
        not isinstance(inputs, dict)
        or inputs.get("frozen_v1_evaluation_id")
        != RQ3_V1_FROZEN_EVALUATION_ID
    ):
        raise RQ3GuardRepairV2Error("RQ3 v2 predecessor mismatch")
    case = report.get("case")
    if not isinstance(case, dict) or case.get("mutation_id") != RQ3_V2_TARGET_ID:
        raise RQ3GuardRepairV2Error("RQ3 v2 target mismatch")
    candidates = case.get("candidates")
    if not isinstance(candidates, list) or case.get("candidate_count") != len(
        candidates
    ):
        raise RQ3GuardRepairV2Error("RQ3 v2 candidate list malformed")
    passed = [
        candidate
        for candidate in candidates
        if isinstance(candidate, dict)
        and isinstance(candidate.get("proof_replay"), dict)
        and candidate["proof_replay"].get("status") == "passed"
    ]
    if len(passed) != case.get("proof_passed_candidate_count"):
        raise RQ3GuardRepairV2Error("RQ3 v2 proof count mismatch")
    for candidate in candidates:
        generation = candidate.get("generation")
        if (
            not isinstance(generation, dict)
            or generation.get("original_source_consulted") is not False
            or generation.get("mutation_diff_consulted") is not False
            or generation.get("deleted_guard_uop_consulted") is not False
            or generation.get("positive_proof_binding_consulted") is not False
        ):
            raise RQ3GuardRepairV2Error("RQ3 v2 information boundary changed")
        proof_passed = candidate["proof_replay"].get("status") == "passed"
        if bool(candidate.get("patch_published")) != proof_passed:
            raise RQ3GuardRepairV2Error("RQ3 v2 published an unproved patch")
    metrics = report.get("metrics")
    if (
        not isinstance(metrics, dict)
        or metrics.get("target_count") != 1
        or metrics.get("placement_count")
        != len(case.get("source_position_anchors", []))
        or metrics.get("candidate_count") != len(candidates)
        or metrics.get("proof_passed_candidate_count") != len(passed)
    ):
        raise RQ3GuardRepairV2Error("RQ3 v2 metrics mismatch")
    artifacts = report.get("artifacts")
    published = sum(bool(candidate["patch_published"]) for candidate in candidates)
    if (
        not isinstance(artifacts, list)
        or len(artifacts) != published
        or metrics.get("published_patch_count") != published
    ):
        raise RQ3GuardRepairV2Error("RQ3 v2 artifact manifest mismatch")
