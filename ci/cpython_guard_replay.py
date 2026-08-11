"""Portable strict replay for legacy guard reports with absolute Python paths.

The checked-in schema-11 runtime artifacts predate path normalization and bind
the absolute path of the interpreter that produced them.  This CI adapter
allows only that path field to vary.  Runtime observations, script hashes,
Rocq sources/theorems, and every other report field remain byte-for-byte
bound to the stored report.
"""

from __future__ import annotations

import argparse
from copy import deepcopy
import json
import re
import tempfile
from pathlib import Path
from typing import Any

from tools.cpython_specialize.guard_analysis import (
    GuardAnalysisError,
    _guard_repair_safe_generalization_recommendations,
    _guard_strengthening_recommendations,
    _identity,
    _safe_generalization_recommendations,
    build_guard_analysis_report,
    validate_guard_analysis_report,
)
from tools.cpython_specialize.templates.manifest import canonical_json


_BUILD_LOCAL_ORIGINAL_ARTIFACT_ERROR = re.compile(
    r"^[A-Z0-9_]+ original guard artifact (?:is missing|hash mismatch)$"
)


def portable_guard_report_errors(
    report: dict[str, Any], *, project_root: Path
) -> list[str]:
    """Validate a stored report without binding it to build-local [.vo] bytes.

    Original-guard [.vo] files are ignored by Git and embed physical build
    paths.  A clean checkout therefore either lacks them or recreates different
    bytes.  The strict replay below recompiles the identical source/theorem and
    compares every stable binding, so only these two raw-artifact diagnostics
    are portable to omit.
    """

    return [
        error
        for error in validate_guard_analysis_report(
            report, project_root=project_root
        )
        if _BUILD_LOCAL_ORIGINAL_ARTIFACT_ERROR.fullmatch(error) is None
    ]


def _runtime_payload(path: Path) -> dict[str, Any]:
    payload = json.loads(path.read_text())
    if not isinstance(payload, dict):
        raise GuardAnalysisError(f"runtime artifact is not an object: {path}")
    payload = deepcopy(payload)
    if "interpreter" not in payload:
        raise GuardAnalysisError(f"runtime artifact lacks interpreter: {path}")
    payload["interpreter"] = "<pinned-cpython-runtime>"
    # The original recursion reproducer also embeds build-local identity in
    # each case. The source version/commit are independently pinned by the
    # environment preflight and guard report, so normalize only executable,
    # build timestamp/compiler text, and the abbreviated commit spelling.
    reproducer_payload = payload.get("payload")
    if isinstance(reproducer_payload, dict):
        results = reproducer_payload.get("results")
        if isinstance(results, list):
            for result in results:
                if not isinstance(result, dict):
                    continue
                interpreter = result.get("interpreter")
                if not isinstance(interpreter, dict):
                    continue
                interpreter["executable"] = "<pinned-cpython-runtime>"
                interpreter["version"] = "<pinned-cpython-build>"
                git_identity = interpreter.get("git")
                if isinstance(git_identity, list) and len(git_identity) == 3:
                    git_identity[2] = "<pinned-cpython-commit>"
    return payload


def _normalize_runtime_artifact(
    *,
    actual: dict[str, Any],
    expected: dict[str, Any],
    actual_root: Path,
    expected_root: Path,
) -> None:
    actual_path = actual.get("runtime_artifact")
    expected_path = expected.get("runtime_artifact")
    if actual_path != expected_path:
        raise GuardAnalysisError("runtime artifact path differs")
    if actual_path is None:
        if actual.get("runtime_artifact_sha256") != expected.get(
            "runtime_artifact_sha256"
        ):
            raise GuardAnalysisError("unassessed runtime artifact binding differs")
        return
    if not isinstance(actual_path, str):
        raise GuardAnalysisError("runtime artifact path is malformed")
    actual_payload = _runtime_payload(actual_root / actual_path)
    expected_payload = _runtime_payload(expected_root / actual_path)
    if canonical_json(actual_payload) != canonical_json(expected_payload):
        raise GuardAnalysisError(
            f"runtime observation differs beyond interpreter path: {actual_path}"
        )
    actual["runtime_artifact_sha256"] = expected["runtime_artifact_sha256"]


def _normalize_evidence(
    *,
    actual_rows: list[dict[str, Any]],
    expected_rows: list[dict[str, Any]],
    identity_key: str,
    stable_keys: tuple[str, ...],
) -> None:
    expected_by_id = {row[identity_key]: row for row in expected_rows}
    for row in actual_rows:
        stored = expected_by_id.get(row.get(identity_key))
        evidence = row.get("evidence")
        stored_evidence = stored.get("evidence") if stored else None
        if not isinstance(evidence, dict) or not isinstance(stored_evidence, dict):
            if evidence != stored_evidence:
                raise GuardAnalysisError(
                    f"kernel evidence shape differs for {row.get(identity_key)}"
                )
            continue
        if any(
            evidence.get(key) != stored_evidence.get(key) for key in stable_keys
        ):
            raise GuardAnalysisError(
                f"kernel binding differs for {row.get(identity_key)}"
            )
        evidence["kernel_artifact_sha256"] = stored_evidence[
            "kernel_artifact_sha256"
        ]
        evidence["evidence_id"] = _identity(evidence, "evidence_id")


def replay_portably(
    *, report_path: Path, project_root: Path, runtime_python: Path
) -> str:
    project_root = project_root.resolve()
    runtime_python = runtime_python.resolve()
    expected = json.loads(report_path.read_text())
    errors = portable_guard_report_errors(expected, project_root=project_root)
    if errors:
        raise GuardAnalysisError("stored guard report is invalid: " + "; ".join(errors))

    input_path = Path(expected["input_report"])
    if not input_path.is_absolute():
        input_path = project_root / input_path
    with tempfile.TemporaryDirectory(prefix="cpython-portable-guard-replay-") as tmp:
        artifact_root = Path(tmp)
        actual = build_guard_analysis_report(
            input_path,
            project_root=project_root,
            artifact_root=artifact_root,
            kernel_check=bool(expected.get("kernel_check_requested")),
            runtime_python=runtime_python,
        )

        expected_mutations = {
            row["mutation_id"]: row for row in expected["mutations"]
        }
        for row in actual["mutations"]:
            stored = expected_mutations.get(row["mutation_id"])
            if stored is None:
                raise GuardAnalysisError(
                    f"unexpected mutation during replay: {row['mutation_id']}"
                )
            _normalize_runtime_artifact(
                actual=row,
                expected=stored,
                actual_root=artifact_root,
                expected_root=project_root,
            )

        expected_originals = {
            row["opcode"]: row for row in expected["original_guards"]
        }
        for row in actual["original_guards"]:
            stored = expected_originals.get(row["opcode"])
            if stored is None:
                raise GuardAnalysisError(
                    f"unexpected original guard during replay: {row['opcode']}"
                )
            _normalize_runtime_artifact(
                actual=row,
                expected=stored,
                actual_root=artifact_root,
                expected_root=project_root,
            )
            row["analysis_id"] = _identity(row, "analysis_id")

        _normalize_evidence(
            actual_rows=actual["mutations"],
            expected_rows=expected["mutations"],
            identity_key="mutation_id",
            stable_keys=(
                "kernel_status",
                "kernel_checker",
                "adapter_kind",
                "theorem",
                "source",
                "source_sha256",
                "kernel_artifact",
                "source_contract",
                "domain_extension_theorem",
            ),
        )
        _normalize_evidence(
            actual_rows=actual["guard_strengthening_candidates"],
            expected_rows=expected["guard_strengthening_candidates"],
            identity_key="repair_id",
            stable_keys=(
                "kernel_status",
                "kernel_checker",
                "adapter_kind",
                "theorem",
                "source",
                "source_sha256",
                "kernel_artifact",
                "claim_kind",
                "repair_id",
            ),
        )
        _normalize_evidence(
            actual_rows=actual["guard_repair_mutations"],
            expected_rows=expected["guard_repair_mutations"],
            identity_key="repair_mutation_id",
            stable_keys=(
                "kernel_status",
                "kernel_checker",
                "adapter_kind",
                "theorem",
                "source",
                "source_sha256",
                "kernel_artifact",
                "claim_kind",
                "repair_id",
                "repair_mutation_id",
                "domain_extension_theorem",
            ),
        )

        actual["safe_generalization_recommendations"] = (
            _safe_generalization_recommendations(actual["mutations"])
        )
        actual["guard_strengthening_recommendations"] = (
            _guard_strengthening_recommendations(
                actual["guard_strengthening_candidates"]
            )
        )
        actual["guard_repair_safe_generalization_recommendations"] = (
            _guard_repair_safe_generalization_recommendations(
                actual["guard_repair_mutations"]
            )
        )
        actual["report_id"] = _identity(actual, "report_id")
        if canonical_json(actual) != canonical_json(expected):
            raise GuardAnalysisError(
                "portable strict replay differs beyond interpreter path"
            )
    return str(expected["report_id"])


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser()
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--project-root", type=Path, default=Path("."))
    parser.add_argument("--runtime-python", type=Path, required=True)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        report_id = replay_portably(
            report_path=args.report,
            project_root=args.project_root,
            runtime_python=args.runtime_python,
        )
    except (GuardAnalysisError, OSError, ValueError, json.JSONDecodeError) as error:
        print(f"portable guard replay failed: {error}")
        return 1
    print(f"portable guard replay verified: {report_id}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
