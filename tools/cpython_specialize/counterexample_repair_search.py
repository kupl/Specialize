"""Bounded, proof-gated search for CPython specialization repairs."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
import re
from typing import Any

from .extractor import (
    ExtractionError,
    _extract_exits_and_guards,
    analyze_cpython,
    extract_from_session,
)
from .guard_repair_materialization import (
    GuardRepairMaterializationError,
    materialize_guard_repair,
    preflight_guard_insertion,
    validate_guard_report_identity,
)
from .ir import SpecializationRule, UopPart
from .templates.manifest import canonical_json


COUNTEREXAMPLE_REPAIR_SEARCH_SCHEMA_VERSION = 1
REPAIR_GRAMMAR_ID = "cpython-specialization-bounded-repair-search.v1"
RUNTIME_RESULT_SCHEMA_VERSION = 1


class CounterexampleRepairSearchError(RuntimeError):
    pass


@dataclass(frozen=True)
class _GuardCatalogEntry:
    uop: str
    condition: str
    exit_kind: str
    semantic_tokens: tuple[str, ...]


_IDENTIFIER = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
_STOP_TOKENS = {
    "and",
    "at",
    "bool",
    "false",
    "generic",
    "int",
    "is",
    "not",
    "none",
    "or",
    "py",
    "specialized",
    "state",
    "the",
    "true",
}


def _digest(value: object) -> str:
    return sha256(canonical_json(value).encode()).hexdigest()


def _is_sha256(value: object) -> bool:
    return (
        isinstance(value, str)
        and len(value) == 64
        and all(character in "0123456789abcdef" for character in value)
    )


def _semantic_tokens(*values: object) -> set[str]:
    result: set[str] = set()
    for value in values:
        for identifier in _IDENTIFIER.findall(str(value)):
            lowered = identifier.lower()
            if lowered not in _STOP_TOKENS and len(lowered) > 2:
                result.add(lowered)
            for component in lowered.split("_"):
                if component not in _STOP_TOKENS and len(component) > 2:
                    result.add(component)
    return result


def _failure_plans(inventory: dict[str, Any]) -> list[dict[str, Any]]:
    plans = inventory.get("plans")
    if not isinstance(plans, list):
        raise CounterexampleRepairSearchError(
            "proof inventory plan list is malformed"
        )
    failures = [
        plan
        for plan in plans
        if isinstance(plan, dict)
        and plan.get("proof_status") == "verification-failure-region"
        and isinstance(plan.get("failure_witness_binding"), dict)
    ]
    failures.sort(
        key=lambda plan: (
            str(plan.get("opcode")),
            str(plan.get("template_id")),
        )
    )
    return failures


def _guard_catalog(session: Any) -> tuple[_GuardCatalogEntry, ...]:
    entries: list[_GuardCatalogEntry] = []
    for uop_name, uop in sorted(session.analysis.uops.items()):
        try:
            _, guards = _extract_exits_and_guards([uop])
        except ExtractionError:
            continue
        if len(guards) != 1:
            continue
        guard = guards[0]
        entries.append(
            _GuardCatalogEntry(
                uop=uop_name,
                condition=guard.condition,
                exit_kind=guard.exit_kind,
                semantic_tokens=tuple(
                    sorted(_semantic_tokens(guard.condition, uop_name))
                ),
            )
        )
    return tuple(entries)


def _counter_risks(
    rule: SpecializationRule, state_predicate: str
) -> tuple[str, ...]:
    risks: set[str] = set()
    for part in rule.parts:
        if not isinstance(part, UopPart):
            continue
        for access in part.state_counter_accesses:
            counter = access.target.rsplit("->", 1)[-1]
            if access.delta < 0 and counter in state_predicate:
                risks.add(counter)
    return tuple(sorted(risks))


def _classification(
    plan: dict[str, Any], rule: SpecializationRule
) -> dict[str, Any]:
    binding = plan["failure_witness_binding"]
    state = str(
        binding.get("state_predicate")
        or plan.get("failure_state_predicate")
        or ""
    )
    generic = str(
        binding.get("generic_observation")
        or plan.get("failure_generic_observation")
        or ""
    )
    specialized = str(
        binding.get("specialized_observation")
        or plan.get("failure_specialized_observation")
        or ""
    )
    counters = _counter_risks(rule, state)
    witness_tokens = _semantic_tokens(
        state,
        generic,
        specialized,
        binding.get("guard_conditions", []),
    )
    if counters:
        kind = "missing-state-guard"
        evidence = {
            "decremented_state_counters": list(counters),
            "generic_observation": generic,
            "specialized_observation": specialized,
        }
    elif "version" in witness_tokens and (
        "cache" in witness_tokens or "cached" in witness_tokens
    ):
        kind = "stale-cache-version"
        evidence = {
            "version_tokens": sorted(
                token
                for token in witness_tokens
                if "version" in token or token in {"cache", "cached"}
            ),
            "generic_observation": generic,
            "specialized_observation": specialized,
        }
    elif rule.guards:
        kind = "insufficient-existing-guard"
        evidence = {
            "existing_guard_count": len(rule.guards),
            "existing_guard_uops": sorted({guard.uop for guard in rule.guards}),
            "generic_observation": generic,
            "specialized_observation": specialized,
        }
    else:
        kind = "missing-deopt-region"
        evidence = {
            "generic_observation": generic,
            "specialized_observation": specialized,
        }
    return {
        "kind": kind,
        "method": "source-ir-and-structured-witness-v1",
        "state_predicate": state,
        "witness_tokens": sorted(witness_tokens),
        "evidence": evidence,
    }


def _counterexample_id(plan: dict[str, Any]) -> str:
    binding = plan["failure_witness_binding"]
    return _digest(
        {
            "source_commit": plan.get("source_commit"),
            "opcode": plan.get("opcode"),
            "template_id": plan.get("template_id"),
            "nsir_fingerprint": plan.get("nsir_fingerprint"),
            "failure_evidence_bundle_sha256": plan.get(
                "failure_evidence_bundle_sha256"
            ),
            "failure_witness_binding": binding,
        }
    )


def _existing_guard_proposals(
    *,
    counterexample_id: str,
    opcode: str,
    rule: SpecializationRule,
    classification: dict[str, Any],
    catalog: tuple[_GuardCatalogEntry, ...],
) -> list[dict[str, Any]]:
    existing = {
        part.name for part in rule.parts if isinstance(part, UopPart)
    }
    witness_tokens = set(classification["witness_tokens"])
    risk_counters = set(
        classification["evidence"].get("decremented_state_counters", [])
    )
    scored: list[tuple[int, _GuardCatalogEntry]] = []
    for entry in catalog:
        if entry.uop in existing:
            continue
        entry_tokens = set(entry.semantic_tokens)
        overlap = witness_tokens & entry_tokens
        score = len(overlap)
        if risk_counters:
            matched_counters = {
                counter
                for counter in risk_counters
                if counter in entry.condition
            }
            if not matched_counters:
                continue
            score += 20 * len(matched_counters)
        elif classification["kind"] == "stale-cache-version":
            if "version" not in entry_tokens:
                continue
            score += 8
        elif score < 2:
            continue
        scored.append((score, entry))
    scored.sort(key=lambda item: (-item[0], item[1].uop))
    proposals: list[dict[str, Any]] = []
    for relevance, entry in scored[:3]:
        placement = (
            "before-python-frame-transfer"
            if classification["kind"] == "missing-state-guard"
            else "before-fast-action"
        )
        mutation_kind = (
            "insert-cache-version-guard"
            if classification["kind"] == "stale-cache-version"
            else "insert-existing-guard"
        )
        source_contract = {
            "uop": entry.uop,
            "exit_condition": entry.condition,
            "placement": placement,
        }
        payload = {
            "counterexample_id": counterexample_id,
            "opcode": opcode,
            "mutation_kind": mutation_kind,
            "source_contract": source_contract,
            "relevance": relevance,
        }
        proposals.append(
            {
                "candidate_id": _digest(payload),
                **payload,
                "generation": {
                    "grammar_rule": mutation_kind,
                    "method": "existing-source-guard-enumeration",
                    "semantic_overlap_score": relevance,
                    "requires_new_uop_definition": False,
                },
                "expected_effect": (
                    "deoptimize before the unsafe specialized action when "
                    "the inserted source guard exits"
                ),
            }
        )
    return proposals


def _abstract_proposals(
    *,
    counterexample_id: str,
    opcode: str,
    rule: SpecializationRule,
    classification: dict[str, Any],
) -> list[dict[str, Any]]:
    proposals: list[dict[str, Any]] = []
    if classification["kind"] == "insufficient-existing-guard":
        payload = {
            "counterexample_id": counterexample_id,
            "opcode": opcode,
            "mutation_kind": "strengthen-guard-condition",
            "source_contract": None,
            "witness_exclusion_predicate": classification["state_predicate"],
            "target_guard_uops": sorted({guard.uop for guard in rule.guards}),
        }
        proposals.append(
            {
                "candidate_id": _digest(payload),
                **payload,
                "generation": {
                    "grammar_rule": "strengthen-guard-condition",
                    "method": "witness-exclusion-obligation",
                    "requires_new_uop_definition": True,
                },
                "expected_effect": "exclude the witnessed false-acceptance region",
            }
        )
    payload = {
        "counterexample_id": counterexample_id,
        "opcode": opcode,
        "mutation_kind": "deopt-on-witness-region",
        "source_contract": None,
        "witness_deopt_predicate": classification["state_predicate"],
        "placement": "before-fast-action",
    }
    proposals.append(
        {
            "candidate_id": _digest(payload),
            **payload,
            "generation": {
                "grammar_rule": "deopt-on-witness-region",
                "method": "conservative-fallback-candidate",
                "requires_new_uop_definition": True,
            },
            "expected_effect": (
                "fall back to the generic opcode on the witnessed unsafe region"
            ),
        }
    )
    return proposals


def _proof_match(
    guard_report: dict[str, Any], proposal: dict[str, Any]
) -> dict[str, Any] | None:
    source_contract = proposal.get("source_contract")
    if not isinstance(source_contract, dict):
        return None
    matches: list[dict[str, Any]] = []
    for candidate in guard_report.get("guard_strengthening_candidates", []):
        if not isinstance(candidate, dict):
            continue
        guard = candidate.get("added_source_guard")
        if (
            candidate.get("opcode") == proposal.get("opcode")
            and isinstance(guard, dict)
            and guard.get("uop") == source_contract.get("uop")
            and guard.get("exit_condition")
            == source_contract.get("exit_condition")
            and guard.get("placement") == source_contract.get("placement")
        ):
            matches.append(candidate)
    if len(matches) > 1:
        raise CounterexampleRepairSearchError(
            f"multiple proof candidates match {proposal['candidate_id']}"
        )
    return matches[0] if matches else None


def _runtime_results(value: dict[str, Any] | None) -> dict[str, dict[str, Any]]:
    if value is None:
        return {}
    if value.get("schema_version") != RUNTIME_RESULT_SCHEMA_VERSION:
        raise CounterexampleRepairSearchError(
            "unsupported repair runtime-result schema"
        )
    results = value.get("results")
    if not isinstance(results, list):
        raise CounterexampleRepairSearchError(
            "repair runtime-result list is malformed"
        )
    indexed: dict[str, dict[str, Any]] = {}
    for result in results:
        candidate_id = (
            result.get("candidate_id") if isinstance(result, dict) else None
        )
        if (
            not _is_sha256(candidate_id)
            or candidate_id in indexed
            or result.get("correctness") not in {"passed", "failed"}
        ):
            raise CounterexampleRepairSearchError(
                "repair runtime result is malformed or duplicated"
            )
        ratio = result.get("throughput_ratio")
        if ratio is not None and (
            not isinstance(ratio, (int, float)) or ratio <= 0
        ):
            raise CounterexampleRepairSearchError(
                "repair throughput ratio must be positive"
            )
        indexed[candidate_id] = result
    return indexed


def _rank(
    proposal: dict[str, Any],
    *,
    proof_status: str,
    source_status: str,
    source_changed_lines: int | None,
    runtime: dict[str, Any] | None,
) -> dict[str, Any]:
    components = {
        "kernel_proof": 500 if proof_status == "passed" else 0,
        "source_preflight": 80 if source_status == "passed" else 0,
        "runtime_correctness": 0,
        "performance": 0,
        "patch_size": -(source_changed_lines or 0),
        "conservatism": (
            -40
            if proposal["mutation_kind"] == "deopt-on-witness-region"
            else -10
            if proposal["mutation_kind"] == "strengthen-guard-condition"
            else -5
        ),
    }
    runtime_status = "not-assessed"
    if runtime is not None:
        runtime_status = str(runtime["correctness"])
        components["runtime_correctness"] = (
            250 if runtime_status == "passed" else -1000
        )
        ratio = runtime.get("throughput_ratio")
        if isinstance(ratio, (int, float)):
            components["performance"] = max(
                -50, min(50, round((float(ratio) - 1.0) * 100))
            )
    score = sum(components.values())
    return {
        "score": score,
        "components": components,
        "runtime_status": runtime_status,
        "eligible_for_runtime_evaluation": (
            proof_status == "passed"
            and source_status == "passed"
            and runtime_status != "failed"
        ),
        "eligible_for_application": (
            proof_status == "passed"
            and source_status == "passed"
            and runtime_status == "passed"
        ),
    }


def _artifact(
    artifacts: dict[str, str], relative_path: str, content: str
) -> None:
    path = Path(relative_path)
    if path.is_absolute() or ".." in path.parts or relative_path in artifacts:
        raise CounterexampleRepairSearchError(
            f"unsafe or duplicate repair artifact path: {relative_path}"
        )
    artifacts[relative_path] = content


def _manifest_text(value: dict[str, Any]) -> str:
    return json.dumps(value, indent=2, sort_keys=True) + "\n"


def _evaluate_proposal(
    proposal: dict[str, Any],
    *,
    guard_report: dict[str, Any],
    project_root: Path,
    baseline_root: Path,
    runtime_index: dict[str, dict[str, Any]],
    artifacts: dict[str, str],
) -> dict[str, Any]:
    source_contract = proposal.get("source_contract")
    preflight: dict[str, Any] | None = None
    source_status = "not-source-lowerable"
    source_diagnostic: str | None = None
    if isinstance(source_contract, dict):
        try:
            preflight, _ = preflight_guard_insertion(
                baseline_root,
                {
                    "adapter_kind": "bounded-repair-search",
                    "opcode": proposal["opcode"],
                    "added_source_guard": source_contract,
                },
            )
            source_status = "passed"
        except (ExtractionError, GuardRepairMaterializationError, OSError) as error:
            source_status = "failed"
            source_diagnostic = str(error)

    proof_candidate = _proof_match(guard_report, proposal)
    proof_status = "required"
    proof: dict[str, Any] | None = None
    materialization: dict[str, Any] | None = None
    status = "proof-required"
    if proof_candidate is not None:
        evidence = proof_candidate.get("evidence")
        proof_status = (
            "passed"
            if proof_candidate.get("status") == "proved"
            and isinstance(evidence, dict)
            and evidence.get("kernel_status") == "passed"
            else "open"
        )
        proof = {
            "repair_id": proof_candidate.get("repair_id"),
            "status": proof_status,
            "theorem": (
                evidence.get("theorem") if isinstance(evidence, dict) else None
            ),
            "evidence_id": (
                evidence.get("evidence_id")
                if isinstance(evidence, dict)
                else None
            ),
            "kernel_artifact_sha256": (
                evidence.get("kernel_artifact_sha256")
                if isinstance(evidence, dict)
                else None
            ),
        }
        if proof_status == "passed" and source_status == "passed":
            manifest, patch = materialize_guard_repair(
                guard_report,
                str(proof_candidate["repair_id"]),
                baseline_root,
                project_root=project_root,
            )
            stem = (
                f"{str(proposal['opcode']).lower()}."
                f"{str(proposal['candidate_id'])[:12]}"
            )
            manifest_name = f"proved/{stem}.repair.json"
            patch_name = f"proved/{stem}.repair.patch"
            _artifact(artifacts, manifest_name, _manifest_text(manifest))
            _artifact(artifacts, patch_name, patch)
            materialization = {
                "manifest": manifest_name,
                "manifest_sha256": sha256(
                    _manifest_text(manifest).encode()
                ).hexdigest(),
                "patch": patch_name,
                "patch_sha256": sha256(patch.encode()).hexdigest(),
                "status": manifest.get("status"),
            }
            status = "materialized-not-runtime-validated"
        elif proof_status == "open":
            status = "proof-open"
        else:
            status = "source-preflight-failed"
    elif source_status == "failed":
        status = "source-preflight-failed"

    runtime = runtime_index.get(str(proposal["candidate_id"]))
    changed_lines = (
        preflight.get("patch_changed_lines")
        if isinstance(preflight, dict)
        else None
    )
    ranking = _rank(
        proposal,
        proof_status=proof_status,
        source_status=source_status,
        source_changed_lines=(
            int(changed_lines) if isinstance(changed_lines, int) else None
        ),
        runtime=runtime,
    )
    return {
        **proposal,
        "status": status,
        "source_validation": {
            "status": source_status,
            "diagnostic": source_diagnostic,
            "preflight": preflight,
            "unproved_patch_emitted": False,
        },
        "proof": proof,
        "runtime_evaluation": (
            runtime
            if runtime is not None
            else {"correctness": "not-assessed"}
        ),
        "ranking": ranking,
        "materialization": materialization,
    }


def build_counterexample_repair_search(
    proof_inventory: dict[str, Any],
    guard_report: dict[str, Any],
    *,
    project_root: Path,
    baseline_root: Path,
    runtime_results: dict[str, Any] | None = None,
) -> tuple[dict[str, Any], dict[str, str]]:
    """Classify failures, enumerate bounded repairs, and publish proved diffs."""

    validate_guard_report_identity(guard_report)
    project_root = project_root.resolve()
    baseline_root = baseline_root.resolve()
    runtime_index = _runtime_results(runtime_results)
    session = analyze_cpython(baseline_root)
    catalog = _guard_catalog(session)
    artifacts: dict[str, str] = {}
    counterexamples: list[dict[str, Any]] = []
    for plan in _failure_plans(proof_inventory):
        opcode = str(plan.get("opcode"))
        try:
            rule = extract_from_session(session, opcode)
        except ExtractionError as error:
            counterexamples.append(
                {
                    "counterexample_id": _counterexample_id(plan),
                    "opcode": opcode,
                    "template_id": plan.get("template_id"),
                    "classification": {
                        "kind": "extraction-unavailable",
                        "diagnostic": str(error),
                    },
                    "candidates": [],
                    "resolution": "open-obligation",
                }
            )
            continue
        counterexample_id = _counterexample_id(plan)
        classification = _classification(plan, rule)
        proposals = _existing_guard_proposals(
            counterexample_id=counterexample_id,
            opcode=opcode,
            rule=rule,
            classification=classification,
            catalog=catalog,
        )
        proposals.extend(
            _abstract_proposals(
                counterexample_id=counterexample_id,
                opcode=opcode,
                rule=rule,
                classification=classification,
            )
        )
        evaluated = [
            _evaluate_proposal(
                proposal,
                guard_report=guard_report,
                project_root=project_root,
                baseline_root=baseline_root,
                runtime_index=runtime_index,
                artifacts=artifacts,
            )
            for proposal in proposals
        ]
        evaluated.sort(
            key=lambda candidate: (
                -int(candidate["ranking"]["score"]),
                str(candidate["candidate_id"]),
            )
        )
        resolved = any(
            candidate["proof"] is not None
            and candidate["proof"]["status"] == "passed"
            and candidate["source_validation"]["status"] == "passed"
            for candidate in evaluated
        )
        counterexamples.append(
            {
                "counterexample_id": counterexample_id,
                "opcode": opcode,
                "template_id": plan.get("template_id"),
                "failure_evidence_bundle_sha256": plan.get(
                    "failure_evidence_bundle_sha256"
                ),
                "classification": classification,
                "candidates": evaluated,
                "resolution": (
                    "proved-candidate-materialized"
                    if resolved
                    else "open-obligation"
                ),
            }
        )

    all_candidates = [
        candidate
        for counterexample in counterexamples
        for candidate in counterexample["candidates"]
    ]
    candidate_ids = {
        str(candidate["candidate_id"]) for candidate in all_candidates
    }
    unknown_runtime_ids = sorted(set(runtime_index) - candidate_ids)
    if unknown_runtime_ids:
        raise CounterexampleRepairSearchError(
            "runtime results reference unknown repair candidates: "
            + ", ".join(unknown_runtime_ids)
        )
    statuses = Counter(
        str(candidate["status"]) for candidate in all_candidates
    )
    classifications = Counter(
        str(counterexample["classification"]["kind"])
        for counterexample in counterexamples
    )
    report: dict[str, Any] = {
        "schema_version": COUNTEREXAMPLE_REPAIR_SEARCH_SCHEMA_VERSION,
        "search_id": "",
        "repair_grammar_id": REPAIR_GRAMMAR_ID,
        "source_version": guard_report.get("source_version"),
        "source_commit": guard_report.get("source_commit"),
        "proof_inventory_sha256": _digest(proof_inventory),
        "guard_report_id": guard_report.get("report_id"),
        "guard_report_sha256": _digest(guard_report),
        "runtime_results_sha256": (
            _digest(runtime_results) if runtime_results is not None else None
        ),
        "grammar": {
            "candidate_kinds": [
                "insert-existing-guard",
                "strengthen-guard-condition",
                "deopt-on-witness-region",
                "insert-cache-version-guard",
            ],
            "existing_guard_catalog_size": len(catalog),
            "maximum_enumerated_existing_guards_per_counterexample": 3,
        },
        "summary": {
            "counterexamples": len(counterexamples),
            "resolved": sum(
                counterexample["resolution"]
                == "proved-candidate-materialized"
                for counterexample in counterexamples
            ),
            "open_obligations": sum(
                counterexample["resolution"] == "open-obligation"
                for counterexample in counterexamples
            ),
            "candidates": len(all_candidates),
            "candidate_statuses": dict(sorted(statuses.items())),
            "classifications": dict(sorted(classifications.items())),
            "published_proved_artifacts": len(artifacts),
        },
        "safety": {
            "bounded_candidate_grammar": True,
            "kernel_proof_required_for_patch_publication": True,
            "unproved_patch_publication": False,
            "runtime_evaluation_required_before_upstream": True,
            "automatic_application": False,
        },
        "counterexamples": counterexamples,
    }
    report["search_id"] = _digest(report)
    validate_counterexample_repair_search(report, artifacts=artifacts)
    return report, artifacts


def validate_counterexample_repair_search(
    report: dict[str, Any], *, artifacts: dict[str, str] | None = None
) -> None:
    if (
        report.get("schema_version")
        != COUNTEREXAMPLE_REPAIR_SEARCH_SCHEMA_VERSION
    ):
        raise CounterexampleRepairSearchError(
            "unsupported counterexample-repair-search schema"
        )
    expected = dict(report)
    expected["search_id"] = ""
    if report.get("search_id") != _digest(expected):
        raise CounterexampleRepairSearchError(
            "counterexample-repair-search identity mismatch"
        )
    safety = report.get("safety")
    if (
        not isinstance(safety, dict)
        or safety.get("bounded_candidate_grammar") is not True
        or safety.get("kernel_proof_required_for_patch_publication") is not True
        or safety.get("unproved_patch_publication") is not False
        or safety.get("automatic_application") is not False
    ):
        raise CounterexampleRepairSearchError(
            "counterexample-repair-search safety policy changed"
        )
    counterexamples = report.get("counterexamples")
    summary = report.get("summary")
    if not isinstance(counterexamples, list) or not isinstance(summary, dict):
        raise CounterexampleRepairSearchError(
            "counterexample-repair-search body is malformed"
        )
    candidates = [
        candidate
        for counterexample in counterexamples
        if isinstance(counterexample, dict)
        for candidate in counterexample.get("candidates", [])
        if isinstance(candidate, dict)
    ]
    if (
        summary.get("counterexamples") != len(counterexamples)
        or summary.get("candidates") != len(candidates)
        or summary.get("resolved")
        != sum(
            counterexample.get("resolution")
            == "proved-candidate-materialized"
            for counterexample in counterexamples
            if isinstance(counterexample, dict)
        )
        or summary.get("open_obligations")
        != sum(
            counterexample.get("resolution") == "open-obligation"
            for counterexample in counterexamples
            if isinstance(counterexample, dict)
        )
    ):
        raise CounterexampleRepairSearchError(
            "counterexample-repair-search counts are malformed"
        )
    artifact_paths: list[str] = []
    candidate_ids: list[str] = []
    for candidate in candidates:
        candidate_id = candidate.get("candidate_id")
        if not _is_sha256(candidate_id):
            raise CounterexampleRepairSearchError(
                "counterexample repair candidate id is malformed"
            )
        candidate_ids.append(str(candidate_id))
        materialization = candidate.get("materialization")
        proof = candidate.get("proof")
        source = candidate.get("source_validation")
        if materialization is not None:
            if (
                not isinstance(proof, dict)
                or proof.get("status") != "passed"
                or not isinstance(source, dict)
                or source.get("status") != "passed"
            ):
                raise CounterexampleRepairSearchError(
                    "unproved repair materialization was published"
                )
            artifact_paths.extend(
                [
                    str(materialization.get("manifest")),
                    str(materialization.get("patch")),
                ]
            )
        if (
            isinstance(source, dict)
            and source.get("unproved_patch_emitted") is not False
        ):
            raise CounterexampleRepairSearchError(
                "unproved repair patch escaped preflight"
            )
    if len(artifact_paths) != len(set(artifact_paths)):
        raise CounterexampleRepairSearchError(
            "counterexample repair artifact path is duplicated"
        )
    if len(candidate_ids) != len(set(candidate_ids)):
        raise CounterexampleRepairSearchError(
            "counterexample repair candidate id is duplicated"
        )
    if summary.get("published_proved_artifacts") != len(artifact_paths):
        raise CounterexampleRepairSearchError(
            "counterexample repair artifact count is malformed"
        )
    if artifacts is not None:
        if set(artifact_paths) != set(artifacts):
            raise CounterexampleRepairSearchError(
                "counterexample repair artifact set differs"
            )
        for candidate in candidates:
            materialization = candidate.get("materialization")
            if not isinstance(materialization, dict):
                continue
            manifest_name = str(materialization["manifest"])
            patch_name = str(materialization["patch"])
            if sha256(artifacts[manifest_name].encode()).hexdigest() != (
                materialization.get("manifest_sha256")
            ):
                raise CounterexampleRepairSearchError(
                    "counterexample repair manifest hash mismatch"
                )
            if sha256(artifacts[patch_name].encode()).hexdigest() != (
                materialization.get("patch_sha256")
            ):
                raise CounterexampleRepairSearchError(
                    "counterexample repair patch hash mismatch"
                )
