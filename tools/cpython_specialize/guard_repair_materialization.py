"""Materialize kernel-proved guard-strengthening recommendations as C diffs."""

from __future__ import annotations

from dataclasses import asdict, dataclass
import difflib
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import tempfile
from typing import Any

from .extractor import (
    _extract_exits_and_guards,
    analyze_cpython,
    analyze_cpython_source_file,
    extract_from_session,
)
from .ir import SpecializationRule, UopPart
from .templates.manifest import canonical_json, sha256_text


GUARD_REPAIR_PATCH_SCHEMA_VERSION = 1


class GuardRepairMaterializationError(RuntimeError):
    pass


@dataclass(frozen=True)
class _RepairAdapter:
    adapter_kind: str
    opcode: str
    source_file: str
    anchor_uop: str
    guard_uop: str
    guard_condition: str
    placement: str
    synthesis_strategy: str
    transfer_uop: str | None = None


def _digest(data: bytes) -> str:
    return sha256(data).hexdigest()


def _is_sha256(value: object) -> bool:
    return (
        isinstance(value, str)
        and len(value) == 64
        and all(character in "0123456789abcdef" for character in value)
    )


def _identity(value: dict[str, Any]) -> str:
    payload = dict(value)
    payload.pop("materialization_id", None)
    return _digest(canonical_json(payload).encode())


def validate_guard_report_identity(report: dict[str, Any]) -> None:
    """Validate the portable, content-addressed identity of a guard report."""

    payload = dict(report)
    payload.pop("report_id", None)
    report_id = report.get("report_id")
    if not _is_sha256(report_id) or report_id != _digest(
        canonical_json(payload).encode()
    ):
        raise GuardRepairMaterializationError(
            "guard analysis report identity mismatch"
        )


def _validate_candidate_identity(candidate: dict[str, Any]) -> None:
    identity_keys = (
        "schema_version",
        "source_commit",
        "source_rule_sha256",
        "nsir_fingerprint",
        "opcode",
        "template_id",
        "template_bindings_sha256",
        "adapter_kind",
        "added_source_guard",
        "repair_relation",
        "deopt_prefix_safety",
    )
    identity = {key: candidate.get(key) for key in identity_keys}
    repair_id = candidate.get("repair_id")
    if not _is_sha256(repair_id) or repair_id != _digest(
        canonical_json(identity).encode()
    ):
        raise GuardRepairMaterializationError(
            "guard strengthening candidate identity mismatch"
        )
    evidence = candidate.get("evidence")
    if isinstance(evidence, dict):
        evidence_payload = dict(evidence)
        evidence_id = evidence_payload.pop("evidence_id", None)
        if not _is_sha256(evidence_id) or evidence_id != _digest(
            canonical_json(evidence_payload).encode()
        ):
            raise GuardRepairMaterializationError(
                "guard strengthening evidence identity mismatch"
            )


def _git_commit(root: Path) -> str:
    try:
        return subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=root,
            check=True,
            capture_output=True,
            text=True,
        ).stdout.strip()
    except subprocess.SubprocessError as error:
        raise GuardRepairMaterializationError(
            f"cannot identify CPython commit: {root}"
        ) from error


def _rule_hash(root: Path, opcode: str) -> str:
    rule = extract_from_session(analyze_cpython(root), opcode)
    return sha256_text(canonical_json(asdict(rule)))


def _require_clean_source_file(root: Path, source_file: str) -> None:
    try:
        result = subprocess.run(
            ["git", "diff", "--quiet", "HEAD", "--", source_file],
            cwd=root,
            check=False,
        )
    except OSError as error:
        raise GuardRepairMaterializationError(
            f"cannot inspect CPython source file: {source_file}"
        ) from error
    if result.returncode != 0:
        raise GuardRepairMaterializationError(
            f"CPython source file differs from the proved commit: {source_file}"
        )


def _select_candidate(
    report: dict[str, Any], repair_id: str
) -> dict[str, Any]:
    candidates = report.get("guard_strengthening_candidates")
    if not isinstance(candidates, list):
        raise GuardRepairMaterializationError(
            "guard strengthening candidate list is malformed"
        )
    matches = [
        item
        for item in candidates
        if isinstance(item, dict) and item.get("repair_id") == repair_id
    ]
    if len(matches) != 1:
        raise GuardRepairMaterializationError(
            f"expected one repair {repair_id}, found {len(matches)}"
        )
    candidate = matches[0]
    _validate_candidate_identity(candidate)
    recommended = repair_id in recommended_repair_ids(report)
    evidence = candidate.get("evidence")
    if (
        candidate.get("status") != "proved"
        or not recommended
        or not isinstance(evidence, dict)
        or evidence.get("kernel_status") != "passed"
        or evidence.get("repair_id") != repair_id
        or not isinstance(candidate.get("opcode"), str)
        or not candidate.get("opcode")
        or not isinstance(candidate.get("adapter_kind"), str)
        or not candidate.get("adapter_kind")
    ):
        raise GuardRepairMaterializationError(
            f"repair {repair_id} is not a kernel-proved recommendation"
        )
    source_guard = candidate.get("added_source_guard")
    if (
        not isinstance(source_guard, dict)
        or not isinstance(source_guard.get("uop"), str)
        or not source_guard.get("uop")
        or not isinstance(source_guard.get("exit_condition"), str)
        or not source_guard.get("exit_condition")
        or not isinstance(source_guard.get("placement"), str)
        or not source_guard.get("placement")
    ):
        raise GuardRepairMaterializationError(
            "repair source guard contract is malformed"
        )
    return candidate


def _frame_transfer_anchor(rule: SpecializationRule) -> tuple[str, str]:
    transfer_indices: list[int] = []
    for index, part in enumerate(rule.parts):
        if not isinstance(part, UopPart):
            continue
        if any(
            access.target == "tstate->py_recursion_remaining"
            and access.delta == -1
            for access in part.state_counter_accesses
        ):
            transfer_indices.append(index)
    if len(transfer_indices) != 1:
        raise GuardRepairMaterializationError(
            f"{rule.name} has no unique Python-frame recursion transfer"
        )
    transfer_index = transfer_indices[0]
    transfer = rule.parts[transfer_index]
    assert isinstance(transfer, UopPart)
    for part in reversed(rule.parts[:transfer_index]):
        if not isinstance(part, UopPart):
            continue
        if any(not slot.peek for slot in part.stack.outputs):
            return part.name, transfer.name
    raise GuardRepairMaterializationError(
        f"{rule.name} has no extracted frame producer before {transfer.name}"
    )


def _placement_anchor(
    rule: SpecializationRule, placement: str
) -> tuple[str, str, str | None]:
    if placement == "macro-entry-before-first-uop":
        first = next(
            (part for part in rule.parts if isinstance(part, UopPart)), None
        )
        if first is None:
            raise GuardRepairMaterializationError(
                f"{rule.name} has no extracted uop for macro-entry placement"
            )
        return first.name, "extracted-empty-prefix", None
    if placement == "after-recording-prefix-before-first-runtime-uop":
        parts = list(rule.parts)
        if (
            len(parts) < 3
            or not isinstance(parts[0], UopPart)
            or not parts[0].name.startswith("_RECORD_")
            or getattr(parts[1], "kind", None) != "skip"
            or not isinstance(parts[2], UopPart)
        ):
            raise GuardRepairMaterializationError(
                f"{rule.name} lacks the proved recording-only prefix"
            )
        return parts[2].name, "extracted-runtime-inert-recording-prefix", None
    if placement == "before-python-frame-transfer":
        anchor, transfer = _frame_transfer_anchor(rule)
        return anchor, "extracted-recursion-transfer-dataflow", transfer
    if placement == "before-fast-action":
        anchor = rule.fast_action.uop
        names = [
            part.name for part in rule.parts if isinstance(part, UopPart)
        ]
        if not isinstance(anchor, str) or names.count(anchor) != 1:
            raise GuardRepairMaterializationError(
                f"{rule.name} has no unique extracted fast-action uop"
            )
        return anchor, "extracted-fast-action", None
    prefix = "before-uop:"
    if placement.startswith(prefix):
        anchor = placement[len(prefix):]
        if re.fullmatch(r"_[A-Z0-9_]+", anchor) is None:
            raise GuardRepairMaterializationError(
                f"unsupported explicit guard placement: {placement}"
            )
        names = [
            part.name for part in rule.parts if isinstance(part, UopPart)
        ]
        if names.count(anchor) != 1:
            raise GuardRepairMaterializationError(
                f"{rule.name} lacks unique placement anchor {anchor}"
            )
        return anchor, "proof-specified-existing-uop", None
    raise GuardRepairMaterializationError(
        f"unsupported guard placement contract: {placement}"
    )


def _synthesize_adapter(root: Path, candidate: dict[str, Any]) -> _RepairAdapter:
    """Lower a proved source-guard contract without an opcode lookup table."""

    session = analyze_cpython(root)
    opcode = str(candidate["opcode"])
    rule = extract_from_session(session, opcode)
    source_guard = candidate["added_source_guard"]
    guard_uop = str(source_guard["uop"])
    guard_condition = str(source_guard["exit_condition"])
    placement = str(source_guard["placement"])
    guard_definition = session.analysis.uops.get(guard_uop)
    if guard_definition is None:
        raise GuardRepairMaterializationError(
            f"guard contract references unknown uop {guard_uop}"
        )
    _, extracted_guards = _extract_exits_and_guards([guard_definition])
    matching_guards = [
        guard
        for guard in extracted_guards
        if guard.uop == guard_uop and guard.condition == guard_condition
    ]
    if len(extracted_guards) != 1 or len(matching_guards) != 1:
        raise GuardRepairMaterializationError(
            f"guard contract does not match extracted semantics of {guard_uop}"
        )
    if any(
        isinstance(part, UopPart) and part.name == guard_uop
        for part in rule.parts
    ):
        raise GuardRepairMaterializationError(
            f"{opcode} already contains guard uop {guard_uop}"
        )
    source_file = rule.source.file
    relative_source = Path(source_file)
    if relative_source.is_absolute() or ".." in relative_source.parts:
        raise GuardRepairMaterializationError(
            f"unsafe extracted source path: {source_file}"
        )
    anchor, strategy, transfer = _placement_anchor(rule, placement)
    return _RepairAdapter(
        adapter_kind=str(candidate["adapter_kind"]),
        opcode=opcode,
        source_file=source_file,
        anchor_uop=anchor,
        guard_uop=guard_uop,
        guard_condition=guard_condition,
        placement=placement,
        synthesis_strategy=strategy,
        transfer_uop=transfer,
    )


def _proof_artifact(root: Path, value: object, *, label: str) -> Path:
    if not isinstance(value, str) or not value:
        raise GuardRepairMaterializationError(f"repair evidence lacks {label}")
    relative = Path(value)
    if relative.is_absolute():
        raise GuardRepairMaterializationError(f"repair {label} must be project-relative")
    path = (root / relative).resolve()
    try:
        path.relative_to(root)
    except ValueError as error:
        raise GuardRepairMaterializationError(
            f"repair {label} escapes the project root"
        ) from error
    if not path.is_file():
        raise GuardRepairMaterializationError(f"repair {label} is missing: {path}")
    return path


def _verify_proof_artifacts(candidate: dict[str, Any], project_root: Path) -> None:
    evidence = candidate["evidence"]
    source = _proof_artifact(project_root, evidence.get("source"), label="proof source")
    kernel = _proof_artifact(
        project_root, evidence.get("kernel_artifact"), label="kernel artifact"
    )
    if _digest(source.read_bytes()) != evidence.get("source_sha256"):
        raise GuardRepairMaterializationError("repair proof source hash mismatch")
    if _digest(kernel.read_bytes()) != evidence.get("kernel_artifact_sha256"):
        raise GuardRepairMaterializationError("repair kernel artifact hash mismatch")


def _replace_in_macro(source: str, adapter: _RepairAdapter) -> str:
    start_token = f"        macro({adapter.opcode}) =\n"
    start = source.find(start_token)
    if start < 0 or source.find(start_token, start + 1) >= 0:
        raise GuardRepairMaterializationError(
            f"expected one macro definition for {adapter.opcode}"
        )
    end = source.find(";", start)
    if end < 0:
        raise GuardRepairMaterializationError(f"unterminated macro {adapter.opcode}")
    end += 1
    block = source[start:end]
    anchor_pattern = re.compile(
        rf"(?m)^(?P<indent>[ \t]*){re.escape(adapter.anchor_uop)}"
        r"(?P<spacing>[ \t]*)(?P<operator>[+;])(?P<trailing>[ \t]*)$"
    )
    matches = list(anchor_pattern.finditer(block))
    guard_pattern = re.compile(
        rf"(?m)^[ \t]*{re.escape(adapter.guard_uop)}[ \t]*[+;][ \t]*$"
    )
    if len(matches) != 1 or guard_pattern.search(block) is not None:
        raise GuardRepairMaterializationError(
            f"{adapter.opcode} source shape changed around {adapter.anchor_uop}"
        )
    match = matches[0]
    insertion = f"{match.group('indent')}{adapter.guard_uop} +\n"
    changed_block = block[:match.start()] + insertion + block[match.start():]
    return source[:start] + changed_block + source[end:]


def _guard_signature(value: object) -> dict[str, Any]:
    signature = asdict(value)
    signature.pop("source_line", None)
    return signature


def _part_signature(value: object) -> dict[str, Any]:
    result = asdict(value)
    result.pop("source_line", None)
    accesses = result.get("state_counter_accesses")
    if isinstance(accesses, tuple):
        result["state_counter_accesses"] = tuple(
            {
                key: item
                for key, item in access.items()
                if key != "source_line"
            }
            for access in accesses
        )
    return result


def _validate_patched_extraction(
    root: Path, changed: str, candidate: dict[str, Any], adapter: _RepairAdapter
) -> dict[str, Any]:
    original = extract_from_session(analyze_cpython(root), adapter.opcode)
    with tempfile.TemporaryDirectory(prefix="cpython-guard-repair-") as temporary:
        source_path = Path(temporary) / adapter.source_file
        source_path.parent.mkdir(parents=True)
        source_path.write_text(changed)
        patched = extract_from_session(
            analyze_cpython_source_file(root, source_path), adapter.opcode
        )
    original_guards = [_guard_signature(guard) for guard in original.guards]
    patched_guards = [_guard_signature(guard) for guard in patched.guards]
    added = {
        "uop": adapter.guard_uop,
        "condition": adapter.guard_condition,
        "source_line": next(
            (
                guard.source_line
                for guard in patched.guards
                if guard.uop == adapter.guard_uop
                and guard.condition == adapter.guard_condition
            ),
            None,
        ),
    }
    target_signature = {
        key: value for key, value in added.items() if key != "source_line"
    }
    matching = [
        guard
        for guard in patched_guards
        if guard.get("uop") == target_signature["uop"]
        and guard.get("condition") == target_signature["condition"]
    ]
    remaining = list(patched_guards)
    if len(matching) != 1:
        raise GuardRepairMaterializationError(
            f"patched {adapter.opcode} did not extract exactly one added guard"
        )
    remaining.remove(matching[0])
    if remaining != original_guards:
        raise GuardRepairMaterializationError(
            f"patched {adapter.opcode} changed non-target guards"
        )
    original_parts = [_part_signature(part) for part in original.parts]
    patched_parts = [_part_signature(part) for part in patched.parts]
    target_parts = [
        part for part in patched_parts if part.get("name") == adapter.guard_uop
    ]
    if len(target_parts) != 1:
        raise GuardRepairMaterializationError(
            f"patched {adapter.opcode} did not add exactly one guard part"
        )
    patched_parts.remove(target_parts[0])
    if patched_parts != original_parts or original.deopt != patched.deopt:
        raise GuardRepairMaterializationError(
            f"patched {adapter.opcode} changed non-target macro parts or deopt edge"
        )
    parts = [getattr(part, "name", None) for part in patched.parts]
    try:
        guard_index = parts.index(adapter.guard_uop)
        anchor_index = parts.index(adapter.anchor_uop)
    except ValueError as error:
        raise GuardRepairMaterializationError(
            f"patched {adapter.opcode} lacks the required macro parts"
        ) from error
    if guard_index + 1 != anchor_index:
        raise GuardRepairMaterializationError(
            f"patched {adapter.opcode} guard is not immediately before "
            f"{adapter.anchor_uop}"
        )
    return {
        "added_guard": added,
        "placement": adapter.placement,
        "anchor_uop": adapter.anchor_uop,
        "transfer_uop": adapter.transfer_uop,
        "synthesis_strategy": adapter.synthesis_strategy,
        "patched_rule_sha256": sha256_text(canonical_json(asdict(patched))),
        "preserved_original_guards_sha256": sha256_text(
            canonical_json(original_guards)
        ),
    }


def preflight_guard_insertion(
    cpython_root: Path, proposal: dict[str, Any]
) -> tuple[dict[str, Any], str]:
    """Syntactically lower and re-extract an unproved guard-insertion proposal.

    This is deliberately not a proof or an authorization to apply the patch.
    Callers must bind the exact proposal to a kernel-passed repair theorem
    before publishing the returned diff as a source suggestion.
    """

    root = cpython_root.resolve()
    adapter = _synthesize_adapter(root, proposal)
    _require_clean_source_file(root, adapter.source_file)
    source_path = root / adapter.source_file
    source = source_path.read_text()
    changed = _replace_in_macro(source, adapter)
    postcondition = _validate_patched_extraction(
        root, changed, proposal, adapter
    )
    patch = "".join(
        difflib.unified_diff(
            source.splitlines(keepends=True),
            changed.splitlines(keepends=True),
            fromfile=f"a/{adapter.source_file}",
            tofile=f"b/{adapter.source_file}",
        )
    )
    if not patch:
        raise GuardRepairMaterializationError(
            "guard insertion preflight produced an empty patch"
        )
    return (
        {
            "status": "source-preflight-only-not-proved",
            "opcode": adapter.opcode,
            "source_file": adapter.source_file,
            "source_before_sha256": _digest(source.encode()),
            "source_after_sha256": _digest(changed.encode()),
            "patch_sha256": _digest(patch.encode()),
            "patch_changed_lines": sum(
                1
                for line in patch.splitlines()
                if line.startswith(("+", "-"))
                and not line.startswith(("+++", "---"))
            ),
            "source_synthesis": {
                "strategy": adapter.synthesis_strategy,
                "proof_placement": adapter.placement,
                "anchor_uop": adapter.anchor_uop,
                "transfer_uop": adapter.transfer_uop,
                "opcode_lookup_table_used": False,
            },
            "extraction_postcondition": postcondition,
            "proof_required": True,
            "publishable_patch": False,
        },
        patch,
    )


def materialize_guard_repair(
    guard_report: dict[str, Any], repair_id: str, cpython_root: Path,
    *, project_root: Path | None = None,
) -> tuple[dict[str, Any], str]:
    root = cpython_root.resolve()
    validate_guard_report_identity(guard_report)
    candidate = _select_candidate(guard_report, repair_id)
    if project_root is not None:
        _verify_proof_artifacts(candidate, project_root.resolve())
    if guard_report.get("source_commit") != candidate.get("source_commit"):
        raise GuardRepairMaterializationError("repair/report source commits differ")
    if _git_commit(root) != candidate.get("source_commit"):
        raise GuardRepairMaterializationError("CPython commit differs from repair proof")
    adapter = _synthesize_adapter(root, candidate)
    _require_clean_source_file(root, adapter.source_file)
    current_rule_hash = _rule_hash(root, adapter.opcode)

    source_path = root / adapter.source_file
    source = source_path.read_text()
    changed = _replace_in_macro(source, adapter)
    postcondition = _validate_patched_extraction(root, changed, candidate, adapter)
    patch = "".join(
        difflib.unified_diff(
            source.splitlines(keepends=True),
            changed.splitlines(keepends=True),
            fromfile=f"a/{adapter.source_file}",
            tofile=f"b/{adapter.source_file}",
        )
    )
    if not patch:
        raise GuardRepairMaterializationError("repair produced an empty patch")
    evidence = candidate["evidence"]
    manifest: dict[str, Any] = {
        "schema_version": GUARD_REPAIR_PATCH_SCHEMA_VERSION,
        "materialization_id": "",
        "status": "materialized-not-runtime-validated",
        "repair_id": repair_id,
        "adapter_kind": adapter.adapter_kind,
        "opcode": adapter.opcode,
        "source_version": guard_report.get("source_version"),
        "source_commit": candidate.get("source_commit"),
        "proof": {
            "status": candidate.get("status"),
            "theorem": evidence.get("theorem"),
            "evidence_id": evidence.get("evidence_id"),
            "kernel_artifact": evidence.get("kernel_artifact"),
            "kernel_artifact_sha256": evidence.get("kernel_artifact_sha256"),
            "deopt_prefix_preservation_theorem": evidence.get(
                "deopt_prefix_preservation_theorem"
            ),
            "conditional_dispatch_reconstruction_theorem": evidence.get(
                "conditional_dispatch_reconstruction_theorem"
            ),
            "deopt_prefix_analysis_sha256": evidence.get(
                "deopt_prefix_analysis_sha256"
            ),
        },
        "source": {
            "file": adapter.source_file,
            "before_sha256": _digest(source.encode()),
            "after_sha256": _digest(changed.encode()),
            "source_rule_sha256": candidate.get("source_rule_sha256"),
            "current_extractor_rule_sha256": current_rule_hash,
            "patch_sha256": _digest(patch.encode()),
            "touched_files": [adapter.source_file],
        },
        "added_source_guard": candidate.get("added_source_guard"),
        "deopt_prefix_safety": candidate.get("deopt_prefix_safety"),
        "source_synthesis": {
            "strategy": adapter.synthesis_strategy,
            "proof_placement": adapter.placement,
            "anchor_uop": adapter.anchor_uop,
            "transfer_uop": adapter.transfer_uop,
            "opcode_lookup_table_used": False,
        },
        "extraction_postcondition": postcondition,
        "runtime_evaluation_required": True,
        "upstream_ready": False,
    }
    manifest["materialization_id"] = _identity(manifest)
    validate_guard_repair_manifest(manifest, patch=patch)
    return manifest, patch


def validate_guard_repair_manifest(
    manifest: dict[str, Any], *, patch: str | None = None
) -> None:
    if manifest.get("schema_version") != GUARD_REPAIR_PATCH_SCHEMA_VERSION:
        raise GuardRepairMaterializationError("unsupported repair-manifest schema")
    if manifest.get("materialization_id") != _identity(manifest):
        raise GuardRepairMaterializationError("repair-manifest identity mismatch")
    proof = manifest.get("proof")
    source = manifest.get("source")
    synthesis = manifest.get("source_synthesis")
    if not isinstance(proof, dict) or proof.get("status") != "proved":
        raise GuardRepairMaterializationError("repair manifest lacks a proved theorem")
    if not isinstance(source, dict):
        raise GuardRepairMaterializationError("repair manifest lacks a source binding")
    if (
        not isinstance(synthesis, dict)
        or not isinstance(synthesis.get("strategy"), str)
        or not synthesis.get("strategy")
        or not isinstance(synthesis.get("anchor_uop"), str)
        or not synthesis.get("anchor_uop")
        or synthesis.get("opcode_lookup_table_used") is not False
    ):
        raise GuardRepairMaterializationError(
            "repair manifest lacks a general source-synthesis binding"
        )
    for owner, key in (
        (proof, "evidence_id"),
        (proof, "kernel_artifact_sha256"),
        (proof, "deopt_prefix_analysis_sha256"),
        (source, "before_sha256"),
        (source, "after_sha256"),
        (source, "source_rule_sha256"),
        (source, "current_extractor_rule_sha256"),
        (source, "patch_sha256"),
    ):
        value = owner.get(key)
        if not _is_sha256(value):
            raise GuardRepairMaterializationError(f"invalid repair digest: {key}")
    for key in (
        "deopt_prefix_preservation_theorem",
        "conditional_dispatch_reconstruction_theorem",
    ):
        if not isinstance(proof.get(key), str) or not proof.get(key):
            raise GuardRepairMaterializationError(
                f"repair manifest lacks deopt-safety theorem: {key}"
            )
    prefix_safety = manifest.get("deopt_prefix_safety")
    if (
        not isinstance(prefix_safety, dict)
        or prefix_safety.get("generic_restart_state_preserved") is not True
        or prefix_safety.get("analysis_sha256")
        != proof.get("deopt_prefix_analysis_sha256")
    ):
        raise GuardRepairMaterializationError(
            "repair manifest lacks source-bound deopt-prefix safety"
        )
    if patch is not None and source.get("patch_sha256") != _digest(patch.encode()):
        raise GuardRepairMaterializationError("repair patch hash mismatch")
    if manifest.get("runtime_evaluation_required") is not True:
        raise GuardRepairMaterializationError("repair runtime validation was removed")
    if manifest.get("upstream_ready") is not False:
        raise GuardRepairMaterializationError("unvalidated repair marked upstream-ready")


def recommended_repair_ids(guard_report: dict[str, Any]) -> list[str]:
    recommendations = guard_report.get("guard_strengthening_recommendations")
    if not isinstance(recommendations, list):
        raise GuardRepairMaterializationError(
            "guard strengthening recommendation list is malformed"
        )
    ids: list[str] = []
    for item in recommendations:
        repair_id = item.get("repair_id") if isinstance(item, dict) else None
        if not _is_sha256(repair_id):
            raise GuardRepairMaterializationError(
                "guard strengthening recommendation id is malformed"
            )
        ids.append(repair_id)
    if len(ids) != len(set(ids)):
        raise GuardRepairMaterializationError("duplicate repair recommendations")
    return sorted(ids)
