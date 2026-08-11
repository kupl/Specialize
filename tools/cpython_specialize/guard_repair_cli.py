"""CLI that emits all proof-bound guard-strengthening C patches."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .guard_repair_materialization import (
    GuardRepairMaterializationError,
    materialize_guard_repair,
    recommended_repair_ids,
    validate_guard_report_identity,
)


def _check_or_write(path: Path, content: str, *, check: bool) -> None:
    if check:
        if not path.is_file() or path.read_text() != content:
            raise GuardRepairMaterializationError(f"repair artifact is stale: {path}")
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="emit exact C diffs for every kernel-proved guard repair"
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
            raise GuardRepairMaterializationError("guard report is not an object")
        validate_guard_report_identity(report)
        index: list[dict[str, object]] = []
        artifacts: list[tuple[Path, str]] = []
        for repair_id in recommended_repair_ids(report):
            manifest, patch = materialize_guard_repair(
                report, repair_id, args.baseline_root, project_root=project_root
            )
            stem = f"{str(manifest['opcode']).lower()}.{repair_id[:12]}"
            manifest_name = f"{stem}.repair.json"
            patch_name = f"{stem}.repair.patch"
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
                    "repair_id": repair_id,
                    "manifest": manifest_name,
                    "patch": patch_name,
                    "status": manifest["status"],
                }
            )
        index_content = json.dumps(
            {"schema_version": 1, "repairs": index}, indent=2, sort_keys=True
        ) + "\n"
        # Complete preflight above ensures no partial output on proof/source failure.
        for path, content in artifacts:
            _check_or_write(path, content, check=args.check)
        _check_or_write(args.output_dir / "index.json", index_content, check=args.check)
    except (
        GuardRepairMaterializationError,
        OSError,
        ValueError,
        json.JSONDecodeError,
    ) as error:
        parser.error(str(error))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
