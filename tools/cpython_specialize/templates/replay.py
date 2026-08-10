"""Replay a stored structural-proof report from source through Rocq kernel."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from .manifest import canonical_json, sha256_file, sha256_text


REPLAY_RESULT_SCHEMA_VERSION = 1


SELECTION_FLAGS = {
    "all-discovered": "--all-discovered",
    "all-supported": "--all-supported",
    "all-pure-binary": "--all-pure-binary",
    "all-unpack": "--all-unpack",
    "all-truthiness": "--all-truthiness",
    "all-comparison": "--all-comparison",
    "all-direct-subscript": "--all-direct-subscript",
}


class ReplayError(RuntimeError):
    pass


def _load_report(path: Path) -> dict[str, object]:
    try:
        report = json.loads(path.read_text())
    except (OSError, json.JSONDecodeError) as error:
        raise ReplayError(f"cannot read replay report: {error}") from error
    if not isinstance(report, dict):
        raise ReplayError("replay report must be a JSON object")
    for key in ("run_manifest", "tcb_inventory", "discovery", "plans"):
        if key not in report:
            raise ReplayError(f"replay report is missing {key}")
    return report


def _mapping(value: object, label: str) -> dict[str, object]:
    if not isinstance(value, dict):
        raise ReplayError(f"replay report {label} must be an object")
    return value


def _source_commit(cpython_root: Path) -> str:
    try:
        result = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=cpython_root,
            check=True,
            capture_output=True,
            text=True,
        )
    except (OSError, subprocess.SubprocessError) as error:
        raise ReplayError(f"cannot identify CPython checkout: {error}") from error
    return result.stdout.strip()


def _selection_arguments(
    manifest: dict[str, object], discovery: dict[str, object]
) -> tuple[str, ...]:
    mode = manifest.get("selection_mode")
    if not isinstance(mode, str):
        raise ReplayError("run manifest lacks a selection mode")
    if mode in SELECTION_FLAGS:
        return (SELECTION_FLAGS[mode],)
    if mode != "explicit-opcode":
        raise ReplayError(f"unsupported replay selection mode: {mode}")
    selected = discovery.get("selected")
    if not isinstance(selected, list) or not all(
        isinstance(opcode, str) for opcode in selected
    ):
        raise ReplayError("explicit-opcode replay lacks a selected opcode list")
    return tuple(item for opcode in selected for item in ("--opcode", opcode))


def replay_report(
    *, report_path: Path, cpython_root: Path, project_root: Path
) -> str:
    expected_text = report_path.read_text()
    report = _load_report(report_path)
    manifest = _mapping(report["run_manifest"], "run_manifest")
    discovery = _mapping(report["discovery"], "discovery")
    expected_commit = manifest.get("source_commit")
    if _source_commit(cpython_root) != expected_commit:
        raise ReplayError(
            "CPython checkout commit differs from the stored run manifest"
        )
    if manifest.get("kernel_check_requested") is not True:
        raise ReplayError("stored report did not request a Rocq kernel check")
    selection = _selection_arguments(manifest, discovery)
    with tempfile.TemporaryDirectory(prefix="cpython-specialize-replay-") as temp:
        output_root = Path(temp)
        command = (
            sys.executable,
            "-m",
            "tools.cpython_specialize.templates.cli",
            "--cpython-root",
            str(cpython_root.resolve()),
            *selection,
            "--proof-plan-out",
            str(output_root / "plans.json"),
            "--report-out",
            str(output_root / "report.json"),
            "--run-manifest-out",
            str(output_root / "run.json"),
            "--tcb-inventory-out",
            str(output_root / "tcb.json"),
            "--rocq-root",
            str(project_root.resolve()),
            "--preserve-canonical-auxiliaries",
            "--kernel-check",
        )
        try:
            subprocess.run(command, cwd=project_root, check=True)
        except (OSError, subprocess.SubprocessError) as error:
            raise ReplayError(f"proof replay command failed: {error}") from error
        actual_text = (output_root / "report.json").read_text()
    if actual_text != expected_text:
        raise ReplayError(
            "replayed report differs from the stored report; source, TCB, "
            "proof plan, theorem, or kernel artifact drifted"
        )
    run_id = manifest.get("run_id")
    if not isinstance(run_id, str):
        raise ReplayError("stored run manifest lacks a run id")
    return run_id


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Replay one stored specialization report from CPython source "
            "through generated Rocq and kernel-checked .vo artifacts."
        )
    )
    parser.add_argument("--report", required=True, type=Path)
    parser.add_argument("--cpython-root", required=True, type=Path)
    parser.add_argument(
        "--project-root",
        type=Path,
        default=Path(__file__).resolve().parents[3],
    )
    parser.add_argument("--result-out", type=Path)
    parser.add_argument("--check-result", action="store_true")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        run_id = replay_report(
            report_path=args.report,
            cpython_root=args.cpython_root,
            project_root=args.project_root,
        )
    except (OSError, ReplayError) as error:
        print(error, file=sys.stderr)
        return 2
    if args.result_out is not None:
        report = _load_report(args.report)
        manifest = _mapping(report["run_manifest"], "run_manifest")
        result: dict[str, object] = {
            "schema_version": REPLAY_RESULT_SCHEMA_VERSION,
            "result_id": "",
            "status": "verified",
            "run_id": run_id,
            "source_commit": manifest.get("source_commit"),
            "proof_implementation_sha256": manifest.get(
                "proof_implementation_sha256"
            ),
            "report": args.report.as_posix(),
            "report_sha256": sha256_file(args.report),
        }
        result["result_id"] = sha256_text(canonical_json(result))
        serialized = json.dumps(result, indent=2, sort_keys=True) + "\n"
        if args.check_result:
            try:
                expected = args.result_out.read_text()
            except OSError as error:
                print(f"cannot read replay result: {error}", file=sys.stderr)
                return 2
            if serialized != expected:
                print("strict replay result drift", file=sys.stderr)
                return 2
        else:
            args.result_out.parent.mkdir(parents=True, exist_ok=True)
            args.result_out.write_text(serialized)
    print(f"replay verified: {run_id}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
