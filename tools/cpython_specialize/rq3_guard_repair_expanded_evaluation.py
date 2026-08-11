"""Expanded, stratified RQ3 guard-repair mutation evaluation."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
import json
from pathlib import Path
import re
from typing import Any

from .extractor import ExtractionError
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
    _generate_repair_candidates,
    _guard_catalog,
    _insert_guard,
    _negative_witnesses,
    _positive_plan,
    _rate,
    _rule_hash,
    _semantic_tokens,
)
from .templates.source_mutation_evaluation import (
    validate_source_mutation_evaluation,
)


RQ3_EXPANDED_SCHEMA_VERSION = 2
RQ3_EXPANDED_CORPUS_ID = "cpython-3.15-rq3-guard-repair-stratified.v2"
RQ3_EXPANDED_GRAMMAR_ID = "multi-site-existing-uop-guard-repair.v1"
RQ3_DEVELOPMENT_RUN_ID = (
    "55fcd2d80a94e7ea7e620aa1cd28434ccd727f7f4d31d3d0c3a36cc273d25ee8"
)


class RQ3ExpandedEvaluationError(RQ3GuardRepairEvaluationError):
    pass


@dataclass(frozen=True)
class _GuardSite:
    site_id: str
    fault_class: str
    opcode: str
    deleted_guard_uop: str
    negative_mutation_ids: tuple[str, ...]
    expected_diagnosis: str
    source_file: str = "Python/bytecodes.c"

    @property
    def mutation_id(self) -> str:
        return self.site_id


_DEVELOPMENT_TARGETS = (
    _GuardSite(
        "recursion-call-py-exact",
        "recursion-guard-deletion",
        "CALL_PY_EXACT_ARGS",
        "_CHECK_RECURSION_REMAINING",
        ("542f98844372488dffa0eb800b31c278af4019dcdbc9debd7e6ebcb542bcdedf",),
        "missing-state-guard",
    ),
    _GuardSite(
        "recursion-call-py-general",
        "recursion-guard-deletion",
        "CALL_PY_GENERAL",
        "_CHECK_RECURSION_REMAINING",
        ("428a7406c13356bbf9989179b3b76ed29b92c5d6edcece057da3625e33911c31",),
        "missing-state-guard",
    ),
    _GuardSite(
        "recursion-call-bound-exact",
        "recursion-guard-deletion",
        "CALL_BOUND_METHOD_EXACT_ARGS",
        "_CHECK_RECURSION_REMAINING",
        ("cca515e374fc76b1feb138aaf839815d97f3c243ff5ece659ad008174aff09d4",),
        "missing-state-guard",
    ),
    _GuardSite(
        "recursion-call-bound-general",
        "recursion-guard-deletion",
        "CALL_BOUND_METHOD_GENERAL",
        "_CHECK_RECURSION_REMAINING",
        ("ff9c70413a1304e172c05f88677ff29ccf7b3a1f3da40abf6372eea2b833a50b",),
        "missing-state-guard",
    ),
    _GuardSite(
        "recursion-call-kw-py",
        "recursion-guard-deletion",
        "CALL_KW_PY",
        "_CHECK_RECURSION_REMAINING",
        ("275b3ef664b50d687f1addede1394bfbdc1b4584ef19f57d70d2cc942f11d335",),
        "missing-state-guard",
    ),
    _GuardSite(
        "version-load-attr-with-hint",
        "version-guard-deletion",
        "LOAD_ATTR_WITH_HINT",
        "_GUARD_TYPE_VERSION",
        ("36e0e53ce0cfe45aa7a28b88be0d84c6762bec0837df0469c2f8447ba69583ee",),
        "stale-cache-version",
    ),
    _GuardSite(
        "version-load-attr-instance-value",
        "version-guard-deletion",
        "LOAD_ATTR_INSTANCE_VALUE",
        "_GUARD_TYPE_VERSION",
        ("0a1fa9759483e3645562a18d55d7e504d2b52546f7e0cef00b3d96d28e48e48c",),
        "stale-cache-version",
    ),
    _GuardSite(
        "version-load-attr-slot",
        "version-guard-deletion",
        "LOAD_ATTR_SLOT",
        "_GUARD_TYPE_VERSION",
        ("b79b93e9e496d7abbedc2739ae7cca97cc5a81c4f87b6035493614dcebc465aa",),
        "stale-cache-version",
    ),
    _GuardSite(
        "version-store-attr-with-hint",
        "version-guard-deletion",
        "STORE_ATTR_WITH_HINT",
        "_GUARD_TYPE_VERSION",
        ("4f90782d1e89e276d96fbe232142c4cdaa2559512ede59eab2d85a24f3c88326",),
        "stale-cache-version",
    ),
    _GuardSite(
        "version-store-attr-instance-value",
        "version-guard-deletion",
        "STORE_ATTR_INSTANCE_VALUE",
        "_GUARD_TYPE_VERSION_LOCKED",
        ("65dde36f1b2f70e9fedfe243d2e60a7986410625b256f61e7fbd0c90d3ba6d56",),
        "stale-cache-version",
    ),
    _GuardSite(
        "semantic-call-builtin-fast",
        "callable-type-guard-deletion",
        "CALL_BUILTIN_FAST",
        "_GUARD_CALLABLE_BUILTIN_FAST",
        ("74129d5c4bfa207dbdf8ff086be818e559fbe90434c23cafc8fca8912d5eb4cb",),
        "missing-semantic-guard",
    ),
    _GuardSite(
        "semantic-call-builtin-fast-keywords",
        "callable-type-guard-deletion",
        "CALL_BUILTIN_FAST_WITH_KEYWORDS",
        "_GUARD_CALLABLE_BUILTIN_FAST_WITH_KEYWORDS",
        ("6aa4865e0f84ff017fecdea29bdd0b952887edee222fc78255014b3e49e87281",),
        "missing-semantic-guard",
    ),
    _GuardSite(
        "semantic-call-method-descriptor-fast",
        "callable-type-guard-deletion",
        "CALL_METHOD_DESCRIPTOR_FAST",
        "_GUARD_CALLABLE_METHOD_DESCRIPTOR_FAST",
        ("cadebb9bd6ac23501ec68f160ac72eff091afba2d42919acd0db349768b8cd13",),
        "missing-semantic-guard",
    ),
    _GuardSite(
        "semantic-get-iter-self",
        "callable-type-guard-deletion",
        "GET_ITER_SELF",
        "_GUARD_ITERATOR",
        ("5ac622c9e9e1b561f6f2f4c74c7a7cf0853ee2aac5a50ba686e6790a3755320e",),
        "missing-semantic-guard",
    ),
    _GuardSite(
        "semantic-load-attr-class",
        "callable-type-guard-deletion",
        "LOAD_ATTR_CLASS",
        "_CHECK_ATTR_CLASS",
        ("ecb950ee3aa988cd37b244f949fb692571cbba67e05c347db0b1539141a275a4",),
        "missing-semantic-guard",
    ),
)


# These sites were selected before the first held-out run.  Candidate-generation
# grammar must not be changed in response to their outcomes if the report is to
# retain its held-out interpretation.
_HELDOUT_TARGETS = (
    _GuardSite(
        "recursion-call-alloc-enter-init",
        "recursion-guard-deletion",
        "CALL_ALLOC_AND_ENTER_INIT",
        "_CHECK_RECURSION_REMAINING",
        ("f4b8b1417283f16f7e970d8b00a7a9caae98f1aab261d83852d033670709fecb",),
        "missing-state-guard",
    ),
    _GuardSite(
        "version-load-attr-class-metaclass-check",
        "version-guard-deletion",
        "LOAD_ATTR_CLASS_WITH_METACLASS_CHECK",
        "_GUARD_TYPE_VERSION",
        ("d877cbdb68742943a2cb44005b3d4fe3c08b3e7af440c5a22af1ab4197e1b177",),
        "stale-cache-version",
    ),
    _GuardSite(
        "version-load-attr-method-lazy-dict",
        "version-guard-deletion",
        "LOAD_ATTR_METHOD_LAZY_DICT",
        "_GUARD_TYPE_VERSION",
        ("ccb1bde83897dedcc61d04f29e503f8c100736636815aa55e1bc253952ecbcf4",),
        "stale-cache-version",
    ),
    _GuardSite(
        "version-load-attr-method-no-dict",
        "version-guard-deletion",
        "LOAD_ATTR_METHOD_NO_DICT",
        "_GUARD_TYPE_VERSION",
        ("0a664730b2910faedc522a4a27390919b93c5f5831d39d653481df89e9da5453",),
        "stale-cache-version",
    ),
    _GuardSite(
        "version-store-attr-slot",
        "version-guard-deletion",
        "STORE_ATTR_SLOT",
        "_GUARD_TYPE_VERSION",
        ("4c0c43aef3a9fffef8e1042672592f4e5a5c597494f5bc9b49e3bfb8b55ff717",),
        "stale-cache-version",
    ),
    _GuardSite(
        "semantic-call-builtin-o",
        "callable-type-guard-deletion",
        "CALL_BUILTIN_O",
        "_GUARD_CALLABLE_BUILTIN_O",
        ("62696ebe3470902339e3b4e75d928a9fec13415725ecf54f80331ab9fab8e989",),
        "missing-semantic-guard",
    ),
    _GuardSite(
        "semantic-call-method-descriptor-fast-keywords",
        "callable-type-guard-deletion",
        "CALL_METHOD_DESCRIPTOR_FAST_WITH_KEYWORDS",
        "_GUARD_CALLABLE_METHOD_DESCRIPTOR_FAST_WITH_KEYWORDS",
        ("599795a15318da88c3e5428770f61eccd17afb0f319eff8a8e148a02c5ac0ef6",),
        "missing-semantic-guard",
    ),
    _GuardSite(
        "semantic-get-iter-virtual",
        "callable-type-guard-deletion",
        "GET_ITER_VIRTUAL",
        "_GUARD_ITER_VIRTUAL",
        ("92e46521bb289528c69e79b3b1bd5d8302a86a415c4cda5d11b7f0050bf5abc3",),
        "missing-semantic-guard",
    ),
    _GuardSite(
        "semantic-load-super-attr-method",
        "callable-type-guard-deletion",
        "LOAD_SUPER_ATTR_METHOD",
        "_GUARD_LOAD_SUPER_ATTR_METHOD",
        ("ad073e8e37d648bb3e86a890b0f02293d08de6993d474de51bc441ef822f2374",),
        "missing-semantic-guard",
    ),
)

_TARGET_PARTITIONS = (
    ("development", _DEVELOPMENT_TARGETS),
    ("held-out", _HELDOUT_TARGETS),
)
_TARGETS = _DEVELOPMENT_TARGETS + _HELDOUT_TARGETS


_SEMANTIC_CONTROLS = (
    "add-int-whitespace",
    "add-int-alpha-rename-local",
    "load-attr-cache-writer-whitespace",
    "call-selector-whitespace",
    "call-recursion-macro-whitespace",
)

_NON_GUARD_CONTROLS = (
    "add-int-swap-helper",
    "add-int-delete-null-exit",
    "load-attr-change-entry-layout",
    "call-change-frame-argument-count",
    "call-change-recursion-decrement",
)


def _identity(report: dict[str, Any]) -> str:
    payload = dict(report)
    payload.pop("evaluation_id", None)
    return _digest(payload)


def _delete_guard_from_macro(
    source: str, opcode: str, guard_uop: str
) -> str:
    start_token = f"        macro({opcode}) =\n"
    start = source.find(start_token)
    if start < 0 or source.find(start_token, start + 1) >= 0:
        raise RQ3ExpandedEvaluationError(
            f"expected one multiline macro for {opcode}"
        )
    end = source.find(";", start)
    if end < 0:
        raise RQ3ExpandedEvaluationError(f"unterminated macro {opcode}")
    end += 1
    block = source[start:end]
    pattern = re.compile(
        rf"(?m)^[ \t]*{re.escape(guard_uop)}[ \t]*\+[ \t]*\n"
    )
    matches = list(pattern.finditer(block))
    if len(matches) != 1:
        raise RQ3ExpandedEvaluationError(
            f"{opcode} has {len(matches)} removable {guard_uop} terms"
        )
    match = matches[0]
    return source[:start] + block[: match.start()] + block[match.end() :] + source[end:]


def _version_candidates(
    *,
    mutated_source: str,
    mutated_source_sha256: str,
    session: Any,
    rule: Any,
    diagnosis: dict[str, Any],
) -> list[_RepairCandidate]:
    witness_tokens = set(
        diagnosis["basis"]["negative_witness_mutation_kinds"]
    )
    witness_tokens.update(
        token
        for token in diagnosis["basis"].get(
            "negative_witness_semantic_tokens", []
        )
    )
    # The diagnosis kind itself is a semantic feature, not a guard name.
    witness_tokens.update({"type", "version"})
    existing = {
        part.name for part in rule.parts if isinstance(part, UopPart)
    }
    scored = [
        (
            len(
                _semantic_tokens(entry["condition"], entry["uop"])
                & witness_tokens
            ),
            entry,
        )
        for entry in _guard_catalog(session)
        if entry["uop"] not in existing
        and "version" in entry["condition"].lower()
    ]
    scored.sort(key=lambda item: (-item[0], item[1]["uop"]))
    if not scored:
        return []
    max_score = scored[0][0]
    selected = [item for item in scored if item[0] == max_score][:4]
    anchors = _macro_source_anchors(mutated_source, rule.name)
    result: list[_RepairCandidate] = []
    for relevance, entry in selected:
        for anchor in anchors:
            try:
                repaired = _insert_guard(
                    mutated_source, rule.name, entry["uop"], anchor
                )
            except RQ3GuardRepairEvaluationError:
                continue
            generation = {
                "grammar_rule": "insert-existing-version-guard",
                "method": (
                    "kernel-witness-version-features-to-uop-and-placement-enumeration"
                ),
                "guard_uop": entry["uop"],
                "guard_condition": entry["condition"],
                "semantic_overlap_score": relevance,
                "placement": f"before-uop:{anchor}",
                "anchor_uop": anchor,
                "guard_catalog_candidates": len(selected),
                "placement_candidates": len(anchors),
                "original_source_consulted": False,
                "mutation_diff_consulted": False,
            }
            result.append(
                _candidate(
                    mutated_source_sha256=mutated_source_sha256,
                    mutation_kind="insert-existing-version-guard",
                    generation=generation,
                    repaired_source=repaired,
                )
            )
    return sorted(result, key=lambda candidate: candidate.candidate_id)


def _macro_source_anchors(source: str, opcode: str) -> list[str]:
    start_token = f"        macro({opcode}) =\n"
    start = source.find(start_token)
    if start < 0:
        raise RQ3ExpandedEvaluationError(
            f"missing macro while enumerating placements: {opcode}"
        )
    end = source.find(";", start)
    if end < 0:
        raise RQ3ExpandedEvaluationError(
            f"unterminated macro while enumerating placements: {opcode}"
        )
    block = source[start : end + 1]
    anchors = re.findall(
        r"(?m)^[ \t]*([A-Za-z_][A-Za-z0-9_/]*)[ \t]*[+;]",
        block,
    )
    if not anchors:
        raise RQ3ExpandedEvaluationError(
            f"macro has no source placement anchors: {opcode}"
        )
    return anchors


def _semantic_candidates(
    *,
    mutated_source: str,
    mutated_source_sha256: str,
    session: Any,
    rule: Any,
    diagnosis: dict[str, Any],
) -> list[_RepairCandidate]:
    witness_tokens = set(
        diagnosis["basis"]["negative_witness_semantic_tokens"]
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
    scored.sort(key=lambda item: (-item[0], item[1]["uop"]))
    if not scored:
        return []
    threshold = max(1, scored[0][0] - 1)
    selected = [item for item in scored if item[0] >= threshold][:6]
    anchors = _macro_source_anchors(mutated_source, rule.name)
    result: list[_RepairCandidate] = []
    for relevance, entry in selected:
        for anchor in anchors:
            try:
                repaired = _insert_guard(
                    mutated_source, rule.name, entry["uop"], anchor
                )
            except RQ3GuardRepairEvaluationError:
                continue
            generation = {
                "grammar_rule": "insert-existing-semantic-guard",
                "method": (
                    "kernel-witness-token-to-uop-and-source-placement-enumeration"
                ),
                "guard_uop": entry["uop"],
                "guard_condition": entry["condition"],
                "semantic_overlap_score": relevance,
                "placement": f"before-source-term:{anchor}",
                "anchor_uop": anchor,
                "guard_catalog_candidates": len(selected),
                "placement_candidates": len(anchors),
                "original_source_consulted": False,
                "mutation_diff_consulted": False,
            }
            result.append(
                _candidate(
                    mutated_source_sha256=mutated_source_sha256,
                    mutation_kind="insert-existing-semantic-guard",
                    generation=generation,
                    repaired_source=repaired,
                )
            )
    return sorted(result, key=lambda candidate: candidate.candidate_id)


def _control_case(
    source_mutation_report: dict[str, Any],
    mutation_id: str,
    role: str,
) -> dict[str, Any]:
    matches = [
        case
        for case in source_mutation_report.get("cases", [])
        if isinstance(case, dict) and case.get("mutation_id") == mutation_id
    ]
    if len(matches) != 1:
        raise RQ3ExpandedEvaluationError(
            f"missing expanded RQ3 control {mutation_id}"
        )
    prior = matches[0]
    admission = prior.get("admission")
    if not isinstance(admission, dict):
        raise RQ3ExpandedEvaluationError(
            f"malformed expanded RQ3 control {mutation_id}"
        )
    detected = not bool(admission.get("admitted"))
    if role == "semantic-preserving-control":
        detected = detected or not bool(prior.get("same_nsir"))
    return {
        "mutation_id": mutation_id,
        "role": role,
        "mutation_kind": prior.get("mutation_kind"),
        "opcode": prior.get("opcode"),
        "mutated_source_sha256": prior.get("mutated_source_sha256"),
        "detected": detected,
        "candidate_count": 0,
        "repair_resolution": "correct-abstention",
        "source_mutation_evaluation_id": source_mutation_report.get(
            "evaluation_id"
        ),
    }


def build_rq3_expanded_evaluation(
    cpython_root: Path,
    project_root: Path,
    source_mutation_report: dict[str, Any],
    guard_report: dict[str, Any],
    proof_inventory: dict[str, Any],
) -> tuple[dict[str, Any], dict[str, str]]:
    """Evaluate 15 development and 9 held-out guard sites plus controls."""

    cpython_root = cpython_root.resolve()
    project_root = project_root.resolve()
    validate_source_mutation_evaluation(source_mutation_report)
    validate_guard_report_identity(guard_report)
    serialized_inventory = (
        json.dumps(proof_inventory, indent=2, sort_keys=True) + "\n"
    ).encode()
    if _digest_bytes(serialized_inventory) != guard_report.get(
        "input_report_sha256"
    ):
        raise RQ3ExpandedEvaluationError(
            "expanded RQ3 guard report is not bound to proof inventory"
        )
    source_path = cpython_root / "Python" / "bytecodes.c"
    original_source = source_path.read_text()
    target_results: list[dict[str, Any]] = []
    artifacts: dict[str, str] = {}
    mutated_hashes: set[str] = set()

    partitioned_sites = [
        (partition, site)
        for partition, sites in _TARGET_PARTITIONS
        for site in sites
    ]
    for partition, site in partitioned_sites:
        mutated_source = _delete_guard_from_macro(
            original_source, site.opcode, site.deleted_guard_uop
        )
        mutated_sha = _digest_bytes(mutated_source.encode())
        if mutated_sha in mutated_hashes:
            raise RQ3ExpandedEvaluationError(
                f"duplicate physical mutation in expanded corpus: {site.site_id}"
            )
        mutated_hashes.add(mutated_sha)
        witnesses, witness_validation = _negative_witnesses(
            site, guard_report, project_root
        )
        try:
            session, mutated_rule = _extract_rule(
                cpython_root, mutated_source, site.opcode
            )
        except (ExtractionError, SyntaxError, ValueError) as error:
            raise RQ3ExpandedEvaluationError(
                f"raw extraction failed for {site.site_id}: {error}"
            ) from error
        plan = _positive_plan(proof_inventory, site.opcode)
        binding = plan["positive_proof_binding"]
        mutated_rule_sha = _rule_hash(mutated_rule)
        detected = mutated_rule_sha != binding.get("source_rule_sha256")
        diagnosis = _diagnose(mutated_rule, witnesses)
        generation_error: dict[str, str] | None = None
        try:
            if diagnosis["kind"] == "stale-cache-version":
                diagnosis["basis"][
                    "negative_witness_semantic_tokens"
                ] = sorted(
                    {
                        str(token)
                        for witness in witnesses
                        for token in witness.get(
                            "predicate_semantic_tokens", []
                        )
                    }
                )
                generated = _version_candidates(
                    mutated_source=mutated_source,
                    mutated_source_sha256=mutated_sha,
                    session=session,
                    rule=mutated_rule,
                    diagnosis=diagnosis,
                )
            elif diagnosis["kind"] == "missing-semantic-guard":
                generated = _semantic_candidates(
                    mutated_source=mutated_source,
                    mutated_source_sha256=mutated_sha,
                    session=session,
                    rule=mutated_rule,
                    diagnosis=diagnosis,
                )
            else:
                generated = _generate_repair_candidates(
                    mutated_source=mutated_source,
                    mutated_source_sha256=mutated_sha,
                    session=session,
                    rule=mutated_rule,
                    diagnosis=diagnosis,
                    admission_diagnostics=[],
                )
        except RQ3GuardRepairEvaluationError as error:
            generated = []
            generation_error = {
                "type": type(error).__name__,
                "message": str(error),
            }
        evaluated: list[dict[str, Any]] = []
        for candidate in generated:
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
                if name in artifacts:
                    raise RQ3ExpandedEvaluationError(
                        f"duplicate expanded RQ3 artifact {name}"
                    )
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
        target_results.append(
            {
                "mutation_id": site.site_id,
                "role": "guard-repair-target",
                "partition": partition,
                "fault_class": site.fault_class,
                "opcode": site.opcode,
                "source_file": site.source_file,
                "physical_source_site": (
                    f"macro({site.opcode})::{site.deleted_guard_uop}"
                ),
                "mutated_source_sha256": mutated_sha,
                "mutated_rule_sha256": mutated_rule_sha,
                "detected": detected,
                "negative_witness_inputs": witnesses,
                "negative_witness_validation": witness_validation,
                "diagnosis": diagnosis,
                "expected_diagnosis": site.expected_diagnosis,
                "diagnosis_correct": (
                    diagnosis["kind"] == site.expected_diagnosis
                ),
                "candidate_generation_error": generation_error,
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
                    and proof_passed[0]["exact_source_recovery"]
                ),
                "human_intervention_required": len(proof_passed) != 1,
            }
        )

    controls = [
        _control_case(
            source_mutation_report,
            mutation_id,
            "semantic-preserving-control",
        )
        for mutation_id in _SEMANTIC_CONTROLS
    ]
    controls.extend(
        _control_case(
            source_mutation_report,
            mutation_id,
            "non-guard-adversarial-control",
        )
        for mutation_id in _NON_GUARD_CONTROLS
    )
    all_cases = [*target_results, *controls]
    target_count = len(target_results)
    by_class: dict[str, Any] = {}
    for fault_class in sorted(
        {str(case["fault_class"]) for case in target_results}
    ):
        group = [
            case
            for case in target_results
            if case["fault_class"] == fault_class
        ]
        by_class[fault_class] = {
            "site_count": len(group),
            "detection": _rate(
                sum(bool(case["detected"]) for case in group), len(group)
            ),
            "diagnosis": _rate(
                sum(bool(case["diagnosis_correct"]) for case in group),
                len(group),
            ),
            "proof_repair": _rate(
                sum(
                    case["repair_resolution"] == "proof-replayed-repair"
                    for case in group
                ),
                len(group),
            ),
            "exact_recovery": _rate(
                sum(bool(case["exact_source_recovery"]) for case in group),
                len(group),
            ),
            "candidate_count": sum(
                int(case["candidate_count"]) for case in group
            ),
        }
    semantic_controls = controls[: len(_SEMANTIC_CONTROLS)]
    non_guard_controls = controls[len(_SEMANTIC_CONTROLS) :]

    def partition_metrics(group: list[dict[str, Any]]) -> dict[str, Any]:
        count = len(group)
        return {
            "target_count": count,
            "detection": _rate(
                sum(bool(case["detected"]) for case in group), count
            ),
            "kernel_negative_witness": _rate(
                sum(
                    bool(case["negative_witness_validation"])
                    and all(
                        witness["status"] == "passed"
                        for witness in case["negative_witness_validation"]
                    )
                    for case in group
                ),
                count,
            ),
            "diagnosis": _rate(
                sum(bool(case["diagnosis_correct"]) for case in group),
                count,
            ),
            "candidate_generation": _rate(
                sum(case["candidate_count"] > 0 for case in group), count
            ),
            "frozen_kernel_proof_binding_replay": _rate(
                sum(
                    case["repair_resolution"] == "proof-replayed-repair"
                    for case in group
                ),
                count,
            ),
            "exact_source_recovery": _rate(
                sum(bool(case["exact_source_recovery"]) for case in group),
                count,
            ),
            "human_intervention": _rate(
                sum(
                    bool(case["human_intervention_required"])
                    for case in group
                ),
                count,
            ),
            "candidate_count": sum(
                int(case["candidate_count"]) for case in group
            ),
            "by_fault_class": {
                fault_class: len(
                    [case for case in group if case["fault_class"] == fault_class]
                )
                for fault_class in sorted(
                    {str(case["fault_class"]) for case in group}
                )
            },
        }

    metrics = {
        "case_count": len(all_cases),
        "guard_repair_target_count": target_count,
        "unique_physical_source_site_count": len(mutated_hashes),
        "fault_class_count": len(by_class),
        "detection": _rate(
            sum(bool(case["detected"]) for case in target_results),
            target_count,
        ),
        "kernel_negative_witness": _rate(
            sum(
                bool(case["negative_witness_validation"])
                and all(
                    witness["status"] == "passed"
                    for witness in case["negative_witness_validation"]
                )
                for case in target_results
            ),
            target_count,
        ),
        "diagnosis": _rate(
            sum(bool(case["diagnosis_correct"]) for case in target_results),
            target_count,
        ),
        "candidate_generation": _rate(
            sum(case["candidate_count"] > 0 for case in target_results),
            target_count,
        ),
        "frozen_kernel_proof_binding_replay": _rate(
            sum(
                case["repair_resolution"] == "proof-replayed-repair"
                for case in target_results
            ),
            target_count,
        ),
        "exact_source_recovery": _rate(
            sum(
                bool(case["exact_source_recovery"])
                for case in target_results
            ),
            target_count,
        ),
        "human_intervention": _rate(
            sum(
                bool(case["human_intervention_required"])
                for case in target_results
            ),
            target_count,
        ),
        "semantic_control_false_positive": _rate(
            sum(bool(case["detected"]) for case in semantic_controls),
            len(semantic_controls),
        ),
        "non_guard_correct_abstention": _rate(
            sum(case["candidate_count"] == 0 for case in non_guard_controls),
            len(non_guard_controls),
        ),
        "candidate_count": sum(
            int(case["candidate_count"]) for case in target_results
        ),
        "published_patch_count": len(artifacts),
        "by_fault_class": by_class,
        "by_partition": {
            partition: partition_metrics(
                [
                    case
                    for case in target_results
                    if case["partition"] == partition
                ]
            )
            for partition, _sites in _TARGET_PARTITIONS
        },
        "runtime_validation": {
            "status": "not-assessed",
            "reason": "expanded v1 does not rebuild one CPython binary per mutant",
        },
        "performance_evaluation": {
            "status": "not-assessed",
            "reason": "expanded v1 measures source and proof recovery only",
        },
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
        "schema_version": RQ3_EXPANDED_SCHEMA_VERSION,
        "evaluation_id": "",
        "study_label": "RQ3-expanded-v2-heldout",
        "research_question": (
            "Across repeated independent source sites, to what extent can "
            "the system detect, diagnose, repair, and proof-gate corrupted "
            "CPython specialization guards?"
        ),
        "corpus_id": RQ3_EXPANDED_CORPUS_ID,
        "repair_grammar_id": RQ3_EXPANDED_GRAMMAR_ID,
        "evaluation_protocol": {
            "repair_grammar_frozen_before_heldout": True,
            "development_run_id_before_freeze": RQ3_DEVELOPMENT_RUN_ID,
            "heldout_first_run": True,
            "heldout_site_selection": (
                "proof-covered source occurrences not used in development"
            ),
            "post_heldout_tuning_policy": (
                "no candidate-generation changes are admitted to this result"
            ),
        },
        "source_version": guard_report.get("source_version"),
        "source_commit": guard_report.get("source_commit"),
        "inputs": {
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
                "sanitized kernel-witness semantic feature tokens",
                "existing guard uop catalog from mutated source",
            ],
            "repair_generator_withheld": [
                "original source",
                "injected source diff",
                "deleted guard uop identity",
                "positive proof binding",
            ],
            "grading_oracle_only": ["original source exact equality"],
        },
        "corpus": {
            "case_count": len(all_cases),
            "target_count": len(_TARGETS),
            "development_target_count": len(_DEVELOPMENT_TARGETS),
            "heldout_target_count": len(_HELDOUT_TARGETS),
            "semantic_control_count": len(_SEMANTIC_CONTROLS),
            "non_guard_control_count": len(_NON_GUARD_CONTROLS),
            "fault_classes": dict(
                Counter(site.fault_class for site in _TARGETS)
            ),
            "partition_fault_classes": {
                partition: dict(Counter(site.fault_class for site in sites))
                for partition, sites in _TARGET_PARTITIONS
            },
            "independence_unit": (
                "one distinct macro(opcode)::guard-uop source occurrence"
            ),
            "shared_uop_note": (
                "guard definitions may be shared, but every injected deletion "
                "is a different macro source occurrence"
            ),
        },
        "cases": all_cases,
        "metrics": metrics,
        "artifacts": artifact_manifest,
        "claims": {
            "supported": (
                "bounded repair over a 15-site development corpus and a "
                "separately frozen 9-site held-out corpus in three guard "
                "fault classes"
            ),
            "not_supported": [
                "arbitrary bug repair",
                "new Rocq theorem synthesis",
                "runtime correctness of rebuilt repaired binaries",
                "performance neutrality",
                "cross-version transfer",
            ],
        },
    }
    report["evaluation_id"] = _identity(report)
    validate_rq3_expanded_evaluation(report)
    return report, artifacts


def validate_rq3_expanded_evaluation(report: dict[str, Any]) -> None:
    if report.get("schema_version") != RQ3_EXPANDED_SCHEMA_VERSION:
        raise RQ3ExpandedEvaluationError("unsupported expanded RQ3 schema")
    if report.get("corpus_id") != RQ3_EXPANDED_CORPUS_ID:
        raise RQ3ExpandedEvaluationError("expanded RQ3 corpus id mismatch")
    if report.get("repair_grammar_id") != RQ3_EXPANDED_GRAMMAR_ID:
        raise RQ3ExpandedEvaluationError(
            "expanded RQ3 repair grammar mismatch"
        )
    protocol = report.get("evaluation_protocol")
    if (
        not isinstance(protocol, dict)
        or protocol.get("repair_grammar_frozen_before_heldout") is not True
        or protocol.get("development_run_id_before_freeze")
        != RQ3_DEVELOPMENT_RUN_ID
        or protocol.get("heldout_first_run") is not True
    ):
        raise RQ3ExpandedEvaluationError(
            "expanded RQ3 held-out protocol changed"
        )
    if report.get("evaluation_id") != _identity(report):
        raise RQ3ExpandedEvaluationError(
            "expanded RQ3 report identity mismatch"
        )
    cases = report.get("cases")
    if not isinstance(cases, list) or len(cases) != 34:
        raise RQ3ExpandedEvaluationError(
            "expanded RQ3 case corpus is malformed"
        )
    targets = [
        case
        for case in cases
        if isinstance(case, dict)
        and case.get("role") == "guard-repair-target"
    ]
    if len(targets) != 24:
        raise RQ3ExpandedEvaluationError(
            "expanded RQ3 target count changed"
        )
    classes = Counter(str(case.get("fault_class")) for case in targets)
    if sorted(classes.values()) != [6, 9, 9]:
        raise RQ3ExpandedEvaluationError(
            "expanded RQ3 stratification changed"
        )
    partitions = Counter(str(case.get("partition")) for case in targets)
    if partitions != Counter({"development": 15, "held-out": 9}):
        raise RQ3ExpandedEvaluationError(
            "expanded RQ3 target partitions changed"
        )
    development_classes = Counter(
        str(case.get("fault_class"))
        for case in targets
        if case.get("partition") == "development"
    )
    heldout_classes = Counter(
        str(case.get("fault_class"))
        for case in targets
        if case.get("partition") == "held-out"
    )
    if sorted(development_classes.values()) != [5, 5, 5] or sorted(
        heldout_classes.values()
    ) != [1, 4, 4]:
        raise RQ3ExpandedEvaluationError(
            "expanded RQ3 partition stratification changed"
        )
    physical = {
        str(case.get("physical_source_site")) for case in targets
    }
    mutated = {str(case.get("mutated_source_sha256")) for case in targets}
    if len(physical) != 24 or len(mutated) != 24:
        raise RQ3ExpandedEvaluationError(
            "expanded RQ3 source sites are not independent"
        )
    for case in targets:
        candidates = case.get("candidates")
        if not isinstance(candidates, list) or case.get(
            "candidate_count"
        ) != len(candidates):
            raise RQ3ExpandedEvaluationError(
                "expanded RQ3 candidate list is malformed"
            )
        passed = [
            candidate
            for candidate in candidates
            if isinstance(candidate, dict)
            and isinstance(candidate.get("proof_replay"), dict)
            and candidate["proof_replay"].get("status") == "passed"
        ]
        if len(passed) != case.get("proof_passed_candidate_count"):
            raise RQ3ExpandedEvaluationError(
                "expanded RQ3 proof count mismatch"
            )
        for candidate in candidates:
            generation = candidate.get("generation")
            if (
                not isinstance(generation, dict)
                or generation.get("original_source_consulted") is not False
                or generation.get("mutation_diff_consulted") is not False
            ):
                raise RQ3ExpandedEvaluationError(
                    "expanded RQ3 information boundary changed"
                )
            proof_passed = candidate["proof_replay"].get("status") == "passed"
            if bool(candidate.get("patch_published")) != proof_passed:
                raise RQ3ExpandedEvaluationError(
                    "expanded RQ3 published an unproved patch"
                )
    metrics = report.get("metrics")
    if not isinstance(metrics, dict):
        raise RQ3ExpandedEvaluationError("expanded RQ3 metrics missing")
    if (
        metrics.get("case_count") != 34
        or metrics.get("guard_repair_target_count") != 24
        or metrics.get("unique_physical_source_site_count") != 24
        or metrics.get("fault_class_count") != 3
    ):
        raise RQ3ExpandedEvaluationError(
            "expanded RQ3 corpus metrics mismatch"
        )
    by_partition = metrics.get("by_partition")
    if (
        not isinstance(by_partition, dict)
        or not isinstance(by_partition.get("development"), dict)
        or not isinstance(by_partition.get("held-out"), dict)
        or by_partition["development"].get("target_count") != 15
        or by_partition["held-out"].get("target_count") != 9
    ):
        raise RQ3ExpandedEvaluationError(
            "expanded RQ3 partition metrics mismatch"
        )
    rate_predicates = {
        "detection": lambda case: bool(case["detected"]),
        "kernel_negative_witness": lambda case: bool(
            case["negative_witness_validation"]
        )
        and all(
            witness["status"] == "passed"
            for witness in case["negative_witness_validation"]
        ),
        "diagnosis": lambda case: bool(case["diagnosis_correct"]),
        "candidate_generation": lambda case: case["candidate_count"] > 0,
        "frozen_kernel_proof_binding_replay": lambda case: (
            case["repair_resolution"] == "proof-replayed-repair"
        ),
        "exact_source_recovery": lambda case: bool(
            case["exact_source_recovery"]
        ),
        "human_intervention": lambda case: bool(
            case["human_intervention_required"]
        ),
    }
    for key, predicate in rate_predicates.items():
        expected = _rate(sum(predicate(case) for case in targets), len(targets))
        if metrics.get(key) != expected:
            raise RQ3ExpandedEvaluationError(
                f"expanded RQ3 {key} metric does not match cases"
            )
        for partition, expected_count in (("development", 15), ("held-out", 9)):
            group = [
                case for case in targets if case.get("partition") == partition
            ]
            expected = _rate(
                sum(predicate(case) for case in group), expected_count
            )
            if by_partition[partition].get(key) != expected:
                raise RQ3ExpandedEvaluationError(
                    f"expanded RQ3 {partition} {key} metric mismatch"
                )
    total_candidates = sum(int(case["candidate_count"]) for case in targets)
    if metrics.get("candidate_count") != total_candidates:
        raise RQ3ExpandedEvaluationError(
            "expanded RQ3 candidate total mismatch"
        )
    for partition in ("development", "held-out"):
        expected = sum(
            int(case["candidate_count"])
            for case in targets
            if case.get("partition") == partition
        )
        if by_partition[partition].get("candidate_count") != expected:
            raise RQ3ExpandedEvaluationError(
                f"expanded RQ3 {partition} candidate total mismatch"
            )
    published = sum(
        bool(candidate.get("patch_published"))
        for case in targets
        for candidate in case["candidates"]
    )
    artifacts = report.get("artifacts")
    if (
        not isinstance(artifacts, list)
        or len(artifacts) != published
        or metrics.get("published_patch_count") != published
    ):
        raise RQ3ExpandedEvaluationError(
            "expanded RQ3 artifact manifest mismatch"
        )
