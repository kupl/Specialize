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
from .guard_condition_semantics import bind_guard_condition_semantics
from .ir import SpecializationRule, UopPart
from .templates.manifest import canonical_json, sha256_text


GUARD_REPAIR_PATCH_SCHEMA_VERSION = 1
INLINE_EXIT_GUARD_REPAIR_SCHEMA_VERSION = 1
FRAME_TRANSFER_COMPCERT_REPAIR_SCHEMA_VERSION = 3

_ITERATOR_PRODUCER_STABILITY_FRONTIER = (
    "the FOR_ITER input state originates from the selected iterator "
    "producer and current type slots preserve that protocol"
)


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


@dataclass(frozen=True)
class InlineExitGuardPreflight:
    """One source-derived insertion and its re-extracted RuleIR."""

    manifest: dict[str, Any]
    patch: str
    changed_source: str
    patched_rule: SpecializationRule


@dataclass(frozen=True)
class GuardInsertionPreflight:
    """One macro-member insertion and the exact re-extracted source view.

    ``changed_source`` is deliberately kept outside ``manifest`` so a repair
    receipt stays compact.  The manifest content-addresses the complete text,
    while ``patched_rule`` is the RuleIR that downstream construction and
    CompCert evidence must consume.
    """

    manifest: dict[str, Any]
    patch: str
    changed_source: str
    patched_rule: SpecializationRule


@dataclass(frozen=True)
class FrameTransferCompCertRepairBundle:
    """Complete source-after proof product for one frame-transfer repair."""

    preflight: GuardInsertionPreflight
    source_after_path: Path
    rule_evidence: object
    proof_plan: object
    specialization_artifact: object
    receipt: dict[str, Any]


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


def _statement_condition(statement: object) -> tuple[str, int] | None:
    tokens = tuple(getattr(statement, "contents", ()))
    if (
        len(tokens) < 5
        or getattr(tokens[0], "text", None) != "EXIT_IF"
        or getattr(tokens[1], "text", None) != "("
        or getattr(tokens[-2], "text", None) != ")"
        or getattr(tokens[-1], "text", None) != ";"
    ):
        return None
    condition = " ".join(str(token.text) for token in tokens[2:-2])
    return condition, int(tokens[0].line)


def _inline_guard_anchor_line(
    guard_definition: object, anchor_condition: str
) -> int:
    matches = tuple(
        line
        for statement in getattr(getattr(guard_definition, "body", None), "body", ())
        if (parsed := _statement_condition(statement)) is not None
        for condition, line in (parsed,)
        if condition == anchor_condition
    )
    if len(matches) != 1:
        raise GuardRepairMaterializationError(
            "inline guard anchor condition is not unique in its source uop"
        )
    return matches[0]


def _inline_exit_statement(condition: str) -> str:
    compact = re.sub(r"\s*->\s*", "->", " ".join(condition.split()))
    compact = re.sub(r"\s*\.\s*", ".", compact)
    return f"EXIT_IF({compact});"


def _rule_without_source_lines(rule: SpecializationRule) -> dict[str, Any]:
    # Canonical JSON also turns dataclass tuples into mutable lists, which is
    # useful for deleting exactly the proposed guard/exit during comparison.
    payload = json.loads(canonical_json(asdict(rule)))
    payload["source"].pop("line", None)
    payload["fast_action"].pop("source_line", None)
    for guard in payload["guards"]:
        guard.pop("source_line", None)
    for exit_condition in payload["exits"]:
        exit_condition.pop("source_line", None)
    for runtime_effect in payload["runtime_effects"]:
        runtime_effect.pop("source_line", None)
    for part in payload["parts"]:
        part.pop("source_line", None)
        for access in part.get("state_counter_accesses", ()):
            access.pop("source_line", None)
    return payload


def preflight_inline_exit_guard_insertion(
    cpython_root: Path,
    *,
    opcode: str,
    anchor_condition: str,
    added_condition: str,
) -> InlineExitGuardPreflight:
    """Insert one typed ``EXIT_IF`` inside an existing guard uop in memory.

    The target uop is derived from the unique existing guard condition.  The
    function never selects an opcode/uop-specific rewrite adapter, never
    writes the CPython checkout, and re-extracts the changed source before
    returning a patch.
    """

    root = cpython_root.resolve()
    session = analyze_cpython(root)
    original = extract_from_session(session, opcode)
    anchor_matches = tuple(
        guard for guard in original.guards
        if guard.condition == anchor_condition
    )
    if len(anchor_matches) != 1:
        raise GuardRepairMaterializationError(
            f"{opcode} lacks one unique inline guard anchor"
        )
    anchor_guard = anchor_matches[0]
    if any(guard.condition == added_condition for guard in original.guards):
        raise GuardRepairMaterializationError(
            f"{opcode} already contains the proposed inline guard"
        )
    semantic_binding = bind_guard_condition_semantics(
        added_condition, "EXIT_IF"
    )
    if semantic_binding is None:
        raise GuardRepairMaterializationError(
            "inline guard condition lacks a reviewed typed meaning"
        )
    guard_definition = session.analysis.uops.get(anchor_guard.uop)
    if guard_definition is None:
        raise GuardRepairMaterializationError(
            f"missing source definition for {anchor_guard.uop}"
        )
    anchor_line = _inline_guard_anchor_line(
        guard_definition, anchor_condition
    )
    relative_source = Path(original.source.file)
    if relative_source.is_absolute() or ".." in relative_source.parts:
        raise GuardRepairMaterializationError(
            f"unsafe extracted source path: {original.source.file}"
        )
    source_path = root / relative_source
    source = source_path.read_text()
    lines = source.splitlines(keepends=True)
    if anchor_line < 1 or anchor_line > len(lines):
        raise GuardRepairMaterializationError(
            "inline guard source line is outside the source file"
        )
    anchor_source_line = lines[anchor_line - 1]
    indent_match = re.match(r"[ \t]*", anchor_source_line)
    assert indent_match is not None
    if "EXIT_IF" not in anchor_source_line:
        raise GuardRepairMaterializationError(
            "inline guard anchor line no longer contains EXIT_IF"
        )
    insertion = (
        indent_match.group(0)
        + _inline_exit_statement(added_condition)
        + ("\n" if anchor_source_line.endswith("\n") else "")
    )
    changed_lines = list(lines)
    changed_lines.insert(anchor_line - 1, insertion)
    changed = "".join(changed_lines)
    with tempfile.TemporaryDirectory(
        prefix="cpython-inline-guard-repair-"
    ) as temporary:
        temporary_source = Path(temporary) / relative_source
        temporary_source.parent.mkdir(parents=True)
        temporary_source.write_text(changed)
        patched = extract_from_session(
            analyze_cpython_source_file(root, temporary_source), opcode
        )

    original_conditions = tuple(guard.condition for guard in original.guards)
    anchor_index = original_conditions.index(anchor_condition)
    expected_conditions = (
        original_conditions[:anchor_index]
        + (added_condition,)
        + original_conditions[anchor_index:]
    )
    patched_conditions = tuple(guard.condition for guard in patched.guards)
    if patched_conditions != expected_conditions:
        raise GuardRepairMaterializationError(
            "re-extracted inline guard sequence differs from the proposal"
        )
    added_guard = patched.guards[anchor_index]
    if (
        added_guard.uop != anchor_guard.uop
        or added_guard.exit_kind != "EXIT_IF"
        or added_guard.condition_semantic_id != semantic_binding.entry_id
        or added_guard.condition_semantic_sha256
        != semantic_binding.semantic_sha256
    ):
        raise GuardRepairMaterializationError(
            "re-extracted inline guard lost its typed semantic binding"
        )

    original_payload = _rule_without_source_lines(original)
    patched_payload = _rule_without_source_lines(patched)
    # Remove the intended source changes, then require the complete RuleIR to
    # be identical.  This is stronger than comparing only macro part names.
    patched_payload["guards"].pop(anchor_index)
    patched_payload["exits"].pop(anchor_index)
    target_part_index = next(
        index for index, part in enumerate(patched.parts)
        if isinstance(part, UopPart) and part.name == anchor_guard.uop
    )
    original_target = original_payload["parts"][target_part_index]
    patched_target = patched_payload["parts"][target_part_index]
    rendered_added = f"EXIT_IF ( {added_condition} ) ; "
    if patched_target["body_text"].count(rendered_added) != 1:
        raise GuardRepairMaterializationError(
            "patched guard uop body lacks one canonical inserted statement"
        )
    patched_target["body_text"] = patched_target["body_text"].replace(
        rendered_added, "", 1
    )
    patched_target["body_sha256"] = original_target["body_sha256"]
    patched_action = patched_payload["fast_action"]
    original_action = original_payload["fast_action"]
    if patched_action["body"].count(rendered_added) != 1:
        raise GuardRepairMaterializationError(
            "patched macro action lacks one canonical inserted statement"
        )
    patched_action["body"] = patched_action["body"].replace(
        rendered_added, "", 1
    )
    patched_action["trusted_contract"] = original_action["trusted_contract"]
    if patched_payload != original_payload:
        raise GuardRepairMaterializationError(
            "inline repair changed RuleIR outside the added guard"
        )

    patch = "".join(
        difflib.unified_diff(
            source.splitlines(keepends=True),
            changed.splitlines(keepends=True),
            fromfile=f"a/{relative_source.as_posix()}",
            tofile=f"b/{relative_source.as_posix()}",
        )
    )
    if not patch:
        raise GuardRepairMaterializationError(
            "inline guard repair produced an empty patch"
        )
    manifest = {
        "schema_version": INLINE_EXIT_GUARD_REPAIR_SCHEMA_VERSION,
        "status": "source-preflight-reextracted",
        "opcode": opcode,
        "source_file": relative_source.as_posix(),
        "source_before_sha256": _digest(source.encode()),
        "source_after_sha256": _digest(changed.encode()),
        "source_rule_sha256": sha256_text(
            canonical_json(asdict(original))
        ),
        "patched_rule_sha256": sha256_text(
            canonical_json(asdict(patched))
        ),
        "patch_sha256": _digest(patch.encode()),
        "guard_uop": anchor_guard.uop,
        "anchor_condition": anchor_condition,
        "added_condition": added_condition,
        "condition_semantic_id": semantic_binding.entry_id,
        "condition_semantic_sha256": semantic_binding.semantic_sha256,
        "opcode_lookup_table_used": False,
    }
    return InlineExitGuardPreflight(
        manifest=manifest,
        patch=patch,
        changed_source=changed,
        patched_rule=patched,
    )


def certify_inline_exit_guard_repair(
    preflight: InlineExitGuardPreflight,
    *,
    compcert_evidence: object,
    specialization_artifact: object,
    logical_proof_source: Path,
    logical_kernel_artifact: Path,
    logical_theorem: str,
) -> dict[str, Any]:
    """Bind an inline C diff to both logical and Clight kernel evidence."""

    from .compcert_bridge import (
        GuardSelectedIteratorClightEvidence,
        validate_guard_selected_iterator_clight_evidence,
        validate_guard_selected_iterator_macro_binding,
    )
    from .compcert_evidence_factory import CompCertSpecializationArtifact

    if not isinstance(
        compcert_evidence, GuardSelectedIteratorClightEvidence
    ):
        raise GuardRepairMaterializationError(
            "inline repair received another CompCert evidence kind"
        )
    if not isinstance(
        specialization_artifact, CompCertSpecializationArtifact
    ):
        raise GuardRepairMaterializationError(
            "inline repair lacks a CompCert specialization artifact"
        )
    validate_guard_selected_iterator_clight_evidence(compcert_evidence)
    validate_guard_selected_iterator_macro_binding(
        preflight.patched_rule, compcert_evidence
    )
    manifest = dict(preflight.manifest)
    if (
        compcert_evidence.frontier_contracts
        or manifest["added_condition"]
        not in compcert_evidence.runtime_guard_conditions
        or manifest["patched_rule_sha256"]
        != sha256_text(canonical_json(asdict(preflight.patched_rule)))
    ):
        raise GuardRepairMaterializationError(
            "inline repair did not close the source-effect frontier"
        )
    for path, expected_hash in (
        (specialization_artifact.source_path,
         specialization_artifact.source_sha256),
        (specialization_artifact.kernel_path,
         specialization_artifact.kernel_sha256),
        (specialization_artifact.specialization_source_path,
         specialization_artifact.specialization_source_sha256),
        (specialization_artifact.specialization_kernel_path,
         specialization_artifact.specialization_kernel_sha256),
    ):
        if not path.is_file() or _digest(path.read_bytes()) != expected_hash:
            raise GuardRepairMaterializationError(
                f"CompCert specialization artifact hash mismatch: {path}"
            )
    logical_proof_source = logical_proof_source.resolve()
    logical_kernel_artifact = logical_kernel_artifact.resolve()
    if (
        not logical_proof_source.is_file()
        or not logical_kernel_artifact.is_file()
        or re.search(
            rf"\bTheorem\s+{re.escape(logical_theorem)}\s*:",
            logical_proof_source.read_text(),
        )
        is None
    ):
        raise GuardRepairMaterializationError(
            "inline repair logical theorem artifact is missing"
        )
    certified = {
        **manifest,
        "status": "kernel-checked-source-derived",
        "compcert_evidence_id": compcert_evidence.evidence_id,
        "source_projection_kind": compcert_evidence.source_projection_kind,
        "observation_model_id": compcert_evidence.observation_model_id,
        "frontier_contracts": list(compcert_evidence.frontier_contracts),
        "runtime_guard_conditions": list(
            compcert_evidence.runtime_guard_conditions
        ),
        "logical_theorem": logical_theorem,
        "logical_proof_source": str(logical_proof_source),
        "logical_proof_source_sha256": _digest(
            logical_proof_source.read_bytes()
        ),
        "logical_kernel_artifact": str(logical_kernel_artifact),
        "logical_kernel_artifact_sha256": _digest(
            logical_kernel_artifact.read_bytes()
        ),
        "specialization_source_sha256": (
            specialization_artifact.source_sha256
        ),
        "specialization_kernel_sha256": (
            specialization_artifact.kernel_sha256
        ),
        "compcert_axioms": list(specialization_artifact.rocq_axioms),
        "human_semantic_contracts": 0,
        "materialization_id": "",
    }
    certified["materialization_id"] = _identity(certified)
    return certified


def certify_frame_transfer_compcert_repair(
    preflight: GuardInsertionPreflight,
    *,
    compcert_evidence: object,
    specialization_artifact: object,
) -> dict[str, Any]:
    """Bind an exact guard-insertion after-image to its final kernel proof.

    This receipt deliberately distinguishes the eliminated generator
    frame-resumption contract from the remaining producer/type-slot state
    invariant.  It certifies the observable refinement of the patched source;
    it does not claim that an untested C patch is ready for upstreaming.
    """

    from .compcert_bridge import (
        GuardSelectedFrameTransferClightEvidence,
        GuardSelectedIteratorClightEvidence,
        validate_guard_selected_frame_transfer_clight_evidence,
        validate_guard_selected_frame_transfer_macro_binding,
        validate_guard_selected_iterator_clight_evidence,
        validate_guard_selected_iterator_macro_binding,
    )
    from .compcert_evidence_factory import CompCertSpecializationArtifact

    if isinstance(compcert_evidence, GuardSelectedIteratorClightEvidence):
        validate_guard_selected_iterator_clight_evidence(compcert_evidence)
        validate_guard_selected_iterator_macro_binding(
            preflight.patched_rule, compcert_evidence
        )
        rule_family = "FOR_ITER"
        evidence_kind = "guard-selected-iterator"
        expected_variant = "null-generator-frame-step"
    elif isinstance(
        compcert_evidence, GuardSelectedFrameTransferClightEvidence
    ):
        validate_guard_selected_frame_transfer_clight_evidence(
            compcert_evidence
        )
        validate_guard_selected_frame_transfer_macro_binding(
            preflight.patched_rule, compcert_evidence
        )
        rule_family = "SEND"
        evidence_kind = "guard-selected-frame-transfer"
        expected_variant = "generator-frame-entry"
    else:
        raise GuardRepairMaterializationError(
            "frame-transfer repair received another CompCert evidence kind"
        )
    if not isinstance(
        specialization_artifact, CompCertSpecializationArtifact
    ):
        raise GuardRepairMaterializationError(
            "frame-transfer repair lacks a final specialization artifact"
        )
    manifest = preflight.manifest
    extraction = manifest.get("extraction_postcondition")
    if (
        manifest.get("opcode") != preflight.patched_rule.name
        or preflight.patched_rule.family != rule_family
        or manifest.get("source_after_sha256")
        != _digest(preflight.changed_source.encode())
        or manifest.get("patch_sha256") != _digest(preflight.patch.encode())
        or not isinstance(extraction, dict)
        or extraction.get("patched_rule_sha256")
        != sha256_text(canonical_json(asdict(preflight.patched_rule)))
    ):
        raise GuardRepairMaterializationError(
            "frame-transfer preflight source binding changed"
        )
    recursion_condition = "tstate -> py_recursion_remaining <= 1"
    if (
        compcert_evidence.variant_id != expected_variant
        or recursion_condition
        not in compcert_evidence.runtime_guard_conditions
        or "generator-recursion-balance"
        not in compcert_evidence.semantic_atoms
        or "generator-continuation-outcome"
        not in compcert_evidence.semantic_atoms
    ):
        raise GuardRepairMaterializationError(
            "CompCert evidence did not close generator frame resumption"
        )
    for path, expected_hash in (
        (specialization_artifact.source_path,
         specialization_artifact.source_sha256),
        (specialization_artifact.kernel_path,
         specialization_artifact.kernel_sha256),
        (specialization_artifact.specialization_source_path,
         specialization_artifact.specialization_source_sha256),
        (specialization_artifact.specialization_kernel_path,
         specialization_artifact.specialization_kernel_sha256),
    ):
        if not path.is_file() or _digest(path.read_bytes()) != expected_hash:
            raise GuardRepairMaterializationError(
                f"frame-transfer proof artifact hash mismatch: {path}"
            )
    top_theorem = "extracted_conditional_contextual_refinement"
    generated_source = specialization_artifact.source_path.read_text()
    if (
        re.search(
            rf"\bTheorem\s+{re.escape(top_theorem)}\s*:",
            generated_source,
        )
        is None
        or compcert_evidence.rocq_relational_theorem
        not in generated_source
    ):
        raise GuardRepairMaterializationError(
            "final Rocq source does not consume the CompCert relation"
        )
    certified: dict[str, Any] = {
        "schema_version": FRAME_TRANSFER_COMPCERT_REPAIR_SCHEMA_VERSION,
        "materialization_id": "",
        "status": "kernel-checked-observable-repair",
        "opcode": manifest["opcode"],
        "effect_capability": "guard-selected-python-frame-transfer",
        "rule_family": rule_family,
        "evidence_kind": evidence_kind,
        "source": {
            "file": manifest["source_file"],
            "before_sha256": manifest["source_before_sha256"],
            "after_sha256": manifest["source_after_sha256"],
            "patch_sha256": manifest["patch_sha256"],
            "patched_rule_sha256": extraction["patched_rule_sha256"],
        },
        "compcert": {
            "evidence_id": compcert_evidence.evidence_id,
            "observation_model_id": compcert_evidence.observation_model_id,
            "source_projection_kind": (
                compcert_evidence.source_projection_kind
            ),
            "variant_id": compcert_evidence.variant_id,
            "semantic_atoms": list(compcert_evidence.semantic_atoms),
            "relational_theorem": (
                compcert_evidence.rocq_relational_theorem
            ),
            "runtime_guard_conditions": list(
                compcert_evidence.runtime_guard_conditions
            ),
            "source_normalization_profile": (
                compcert_evidence.source_normalization_profile
            ),
            **(
                {
                    "fast_observable_effect_profile_sha256": (
                        compcert_evidence
                        .fast_observable_effect_profile_sha256
                    ),
                    "fast_observable_effect_source_bindings": [
                        list(binding)
                        for binding in (
                            compcert_evidence
                            .fast_observable_effect_source_bindings
                        )
                    ],
                    "generic_observable_effect_profile_sha256": (
                        compcert_evidence
                        .generic_observable_effect_profile_sha256
                    ),
                    "generic_observable_effect_source_bindings": [
                        list(binding)
                        for binding in (
                            compcert_evidence
                            .generic_observable_effect_source_bindings
                        )
                    ],
                }
                if rule_family == "SEND"
                else {}
            ),
        },
        "final_rocq": {
            "theorem": top_theorem,
            "source_sha256": specialization_artifact.source_sha256,
            "kernel_artifact_sha256": specialization_artifact.kernel_sha256,
            "specialization_schema_source_sha256": (
                specialization_artifact.specialization_source_sha256
            ),
            "specialization_schema_kernel_sha256": (
                specialization_artifact.specialization_kernel_sha256
            ),
            "axioms": list(specialization_artifact.rocq_axioms),
        },
        "helper_semantic_contracts": 0,
        "discharged_obligation": (
            "generator-frame-resumption-observation"
        ),
        "remaining_state_invariants": list(
            compcert_evidence.frontier_contracts
        ),
        "runtime_evaluation_required": True,
        "upstream_ready": False,
    }
    certified["materialization_id"] = _identity(certified)
    validate_frame_transfer_compcert_repair(certified)
    return certified


def validate_frame_transfer_compcert_repair(
    manifest: dict[str, Any]
) -> None:
    """Fail closed on an overstated positive frame-transfer receipt."""

    if (
        manifest.get("schema_version")
        != FRAME_TRANSFER_COMPCERT_REPAIR_SCHEMA_VERSION
        or manifest.get("materialization_id") != _identity(manifest)
        or manifest.get("status") != "kernel-checked-observable-repair"
        or not isinstance(manifest.get("opcode"), str)
        or not manifest.get("opcode")
        or manifest.get("effect_capability")
        != "guard-selected-python-frame-transfer"
    ):
        raise GuardRepairMaterializationError(
            "invalid frame-transfer CompCert repair identity"
        )
    source = manifest.get("source")
    compcert = manifest.get("compcert")
    final = manifest.get("final_rocq")
    if not all(isinstance(item, dict) for item in (source, compcert, final)):
        raise GuardRepairMaterializationError(
            "frame-transfer CompCert repair lacks proof components"
        )
    assert isinstance(source, dict)
    assert isinstance(compcert, dict)
    assert isinstance(final, dict)
    evidence_profile = (
        manifest.get("rule_family"),
        manifest.get("evidence_kind"),
        compcert.get("variant_id"),
    )
    if evidence_profile not in {
        (
            "FOR_ITER",
            "guard-selected-iterator",
            "null-generator-frame-step",
        ),
        (
            "SEND",
            "guard-selected-frame-transfer",
            "generator-frame-entry",
        ),
    }:
        raise GuardRepairMaterializationError(
            "frame-transfer repair has an unsupported effect profile"
        )
    for owner, key in (
        (source, "before_sha256"),
        (source, "after_sha256"),
        (source, "patch_sha256"),
        (source, "patched_rule_sha256"),
        (compcert, "evidence_id"),
        (final, "source_sha256"),
        (final, "kernel_artifact_sha256"),
        (final, "specialization_schema_source_sha256"),
        (final, "specialization_schema_kernel_sha256"),
    ):
        if not _is_sha256(owner.get(key)):
            raise GuardRepairMaterializationError(
                f"invalid positive repair digest: {key}"
            )
    runtime_guards = compcert.get("runtime_guard_conditions")
    semantic_atoms = compcert.get("semantic_atoms")
    remaining = manifest.get("remaining_state_invariants")
    source_profile = compcert.get("source_normalization_profile")
    send_profile = evidence_profile == (
        "SEND",
        "guard-selected-frame-transfer",
        "generator-frame-entry",
    )
    fast_effect_bindings = compcert.get(
        "fast_observable_effect_source_bindings"
    )
    generic_effect_bindings = compcert.get(
        "generic_observable_effect_source_bindings"
    )

    def valid_effect_bindings(value: object) -> bool:
        return (
            isinstance(value, list)
            and bool(value)
            and all(
                isinstance(item, list)
                and len(item) == 6
                and isinstance(item[0], str)
                and bool(item[0])
                and isinstance(item[1], str)
                and bool(item[1])
                and isinstance(item[2], int)
                and item[2] > 0
                and _is_sha256(item[3])
                and isinstance(item[4], int)
                and item[4] >= 0
                and _is_sha256(item[5])
                for item in value
            )
        )

    send_effect_receipt_valid = True
    if send_profile:
        fast_bindings_valid = valid_effect_bindings(
            fast_effect_bindings
        )
        generic_bindings_valid = valid_effect_bindings(
            generic_effect_bindings
        )
        fast_roles = tuple(
            item[0] for item in fast_effect_bindings
        ) if fast_bindings_valid else ()
        generic_roles = tuple(
            item[0] for item in generic_effect_bindings
        ) if generic_bindings_valid else ()
        fast_prefix = (
            "stack-value-publication",
            "previous-exception-link",
            "current-exception-link",
            "return-offset-publication",
            "caller-frame-link",
            "current-frame-publication",
            "recursion-counter-decrement",
        )
        generic_prefix = (
            "generic-stack-value-publication",
            "generic-stackref-heap-safety",
        )
        generic_suffix = (
            "generic-previous-exception-link",
            "generic-current-exception-link",
            "generic-return-offset-publication",
            "generic-caller-frame-link",
            "generic-checked-frame-dispatch",
        )
        expected_fast_profile_sha256 = sha256_text(canonical_json(tuple(
            (item[0], item[5]) for item in fast_effect_bindings
        ))) if fast_bindings_valid else ""
        expected_generic_profile_sha256 = sha256_text(canonical_json(tuple(
            (item[0], item[5]) for item in generic_effect_bindings
        ))) if generic_bindings_valid else ""
        send_effect_receipt_valid = (
            _is_sha256(compcert.get(
                "fast_observable_effect_profile_sha256"
            ))
            and _is_sha256(compcert.get(
                "generic_observable_effect_profile_sha256"
            ))
            and compcert.get("fast_observable_effect_profile_sha256")
            == expected_fast_profile_sha256
            and compcert.get("generic_observable_effect_profile_sha256")
            == expected_generic_profile_sha256
            and fast_bindings_valid
            and generic_bindings_valid
            and fast_roles[:len(fast_prefix)] == fast_prefix
            and bool(fast_roles[len(fast_prefix):])
            and all(
                role == "post-entry-stack-ip-transition"
                for role in fast_roles[len(fast_prefix):]
            )
            and generic_roles[:len(generic_prefix)] == generic_prefix
            and generic_roles[-len(generic_suffix):] == generic_suffix
            and bool(generic_roles[
                len(generic_prefix):-len(generic_suffix)
            ])
            and all(
                role == "generic-pre-dispatch-stack-sync"
                for role in generic_roles[
                    len(generic_prefix):-len(generic_suffix)
                ]
            )
            and isinstance(semantic_atoms, list)
            and {
                "generic-guard-true-effect-slice",
                "generic-exception-link-transition",
                "generic-checked-frame-dispatch",
            } <= set(semantic_atoms)
        )
    if (
        not isinstance(runtime_guards, list)
        or "tstate -> py_recursion_remaining <= 1"
        not in runtime_guards
        or not isinstance(semantic_atoms, list)
        or not {
            "generator-recursion-balance",
            "generator-continuation-outcome",
        } <= set(semantic_atoms)
        or not isinstance(remaining, list)
        or any(not isinstance(item, str) or not item for item in remaining)
        or not isinstance(source_profile, str)
        or not source_profile
        or not send_effect_receipt_valid
        or manifest.get("helper_semantic_contracts") != 0
        or manifest.get("discharged_obligation")
        != "generator-frame-resumption-observation"
        or manifest.get("runtime_evaluation_required") is not True
        or manifest.get("upstream_ready") is not False
    ):
        raise GuardRepairMaterializationError(
            "frame-transfer repair overstates its semantic closure"
        )


def prove_frame_transfer_recursion_guard_repair(
    cpython_root: Path,
    *,
    opcode: str,
    project_root: Path,
    output_dir: Path,
    toolchain: object,
    require_clean_source: bool = True,
) -> FrameTransferCompCertRepairBundle:
    """Synthesize and kernel-check one exact source-after repair.

    The source file is never changed in the CPython checkout.  The exact
    after-image is content-addressed below ``output_dir`` and is passed to
    every source-consuming stage.  Construction dispatch is by extracted
    family capability, not by an opcode repair table.
    """

    from .compcert_evidence_factory import (
        build_guard_selected_compcert_evidence,
        compile_compcert_specialization_artifact,
    )
    from .for_iter_construction import build_for_iter_construction_report
    from .installations import build_installation_report
    from .send_construction import build_send_construction_report
    from .templates import build_proof_plan, instantiate_rocq
    from .templates.evidence import (
        for_iter_construction_evidence,
        send_construction_evidence,
    )

    root = cpython_root.resolve()
    project = project_root.resolve()
    output = output_dir.resolve()
    _diagnosis, preflight = (
        preflight_frame_transfer_recursion_guard_insertion(
            root,
            opcode=opcode,
            require_clean_source=require_clean_source,
        )
    )
    source_path = (
        output
        / "source-after"
        / preflight.manifest["source_after_sha256"]
        / preflight.manifest["source_file"]
    )
    source_path.parent.mkdir(parents=True, exist_ok=True)
    encoded_source = preflight.changed_source.encode()
    if source_path.exists() and source_path.read_bytes() != encoded_source:
        raise GuardRepairMaterializationError(
            "content-addressed frame-transfer after-image changed"
        )
    source_path.write_bytes(encoded_source)
    if _digest(source_path.read_bytes()) != preflight.manifest[
        "source_after_sha256"
    ]:
        raise GuardRepairMaterializationError(
            "frame-transfer after-image digest mismatch"
        )

    rule = preflight.patched_rule
    installations = build_installation_report(
        root, bytecodes_source=source_path
    )
    if rule.family == "FOR_ITER":
        construction = for_iter_construction_evidence(
            rule,
            build_for_iter_construction_report(
                root, bytecodes_source=source_path
            ),
        )
    elif rule.family == "SEND":
        construction = send_construction_evidence(
            rule,
            build_send_construction_report(
                root,
                bytecodes_source=source_path,
                selected_targets=(rule.name,),
            ),
        )
    else:
        raise GuardRepairMaterializationError(
            "frame-transfer repair reached an unsupported extracted family: "
            f"{rule.family}"
        )
    source_overrides = {preflight.manifest["source_file"]: source_path}
    rule_evidence = build_guard_selected_compcert_evidence(
        cpython_root=root,
        project_root=project,
        rule=rule,
        installation_report=installations,
        output_dir=output / "compcert",
        toolchain=toolchain,
        construction_evidence=construction,
        source_overrides=source_overrides,
    )
    evidence = rule_evidence.evidence
    proof_plan = build_proof_plan(
        rule,
        construction_evidence=construction,
        source_root=root,
        compcert_evidence=evidence,
        installation_report=installations,
        helper_contracts=(),
    )
    if any(
        getattr(contract, "source_contract", None)
        == f"trusted:macro:{rule.name}"
        for contract in getattr(proof_plan, "contracts", ())
    ):
        raise GuardRepairMaterializationError(
            "frame-transfer source-after proof retained a whole-macro contract"
        )
    generated_source = instantiate_rocq(
        rule,
        installation_report=installations,
        construction_evidence=construction,
        compcert_evidence=evidence,
        helper_contracts=(),
        generic_path_ir=rule_evidence.generic_path,
    )
    artifact = compile_compcert_specialization_artifact(
        project_root=project,
        output_dir=output / "compcert",
        rule=rule,
        generated_source=generated_source,
        toolchain=toolchain,
        rule_evidence=rule_evidence,
    )
    receipt = certify_frame_transfer_compcert_repair(
        preflight,
        compcert_evidence=evidence,
        specialization_artifact=artifact,
    )
    return FrameTransferCompCertRepairBundle(
        preflight=preflight,
        source_after_path=source_path,
        rule_evidence=rule_evidence,
        proof_plan=proof_plan,
        specialization_artifact=artifact,
        receipt=receipt,
    )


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


def _extract_patched_rule(
    root: Path, changed_source: str, adapter: _RepairAdapter
) -> SpecializationRule:
    """Re-run the real CPython analyzer on one in-memory source override."""

    with tempfile.TemporaryDirectory(
        prefix="cpython-guard-repair-rule-"
    ) as temporary:
        source_path = Path(temporary) / adapter.source_file
        source_path.parent.mkdir(parents=True)
        source_path.write_text(changed_source)
        return extract_from_session(
            analyze_cpython_source_file(root, source_path), adapter.opcode
        )


def prepare_guard_insertion(
    cpython_root: Path,
    proposal: dict[str, Any],
    *,
    require_clean_source: bool = True,
) -> GuardInsertionPreflight:
    """Lower a proposal and retain its content-addressed patched RuleIR.

    This is still a preflight, not an authorization to publish the patch.
    Unlike the legacy tuple API below, it exposes the exact source override
    and re-extracted rule needed by a later CompCert/Rocq proof.
    """

    root = cpython_root.resolve()
    adapter = _synthesize_adapter(root, proposal)
    if require_clean_source:
        _require_clean_source_file(root, adapter.source_file)
    source_path = root / adapter.source_file
    source = source_path.read_text()
    changed = _replace_in_macro(source, adapter)
    postcondition = _validate_patched_extraction(
        root, changed, proposal, adapter
    )
    patched_rule = _extract_patched_rule(root, changed, adapter)
    patched_rule_sha256 = sha256_text(
        canonical_json(asdict(patched_rule))
    )
    if postcondition.get("patched_rule_sha256") != patched_rule_sha256:
        raise GuardRepairMaterializationError(
            "guard repair re-extractions produced different RuleIR"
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
    manifest = {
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
    }
    return GuardInsertionPreflight(
        manifest=manifest,
        patch=patch,
        changed_source=changed,
        patched_rule=patched_rule,
    )


def preflight_guard_insertion(
    cpython_root: Path, proposal: dict[str, Any]
) -> tuple[dict[str, Any], str]:
    """Syntactically lower and re-extract an unproved guard-insertion proposal.

    This is deliberately not a proof or an authorization to apply the patch.
    Callers must bind the exact proposal to a kernel-passed repair theorem
    before publishing the returned diff as a source suggestion.
    """

    prepared = prepare_guard_insertion(cpython_root, proposal)
    return prepared.manifest, prepared.patch


def preflight_frame_transfer_recursion_guard_insertion(
    cpython_root: Path,
    *,
    opcode: str,
    require_clean_source: bool = True,
) -> tuple[dict[str, Any], GuardInsertionPreflight]:
    """Discover and re-extract one missing frame-transfer guard repair."""

    from .compcert_bridge import frame_transfer_recursion_guard_proposal

    root = cpython_root.resolve()
    rule = extract_from_session(analyze_cpython(root), opcode)
    diagnosis = frame_transfer_recursion_guard_proposal(root, rule)
    proposal = diagnosis.get("proposal")
    if (
        diagnosis.get("status") != "missing-source-guard"
        or not isinstance(proposal, dict)
    ):
        raise GuardRepairMaterializationError(
            f"{opcode} has no source-derived missing recursion guard"
        )
    return diagnosis, prepare_guard_insertion(
        root,
        proposal,
        require_clean_source=require_clean_source,
    )


def certify_frame_transfer_recursion_guard_repair(
    cpython_root: Path,
    *,
    opcode: str,
    project_root: Path,
) -> tuple[dict[str, Any], str]:
    """Bind a source-derived recursion repair to the common Rocq schema.

    Unlike the historical guard-report path, this route starts from current
    RuleIR counter dataflow.  It is therefore usable for iterator, SEND, and
    future frame-transfer specializations without registering an opcode
    adapter.  The result is still not marked upstream-ready until runtime and
    whole-specialization validation are attached.
    """

    root = cpython_root.resolve()
    project = project_root.resolve()
    from .compcert_bridge import frame_transfer_recursion_guard_proposal

    rule = extract_from_session(analyze_cpython(root), opcode)
    diagnosis = frame_transfer_recursion_guard_proposal(root, rule)
    proposal = diagnosis.get("proposal")
    if (
        diagnosis.get("status") != "missing-source-guard"
        or not isinstance(proposal, dict)
    ):
        raise GuardRepairMaterializationError(
            f"{opcode} has no source-derived missing recursion guard"
        )
    preflight, patch = preflight_guard_insertion(root, proposal)
    proof_source = (
        project / "sequential/cpython_common/FrameTransferRecursion.v"
    )
    proof_kernel = proof_source.with_suffix(".vo")
    theorem = (
        "CPythonFrameTransferRecursion."
        "guarded_fast_generic_agreement"
    )
    deopt_theorem = (
        "CPythonFrameTransferRecursion.recursion_deopt_preservation"
    )
    dispatch_theorem = (
        "CPythonFrameTransferRecursion."
        "repaired_conditional_dispatch_refinement"
    )
    if (
        not proof_source.is_file()
        or not proof_kernel.is_file()
        or "Theorem guarded_fast_generic_agreement" not in proof_source.read_text()
        or "Theorem repaired_conditional_dispatch_refinement"
        not in proof_source.read_text()
    ):
        raise GuardRepairMaterializationError(
            "frame-transfer recursion repair proof is not kernel-compiled"
        )
    source_guard = proposal.get("added_source_guard")
    extraction = preflight.get("extraction_postcondition")
    if not isinstance(source_guard, dict) or not isinstance(extraction, dict):
        raise GuardRepairMaterializationError(
            "recursion repair preflight lacks a source binding"
        )
    prefix_payload = {
        "opcode": opcode,
        "placement": source_guard.get("placement"),
        "anchor_uop": extraction.get("anchor_uop"),
        "transfer_uop": extraction.get("transfer_uop"),
        "added_guard": extraction.get("added_guard"),
        "observation": "python-value-stack-exception-control",
        "deopt_before_stateful_frame-producer": True,
    }
    prefix_hash = _digest(canonical_json(prefix_payload).encode())
    proof_payload = {
        "source_sha256": _digest(proof_source.read_bytes()),
        "kernel_artifact_sha256": _digest(proof_kernel.read_bytes()),
        "theorem": theorem,
        "deopt_theorem": deopt_theorem,
        "dispatch_theorem": dispatch_theorem,
        "diagnosis": diagnosis,
    }
    evidence_id = _digest(canonical_json(proof_payload).encode())
    rule_hash = _rule_hash(root, opcode)
    repair_id = _digest(canonical_json({
        "source_commit": _git_commit(root),
        "source_rule_sha256": rule_hash,
        "proposal": proposal,
        "evidence_id": evidence_id,
    }).encode())
    source_manifest = preflight["source_synthesis"]
    assert isinstance(source_manifest, dict)
    manifest: dict[str, Any] = {
        "schema_version": GUARD_REPAIR_PATCH_SCHEMA_VERSION,
        "materialization_id": "",
        "status": "materialized-not-runtime-validated",
        "repair_id": repair_id,
        "adapter_kind": proposal.get("adapter_kind"),
        "opcode": opcode,
        "source_version": rule.source.cpython_version,
        "source_commit": _git_commit(root),
        "proof": {
            "status": "proved",
            "theorem": theorem,
            "evidence_id": evidence_id,
            "kernel_artifact": str(proof_kernel.relative_to(project)),
            "kernel_artifact_sha256": proof_payload[
                "kernel_artifact_sha256"
            ],
            "deopt_prefix_preservation_theorem": deopt_theorem,
            "conditional_dispatch_reconstruction_theorem": dispatch_theorem,
            "deopt_prefix_analysis_sha256": prefix_hash,
        },
        "source": {
            "file": rule.source.file,
            "before_sha256": preflight["source_before_sha256"],
            "after_sha256": preflight["source_after_sha256"],
            "source_rule_sha256": rule_hash,
            "current_extractor_rule_sha256": rule_hash,
            "patch_sha256": preflight["patch_sha256"],
            "touched_files": [rule.source.file],
        },
        "added_source_guard": source_guard,
        "deopt_prefix_safety": {
            "generic_restart_state_preserved": True,
            "analysis_sha256": prefix_hash,
            "analysis": prefix_payload,
        },
        "source_synthesis": source_manifest,
        "extraction_postcondition": extraction,
        "runtime_evaluation_required": True,
        "whole_specialization_certificate_required": True,
        "upstream_ready": False,
    }
    manifest["materialization_id"] = _identity(manifest)
    validate_guard_repair_manifest(manifest, patch=patch)
    return manifest, patch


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
