"""Build one proof-bound bundle of CPython guard source suggestions."""

from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
from typing import Any

from .guard_ab_evaluation import materialize_guard_patch
from .guard_relaxation_cli import (
    recommended_mutation_ids,
    verify_relaxation_proof_artifacts,
)
from .guard_repair_materialization import (
    materialize_guard_repair,
    recommended_repair_ids,
    validate_guard_report_identity,
)
from .templates.manifest import canonical_json


GUARD_SOURCE_SUGGESTION_SCHEMA_VERSION = 1


class GuardSourceSuggestionError(RuntimeError):
    pass


def _digest(value: object) -> str:
    return sha256(canonical_json(value).encode()).hexdigest()


def _artifact(
    artifacts: dict[str, str], relative_path: str, content: str
) -> None:
    path = Path(relative_path)
    if path.is_absolute() or ".." in path.parts or relative_path in artifacts:
        raise GuardSourceSuggestionError(
            f"duplicate or unsafe suggestion artifact path: {relative_path}"
        )
    artifacts[relative_path] = content


def _manifest_content(manifest: dict[str, Any]) -> str:
    return json.dumps(manifest, indent=2, sort_keys=True) + "\n"


def _entry(
    *,
    category: str,
    opcode: object,
    suggestion_id: str,
    manifest_name: str,
    patch_name: str,
    manifest: dict[str, Any],
) -> dict[str, Any]:
    proof = manifest.get("proof")
    source = manifest.get("source")
    if not isinstance(proof, dict) or not isinstance(source, dict):
        raise GuardSourceSuggestionError("suggestion lacks source/proof binding")
    return {
        "category": category,
        "opcode": opcode,
        "suggestion_id": suggestion_id,
        "manifest": manifest_name,
        "manifest_sha256": sha256(_manifest_content(manifest).encode()).hexdigest(),
        "patch": patch_name,
        "status": manifest.get("status"),
        "theorem": proof.get("theorem"),
        "kernel_artifact_sha256": proof.get("kernel_artifact_sha256"),
        "patch_sha256": source.get("patch_sha256"),
        "runtime_evaluation_required": manifest.get("runtime_evaluation_required"),
        "upstream_ready": manifest.get("upstream_ready"),
    }


def build_guard_source_suggestions(
    guard_report: dict[str, Any],
    *,
    project_root: Path,
    baseline_root: Path,
) -> tuple[dict[str, Any], dict[str, str]]:
    """Materialize every reviewed repair and maximal proved relaxation."""

    project_root = project_root.resolve()
    baseline_root = baseline_root.resolve()
    validate_guard_report_identity(guard_report)
    artifacts: dict[str, str] = {}
    repairs: list[dict[str, Any]] = []
    relaxations: list[dict[str, Any]] = []

    for repair_id in recommended_repair_ids(guard_report):
        manifest, patch = materialize_guard_repair(
            guard_report,
            repair_id,
            baseline_root,
            project_root=project_root,
        )
        stem = f"{str(manifest['opcode']).lower()}.{repair_id[:12]}"
        manifest_name = f"repairs/{stem}.repair.json"
        patch_name = f"repairs/{stem}.repair.patch"
        _artifact(artifacts, manifest_name, _manifest_content(manifest))
        _artifact(artifacts, patch_name, patch)
        repairs.append(
            _entry(
                category="counterexample-repair",
                opcode=manifest.get("opcode"),
                suggestion_id=repair_id,
                manifest_name=manifest_name,
                patch_name=patch_name,
                manifest=manifest,
            )
        )

    for mutation_id in recommended_mutation_ids(guard_report):
        manifest, patch = materialize_guard_patch(
            guard_report, mutation_id, baseline_root
        )
        verify_relaxation_proof_artifacts(
            project_root, guard_report, mutation_id, manifest
        )
        stem = f"{str(manifest['opcode']).lower()}.{mutation_id[:12]}"
        manifest_name = f"relaxations/{stem}.relaxation.json"
        patch_name = f"relaxations/{stem}.relaxation.patch"
        _artifact(artifacts, manifest_name, _manifest_content(manifest))
        _artifact(artifacts, patch_name, patch)
        entry = _entry(
            category="safe-relaxation",
            opcode=manifest.get("opcode"),
            suggestion_id=mutation_id,
            manifest_name=manifest_name,
            patch_name=patch_name,
            manifest=manifest,
        )
        predicates = manifest.get("realized_predicate")
        if not isinstance(predicates, dict):
            raise GuardSourceSuggestionError(
                "relaxation lacks realized predicate binding"
            )
        entry["original_predicate"] = predicates.get("original")
        entry["relaxed_predicate"] = predicates.get("mutated")
        relaxations.append(entry)

    index: dict[str, Any] = {
        "schema_version": GUARD_SOURCE_SUGGESTION_SCHEMA_VERSION,
        "bundle_id": "",
        "guard_report_id": guard_report.get("report_id"),
        "guard_report_sha256": _digest(guard_report),
        "source_version": guard_report.get("source_version"),
        "source_commit": guard_report.get("source_commit"),
        "counts": {
            "counterexample_repairs": len(repairs),
            "safe_relaxations": len(relaxations),
            "total": len(repairs) + len(relaxations),
        },
        "safety": {
            "automatic_application": False,
            "runtime_evaluation_required": True,
            "upstream_ready": False,
            "semantics": (
                "Each patch is an independent proof-bound source suggestion; "
                "patches are not composed or applied by this tool."
            ),
        },
        "counterexample_repairs": repairs,
        "safe_relaxations": relaxations,
    }
    index["bundle_id"] = _digest(index)
    validate_guard_source_suggestion_index(index, artifacts=artifacts)
    return index, artifacts


def validate_guard_source_suggestion_index(
    index: dict[str, Any], *, artifacts: dict[str, str] | None = None
) -> None:
    if index.get("schema_version") != GUARD_SOURCE_SUGGESTION_SCHEMA_VERSION:
        raise GuardSourceSuggestionError("unsupported suggestion-bundle schema")
    expected = dict(index)
    expected["bundle_id"] = ""
    if index.get("bundle_id") != _digest(expected):
        raise GuardSourceSuggestionError("suggestion-bundle identity mismatch")
    repairs = index.get("counterexample_repairs")
    relaxations = index.get("safe_relaxations")
    counts = index.get("counts")
    safety = index.get("safety")
    if (
        not isinstance(repairs, list)
        or not isinstance(relaxations, list)
        or not isinstance(counts, dict)
        or counts.get("counterexample_repairs") != len(repairs)
        or counts.get("safe_relaxations") != len(relaxations)
        or counts.get("total") != len(repairs) + len(relaxations)
    ):
        raise GuardSourceSuggestionError("suggestion-bundle counts are malformed")
    if (
        not isinstance(safety, dict)
        or safety.get("automatic_application") is not False
        or safety.get("runtime_evaluation_required") is not True
        or safety.get("upstream_ready") is not False
    ):
        raise GuardSourceSuggestionError("suggestion-bundle safety policy changed")
    paths: list[str] = []
    for entry in [*repairs, *relaxations]:
        if not isinstance(entry, dict):
            raise GuardSourceSuggestionError("suggestion entry is malformed")
        if (
            entry.get("status") != "materialized-not-runtime-validated"
            or
            entry.get("runtime_evaluation_required") is not True
            or entry.get("upstream_ready") is not False
        ):
            raise GuardSourceSuggestionError("suggestion safety status changed")
        for key in ("manifest", "patch"):
            value = entry.get(key)
            if not isinstance(value, str):
                raise GuardSourceSuggestionError("suggestion artifact path is malformed")
            paths.append(value)
    if len(paths) != len(set(paths)):
        raise GuardSourceSuggestionError("suggestion artifact path is duplicated")
    if artifacts is not None:
        if set(paths) != set(artifacts):
            raise GuardSourceSuggestionError("suggestion artifact set differs from index")
        for entry in [*repairs, *relaxations]:
            manifest_name = str(entry["manifest"])
            patch_name = str(entry["patch"])
            if sha256(artifacts[manifest_name].encode()).hexdigest() != entry.get(
                "manifest_sha256"
            ):
                raise GuardSourceSuggestionError("suggestion manifest hash mismatch")
            if sha256(artifacts[patch_name].encode()).hexdigest() != entry.get(
                "patch_sha256"
            ):
                raise GuardSourceSuggestionError("suggestion patch hash mismatch")
