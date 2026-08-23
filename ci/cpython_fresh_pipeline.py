"""Run and validate a fresh pinned specialization proof inventory."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import stat
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

from tools.cpython_specialize.guard_analysis import (
    build_guard_analysis_report,
    validate_guard_analysis_report,
)


class FreshPipelineError(RuntimeError):
    pass


EXPECTED_SUMMARY: dict[str, object] = {
    "total": 91,
    "extraction_status": {"ok": 91},
    "match_status": {"unique": 91},
    "proof_status": {"proved": 89, "verification-failure-region": 2},
    "trust_status": {"trusted-contracts-used": 91},
}

REPAIRED_EXPECTED_SUMMARY: dict[str, object] = {
    "total": 91,
    "extraction_status": {"ok": 91},
    "match_status": {"unique": 91},
    "proof_status": {"proved": 91},
    "trust_status": {"trusted-contracts-used": 91},
}

REPAIRED_GUARD_MUTATION_COUNT = 282
REPAIRED_PROFILE_CONDITIONAL_COUNT = 14

COMPACT_LONG_REMAINING_BOUNDARY = (
    "trusted:medium_value+medium_from_stwodigits/"
    "object-representation-allocation-and-null-exit"
)

_COMPACT_LONG_RULES = {
    "BINARY_OP_ADD_INT": (
        "add",
        "_PyCompactLong_Add",
        "CompactLongCArithmetic.add_denotes_mathematical_operation",
        "CompactLongCArithmetic.add_fits_stwodigits",
    ),
    "BINARY_OP_MULTIPLY_INT": (
        "multiply",
        "_PyCompactLong_Multiply",
        "CompactLongCArithmetic.multiply_denotes_mathematical_operation",
        "CompactLongCArithmetic.multiply_fits_stwodigits",
    ),
    "BINARY_OP_SUBTRACT_INT": (
        "subtract",
        "_PyCompactLong_Subtract",
        "CompactLongCArithmetic.subtract_denotes_mathematical_operation",
        "CompactLongCArithmetic.subtract_fits_stwodigits",
    ),
}

_CONTENT_ADDRESSED_ARTIFACT = re.compile(
    r".+__artifact_[0-9a-f]{20}\.(?:v|vo|vos|vok|glob|aux)$"
)
_ROCQ_BUILD_METADATA = (
    "_CoqProject",
    "Makefile.coq",
    "Makefile.coq.conf",
    ".Makefile.coq.d",
)


def validate_fresh_report(
    report: dict[str, Any],
    *,
    expected_version: str,
    expected_commit: str,
    expected_summary: dict[str, object] = EXPECTED_SUMMARY,
) -> dict[str, object]:
    manifest = report.get("run_manifest")
    if not isinstance(manifest, dict):
        raise FreshPipelineError("fresh report lacks a run manifest")
    if manifest.get("source_version") != expected_version:
        raise FreshPipelineError("fresh report source version differs")
    if manifest.get("source_commit") != expected_commit:
        raise FreshPipelineError("fresh report source commit differs")
    if report.get("schema_version") != 12:
        raise FreshPipelineError("fresh report schema is not 12")
    for key, expected in expected_summary.items():
        if report.get(key) != expected:
            plan_details = ""
            if key == "proof_status":
                unexpected = [
                    (
                        str(plan.get("opcode")),
                        str(plan.get("proof_status")),
                        tuple(str(item) for item in plan.get("diagnostics", [])),
                    )
                    for plan in report.get("plans", [])
                    if isinstance(plan, dict)
                    and plan.get("proof_status") != "proved"
                ]
                if unexpected:
                    plan_details = f"; unexpected plans: {unexpected!r}"
            raise FreshPipelineError(
                f"fresh report {key} differs: expected {expected!r}, "
                f"got {report.get(key)!r}{plan_details}"
            )
    validate_structural_proof_inventory(report)
    validate_compact_long_c_verification_inventory(report)
    return {key: report[key] for key in expected_summary}


def validate_compact_long_c_verification_inventory(
    report: dict[str, Any],
) -> dict[str, object]:
    """Require source-bound integer-helper receipts and narrowed frontier trust."""

    verification = report.get("c_helper_verification")
    if not isinstance(verification, dict):
        raise FreshPipelineError("fresh report lacks compact-long C verification")
    receipts = verification.get("receipts")
    if (
        verification.get("schema_version") != 2
        or verification.get("status") != "passed"
        or verification.get("verified_helper_count") != 3
        or verification.get("requested_helpers")
        != sorted(values[1] for values in _COMPACT_LONG_RULES.values())
        or verification.get("remaining_trusted_boundaries")
        != [COMPACT_LONG_REMAINING_BOUNDARY]
        or not isinstance(receipts, list)
        or len(receipts) != 3
    ):
        raise FreshPipelineError("compact-long C verification is incomplete")

    expected_by_helper = {
        values[1]: (values[0], values[2], values[3])
        for values in _COMPACT_LONG_RULES.values()
    }
    receipts_by_helper: dict[str, dict[str, Any]] = {}
    for receipt in receipts:
        if not isinstance(receipt, dict):
            raise FreshPipelineError("compact-long C receipt is malformed")
        helper = receipt.get("helper")
        expected = expected_by_helper.get(helper)
        identity_payload = dict(receipt)
        receipt_id = identity_payload.pop("receipt_id", None)
        expected_receipt_id = hashlib.sha256(
            json.dumps(
                identity_payload, sort_keys=True, separators=(",", ":")
            ).encode()
        ).hexdigest()
        hash_fields = (
            "source_body_sha256",
            "representation_sha256",
            "pyconfig_sha256",
            "pyport_sha256",
            "rocq_source_sha256",
        )
        if (
            expected is None
            or helper in receipts_by_helper
            or receipt.get("schema_version") != 2
            or receipt.get("operation") != expected[0]
            or receipt.get("rocq_arithmetic_theorem") != expected[1]
            or receipt.get("rocq_no_overflow_theorem") != expected[2]
            or receipt.get("source_file") != "Objects/longobject.c"
            or receipt.get("representation_file")
            != "Include/cpython/longintrepr.h"
            or receipt.get("configuration_file")
            not in {"pyconfig.h", "pyconfig.h.in"}
            or receipt.get("digit_bits") != 30
            or receipt.get("stwodigits_c_type") != "int64_t"
            or receipt.get("c_syntax_check_status") != "passed"
            or not receipt.get("c_syntax_checker")
            or receipt.get("rocq_source")
            != "sequential/cpython_common/CompactLongCArithmetic.v"
            or receipt.get("remaining_trusted_boundary")
            != COMPACT_LONG_REMAINING_BOUNDARY
            or receipt.get("verification_mode")
            != "complete-compact-arithmetic-fragment"
            or receipt.get("verified_domain") != "exact-compact-int"
            or receipt.get("source_dependencies") != []
            or receipt.get("frontier_contracts")
            != ["medium_value", "medium_from_stwodigits"]
            or receipt_id != expected_receipt_id
            or any(
                not isinstance(receipt.get(field), str)
                or re.fullmatch(r"[0-9a-f]{64}", receipt[field]) is None
                for field in hash_fields
            )
        ):
            raise FreshPipelineError(
                f"invalid compact-long C verification receipt: {helper!r}"
            )
        receipts_by_helper[helper] = receipt

    providers = report.get("evidence_providers")
    provider = next(
        (
            item
            for item in providers or []
            if isinstance(item, dict)
            and item.get("provider_id") == "integer-helper-c-verification"
        ),
        None,
    )
    if not isinstance(provider, dict) or provider.get("status") != "passed":
        raise FreshPipelineError(
            "compact-long C verification provider did not pass"
        )
    tcb = report.get("tcb_inventory")
    components = tcb.get("components") if isinstance(tcb, dict) else None
    tcb_component = next(
        (
            item
            for item in components or []
            if isinstance(item, dict)
            and item.get("component_id")
            == "integer-helper-c-translation-validator"
        ),
        None,
    )
    verification_hash = hashlib.sha256(
        json.dumps(
            verification, sort_keys=True, separators=(",", ":")
        ).encode()
    ).hexdigest()
    if (
        not isinstance(tcb_component, dict)
        or tcb_component.get("category") != "source-translation-validator"
        or tcb_component.get("content_sha256") != verification_hash
    ):
        raise FreshPipelineError(
            "compact-long C verifier is missing from the TCB inventory"
        )

    plans = report.get("plans")
    if not isinstance(plans, list):
        raise FreshPipelineError("fresh report lacks compact-long proof plans")
    for plan in plans:
        if not isinstance(plan, dict):
            continue
        for contract in plan.get("contracts", []):
            if (
                isinstance(contract, dict)
                and contract.get("source_contract")
                in {f"trusted:{helper}" for helper in expected_by_helper}
            ):
                raise FreshPipelineError(
                    "legacy monolithic compact-long helper trust remains"
                )
    by_opcode = {
        plan.get("opcode"): plan for plan in plans if isinstance(plan, dict)
    }
    for opcode, (operation, helper, _arithmetic, _overflow) in (
        _COMPACT_LONG_RULES.items()
    ):
        plan = by_opcode.get(opcode)
        contracts = plan.get("contracts") if isinstance(plan, dict) else None
        expected_receipt = receipts_by_helper[helper]
        if not isinstance(contracts, list) or len(contracts) != 1:
            raise FreshPipelineError(f"{opcode}: narrowed contract is missing")
        contract = contracts[0]
        if (
            not isinstance(contract, dict)
            or contract.get("contract_id")
            != f"cpython.integer-helper-source-boundary.{operation}.v1"
            or contract.get("source_contract")
            != COMPACT_LONG_REMAINING_BOUNDARY
            or contract.get("semantic_boundary")
            != "integer-helper-complete-compact-arithmetic-fragment"
            or expected_receipt["receipt_id"]
            not in str(contract.get("provenance", ""))
        ):
            raise FreshPipelineError(
                f"{opcode}: compact-long trust was not narrowed"
            )
    return {
        "verified_helper_count": 3,
        "remaining_trusted_boundaries": [COMPACT_LONG_REMAINING_BOUNDARY],
    }


def validate_structural_proof_inventory(
    report: dict[str, Any],
) -> dict[str, int]:
    """Require every selected proof to use its structural family theorem.

    Baseline guard bugs are allowed only as generated refutations.  In a
    repaired run every plan is positive, so this gate proves that all 91
    selected proofs are backed by structural, parameterized theorems rather
    than the generic obligation-lifting fallback.
    """

    soundness = report.get("template_soundness")
    entries = soundness.get("entries") if isinstance(soundness, dict) else None
    plans = report.get("plans")
    if not isinstance(entries, list) or not isinstance(plans, list):
        raise FreshPipelineError(
            "fresh report lacks structural proof inventory"
        )
    if len(plans) != report.get("total"):
        raise FreshPipelineError("fresh report plan denominator differs")
    by_template = {
        entry.get("template_id"): entry
        for entry in entries
        if isinstance(entry, dict) and isinstance(entry.get("template_id"), str)
    }
    counts = {"structural-parameterized": 0, "generated-refutation": 0}
    for plan in plans:
        if not isinstance(plan, dict):
            raise FreshPipelineError("fresh report contains malformed proof plan")
        template_id = plan.get("template_id")
        entry = by_template.get(template_id)
        if entry is None:
            raise FreshPipelineError(
                f"{plan.get('opcode')}: missing template soundness entry"
            )
        expected_kind = (
            "generated-refutation"
            if plan.get("claim_kind") == "refinement-refutation"
            else "structural-parameterized"
        )
        if entry.get("validation_status") != "valid":
            raise FreshPipelineError(
                f"{plan.get('opcode')}: template soundness is not valid"
            )
        if entry.get("soundness_kind") != expected_kind:
            raise FreshPipelineError(
                f"{plan.get('opcode')}: expected {expected_kind}, got "
                f"{entry.get('soundness_kind')!r}"
            )
        counts[expected_kind] += 1
    return counts


def validate_repaired_guard_audit(
    report: dict[str, Any],
) -> dict[str, object]:
    """Require exhaustive kernel conclusions for the repaired guard inventory."""

    if report.get("kernel_check_requested") is not True:
        raise FreshPipelineError("repaired guard audit was not kernel-checked")
    if report.get("original_guard_status") != {
        "guard-sufficient": 89,
        "guard-unavailable": 2,
    }:
        raise FreshPipelineError(
            "repaired original guard status differs: "
            f"{report.get('original_guard_status')!r}"
        )
    if report.get("mutation_count") != REPAIRED_GUARD_MUTATION_COUNT:
        raise FreshPipelineError(
            "repaired guard mutation denominator differs: "
            f"{report.get('mutation_count')!r}"
        )
    statuses = report.get("mutation_status")
    if not isinstance(statuses, dict):
        raise FreshPipelineError("repaired guard mutation status is malformed")
    nonconclusive = set(statuses) - {
        "guard-necessary",
        "safe-relaxation",
        "guard-equivalent",
    }
    if nonconclusive:
        raise FreshPipelineError(
            "repaired guard audit has nonconclusive mutations: "
            + ", ".join(sorted(nonconclusive))
        )
    if sum(statuses.values()) != REPAIRED_GUARD_MUTATION_COUNT:
        raise FreshPipelineError("repaired guard conclusion count differs")
    if report.get("open_obligation_reasons") != {}:
        raise FreshPipelineError(
            "repaired guard audit has open obligations: "
            f"{report.get('open_obligation_reasons')!r}"
        )
    if report.get("guard_strengthening_candidate_count") != 0:
        raise FreshPipelineError(
            "repaired source still requires guard strengthening"
        )
    if report.get("guard_repair_mutation_count") != 0:
        raise FreshPipelineError(
            "repaired source still carries hypothetical guard repairs"
        )
    profile_count = sum(
        1
        for mutation in report.get("mutations", [])
        if mutation.get("profile_conditional") is True
    )
    if profile_count != REPAIRED_PROFILE_CONDITIONAL_COUNT:
        raise FreshPipelineError(
            "repaired profile-conditional guard count differs: "
            f"{profile_count!r}"
        )
    return {
        "mutation_count": report["mutation_count"],
        "mutation_status": statuses,
        "open_obligation_reasons": report["open_obligation_reasons"],
        "profile_conditional_count": profile_count,
    }


def _tracked_state(project_root: Path) -> str:
    result = subprocess.run(
        ["git", "status", "--porcelain", "--untracked-files=all"],
        cwd=project_root,
        check=True,
        capture_output=True,
        text=True,
    )
    return result.stdout


def _generated_files(project_root: Path) -> set[Path]:
    sequential = project_root / "sequential"
    files = {
        path.resolve()
        for path in sequential.rglob("*")
        if path.is_file() or path.is_symlink()
    }
    files.update(
        path.resolve()
        for name in _ROCQ_BUILD_METADATA
        if (path := project_root / name).is_file() or path.is_symlink()
    )
    return files


def _snapshot_generated_files(
    project_root: Path,
) -> dict[Path, tuple[str, bytes | str, int]]:
    """Capture generated files so a fresh check can be observationally pure."""

    snapshot: dict[Path, tuple[str, bytes | str, int]] = {}
    for path in _generated_files(project_root):
        if path.is_symlink():
            snapshot[path] = ("symlink", str(path.readlink()), 0)
        else:
            snapshot[path] = (
                "file",
                path.read_bytes(),
                stat.S_IMODE(path.stat().st_mode),
            )
    return snapshot


def _clear_content_addressed_artifacts(project_root: Path) -> None:
    """Remove prior proof caches so the run cannot reuse stale assumptions."""

    for path in sorted(_generated_files(project_root), reverse=True):
        if _CONTENT_ADDRESSED_ARTIFACT.fullmatch(path.name):
            path.unlink()


def _restore_generated_files(
    project_root: Path,
    before: dict[Path, tuple[str, bytes | str, int]],
) -> None:
    """Restore pre-existing files and remove caches created by this run."""

    build_metadata = {
        (project_root / name).resolve() for name in _ROCQ_BUILD_METADATA
    }
    for path in sorted(_generated_files(project_root) - before.keys(), reverse=True):
        if (
            _CONTENT_ADDRESSED_ARTIFACT.fullmatch(path.name)
            or path in build_metadata
        ):
            path.unlink()
    for path, (kind, contents, mode) in before.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        if kind == "symlink":
            target = str(contents)
            if not path.is_symlink() or str(path.readlink()) != target:
                if path.exists() or path.is_symlink():
                    path.unlink()
                path.symlink_to(target)
            continue
        data = bytes(contents)
        if path.is_symlink():
            path.unlink()
        if not path.exists() or path.read_bytes() != data:
            path.write_bytes(data)
        path.chmod(mode)


def run_fresh_pipeline(
    *,
    project_root: Path,
    cpython_root: Path,
    expected_version: str,
    expected_commit: str,
    expected_summary: dict[str, object] = EXPECTED_SUMMARY,
    require_repaired_guard_audit: bool = False,
) -> dict[str, object]:
    project_root = project_root.resolve()
    cpython_root = cpython_root.resolve()
    before = _tracked_state(project_root)
    generated_before = _snapshot_generated_files(project_root)
    try:
        _clear_content_addressed_artifacts(project_root)
        with tempfile.TemporaryDirectory(
            prefix="cpython-fresh-proof-"
        ) as temporary:
            output = Path(temporary)
            report_path = output / "coverage.json"
            command = [
                sys.executable,
                "-m",
                "tools.cpython_specialize.templates.cli",
                "--cpython-root",
                str(cpython_root),
                "--all-supported",
                "--proof-plan-out",
                str(output / "plans.json"),
                "--report-out",
                str(report_path),
                "--run-manifest-out",
                str(output / "manifest.json"),
                "--tcb-inventory-out",
                str(output / "tcb.json"),
                "--rocq-root",
                str(project_root),
                "--preserve-canonical-auxiliaries",
                "--kernel-check",
            ]
            subprocess.run(command, cwd=project_root, check=True)
            report = json.loads(report_path.read_text())
            summary = validate_fresh_report(
                report,
                expected_version=expected_version,
                expected_commit=expected_commit,
                expected_summary=expected_summary,
            )
            if require_repaired_guard_audit:
                guard_report = build_guard_analysis_report(
                    report_path,
                    project_root=project_root,
                    artifact_root=output,
                    kernel_check=True,
                )
                guard_errors = validate_guard_analysis_report(
                    guard_report,
                    project_root=project_root,
                    artifact_root=output,
                )
                if guard_errors:
                    raise FreshPipelineError(
                        "fresh repaired guard audit is invalid: "
                        + "; ".join(guard_errors)
                    )
                validate_repaired_guard_audit(guard_report)
    finally:
        _restore_generated_files(project_root, generated_before)
    after = _tracked_state(project_root)
    if after != before:
        raise FreshPipelineError(
            "fresh generation changed the repository; canonical artifacts are stale"
        )
    return summary


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser()
    parser.add_argument("--project-root", type=Path, required=True)
    parser.add_argument("--cpython-root", type=Path, required=True)
    parser.add_argument("--expected-version", required=True)
    parser.add_argument("--expected-commit", required=True)
    parser.add_argument(
        "--expect-repaired-guards",
        action="store_true",
        help="require all 91 repaired specializations to be kernel-proved",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        summary = run_fresh_pipeline(
            project_root=args.project_root,
            cpython_root=args.cpython_root,
            expected_version=args.expected_version,
            expected_commit=args.expected_commit,
            expected_summary=(
                REPAIRED_EXPECTED_SUMMARY
                if args.expect_repaired_guards
                else EXPECTED_SUMMARY
            ),
            require_repaired_guard_audit=args.expect_repaired_guards,
        )
    except (
        FreshPipelineError,
        OSError,
        ValueError,
        json.JSONDecodeError,
        subprocess.CalledProcessError,
    ) as error:
        print(f"fresh specialization pipeline failed: {error}")
        return 1
    print("fresh specialization pipeline verified: " + json.dumps(summary, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
