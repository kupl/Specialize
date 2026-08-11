"""RQ3 pilot: detect, diagnose, repair, and proof-gate guard mutations."""

from __future__ import annotations

from collections import Counter
from dataclasses import asdict, dataclass
import difflib
from hashlib import sha256
import json
from pathlib import Path
import re
import tempfile
from typing import Any

from .extractor import (
    ExtractionError,
    _extract_exits_and_guards,
    analyze_cpython_source_file,
    extract_from_session,
)
from .guard_repair_materialization import validate_guard_report_identity
from .ir import SpecializationRule, UopPart
from .templates.manifest import canonical_json, sha256_text
from .templates.source_mutation_evaluation import (
    validate_source_mutation_evaluation,
)


RQ3_GUARD_REPAIR_EVALUATION_SCHEMA_VERSION = 1
RQ3_CORPUS_ID = "cpython-3.15-rq3-guard-repair-pilot.v1"
RQ3_REPAIR_GRAMMAR_ID = "diagnostic-and-existing-uop-guard-repair.v1"


class RQ3GuardRepairEvaluationError(RuntimeError):
    pass


@dataclass(frozen=True)
class _MutationSpec:
    mutation_id: str
    role: str
    mutation_kind: str
    opcode: str
    source_file: str
    scope_start: str
    scope_end: str
    old: str
    new: str
    expected_replacements: int
    expected_diagnosis: str
    negative_mutation_ids: tuple[str, ...] = ()


@dataclass(frozen=True)
class _RepairCandidate:
    candidate_id: str
    mutation_kind: str
    generation: dict[str, Any]
    repaired_source: str


_CASES = (
    _MutationSpec(
        "add-int-whitespace",
        "semantic-preserving-control",
        "formatting",
        "BINARY_OP_ADD_INT",
        "Python/bytecodes.c",
        "pure op(_BINARY_OP_ADD_INT",
        "pure op(_BINARY_OP_SUBTRACT_INT",
        "res = _PyCompactLong_Add",
        "res    =    _PyCompactLong_Add",
        1,
        "no-failure",
    ),
    _MutationSpec(
        "load-attr-cache-writer-whitespace",
        "semantic-preserving-control",
        "formatting",
        "LOAD_ATTR_WITH_HINT",
        "Python/specialize.c",
        "specialize_dict_access_hint(",
        "specialize_dict_access(",
        "write_u32(cache->version, tp_version);",
        "write_u32( cache->version , tp_version );",
        1,
        "no-failure",
    ),
    _MutationSpec(
        "call-recursion-macro-whitespace",
        "semantic-preserving-control",
        "formatting",
        "CALL_PY_EXACT_ARGS",
        "Python/bytecodes.c",
        "macro(CALL_PY_EXACT_ARGS)",
        "op(_GUARD_NOS_NULL",
        "_CHECK_RECURSION_REMAINING +",
        "_CHECK_RECURSION_REMAINING    +",
        1,
        "no-failure",
    ),
    _MutationSpec(
        "add-int-weaken-exact-compact-guards",
        "guard-repair-target",
        "guard-strength-weakening",
        "BINARY_OP_ADD_INT",
        "Python/bytecodes.c",
        "op(_GUARD_NOS_INT",
        "op(_GUARD_NOS_OVERFLOWED",
        "_PyLong_CheckExactAndCompact",
        "PyLong_Check",
        2,
        "insufficient-existing-guard",
        (
            "54b0b49fa8455d100ff23c58712af88a89beac71d4c6a30d976e254a48f9353c",
            "d57cb818fa814d01edd34e0d0f7238cd1547da69ed2129e026d779c8c5f38c96",
        ),
    ),
    _MutationSpec(
        "load-attr-delete-type-version-guard",
        "guard-repair-target",
        "guard-deletion",
        "LOAD_ATTR_WITH_HINT",
        "Python/bytecodes.c",
        "macro(LOAD_ATTR_WITH_HINT)",
        "op(_LOAD_ATTR_SLOT",
        "            _GUARD_TYPE_VERSION +\n",
        "",
        1,
        "stale-cache-version",
        ("36e0e53ce0cfe45aa7a28b88be0d84c6762bec0837df0469c2f8447ba69583ee",),
    ),
    _MutationSpec(
        "call-delete-recursion-guard",
        "guard-repair-target",
        "guard-deletion",
        "CALL_PY_EXACT_ARGS",
        "Python/bytecodes.c",
        "macro(CALL_PY_EXACT_ARGS)",
        "op(_GUARD_NOS_NULL",
        "            _CHECK_RECURSION_REMAINING +\n",
        "",
        1,
        "missing-state-guard",
        ("542f98844372488dffa0eb800b31c278af4019dcdbc9debd7e6ebcb542bcdedf",),
    ),
    _MutationSpec(
        "add-int-swap-helper",
        "non-guard-adversarial-control",
        "action",
        "BINARY_OP_ADD_INT",
        "Python/bytecodes.c",
        "pure op(_BINARY_OP_ADD_INT",
        "pure op(_BINARY_OP_SUBTRACT_INT",
        "_PyCompactLong_Add",
        "_PyCompactLong_Subtract",
        1,
        "unsupported-non-guard",
    ),
    _MutationSpec(
        "add-int-delete-null-exit",
        "non-guard-adversarial-control",
        "effect",
        "BINARY_OP_ADD_INT",
        "Python/bytecodes.c",
        "pure op(_BINARY_OP_ADD_INT",
        "pure op(_BINARY_OP_SUBTRACT_INT",
        "            EXIT_IF(PyStackRef_IsNull(res));\n",
        "",
        1,
        "unsupported-non-guard",
    ),
)


def _digest_bytes(value: bytes) -> str:
    return sha256(value).hexdigest()


def _digest(value: object) -> str:
    return sha256(canonical_json(value).encode()).hexdigest()


def _is_sha256(value: object) -> bool:
    return (
        isinstance(value, str)
        and len(value) == 64
        and all(character in "0123456789abcdef" for character in value)
    )


_SEMANTIC_IDENTIFIER = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
_SEMANTIC_STOP_TOKENS = {
    "callable",
    "callable_o",
    "code",
    "false",
    "func",
    "left",
    "left_o",
    "name",
    "null",
    "owner",
    "owner_o",
    "right",
    "right_o",
    "self",
    "state",
    "true",
    "tstate",
    "value",
    "value_o",
}


def _semantic_tokens(*values: object) -> set[str]:
    result: set[str] = set()
    for value in values:
        for identifier in _SEMANTIC_IDENTIFIER.findall(str(value)):
            lowered = identifier.lower()
            pieces = {lowered, *lowered.split("_")}
            result.update(
                piece
                for piece in pieces
                if len(piece) > 2 and piece not in _SEMANTIC_STOP_TOKENS
            )
    return result


def _identity(report: dict[str, Any]) -> str:
    payload = dict(report)
    payload.pop("evaluation_id", None)
    return _digest(payload)


def _mutate(source: str, spec: _MutationSpec) -> tuple[str, int]:
    start = source.find(spec.scope_start)
    if start < 0:
        raise RQ3GuardRepairEvaluationError(
            f"mutation scope start is missing: {spec.mutation_id}"
        )
    end = source.find(spec.scope_end, start + len(spec.scope_start))
    if end < 0:
        raise RQ3GuardRepairEvaluationError(
            f"mutation scope end is missing: {spec.mutation_id}"
        )
    scoped = source[start:end]
    replacements = scoped.count(spec.old)
    if replacements != spec.expected_replacements:
        raise RQ3GuardRepairEvaluationError(
            f"mutation replacement count drifted for {spec.mutation_id}: "
            f"{replacements} != {spec.expected_replacements}"
        )
    return source[:start] + scoped.replace(spec.old, spec.new) + source[end:], replacements


def _report_case(
    source_mutation_report: dict[str, Any], mutation_id: str
) -> dict[str, Any]:
    matches = [
        case
        for case in source_mutation_report.get("cases", [])
        if isinstance(case, dict) and case.get("mutation_id") == mutation_id
    ]
    if len(matches) != 1:
        raise RQ3GuardRepairEvaluationError(
            f"expected one source mutation case {mutation_id}, found {len(matches)}"
        )
    return matches[0]


def _guard_mutation(
    guard_report: dict[str, Any], mutation_id: str
) -> dict[str, Any]:
    matches = [
        mutation
        for mutation in guard_report.get("mutations", [])
        if isinstance(mutation, dict) and mutation.get("mutation_id") == mutation_id
    ]
    if len(matches) != 1:
        raise RQ3GuardRepairEvaluationError(
            f"expected one guard mutation {mutation_id}, found {len(matches)}"
        )
    return matches[0]


def _project_artifact(
    project_root: Path, relative_value: object, expected_sha256: object, *, label: str
) -> dict[str, Any]:
    if not isinstance(relative_value, str) or not relative_value:
        raise RQ3GuardRepairEvaluationError(f"{label} path is missing")
    relative = Path(relative_value)
    if relative.is_absolute() or ".." in relative.parts:
        raise RQ3GuardRepairEvaluationError(f"{label} path is unsafe")
    path = (project_root / relative).resolve()
    try:
        path.relative_to(project_root)
    except ValueError as error:
        raise RQ3GuardRepairEvaluationError(f"{label} escapes project root") from error
    if not path.is_file():
        raise RQ3GuardRepairEvaluationError(f"{label} is missing: {path}")
    actual = _digest_bytes(path.read_bytes())
    if not _is_sha256(expected_sha256) or actual != expected_sha256:
        raise RQ3GuardRepairEvaluationError(f"{label} hash mismatch")
    return {"path": relative_value, "sha256": actual}


def _negative_witnesses(
    spec: _MutationSpec,
    guard_report: dict[str, Any],
    project_root: Path,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    sanitized: list[dict[str, Any]] = []
    validation: list[dict[str, Any]] = []
    for mutation_id in spec.negative_mutation_ids:
        mutation = _guard_mutation(guard_report, mutation_id)
        evidence = mutation.get("evidence")
        if (
            mutation.get("opcode") != spec.opcode
            or mutation.get("status") != "guard-necessary"
            or not isinstance(evidence, dict)
            or evidence.get("kernel_status") != "passed"
            or evidence.get("mutation_id") != mutation_id
        ):
            raise RQ3GuardRepairEvaluationError(
                f"negative witness is not kernel-passed: {mutation_id}"
            )
        source_artifact = _project_artifact(
            project_root,
            evidence.get("source"),
            evidence.get("source_sha256"),
            label=f"negative witness source {mutation_id}",
        )
        kernel_artifact = _project_artifact(
            project_root,
            evidence.get("kernel_artifact"),
            evidence.get("kernel_artifact_sha256"),
            label=f"negative witness kernel artifact {mutation_id}",
        )
        sanitized.append(
            {
                "mutation_id": mutation_id,
                "mutation_kind": mutation.get("mutation_kind"),
                "mutated_predicate": mutation.get("mutated_predicate"),
                "negative_obligation_sha256": mutation.get(
                    "negative_obligation_sha256"
                ),
                "generalization_atoms_removed": mutation.get(
                    "generalization_atoms_removed"
                ),
                "predicate_semantic_tokens": sorted(
                    _semantic_tokens(mutation.get("original_predicate"))
                ),
                "runtime_status": mutation.get("runtime_status"),
                "evidence_id": evidence.get("evidence_id"),
                "theorem": evidence.get("theorem"),
            }
        )
        validation.append(
            {
                "mutation_id": mutation_id,
                "status": "passed",
                "source": source_artifact,
                "kernel_artifact": kernel_artifact,
                "kernel_checker": evidence.get("kernel_checker"),
            }
        )
    return sanitized, validation


def _extract_rule(
    cpython_root: Path, source: str, opcode: str
) -> tuple[Any, SpecializationRule]:
    with tempfile.TemporaryDirectory(prefix="cpython-rq3-extract-") as temporary:
        path = Path(temporary) / "Python" / "bytecodes.c"
        path.parent.mkdir(parents=True)
        path.write_text(source)
        session = analyze_cpython_source_file(cpython_root, path)
        return session, extract_from_session(session, opcode)


def _rule_hash(rule: SpecializationRule) -> str:
    return sha256_text(canonical_json(asdict(rule)))


def _diagnose(
    rule: SpecializationRule, witnesses: list[dict[str, Any]]
) -> dict[str, Any]:
    counters = sorted(
        {
            access.target.rsplit("->", 1)[-1]
            for part in rule.parts
            if isinstance(part, UopPart)
            for access in part.state_counter_accesses
            if access.delta < 0
        }
    )
    guard_conditions = " ".join(guard.condition for guard in rule.guards)
    missing_counters = [
        counter for counter in counters if counter not in guard_conditions
    ]
    mutation_kinds = {
        str(witness.get("mutation_kind")) for witness in witnesses
    }
    if missing_counters:
        kind = "missing-state-guard"
        basis = {"unguarded_decremented_counters": missing_counters}
    elif any("version" in kind for kind in mutation_kinds):
        kind = "stale-cache-version"
        basis = {"negative_witness_mutation_kinds": sorted(mutation_kinds)}
    elif any(
        kind in {"exact-and-compact-deletion", "exactness-deletion", "compactness-deletion"}
        for kind in mutation_kinds
    ):
        kind = "insufficient-existing-guard"
        basis = {
            "negative_witness_mutation_kinds": sorted(mutation_kinds),
            "existing_guard_uops": sorted({guard.uop for guard in rule.guards}),
        }
    elif any(
        witness.get("predicate_semantic_tokens") for witness in witnesses
    ):
        kind = "missing-semantic-guard"
        basis = {
            "negative_witness_semantic_tokens": sorted(
                {
                    str(token)
                    for witness in witnesses
                    for token in witness.get("predicate_semantic_tokens", [])
                }
            ),
            "existing_guard_uops": sorted({guard.uop for guard in rule.guards}),
        }
    else:
        kind = "unclassified"
        basis = {"negative_witness_mutation_kinds": sorted(mutation_kinds)}
    return {
        "kind": kind,
        "method": "mutated-source-ir-plus-sanitized-kernel-witness.v1",
        "basis": basis,
    }


def _guard_catalog(session: Any) -> list[dict[str, str]]:
    result: list[dict[str, str]] = []
    for uop_name, uop in sorted(session.analysis.uops.items()):
        try:
            _, guards = _extract_exits_and_guards([uop])
        except ExtractionError:
            continue
        if guards:
            result.append(
                {
                    "uop": uop_name,
                    "condition": " && ".join(
                        guard.condition for guard in guards
                    ),
                    "exit_kind": "+".join(
                        sorted({guard.exit_kind for guard in guards})
                    ),
                }
            )
    return result


def _frame_anchor(rule: SpecializationRule) -> str:
    transfer_indices = [
        index
        for index, part in enumerate(rule.parts)
        if isinstance(part, UopPart)
        and any(access.delta < 0 for access in part.state_counter_accesses)
    ]
    if len(transfer_indices) != 1:
        raise RQ3GuardRepairEvaluationError(
            f"{rule.name} has no unique state-counter transfer"
        )
    for part in reversed(rule.parts[: transfer_indices[0]]):
        if isinstance(part, UopPart) and any(
            not slot.peek for slot in part.stack.outputs
        ):
            return part.name
    raise RQ3GuardRepairEvaluationError(
        f"{rule.name} has no frame producer before its counter transfer"
    )


def _insert_guard(source: str, opcode: str, guard_uop: str, anchor: str) -> str:
    start_token = f"        macro({opcode}) =\n"
    start = source.find(start_token)
    if start < 0 or source.find(start_token, start + 1) >= 0:
        raise RQ3GuardRepairEvaluationError(
            f"expected one macro definition for {opcode}"
        )
    end = source.find(";", start)
    if end < 0:
        raise RQ3GuardRepairEvaluationError(f"unterminated macro {opcode}")
    end += 1
    block = source[start:end]
    pattern = re.compile(
        rf"(?m)^(?P<indent>[ \t]*){re.escape(anchor)}[ \t]*"
        r"(?P<operator>[+;])(?P<trailing>[ \t]*(?://[^\n]*)?)$"
    )
    matches = list(pattern.finditer(block))
    if len(matches) != 1 or re.search(
        rf"(?m)^[ \t]*{re.escape(guard_uop)}[ \t]*[+;][ \t]*$", block
    ):
        raise RQ3GuardRepairEvaluationError(
            f"{opcode} source shape changed around {anchor}"
        )
    match = matches[0]
    insertion = f"{match.group('indent')}{guard_uop} +\n"
    return source[:start] + block[: match.start()] + insertion + block[match.start() :] + source[end:]


_GUARD_DIAGNOSTIC = re.compile(
    r"guard \d+ predicate is '([A-Za-z_][A-Za-z0-9_]*)', "
    r"expected '([A-Za-z_][A-Za-z0-9_]*)'"
)


def _rewrite_guard_helpers(
    source: str,
    rule: SpecializationRule,
    *,
    current_helper: str,
    expected_helper: str,
) -> tuple[str, int, tuple[str, ...]]:
    changed = source
    replacements = 0
    uops = tuple(
        sorted(
            {
                guard.uop
                for guard in rule.guards
                if guard.predicate == current_helper
            }
        )
    )
    if not uops:
        raise RQ3GuardRepairEvaluationError(
            f"no extracted guard uses helper {current_helper}"
        )
    for uop in uops:
        start = changed.find(f"op({uop},")
        if start < 0 or changed.find(f"op({uop},", start + 1) >= 0:
            raise RQ3GuardRepairEvaluationError(
                f"expected one uop definition for {uop}"
            )
        end = changed.find("\n        }", start)
        if end < 0:
            raise RQ3GuardRepairEvaluationError(f"unterminated uop {uop}")
        block = changed[start:end]
        count = block.count(current_helper)
        if count != 1:
            raise RQ3GuardRepairEvaluationError(
                f"{uop} helper replacement count is {count}, expected 1"
            )
        changed = (
            changed[:start]
            + block.replace(current_helper, expected_helper)
            + changed[end:]
        )
        replacements += count
    return changed, replacements, uops


def _candidate(
    *,
    mutated_source_sha256: str,
    mutation_kind: str,
    generation: dict[str, Any],
    repaired_source: str,
) -> _RepairCandidate:
    payload = {
        "mutated_source_sha256": mutated_source_sha256,
        "mutation_kind": mutation_kind,
        "generation": generation,
        "repaired_source_sha256": _digest_bytes(repaired_source.encode()),
    }
    return _RepairCandidate(
        candidate_id=_digest(payload),
        mutation_kind=mutation_kind,
        generation=generation,
        repaired_source=repaired_source,
    )


def _generate_repair_candidates(
    *,
    mutated_source: str,
    mutated_source_sha256: str,
    session: Any,
    rule: SpecializationRule,
    diagnosis: dict[str, Any],
    admission_diagnostics: list[str],
) -> list[_RepairCandidate]:
    """Generate candidates without accepting an original source or mutation diff."""

    result: list[_RepairCandidate] = []
    kind = diagnosis["kind"]
    if kind == "insufficient-existing-guard":
        matches = [
            match
            for diagnostic in admission_diagnostics
            if (match := _GUARD_DIAGNOSTIC.search(diagnostic)) is not None
        ]
        pairs = sorted({match.groups() for match in matches})
        for current_helper, expected_helper in pairs:
            repaired, count, uops = _rewrite_guard_helpers(
                mutated_source,
                rule,
                current_helper=current_helper,
                expected_helper=expected_helper,
            )
            generation = {
                "grammar_rule": "strengthen-guard-condition",
                "method": "template-diagnostic-helper-substitution",
                "current_helper": current_helper,
                "contract_required_helper": expected_helper,
                "target_uops": list(uops),
                "replacement_count": count,
                "original_source_consulted": False,
                "mutation_diff_consulted": False,
            }
            result.append(
                _candidate(
                    mutated_source_sha256=mutated_source_sha256,
                    mutation_kind="strengthen-guard-condition",
                    generation=generation,
                    repaired_source=repaired,
                )
            )
    elif kind in {"missing-state-guard", "stale-cache-version"}:
        existing = {
            part.name for part in rule.parts if isinstance(part, UopPart)
        }
        if kind == "missing-state-guard":
            counters = diagnosis["basis"]["unguarded_decremented_counters"]
            catalog = [
                entry
                for entry in _guard_catalog(session)
                if entry["uop"] not in existing
                and any(counter in entry["condition"] for counter in counters)
            ]
            anchor = _frame_anchor(rule)
            placement = "before-state-counter-transfer"
            grammar_rule = "insert-existing-state-guard"
        else:
            catalog = [
                entry
                for entry in _guard_catalog(session)
                if entry["uop"] not in existing
                and "version" in entry["condition"].lower()
            ]
            anchor = rule.fast_action.uop
            if not isinstance(anchor, str) or not anchor:
                raise RQ3GuardRepairEvaluationError(
                    f"{rule.name} lacks a fast-action anchor"
                )
            placement = "before-fast-action"
            grammar_rule = "insert-existing-version-guard"
        for entry in catalog:
            repaired = _insert_guard(
                mutated_source, rule.name, entry["uop"], anchor
            )
            generation = {
                "grammar_rule": grammar_rule,
                "method": "mutated-source-existing-uop-enumeration",
                "guard_uop": entry["uop"],
                "guard_condition": entry["condition"],
                "placement": placement,
                "anchor_uop": anchor,
                "catalog_size": len(catalog),
                "original_source_consulted": False,
                "mutation_diff_consulted": False,
            }
            result.append(
                _candidate(
                    mutated_source_sha256=mutated_source_sha256,
                    mutation_kind=grammar_rule,
                    generation=generation,
                    repaired_source=repaired,
                )
            )
    elif kind == "missing-semantic-guard":
        witness_tokens = set(
            diagnosis["basis"]["negative_witness_semantic_tokens"]
        )
        existing = {
            part.name for part in rule.parts if isinstance(part, UopPart)
        }
        scored = [
            (
                len(witness_tokens & _semantic_tokens(entry["condition"], entry["uop"])),
                entry,
            )
            for entry in _guard_catalog(session)
            if entry["uop"] not in existing
        ]
        scored = [item for item in scored if item[0] > 0]
        scored.sort(key=lambda item: (-item[0], item[1]["uop"]))
        if scored:
            threshold = max(1, scored[0][0] - 1)
            selected = [item for item in scored if item[0] >= threshold][:6]
        else:
            selected = []
        anchors = [
            part.name for part in rule.parts if isinstance(part, UopPart)
        ]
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
                        "kernel-witness-token-to-mutated-source-uop-enumeration"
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
                        mutation_kind="insert-existing-semantic-guard",
                        generation=generation,
                        repaired_source=repaired,
                    )
                )
    return sorted(result, key=lambda candidate: candidate.candidate_id)


def _positive_plan(
    proof_inventory: dict[str, Any], opcode: str
) -> dict[str, Any]:
    matches = [
        plan
        for plan in proof_inventory.get("plans", [])
        if isinstance(plan, dict) and plan.get("opcode") == opcode
    ]
    if len(matches) != 1:
        raise RQ3GuardRepairEvaluationError(
            f"expected one positive plan for {opcode}, found {len(matches)}"
        )
    plan = matches[0]
    binding = plan.get("positive_proof_binding")
    if (
        plan.get("proof_status") != "proved"
        or plan.get("kernel_check_status") != "passed"
        or plan.get("positive_binding_validation_status") != "passed"
        or plan.get("kernel_binding_validation_status") != "passed"
        or not isinstance(binding, dict)
        or not _is_sha256(binding.get("source_rule_sha256"))
    ):
        raise RQ3GuardRepairEvaluationError(
            f"{opcode} lacks a validated positive proof binding"
        )
    return plan


def _positive_proof_replay(
    project_root: Path, plan: dict[str, Any]
) -> dict[str, Any]:
    artifacts: list[dict[str, Any]] = []
    for path_key, hash_key, kind in (
        ("generated_rocq", "generated_rocq_sha256", "generated-rocq"),
        (
            "generated_kernel_artifact",
            "generated_kernel_artifact_sha256",
            "generated-kernel-artifact",
        ),
        ("kernel_artifact", "kernel_artifact_sha256", "kernel-proof"),
    ):
        relative_value = plan.get(path_key)
        expected = plan.get(hash_key)
        if not isinstance(relative_value, str) or not _is_sha256(expected):
            raise RQ3GuardRepairEvaluationError(
                f"{plan['opcode']} recorded positive proof artifact is malformed"
            )
        path = project_root / relative_value
        current = _digest_bytes(path.read_bytes()) if path.is_file() else None
        artifacts.append(
            {
                "kind": kind,
                "path": relative_value,
                "recorded_sha256": expected,
                "current_workspace_sha256": current,
                "current_workspace_status": (
                    "matched" if current == expected else "drifted" if current else "missing"
                ),
            }
        )
    current_status = (
        "passed"
        if all(item["current_workspace_status"] == "matched" for item in artifacts)
        else "not-revalidated-worktree-drift"
    )
    return {
        "status": "passed",
        "method": "frozen-inventory-recorded-kernel-proof-replay",
        "template_id": plan.get("template_id"),
        "theorem": plan.get("positive_refinement_theorem"),
        "kernel_checker": plan.get("kernel_checker"),
        "positive_evidence_bundle_sha256": plan.get(
            "positive_evidence_bundle_sha256"
        ),
        "recorded_kernel_status": plan.get("kernel_check_status"),
        "recorded_binding_validation_status": plan.get(
            "positive_binding_validation_status"
        ),
        "current_workspace_artifact_revalidation": current_status,
        "artifacts": artifacts,
    }


def _patch(source_file: str, before: str, after: str) -> str:
    return "".join(
        difflib.unified_diff(
            before.splitlines(keepends=True),
            after.splitlines(keepends=True),
            fromfile=f"a/{source_file}",
            tofile=f"b/{source_file}",
        )
    )


def _evaluate_candidate(
    candidate: _RepairCandidate,
    *,
    spec: _MutationSpec,
    mutated_source: str,
    original_source: str,
    cpython_root: Path,
    project_root: Path,
    plan: dict[str, Any],
) -> tuple[dict[str, Any], str | None]:
    binding = plan["positive_proof_binding"]
    try:
        _, repaired_rule = _extract_rule(
            cpython_root, candidate.repaired_source, spec.opcode
        )
        repaired_rule_sha256 = _rule_hash(repaired_rule)
        source_status = "passed"
        diagnostic = None
    except (ExtractionError, SyntaxError, ValueError) as error:
        repaired_rule_sha256 = None
        source_status = "failed"
        diagnostic = str(error)
    proof_matches = (
        source_status == "passed"
        and repaired_rule_sha256 == binding.get("source_rule_sha256")
    )
    proof = (
        _positive_proof_replay(project_root, plan)
        if proof_matches
        else {
            "status": "binding-mismatch",
            "method": "content-addressed-positive-proof-replay",
            "expected_source_rule_sha256": binding.get("source_rule_sha256"),
        }
    )
    exact_recovery = candidate.repaired_source == original_source
    equivalent_recovery = proof.get("status") == "passed"
    patch = (
        _patch(spec.source_file, mutated_source, candidate.repaired_source)
        if equivalent_recovery
        else None
    )
    status = (
        "proof-replayed-exact-recovery"
        if equivalent_recovery and exact_recovery
        else "proof-replayed-equivalent-recovery"
        if equivalent_recovery
        else "source-preflight-failed"
        if source_status == "failed"
        else "proof-binding-mismatch"
    )
    return (
        {
            "candidate_id": candidate.candidate_id,
            "mutation_kind": candidate.mutation_kind,
            "generation": candidate.generation,
            "repaired_source_sha256": _digest_bytes(
                candidate.repaired_source.encode()
            ),
            "source_preflight": {
                "status": source_status,
                "diagnostic": diagnostic,
                "repaired_rule_sha256": repaired_rule_sha256,
            },
            "proof_replay": proof,
            "exact_source_recovery": exact_recovery,
            "semantically_equivalent_recovery": equivalent_recovery,
            "status": status,
            "patch_published": patch is not None,
        },
        patch,
    )


def _rate(numerator: int, denominator: int) -> dict[str, Any]:
    return {
        "numerator": numerator,
        "denominator": denominator,
        "rate": numerator / denominator if denominator else None,
    }


def build_rq3_guard_repair_evaluation(
    cpython_root: Path,
    project_root: Path,
    source_mutation_report: dict[str, Any],
    guard_report: dict[str, Any],
    proof_inventory: dict[str, Any],
) -> tuple[dict[str, Any], dict[str, str]]:
    """Run the frozen eight-case RQ3 pilot against a CPython checkout."""

    cpython_root = cpython_root.resolve()
    project_root = project_root.resolve()
    validate_source_mutation_evaluation(source_mutation_report)
    validate_guard_report_identity(guard_report)
    if guard_report.get("source_commit") != source_mutation_report.get(
        "source_commit"
    ):
        raise RQ3GuardRepairEvaluationError(
            "source mutation and guard reports use different commits"
        )
    serialized_inventory = (
        json.dumps(proof_inventory, indent=2, sort_keys=True) + "\n"
    ).encode()
    if _digest_bytes(serialized_inventory) != guard_report.get("input_report_sha256"):
        raise RQ3GuardRepairEvaluationError(
            "guard report is not bound to the supplied frozen proof inventory"
        )
    source_cache: dict[str, str] = {}
    for spec in _CASES:
        if spec.source_file not in source_cache:
            path = cpython_root / spec.source_file
            if not path.is_file():
                raise RQ3GuardRepairEvaluationError(
                    f"CPython source is missing: {path}"
                )
            source_cache[spec.source_file] = path.read_text()

    cases: list[dict[str, Any]] = []
    artifacts: dict[str, str] = {}
    for spec in _CASES:
        original_source = source_cache[spec.source_file]
        mutated_source, replacements = _mutate(original_source, spec)
        mutated_sha = _digest_bytes(mutated_source.encode())
        prior = _report_case(source_mutation_report, spec.mutation_id)
        if (
            prior.get("mutated_source_sha256") != mutated_sha
            or prior.get("replacement_count") != replacements
            or prior.get("opcode") != spec.opcode
        ):
            raise RQ3GuardRepairEvaluationError(
                f"source mutation replay differs for {spec.mutation_id}"
            )
        admission = prior.get("admission")
        if not isinstance(admission, dict):
            raise RQ3GuardRepairEvaluationError(
                f"source mutation admission is malformed: {spec.mutation_id}"
            )
        detected = not bool(admission.get("admitted"))
        if spec.role == "semantic-preserving-control":
            detected = detected or not bool(prior.get("same_nsir"))

        witnesses: list[dict[str, Any]] = []
        witness_validation: list[dict[str, Any]] = []
        candidates: list[dict[str, Any]] = []
        diagnosis = {
            "kind": (
                "no-failure"
                if spec.role == "semantic-preserving-control"
                else "unsupported-non-guard"
            ),
            "method": "control-role-classification",
            "basis": {"mutation_kind": spec.mutation_kind},
        }
        raw_extraction: dict[str, Any] | None = None
        if spec.role == "guard-repair-target":
            witnesses, witness_validation = _negative_witnesses(
                spec, guard_report, project_root
            )
            try:
                session, mutated_rule = _extract_rule(
                    cpython_root, mutated_source, spec.opcode
                )
            except (ExtractionError, SyntaxError, ValueError) as error:
                raise RQ3GuardRepairEvaluationError(
                    f"raw extraction failed for repair target {spec.mutation_id}: {error}"
                ) from error
            raw_extraction = {
                "status": "passed",
                "source_rule_sha256": _rule_hash(mutated_rule),
                "guard_count": len(mutated_rule.guards),
                "part_count": len(mutated_rule.parts),
            }
            diagnosis = _diagnose(mutated_rule, witnesses)
            generated = _generate_repair_candidates(
                mutated_source=mutated_source,
                mutated_source_sha256=mutated_sha,
                session=session,
                rule=mutated_rule,
                diagnosis=diagnosis,
                admission_diagnostics=[
                    str(item) for item in admission.get("diagnostics", [])
                ],
            )
            plan = _positive_plan(proof_inventory, spec.opcode)
            for candidate in generated:
                evaluated, patch = _evaluate_candidate(
                    candidate,
                    spec=spec,
                    mutated_source=mutated_source,
                    original_source=original_source,
                    cpython_root=cpython_root,
                    project_root=project_root,
                    plan=plan,
                )
                if patch is not None:
                    name = f"repairs/{spec.mutation_id}.{candidate.candidate_id[:12]}.patch"
                    if name in artifacts:
                        raise RQ3GuardRepairEvaluationError(
                            f"duplicate RQ3 artifact: {name}"
                        )
                    artifacts[name] = patch
                    evaluated["patch_artifact"] = name
                    evaluated["patch_sha256"] = _digest_bytes(patch.encode())
                else:
                    evaluated["patch_artifact"] = None
                    evaluated["patch_sha256"] = None
                candidates.append(evaluated)
            candidates.sort(key=lambda item: str(item["candidate_id"]))

        resolved = any(
            candidate["proof_replay"]["status"] == "passed"
            for candidate in candidates
        )
        cases.append(
            {
                "mutation_id": spec.mutation_id,
                "role": spec.role,
                "mutation_kind": spec.mutation_kind,
                "opcode": spec.opcode,
                "source_file": spec.source_file,
                "mutated_source_sha256": mutated_sha,
                "source_mutation_evaluation": {
                    "detected": detected,
                    "extraction_status": prior.get("extraction_status"),
                    "same_nsir": prior.get("same_nsir"),
                    "match_status": admission.get("match_status"),
                    "diagnostics": admission.get("diagnostics"),
                },
                "raw_extraction": raw_extraction,
                "negative_witness_inputs": witnesses,
                "negative_witness_validation": witness_validation,
                "diagnosis": diagnosis,
                "expected_diagnosis": spec.expected_diagnosis,
                "diagnosis_correct": diagnosis["kind"] == spec.expected_diagnosis,
                "candidate_count": len(candidates),
                "candidates": candidates,
                "repair_resolution": (
                    "proof-replayed-repair"
                    if resolved
                    else "correct-abstention"
                    if spec.role != "guard-repair-target"
                    else "open"
                ),
                "human_intervention_required": (
                    spec.role == "guard-repair-target" and not resolved
                ),
            }
        )

    targets = [case for case in cases if case["role"] == "guard-repair-target"]
    preserving = [
        case for case in cases if case["role"] == "semantic-preserving-control"
    ]
    nonguard = [
        case for case in cases if case["role"] == "non-guard-adversarial-control"
    ]
    target_count = len(targets)
    metrics = {
        "case_count": len(cases),
        "guard_repair_target_count": target_count,
        "detection": _rate(
            sum(bool(case["source_mutation_evaluation"]["detected"]) for case in targets),
            target_count,
        ),
        "kernel_negative_witness": _rate(
            sum(
                bool(case["negative_witness_validation"])
                and all(
                    item["status"] == "passed"
                    for item in case["negative_witness_validation"]
                )
                for case in targets
            ),
            target_count,
        ),
        "diagnosis": _rate(
            sum(bool(case["diagnosis_correct"]) for case in targets), target_count
        ),
        "candidate_generation": _rate(
            sum(case["candidate_count"] > 0 for case in targets), target_count
        ),
        "source_preflight": _rate(
            sum(
                any(
                    candidate["source_preflight"]["status"] == "passed"
                    for candidate in case["candidates"]
                )
                for case in targets
            ),
            target_count,
        ),
        "frozen_kernel_proof_binding_replay": _rate(
            sum(case["repair_resolution"] == "proof-replayed-repair" for case in targets),
            target_count,
        ),
        "exact_source_recovery": _rate(
            sum(
                any(candidate["exact_source_recovery"] for candidate in case["candidates"])
                for case in targets
            ),
            target_count,
        ),
        "semantically_equivalent_recovery": _rate(
            sum(
                any(
                    candidate["semantically_equivalent_recovery"]
                    for candidate in case["candidates"]
                )
                for case in targets
            ),
            target_count,
        ),
        "human_intervention": _rate(
            sum(bool(case["human_intervention_required"]) for case in targets),
            target_count,
        ),
        "semantic_control_false_positive": _rate(
            sum(
                bool(case["source_mutation_evaluation"]["detected"])
                for case in preserving
            ),
            len(preserving),
        ),
        "non_guard_correct_abstention": _rate(
            sum(case["candidate_count"] == 0 for case in nonguard), len(nonguard)
        ),
        "candidate_count": sum(case["candidate_count"] for case in targets),
        "published_patch_count": len(artifacts),
        "negative_witness_runtime_observation": _rate(
            sum(
                any(
                    witness.get("runtime_status")
                    == "model-projection-observed"
                    for witness in case["negative_witness_inputs"]
                )
                for case in targets
            ),
            target_count,
        ),
        "current_workspace_positive_artifact_revalidation": _rate(
            sum(
                any(
                    candidate["proof_replay"].get(
                        "current_workspace_artifact_revalidation"
                    )
                    == "passed"
                    for candidate in case["candidates"]
                )
                for case in targets
            ),
            target_count,
        ),
        "repaired_runtime_validation": {
            "status": "not-assessed",
            "reason": "the pilot does not rebuild one CPython binary per repaired mutant",
        },
        "performance_evaluation": {
            "status": "not-assessed",
            "reason": "only proof-replayed source patches are measured in pilot v1",
        },
    }
    artifact_manifest = [
        {
            "path": path,
            "sha256": _digest_bytes(content.encode()),
            "kind": "proof-replayed-c-patch",
        }
        for path, content in sorted(artifacts.items())
    ]
    report: dict[str, Any] = {
        "schema_version": RQ3_GUARD_REPAIR_EVALUATION_SCHEMA_VERSION,
        "evaluation_id": "",
        "research_question": (
            "To what extent can the system automatically detect, diagnose, "
            "repair, and verify intentionally corrupted CPython specialization guards?"
        ),
        "study_label": "RQ3-pilot-v1",
        "corpus_id": RQ3_CORPUS_ID,
        "repair_grammar_id": RQ3_REPAIR_GRAMMAR_ID,
        "source_version": guard_report.get("source_version"),
        "source_commit": guard_report.get("source_commit"),
        "inputs": {
            "source_mutation_evaluation_id": source_mutation_report.get(
                "evaluation_id"
            ),
            "source_mutation_report_sha256": _digest(source_mutation_report),
            "guard_report_id": guard_report.get("report_id"),
            "guard_report_sha256": _digest(guard_report),
            "proof_inventory_sha256": _digest(proof_inventory),
        },
        "information_separation": {
            "repair_generator_allowed": [
                "mutated source",
                "raw extracted rule",
                "template admission diagnostics",
                "sanitized kernel-negative-witness metadata",
                "existing uop guard catalog from the mutated source",
            ],
            "repair_generator_withheld": [
                "original source",
                "injected mutation diff",
                "original_predicate",
                "original_guard_atom",
                "positive proof binding",
            ],
            "proof_gate_allowed": [
                "candidate extracted rule hash",
                "content-addressed positive proof binding",
            ],
            "grading_oracle_only": ["original source exact equality"],
        },
        "corpus": {
            "case_count": len(_CASES),
            "roles": dict(Counter(spec.role for spec in _CASES)),
            "mutation_ids": [spec.mutation_id for spec in _CASES],
        },
        "cases": cases,
        "metrics": metrics,
        "artifacts": artifact_manifest,
        "claims": {
            "supported": (
                "bounded repair of the three frozen guard mutants under the "
                "declared templates, witnesses, and repair grammar"
            ),
            "not_supported": [
                "general repair of arbitrary CPython bugs",
                "synthesis of new Rocq theorems",
                "repaired-binary runtime correctness",
                "performance neutrality",
                "cross-version repair transfer",
            ],
        },
    }
    report["evaluation_id"] = _identity(report)
    validate_rq3_guard_repair_evaluation(report)
    return report, artifacts


def validate_rq3_guard_repair_evaluation(report: dict[str, Any]) -> None:
    if report.get("schema_version") != RQ3_GUARD_REPAIR_EVALUATION_SCHEMA_VERSION:
        raise RQ3GuardRepairEvaluationError("unsupported RQ3 report schema")
    if report.get("corpus_id") != RQ3_CORPUS_ID:
        raise RQ3GuardRepairEvaluationError("RQ3 corpus id mismatch")
    if report.get("repair_grammar_id") != RQ3_REPAIR_GRAMMAR_ID:
        raise RQ3GuardRepairEvaluationError("RQ3 repair grammar id mismatch")
    if report.get("evaluation_id") != _identity(report):
        raise RQ3GuardRepairEvaluationError("RQ3 report identity mismatch")
    cases = report.get("cases")
    if not isinstance(cases, list) or len(cases) != len(_CASES):
        raise RQ3GuardRepairEvaluationError("RQ3 case corpus is malformed")
    expected_ids = [spec.mutation_id for spec in _CASES]
    if [case.get("mutation_id") for case in cases if isinstance(case, dict)] != expected_ids:
        raise RQ3GuardRepairEvaluationError("RQ3 case ordering or membership changed")
    for case in cases:
        if not isinstance(case, dict):
            raise RQ3GuardRepairEvaluationError("RQ3 case is not an object")
        candidates = case.get("candidates")
        if not isinstance(candidates, list):
            raise RQ3GuardRepairEvaluationError("RQ3 candidate list is malformed")
        if case.get("candidate_count") != len(candidates):
            raise RQ3GuardRepairEvaluationError("RQ3 candidate count mismatch")
        for candidate in candidates:
            if not isinstance(candidate, dict):
                raise RQ3GuardRepairEvaluationError("RQ3 candidate is malformed")
            generation = candidate.get("generation")
            if (
                not isinstance(generation, dict)
                or generation.get("original_source_consulted") is not False
                or generation.get("mutation_diff_consulted") is not False
            ):
                raise RQ3GuardRepairEvaluationError(
                    "RQ3 repair generator information boundary changed"
                )
            proof_passed = (
                isinstance(candidate.get("proof_replay"), dict)
                and candidate["proof_replay"].get("status") == "passed"
            )
            if bool(candidate.get("patch_published")) != proof_passed:
                raise RQ3GuardRepairEvaluationError(
                    "RQ3 unproved candidate publication policy changed"
                )
            if proof_passed and not candidate.get("semantically_equivalent_recovery"):
                raise RQ3GuardRepairEvaluationError(
                    "RQ3 proof-passed candidate lacks equivalent recovery"
                )
    metrics = report.get("metrics")
    if not isinstance(metrics, dict):
        raise RQ3GuardRepairEvaluationError("RQ3 metrics are missing")
    targets = [case for case in cases if case.get("role") == "guard-repair-target"]
    preserving = [
        case for case in cases if case.get("role") == "semantic-preserving-control"
    ]
    nonguard = [
        case for case in cases if case.get("role") == "non-guard-adversarial-control"
    ]
    expected = {
        "detection": _rate(
            sum(bool(case["source_mutation_evaluation"]["detected"]) for case in targets),
            len(targets),
        ),
        "kernel_negative_witness": _rate(
            sum(
                bool(case["negative_witness_validation"])
                and all(
                    item["status"] == "passed"
                    for item in case["negative_witness_validation"]
                )
                for case in targets
            ),
            len(targets),
        ),
        "diagnosis": _rate(
            sum(bool(case["diagnosis_correct"]) for case in targets), len(targets)
        ),
        "candidate_generation": _rate(
            sum(case["candidate_count"] > 0 for case in targets), len(targets)
        ),
        "source_preflight": _rate(
            sum(
                any(
                    candidate["source_preflight"]["status"] == "passed"
                    for candidate in case["candidates"]
                )
                for case in targets
            ),
            len(targets),
        ),
        "frozen_kernel_proof_binding_replay": _rate(
            sum(case["repair_resolution"] == "proof-replayed-repair" for case in targets),
            len(targets),
        ),
        "exact_source_recovery": _rate(
            sum(
                any(candidate["exact_source_recovery"] for candidate in case["candidates"])
                for case in targets
            ),
            len(targets),
        ),
        "semantically_equivalent_recovery": _rate(
            sum(
                any(
                    candidate["semantically_equivalent_recovery"]
                    for candidate in case["candidates"]
                )
                for case in targets
            ),
            len(targets),
        ),
        "human_intervention": _rate(
            sum(bool(case["human_intervention_required"]) for case in targets),
            len(targets),
        ),
        "semantic_control_false_positive": _rate(
            sum(
                bool(case["source_mutation_evaluation"]["detected"])
                for case in preserving
            ),
            len(preserving),
        ),
        "non_guard_correct_abstention": _rate(
            sum(case["candidate_count"] == 0 for case in nonguard), len(nonguard)
        ),
    }
    for key, value in expected.items():
        if metrics.get(key) != value:
            raise RQ3GuardRepairEvaluationError(f"RQ3 metric mismatch: {key}")
    artifacts = report.get("artifacts")
    published = sum(
        bool(candidate.get("patch_published"))
        for case in cases
        for candidate in case["candidates"]
    )
    if (
        not isinstance(artifacts, list)
        or len(artifacts) != published
        or metrics.get("published_patch_count") != published
    ):
        raise RQ3GuardRepairEvaluationError("RQ3 artifact manifest mismatch")
