"""CLI for proof-bound guard source materialization and CPython A/B runs."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import subprocess

from .guard_ab_evaluation import (
    GuardABEvaluationError,
    build_guard_ab_evaluation,
    load_guard_report,
    materialize_guard_patch,
    stable_evaluation_projection,
    validate_guard_ab_evaluation,
    validate_guard_patch_manifest,
)


def _render(value: dict[str, object]) -> str:
    return json.dumps(value, indent=2, sort_keys=True) + "\n"


def _check_or_write(path: Path, content: str, *, check: bool, label: str) -> None:
    if check:
        if not path.is_file() or path.read_text() != content:
            raise GuardABEvaluationError(f"{label} is stale: {path}")
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content)


def _common_materialization(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--project-root", required=True, type=Path)
    parser.add_argument("--guard-report", required=True, type=Path)
    parser.add_argument("--mutation-id", required=True)
    parser.add_argument("--baseline-root", required=True, type=Path)
    parser.add_argument("--manifest", required=True, type=Path)
    parser.add_argument("--patch", required=True, type=Path)


def _materialize(args: argparse.Namespace) -> tuple[dict[str, object], str]:
    project_root = args.project_root.resolve()
    report = load_guard_report(args.guard_report, project_root=project_root)
    manifest, patch = materialize_guard_patch(
        report, args.mutation_id, args.baseline_root
    )
    return manifest, patch


def _project_output(project_root: Path, value: object, *, label: str) -> Path:
    if not isinstance(value, str) or not value:
        raise GuardABEvaluationError(f"family member lacks {label}")
    relative = Path(value)
    if relative.is_absolute():
        raise GuardABEvaluationError(f"family {label} must be project-relative")
    resolved = (project_root / relative).resolve()
    try:
        resolved.relative_to(project_root)
    except ValueError as error:
        raise GuardABEvaluationError(
            f"family {label} escapes the project root"
        ) from error
    return resolved


def _materialize_family(args: argparse.Namespace) -> None:
    project_root = args.project_root.resolve()
    try:
        config = json.loads(args.config.read_text())
    except (OSError, json.JSONDecodeError) as error:
        raise GuardABEvaluationError(
            f"cannot load source-adapter config: {error}"
        ) from error
    if not isinstance(config, dict) or config.get("schema_version") != 1:
        raise GuardABEvaluationError("unsupported source-adapter config")
    matches = [
        family
        for family in config.get("families", [])
        if isinstance(family, dict)
        and family.get("family_id") == args.family_id
    ]
    if len(matches) != 1:
        raise GuardABEvaluationError(
            f"expected one source-adapter family {args.family_id}"
        )
    members = matches[0].get("members")
    if not isinstance(members, list) or not members:
        raise GuardABEvaluationError("source-adapter family has no members")
    report = load_guard_report(args.guard_report, project_root=project_root)
    seen_mutations: set[str] = set()
    seen_outputs: set[Path] = set()
    validated_members: list[tuple[str, str, Path, Path]] = []
    for member in members:
        if not isinstance(member, dict):
            raise GuardABEvaluationError("source-adapter family member is malformed")
        mutation_id = member.get("mutation_id")
        opcode = member.get("opcode")
        if (
            not isinstance(mutation_id, str)
            or mutation_id in seen_mutations
            or not isinstance(opcode, str)
        ):
            raise GuardABEvaluationError(
                "source-adapter family has duplicate or malformed identities"
            )
        manifest_path = _project_output(
            project_root, member.get("manifest"), label="manifest"
        )
        patch_path = _project_output(
            project_root, member.get("patch"), label="patch"
        )
        if manifest_path in seen_outputs or patch_path in seen_outputs:
            raise GuardABEvaluationError("source-adapter family reuses an output path")
        seen_mutations.add(mutation_id)
        seen_outputs.update((manifest_path, patch_path))
        validated_members.append(
            (mutation_id, opcode, manifest_path, patch_path)
        )

    # Preflight the complete family before reading or writing any artifact.
    # This makes malformed configs deterministic even when stored outputs are
    # stale and prevents a later duplicate/path error from leaving a prefix of
    # the family updated.
    for mutation_id, opcode, manifest_path, patch_path in validated_members:
        manifest, patch = materialize_guard_patch(
            report, mutation_id, args.baseline_root
        )
        if manifest.get("opcode") != opcode:
            raise GuardABEvaluationError(
                f"family config opcode differs from proof: {opcode}"
            )
        _check_or_write(
            manifest_path, _render(manifest), check=args.check,
            label=f"{opcode} guard patch manifest",
        )
        _check_or_write(
            patch_path, patch, check=args.check,
            label=f"{opcode} guard source patch",
        )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "materialize a kernel-proved guard relaxation and evaluate an "
            "original/patched CPython pair"
        )
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    materialize = subparsers.add_parser("materialize")
    _common_materialization(materialize)
    materialize.add_argument("--check", action="store_true")

    materialize_family = subparsers.add_parser("materialize-family")
    materialize_family.add_argument("--project-root", required=True, type=Path)
    materialize_family.add_argument("--guard-report", required=True, type=Path)
    materialize_family.add_argument("--baseline-root", required=True, type=Path)
    materialize_family.add_argument("--config", required=True, type=Path)
    materialize_family.add_argument("--family-id", required=True)
    materialize_family.add_argument("--check", action="store_true")

    evaluate = subparsers.add_parser("evaluate")
    _common_materialization(evaluate)
    evaluate.add_argument("--patched-root", required=True, type=Path)
    evaluate.add_argument("--baseline-python", required=True, type=Path)
    evaluate.add_argument("--patched-python", required=True, type=Path)
    evaluate.add_argument("--output", required=True, type=Path)
    evaluate.add_argument("--check", action="store_true")

    args = parser.parse_args(argv)
    try:
        if args.command == "materialize-family":
            _materialize_family(args)
            return 0
        manifest, patch = _materialize(args)
        if args.command == "materialize":
            _check_or_write(
                args.manifest,
                _render(manifest),
                check=args.check,
                label="guard patch manifest",
            )
            _check_or_write(
                args.patch,
                patch,
                check=args.check,
                label="guard source patch",
            )
            return 0

        # Evaluation never trusts a detached manifest: regenerate it from the
        # proof report and exact baseline source first.
        _check_or_write(
            args.manifest,
            _render(manifest),
            check=True,
            label="guard patch manifest",
        )
        _check_or_write(
            args.patch,
            patch,
            check=True,
            label="guard source patch",
        )
        current = build_guard_ab_evaluation(
            manifest,
            baseline_root=args.baseline_root,
            patched_root=args.patched_root,
            baseline_python=args.baseline_python,
            patched_python=args.patched_python,
        )
        if args.check:
            if not args.output.is_file():
                raise GuardABEvaluationError(
                    f"guard A/B evaluation is missing: {args.output}"
                )
            stored = json.loads(args.output.read_text())
            if not isinstance(stored, dict):
                raise GuardABEvaluationError("stored A/B evaluation is malformed")
            validate_guard_patch_manifest(manifest, patch=patch)
            validate_guard_ab_evaluation(stored, manifest=manifest)
            if stable_evaluation_projection(stored) != stable_evaluation_projection(
                current
            ):
                raise GuardABEvaluationError(
                    "guard A/B stable observations differ on replay"
                )
        else:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(_render(current))
    except (
        GuardABEvaluationError,
        OSError,
        ValueError,
        json.JSONDecodeError,
        subprocess.SubprocessError,
    ) as error:
        print(error)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
