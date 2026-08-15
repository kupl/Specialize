"""Frozen held-out evaluation of v2 guard/source-position enumeration."""

from __future__ import annotations

from collections import Counter
from dataclasses import asdict
import json
from pathlib import Path
import re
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
    _negative_witnesses,
    _positive_plan,
    _rule_hash,
    _semantic_tokens,
)
from .rq3_guard_repair_expanded_evaluation import (
    _GuardSite,
    _delete_guard_from_macro,
    validate_rq3_expanded_evaluation,
)
from .rq3_guard_repair_v2_evaluation import (
    validate_rq3_guard_repair_v2_evaluation,
)
from .templates.source_mutation_evaluation import (
    validate_source_mutation_evaluation,
)


RQ3_V21_SCHEMA_VERSION = 1
RQ3_V21_CORPUS_ID = "cpython-3.15-rq3-guard-position-heldout.v1"
RQ3_V21_GRAMMAR_ID = "semantic-guard-source-occurrence-enumeration.v2.1"
RQ3_V1_FROZEN_ID = (
    "4494d8531e9b6d8924c9f6a643622940dfd7ef7265863a18c6cb516d716ff44d"
)
RQ3_V2_FOLLOWUP_ID = (
    "a52b55a1b922910447e02f9b44d4bc0f3c469a35cb159468efcef2279302307e"
)


class RQ3V21GeneralizationError(RQ3GuardRepairEvaluationError):
    pass


# Frozen before the first candidate/proof run.  Every opcode is absent from the
# 15-target v1 corpus, has a kernel-passed conjunct-deletion witness, and has a
# validated positive proof binding in the frozen inventory.
_HELDOUT_TARGETS = (
    _GuardSite(
        "v21-pep523-binary-subscr-getitem",
        "pep523-guard-deletion",
        "BINARY_OP_SUBSCR_GETITEM",
        "_CHECK_PEP_523",
        ("500acfae4b4e0ef769f8924fa796e6f1e8c551aac3b420c4fd86a09228ae5791",),
        "missing-semantic-guard",
    ),
    _GuardSite(
        "v21-recursion-method-descriptor-noargs",
        "recursion-limit-guard-deletion",
        "CALL_METHOD_DESCRIPTOR_NOARGS",
        "_CHECK_RECURSION_LIMIT",
        ("3ab027eb21e8a7b58839b2499cb59b9cce1e12b8399dc843796f36ff75e5baa9",),
        "missing-semantic-guard",
    ),
    _GuardSite(
        "v21-recursion-method-descriptor-o",
        "recursion-limit-guard-deletion",
        "CALL_METHOD_DESCRIPTOR_O",
        "_CHECK_RECURSION_LIMIT",
        ("db398c797633bb6c73f119614a3c0da0934f8561022210732c38292851b5dfae",),
        "missing-semantic-guard",
    ),
    _GuardSite(
        "v21-pep523-for-iter-gen",
        "pep523-guard-deletion",
        "FOR_ITER_GEN",
        "_CHECK_PEP_523",
        ("3d337a3a3abbd6fb84c8a1a16ef4d88bcf944cdc972dc2dcdd4462c242bead5b",),
        "missing-semantic-guard",
    ),
    _GuardSite(
        "v21-pep523-load-attr-getattribute-overridden",
        "pep523-guard-deletion",
        "LOAD_ATTR_GETATTRIBUTE_OVERRIDDEN",
        "_CHECK_PEP_523",
        ("0a56a78d09ec7ae59a54a25839d1887a2b952943020abfd45a14659abe84a08d",),
        "missing-semantic-guard",
    ),
    _GuardSite(
        "v21-pep523-load-attr-property",
        "pep523-guard-deletion",
        "LOAD_ATTR_PROPERTY",
        "_CHECK_PEP_523",
        ("628658f069fe2e4d549891856bd649d67597ba98bb2574a23a5ec6ded5caf126",),
        "missing-semantic-guard",
    ),
    _GuardSite(
        "v21-pep523-send-gen",
        "pep523-guard-deletion",
        "SEND_GEN",
        "_CHECK_PEP_523",
        ("5a5441edb7dbfb050adc113e1550c26703da6191b3ea6748aef308c7cd47b2ba",),
        "missing-semantic-guard",
    ),
)


_MACRO_TERM = re.compile(
    r"(?m)^(?P<indent>[ \t]*)"
    r"(?P<anchor>[A-Za-z_][A-Za-z0-9_/]*)"
    r"[ \t]*(?:[+;])(?:[ \t]*//.*)?$"
)


def _identity(report: dict[str, Any]) -> str:
    payload = dict(report)
    payload.pop("evaluation_id", None)
    return _digest(payload)


def _macro_block(source: str, opcode: str) -> tuple[int, int, str]:
    start_token = f"        macro({opcode}) =\n"
    start = source.find(start_token)
    if start < 0 or source.find(start_token, start + 1) >= 0:
        raise RQ3V21GeneralizationError(
            f"expected one multiline macro for {opcode}"
        )
    end = source.find(";", start)
    if end < 0:
        raise RQ3V21GeneralizationError(f"unterminated macro {opcode}")
    end += 1
    return start, end, source[start:end]


def _macro_source_positions(source: str, opcode: str) -> list[dict[str, Any]]:
    _start, _end, block = _macro_block(source, opcode)
    occurrences: Counter[str] = Counter()
    positions: list[dict[str, Any]] = []
    for index, match in enumerate(_MACRO_TERM.finditer(block)):
        anchor = match.group("anchor")
        occurrence = occurrences[anchor]
        occurrences[anchor] += 1
        positions.append(
            {
                "position_index": index,
                "anchor_uop": anchor,
                "anchor_occurrence": occurrence,
                "position_id": f"{anchor}#{occurrence}",
            }
        )
    if not positions:
        raise RQ3V21GeneralizationError(
            f"macro has no source positions: {opcode}"
        )
    return positions


def _insert_guard_at_position(
    source: str,
    opcode: str,
    guard_uop: str,
    position_index: int,
) -> str:
    start, end, block = _macro_block(source, opcode)
    matches = list(_MACRO_TERM.finditer(block))
    if position_index < 0 or position_index >= len(matches):
        raise RQ3V21GeneralizationError(
            f"invalid macro position {position_index} for {opcode}"
        )
    match = matches[position_index]
    insertion = f"{match.group('indent')}{guard_uop} +\n"
    repaired = block[: match.start()] + insertion + block[match.start() :]
    return source[:start] + repaired + source[end:]


def _guard_position_candidates(
    *,
    mutated_source: str,
    mutated_source_sha256: str,
    session: Any,
    rule: Any,
    diagnosis: dict[str, Any],
) -> list[_RepairCandidate]:
    """Select guards by witness features and enumerate physical positions."""

    witness_tokens = set(
        diagnosis["basis"].get("negative_witness_semantic_tokens", [])
    )
    existing = {
        part.name for part in rule.parts if isinstance(part, UopPart)
    }
    scored = [
        (
            len(
                witness_tokens
                & _semantic_tokens(entry["condition"], entry["uop"])
            ),
            entry,
        )
        for entry in _guard_catalog(session)
        if entry["uop"] not in existing
    ]
    scored = [item for item in scored if item[0] > 0]
    scored.sort(key=lambda item: (-item[0], str(item[1]["uop"])))
    if not scored:
        return []
    max_score = scored[0][0]
    selected = [item for item in scored if item[0] == max_score][:4]
    positions = _macro_source_positions(mutated_source, rule.name)
    result: list[_RepairCandidate] = []
    for relevance, entry in selected:
        for position in positions:
            repaired = _insert_guard_at_position(
                mutated_source,
                rule.name,
                entry["uop"],
                int(position["position_index"]),
            )
            generation = {
                "grammar_rule": "semantic-guard-source-occurrence-enumeration",
                "method": (
                    "negative-witness-features-to-existing-guard-and-physical-position"
                ),
                "guard_uop": entry["uop"],
                "guard_condition": entry["condition"],
                "semantic_overlap_score": relevance,
                **position,
                "guard_catalog_candidates": len(selected),
                "placement_candidates": len(positions),
                "original_source_consulted": False,
                "mutation_diff_consulted": False,
                "deleted_guard_uop_consulted": False,
                "positive_proof_binding_consulted": False,
            }
            result.append(
                _candidate(
                    mutated_source_sha256=mutated_source_sha256,
                    mutation_kind=(
                        "semantic-guard-source-occurrence-enumeration"
                    ),
                    generation=generation,
                    repaired_source=repaired,
                )
            )
    return sorted(result, key=lambda candidate: candidate.candidate_id)


def build_rq3_v21_generalization_evaluation(
    cpython_root: Path,
    project_root: Path,
    source_mutation_report: dict[str, Any],
    guard_report: dict[str, Any],
    proof_inventory: dict[str, Any],
    frozen_v1_report: dict[str, Any],
    v2_followup_report: dict[str, Any],
) -> tuple[dict[str, Any], dict[str, str]]:
    """Run the frozen seven-site v2.1 held-out corpus."""

    cpython_root = cpython_root.resolve()
    project_root = project_root.resolve()
    validate_source_mutation_evaluation(source_mutation_report)
    validate_guard_report_identity(guard_report)
    validate_rq3_expanded_evaluation(frozen_v1_report)
    validate_rq3_guard_repair_v2_evaluation(v2_followup_report)
    if frozen_v1_report.get("evaluation_id") != RQ3_V1_FROZEN_ID:
        raise RQ3V21GeneralizationError("v2.1 v1 predecessor mismatch")
    if v2_followup_report.get("evaluation_id") != RQ3_V2_FOLLOWUP_ID:
        raise RQ3V21GeneralizationError("v2.1 v2 predecessor mismatch")
    prior_opcodes = {
        str(case.get("opcode"))
        for case in frozen_v1_report["cases"]
        if case.get("role") == "guard-repair-target"
    }
    selected_opcodes = {site.opcode for site in _HELDOUT_TARGETS}
    if prior_opcodes & selected_opcodes:
        raise RQ3V21GeneralizationError(
            "v2.1 held-out macro overlaps a v1 repair target"
        )
    serialized_inventory = (
        json.dumps(proof_inventory, indent=2, sort_keys=True) + "\n"
    ).encode()
    if _digest_bytes(serialized_inventory) != guard_report.get(
        "input_report_sha256"
    ):
        raise RQ3V21GeneralizationError(
            "v2.1 guard report is not bound to proof inventory"
        )

    original_source = (cpython_root / "Python" / "bytecodes.c").read_text()
    results: list[dict[str, Any]] = []
    artifacts: dict[str, str] = {}
    mutated_hashes: set[str] = set()
    for site in _HELDOUT_TARGETS:
        mutated_source = _delete_guard_from_macro(
            original_source, site.opcode, site.deleted_guard_uop
        )
        mutated_sha = _digest_bytes(mutated_source.encode())
        if mutated_sha in mutated_hashes:
            raise RQ3V21GeneralizationError(
                f"duplicate v2.1 mutation {site.site_id}"
            )
        mutated_hashes.add(mutated_sha)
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
        generation_error: dict[str, str] | None = None
        try:
            candidates = _guard_position_candidates(
                mutated_source=mutated_source,
                mutated_source_sha256=mutated_sha,
                session=session,
                rule=mutated_rule,
                diagnosis=diagnosis,
            )
        except RQ3GuardRepairEvaluationError as error:
            candidates = []
            generation_error = {
                "type": type(error).__name__,
                "message": str(error),
            }
        evaluated: list[dict[str, Any]] = []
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
                name = (
                    f"repairs/{site.site_id}."
                    f"{candidate.candidate_id[:12]}.patch"
                )
                artifacts[name] = patch
                result["patch_artifact"] = name
                result["patch_sha256"] = _digest_bytes(patch.encode())
            else:
                result["patch_artifact"] = None
                result["patch_sha256"] = None
            evaluated.append(result)
        evaluated.sort(key=lambda candidate: str(candidate["candidate_id"]))
        passed = [
            candidate
            for candidate in evaluated
            if candidate["proof_replay"]["status"] == "passed"
        ]
        results.append(
            {
                "mutation_id": site.site_id,
                "opcode": site.opcode,
                "source_file": site.source_file,
                "physical_source_site": (
                    f"macro({site.opcode})::{site.deleted_guard_uop}"
                ),
                "fault_class": site.fault_class,
                "partition": "held-out-v2.1",
                "mutated_source_sha256": mutated_sha,
                "mutated_rule_sha256": mutated_rule_sha,
                "detected": (
                    mutated_rule_sha != binding.get("source_rule_sha256")
                ),
                "negative_witness_inputs": witnesses,
                "negative_witness_validation": witness_validation,
                "diagnosis": diagnosis,
                "expected_diagnosis": site.expected_diagnosis,
                "diagnosis_correct": (
                    diagnosis["kind"] == site.expected_diagnosis
                ),
                "source_positions": _macro_source_positions(
                    mutated_source, site.opcode
                ),
                "candidate_generation_error": generation_error,
                "candidate_count": len(evaluated),
                "candidates": evaluated,
                "proof_passed_candidate_count": len(passed),
                "repair_resolution": (
                    "proof-replayed-repair"
                    if len(passed) == 1
                    else "ambiguous-proof-repair"
                    if len(passed) > 1
                    else "open"
                ),
                "exact_source_recovery": (
                    len(passed) == 1
                    and bool(passed[0]["exact_source_recovery"])
                ),
                "human_intervention_required": len(passed) != 1,
            }
        )

    count = len(results)
    metrics = {
        "target_count": count,
        "unique_macro_count": len({case["opcode"] for case in results}),
        "fault_class_count": len({case["fault_class"] for case in results}),
        "detection_count": sum(bool(case["detected"]) for case in results),
        "negative_witness_count": sum(
            bool(case["negative_witness_validation"])
            and all(
                witness["status"] == "passed"
                for witness in case["negative_witness_validation"]
            )
            for case in results
        ),
        "diagnosis_count": sum(
            bool(case["diagnosis_correct"]) for case in results
        ),
        "candidate_generation_count": sum(
            case["candidate_count"] > 0 for case in results
        ),
        "proof_repair_count": sum(
            case["repair_resolution"] == "proof-replayed-repair"
            for case in results
        ),
        "exact_source_recovery_count": sum(
            bool(case["exact_source_recovery"]) for case in results
        ),
        "human_intervention_count": sum(
            bool(case["human_intervention_required"]) for case in results
        ),
        "source_position_count": sum(
            len(case["source_positions"]) for case in results
        ),
        "candidate_count": sum(
            int(case["candidate_count"]) for case in results
        ),
        "published_patch_count": len(artifacts),
        "by_fault_class": dict(
            Counter(str(case["fault_class"]) for case in results)
        ),
        "runtime_validation": "not-assessed",
        "performance_evaluation": "not-assessed",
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
        "schema_version": RQ3_V21_SCHEMA_VERSION,
        "evaluation_id": "",
        "study_label": "RQ3-v2.1-frozen-heldout-generalization",
        "corpus_id": RQ3_V21_CORPUS_ID,
        "repair_grammar_id": RQ3_V21_GRAMMAR_ID,
        "source_version": guard_report.get("source_version"),
        "source_commit": guard_report.get("source_commit"),
        "evaluation_protocol": {
            "grammar_and_corpus_frozen_before_first_run": True,
            "first_run_outcomes_retained_without_tuning": True,
            "selection_contract": [
                "opcode absent from all 15 v1 repair targets",
                "distinct macro(opcode)::guard-uop source occurrence",
                "kernel-passed conjunct-deletion negative witness",
                "kernel-passed positive proof binding",
            ],
        },
        "inputs": {
            "frozen_v1_evaluation_id": frozen_v1_report["evaluation_id"],
            "v2_followup_evaluation_id": v2_followup_report["evaluation_id"],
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
                "sanitized negative-witness semantic tokens",
                "existing guard uop catalog from mutated source",
                "physical mutated-macro uop occurrences",
            ],
            "repair_generator_withheld": [
                "original source",
                "injected source diff",
                "deleted guard uop identity",
                "positive proof binding",
            ],
        },
        "corpus": {
            "target_count": len(_HELDOUT_TARGETS),
            "unique_macro_count": len(selected_opcodes),
            "fault_classes": dict(
                Counter(site.fault_class for site in _HELDOUT_TARGETS)
            ),
            "targets": [asdict(site) for site in _HELDOUT_TARGETS],
        },
        "cases": results,
        "metrics": metrics,
        "artifacts": artifact_manifest,
        "claims": {
            "supported": (
                "frozen held-out v2.1 guard/position recovery on seven macros "
                "not used by any v1 repair target"
            ),
            "not_supported": [
                "arbitrary guard repair",
                "new Rocq theorem synthesis",
                "runtime correctness of rebuilt binaries",
                "performance neutrality",
                "cross-version transfer",
            ],
        },
    }
    report["evaluation_id"] = _identity(report)
    validate_rq3_v21_generalization_evaluation(report)
    return report, artifacts


def validate_rq3_v21_generalization_evaluation(
    report: dict[str, Any],
) -> None:
    if report.get("schema_version") != RQ3_V21_SCHEMA_VERSION:
        raise RQ3V21GeneralizationError("unsupported RQ3 v2.1 schema")
    if report.get("corpus_id") != RQ3_V21_CORPUS_ID:
        raise RQ3V21GeneralizationError("RQ3 v2.1 corpus id mismatch")
    if report.get("repair_grammar_id") != RQ3_V21_GRAMMAR_ID:
        raise RQ3V21GeneralizationError("RQ3 v2.1 grammar id mismatch")
    if report.get("evaluation_id") != _identity(report):
        raise RQ3V21GeneralizationError("RQ3 v2.1 identity mismatch")
    protocol = report.get("evaluation_protocol")
    if (
        not isinstance(protocol, dict)
        or protocol.get("grammar_and_corpus_frozen_before_first_run") is not True
        or protocol.get("first_run_outcomes_retained_without_tuning") is not True
    ):
        raise RQ3V21GeneralizationError("RQ3 v2.1 protocol mismatch")
    cases = report.get("cases")
    if not isinstance(cases, list) or len(cases) != 7:
        raise RQ3V21GeneralizationError("RQ3 v2.1 case corpus malformed")
    if len({case.get("opcode") for case in cases}) != 7:
        raise RQ3V21GeneralizationError("RQ3 v2.1 macros are not unique")
    if len({case.get("mutated_source_sha256") for case in cases}) != 7:
        raise RQ3V21GeneralizationError("RQ3 v2.1 mutations are not unique")
    for case in cases:
        candidates = case.get("candidates")
        if not isinstance(candidates, list) or case.get(
            "candidate_count"
        ) != len(candidates):
            raise RQ3V21GeneralizationError(
                "RQ3 v2.1 candidate list malformed"
            )
        passed = [
            candidate
            for candidate in candidates
            if isinstance(candidate, dict)
            and isinstance(candidate.get("proof_replay"), dict)
            and candidate["proof_replay"].get("status") == "passed"
        ]
        if len(passed) != case.get("proof_passed_candidate_count"):
            raise RQ3V21GeneralizationError("RQ3 v2.1 proof count mismatch")
        for candidate in candidates:
            generation = candidate.get("generation")
            if (
                not isinstance(generation, dict)
                or generation.get("original_source_consulted") is not False
                or generation.get("mutation_diff_consulted") is not False
                or generation.get("deleted_guard_uop_consulted") is not False
                or generation.get("positive_proof_binding_consulted") is not False
            ):
                raise RQ3V21GeneralizationError(
                    "RQ3 v2.1 information boundary changed"
                )
            proof_passed = candidate["proof_replay"].get("status") == "passed"
            if bool(candidate.get("patch_published")) != proof_passed:
                raise RQ3V21GeneralizationError(
                    "RQ3 v2.1 published an unproved patch"
                )
    metrics = report.get("metrics")
    if not isinstance(metrics, dict):
        raise RQ3V21GeneralizationError("RQ3 v2.1 metrics missing")
    expected = {
        "target_count": len(cases),
        "unique_macro_count": len({case["opcode"] for case in cases}),
        "fault_class_count": len({case["fault_class"] for case in cases}),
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
        "candidate_count": sum(int(case["candidate_count"]) for case in cases),
    }
    for key, value in expected.items():
        if metrics.get(key) != value:
            raise RQ3V21GeneralizationError(
                f"RQ3 v2.1 {key} metric mismatch"
            )
    published = sum(
        bool(candidate["patch_published"])
        for case in cases
        for candidate in case["candidates"]
    )
    artifacts = report.get("artifacts")
    if (
        not isinstance(artifacts, list)
        or len(artifacts) != published
        or metrics.get("published_patch_count") != published
    ):
        raise RQ3V21GeneralizationError("RQ3 v2.1 artifact manifest mismatch")
