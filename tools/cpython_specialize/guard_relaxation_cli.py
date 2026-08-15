"""CLI that emits every maximal kernel-proved guard-relaxation patch."""

from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path

from .guard_ab_evaluation import GuardABEvaluationError, materialize_guard_patch
from .guard_repair_materialization import (
    GuardRepairMaterializationError,
    validate_guard_report_identity,
)


def _is_sha256(value: object) -> bool:
    return (
        isinstance(value, str)
        and len(value) == 64
        and all(character in "0123456789abcdef" for character in value)
    )


def _project_artifact(project_root: Path, value: object, *, label: str) -> Path:
    if not isinstance(value, str) or not value:
        raise GuardABEvaluationError(f"relaxation {label} is missing")
    relative = Path(value)
    if relative.is_absolute():
        raise GuardABEvaluationError(f"relaxation {label} must be project-relative")
    path = (project_root / relative).resolve()
    try:
        path.relative_to(project_root)
    except ValueError as error:
        raise GuardABEvaluationError(
            f"relaxation {label} escapes the project root"
        ) from error
    if not path.is_file():
        raise GuardABEvaluationError(f"relaxation {label} is missing: {path}")
    return path


def _report_mutation(
    report: dict[str, object], mutation_id: str
) -> dict[str, object]:
    mutations = report.get("mutations")
    if not isinstance(mutations, list):
        raise GuardABEvaluationError("guard mutation list is malformed")
    matches = [
        mutation
        for mutation in mutations
        if isinstance(mutation, dict) and mutation.get("mutation_id") == mutation_id
    ]
    if len(matches) != 1:
        raise GuardABEvaluationError(
            f"expected one relaxation mutation {mutation_id}, found {len(matches)}"
        )
    return matches[0]


def verify_relaxation_proof_artifacts(
    project_root: Path,
    report: dict[str, object],
    mutation_id: str,
    manifest: dict[str, object],
) -> None:
    mutation = _report_mutation(report, mutation_id)
    evidence = mutation.get("evidence")
    proof = manifest.get("proof")
    if (
        not isinstance(evidence, dict)
        or evidence.get("kernel_status") != "passed"
        or evidence.get("mutation_id") != mutation_id
        or not isinstance(proof, dict)
    ):
        raise GuardABEvaluationError(
            "relaxation does not have one kernel-passed proof binding"
        )
    expected_proof = {
        "theorem": evidence.get("theorem"),
        "evidence_id": evidence.get("evidence_id"),
        "kernel_artifact": evidence.get("kernel_artifact"),
        "kernel_artifact_sha256": evidence.get("kernel_artifact_sha256"),
    }
    if any(proof.get(key) != value for key, value in expected_proof.items()):
        raise GuardABEvaluationError("relaxation manifest/report proof binding differs")
    source = _project_artifact(
        project_root, evidence.get("source"), label="proof source"
    )
    kernel = _project_artifact(
        project_root, evidence.get("kernel_artifact"), label="kernel artifact"
    )
    source_digest = evidence.get("source_sha256")
    kernel_digest = evidence.get("kernel_artifact_sha256")
    if not _is_sha256(source_digest) or sha256(source.read_bytes()).hexdigest() != source_digest:
        raise GuardABEvaluationError("relaxation proof source hash mismatch")
    if not _is_sha256(kernel_digest) or sha256(kernel.read_bytes()).hexdigest() != kernel_digest:
        raise GuardABEvaluationError("relaxation kernel artifact hash mismatch")


def recommended_mutation_ids(report: dict[str, object]) -> list[str]:
    result: list[str] = []
    groups = report.get("safe_generalization_recommendations")
    if not isinstance(groups, list):
        raise GuardABEvaluationError("safe-generalization recommendations are missing")
    for group in groups:
        if not isinstance(group, dict):
            raise GuardABEvaluationError("safe-generalization group is malformed")
        candidates = group.get("maximal_proven_relaxations")
        if not isinstance(candidates, list):
            raise GuardABEvaluationError("safe-generalization candidates are malformed")
        maximality = group.get("finite_lattice_maximality_status")
        if candidates and maximality != "complete":
            raise GuardABEvaluationError(
                "safe-generalization frontier is not complete in GuardIR"
            )
        if candidates and not _is_sha256(group.get("cegis_search_id")):
            raise GuardABEvaluationError(
                "safe-generalization lacks a bound CEGIS search"
            )
        for candidate in candidates:
            mutation_id = candidate.get("mutation_id") if isinstance(candidate, dict) else None
            if not _is_sha256(mutation_id):
                raise GuardABEvaluationError("safe-generalization mutation id is malformed")
            if not _is_sha256(candidate.get("guard_ir_relaxation_id")):
                raise GuardABEvaluationError(
                    "safe-generalization lacks a GuardIR candidate binding"
                )
            result.append(mutation_id)
    if len(result) != len(set(result)):
        raise GuardABEvaluationError("duplicate safe-generalization recommendation")
    return sorted(result)


def _check_or_write(path: Path, content: str, *, check: bool) -> None:
    if check:
        if not path.is_file() or path.read_text() != content:
            raise GuardABEvaluationError(f"relaxation artifact is stale: {path}")
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="emit exact C diffs for all maximal proved guard relaxations"
    )
    parser.add_argument("--project-root", required=True, type=Path)
    parser.add_argument("--guard-report", required=True, type=Path)
    parser.add_argument("--baseline-root", required=True, type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    try:
        project_root = args.project_root.resolve()
        report = json.loads(args.guard_report.read_text())
        if not isinstance(report, dict):
            raise GuardABEvaluationError("guard report is not an object")
        validate_guard_report_identity(report)
        artifacts: list[tuple[Path, str]] = []
        index: list[dict[str, object]] = []
        for mutation_id in recommended_mutation_ids(report):
            manifest, patch = materialize_guard_patch(
                report, mutation_id, args.baseline_root
            )
            verify_relaxation_proof_artifacts(
                project_root, report, mutation_id, manifest
            )
            stem = f"{str(manifest['opcode']).lower()}.{mutation_id[:12]}"
            manifest_name = f"{stem}.relaxation.json"
            patch_name = f"{stem}.relaxation.patch"
            artifacts.extend(
                [
                    (
                        args.output_dir / manifest_name,
                        json.dumps(manifest, indent=2, sort_keys=True) + "\n",
                    ),
                    (args.output_dir / patch_name, patch),
                ]
            )
            index.append(
                {
                    "opcode": manifest["opcode"],
                    "mutation_id": mutation_id,
                    "manifest": manifest_name,
                    "patch": patch_name,
                    "status": manifest["status"],
                    "original_predicate": manifest["realized_predicate"]["original"],
                    "relaxed_predicate": manifest["realized_predicate"]["mutated"],
                }
            )
        rendered_index = json.dumps(
            {"schema_version": 1, "relaxations": index},
            indent=2,
            sort_keys=True,
        ) + "\n"
        # Materialize and validate the complete family before writing any prefix.
        for path, content in artifacts:
            _check_or_write(path, content, check=args.check)
        _check_or_write(
            args.output_dir / "index.json", rendered_index, check=args.check
        )
    except (
        GuardABEvaluationError,
        GuardRepairMaterializationError,
        OSError,
        ValueError,
        json.JSONDecodeError,
    ) as error:
        parser.error(str(error))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
