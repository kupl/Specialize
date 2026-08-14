"""Kernel-backed source transition for a repaired CALL_KW bound method."""

from __future__ import annotations

import hashlib
from pathlib import Path
import subprocess
import tempfile

from ..call_kw_capability_construction import (
    build_bound_method_call_kw_construction_report,
)
from ..call_kw_capability_construction_rocq_codegen import (
    generate_bound_method_call_kw_construction_rocq,
)
from ..extractor import (
    analyze_cpython,
    analyze_cpython_source_file,
    extract_from_session,
)
from ..rocq_codegen import generate_template_rocq
from . import build_proof_plan
from .artifacts import artifact_for_plan
from .evidence import call_extended_construction_evidence
from .manifest import canonical_json, sha256_text
from .parameterized_artifacts import route_rule_artifact
from .schema import MatchStatus, ProofClaimKind, ProofStatus, TrustStatus
from .source_mutation_evaluation import (
    _CALL_KW_BOUND_RECURSION_REPAIR,
    _mutate,
)


CALL_KW_GUARD_TRANSITION_SCHEMA_VERSION = 1


class CallKwGuardTransitionEvaluationError(RuntimeError):
    pass


_REPAIR = _CALL_KW_BOUND_RECURSION_REPAIR


def _identity(report: dict[str, object]) -> str:
    payload = dict(report)
    payload.pop("evaluation_id", None)
    return sha256_text(canonical_json(payload))


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _is_sha256(value: object) -> bool:
    return (
        isinstance(value, str)
        and len(value) == 64
        and all(character in "0123456789abcdef" for character in value)
    )


def _coqc_arguments(project_root: Path, overlay: Path) -> list[str]:
    local = project_root / "_opam" / "bin" / "coqc"
    checker = local if local.is_file() else Path("coqc")
    return [
        str(checker),
        "-q",
        "-require-import",
        "ExtLib.Structures.Monad",
        "-Q",
        "CRIS/itreeS",
        "ITreeS",
        "-Q",
        "CRIS/theories",
        "CRIS",
        "-Q",
        "CRIS/library",
        "CRIS",
        "-Q",
        "CRIS/extract",
        "CRIS",
        "-Q",
        "sequential/cpython_common",
        "CRIS.cpython_common",
        "-Q",
        "sequential/cpython_call",
        "CRIS.cpython_call",
        "-Q",
        str(overlay / "sequential" / "cpython_call"),
        "CRIS.cpython_call",
    ]


def _compile_outputs(
    project_root: Path,
    overlay: Path,
    outputs: tuple[tuple[str, str], ...],
) -> tuple[dict[str, str], ...]:
    for relative, source in outputs:
        target = overlay / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(source)

    def priority(item: tuple[str, str]) -> tuple[int, str]:
        path = item[0]
        if "ConstructionExtracted" in path:
            return (0, path)
        if "/generated/" in path:
            return (1, path)
        return (2, path)

    arguments = _coqc_arguments(project_root, overlay)
    compiled: list[dict[str, str]] = []
    for relative, _ in sorted(outputs, key=priority):
        source_path = overlay / relative
        subprocess.run(
            [*arguments, str(source_path)],
            cwd=project_root,
            check=True,
            capture_output=True,
            text=True,
        )
        artifact = source_path.with_suffix(".vo")
        if not artifact.is_file():
            raise CallKwGuardTransitionEvaluationError(
                f"Rocq did not produce {artifact}"
            )
        compiled.append(
            {
                "source": relative,
                "source_sha256": _sha256_file(source_path),
                "kernel_artifact": str(Path(relative).with_suffix(".vo")),
            }
        )
    return tuple(compiled)


def build_call_kw_guard_transition_evaluation(
    cpython_root: Path,
    *,
    project_root: Path | None = None,
) -> dict[str, object]:
    cpython_root = cpython_root.resolve()
    project_root = (
        Path(__file__).resolve().parents[3]
        if project_root is None
        else project_root.resolve()
    )
    original_session = analyze_cpython(cpython_root)
    original_rule = extract_from_session(
        original_session, "CALL_KW_BOUND_METHOD"
    )
    original_report = build_bound_method_call_kw_construction_report(
        cpython_root
    )
    original_evidence = call_extended_construction_evidence(
        original_rule, call_kw_report=original_report
    )
    original_plan = build_proof_plan(
        original_rule, construction_evidence=original_evidence
    )
    if (
        original_plan.template_id
        != "call.frame-entry-missing-recursion-guard.v1"
        or original_plan.claim_kind is not ProofClaimKind.REFINEMENT_REFUTATION
    ):
        raise CallKwGuardTransitionEvaluationError(
            "unmodified CALL_KW bound-method classification changed"
        )

    source = (cpython_root / "Python" / "bytecodes.c").read_text()
    changed, replacements = _mutate(source, _REPAIR)
    with tempfile.TemporaryDirectory(
        prefix="cpython-call-kw-guard-transition-"
    ) as temporary:
        temporary_root = Path(temporary)
        bytecodes = temporary_root / "Python" / "bytecodes.c"
        bytecodes.parent.mkdir(parents=True)
        bytecodes.write_text(changed)
        session = analyze_cpython_source_file(cpython_root, bytecodes)
        rule = extract_from_session(session, "CALL_KW_BOUND_METHOD")
        construction_report = (
            build_bound_method_call_kw_construction_report(
                cpython_root, bytecodes_source=bytecodes
            )
        )
        construction_evidence = call_extended_construction_evidence(
            rule, call_kw_report=construction_report
        )
        plan = build_proof_plan(
            rule, construction_evidence=construction_evidence
        )
        if (
            plan.match_status is not MatchStatus.UNIQUE
            or plan.proof_status is not ProofStatus.OPEN
            or plan.trust_status is not TrustStatus.CONTRACTS_USED
            or plan.claim_kind is not ProofClaimKind.REFINEMENT
            or plan.template_id != "call.keyword-python-frame-entry.v1"
            or construction_evidence.variant_id != "keyword-bound-python"
        ):
            raise CallKwGuardTransitionEvaluationError(
                "guard repair was not admitted by the positive template"
            )
        canonical = artifact_for_plan(plan)
        if canonical is None:
            raise CallKwGuardTransitionEvaluationError(
                "guard repair lacks kernel artifact routing"
            )
        generated = generate_template_rocq(
            rule,
            "call-keyword-python-frame",
            proof_goal=plan.goal_directed_proof,
        )
        construction_source = (
            generate_bound_method_call_kw_construction_rocq(
                construction_report
            )
        )
        construction_path = (
            "sequential/cpython_call/generated/"
            "CallKwBoundMethodConstructionExtracted.v"
        )
        routed = route_rule_artifact(
            plan=plan,
            canonical=canonical,
            generated_source=generated,
            project_root=project_root,
            artifact_owners={},
            owner=rule.name,
            auxiliary_sources={construction_path: construction_source},
        )
        subprocess.run(
            [
                "make",
                "-f",
                "Makefile.coq",
                "sequential/cpython_call/CallKw.vo",
            ],
            cwd=project_root,
            check=True,
            capture_output=True,
            text=True,
        )
        compiled = _compile_outputs(
            project_root, temporary_root / "overlay", routed.outputs
        )

    checker = _coqc_arguments(project_root, Path("overlay"))[0]
    checker_version = subprocess.run(
        [checker, "--version"],
        cwd=project_root,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.splitlines()[0]
    report: dict[str, object] = {
        "schema_version": CALL_KW_GUARD_TRANSITION_SCHEMA_VERSION,
        "evaluation_id": "",
        "source_version": original_session.cpython_version,
        "source_commit": original_session.commit,
        "mutation_id": _REPAIR.mutation_id,
        "replacement_count": replacements,
        "mutated_source_sha256": hashlib.sha256(changed.encode()).hexdigest(),
        "before": {
            "construction_variant": original_evidence.variant_id,
            "template_id": original_plan.template_id,
            "claim_kind": str(original_plan.claim_kind),
        },
        "after": {
            "construction_variant": construction_evidence.variant_id,
            "template_id": plan.template_id,
            "claim_kind": str(plan.claim_kind),
            "artifact_identity": routed.identity,
            "generated_rocq": routed.target.generated_rocq,
            "kernel_artifact": routed.target.kernel_artifact,
        },
        "kernel_check_status": "passed",
        "kernel_checker": checker_version,
        "compiled_modules": list(compiled),
    }
    validate_call_kw_guard_transition_evaluation(report)
    report["evaluation_id"] = _identity(report)
    return report


def validate_call_kw_guard_transition_evaluation(
    report: dict[str, object],
) -> None:
    if report.get("schema_version") != CALL_KW_GUARD_TRANSITION_SCHEMA_VERSION:
        raise CallKwGuardTransitionEvaluationError(
            "unsupported CALL_KW guard-transition schema"
        )
    if (
        report.get("mutation_id") != _REPAIR.mutation_id
        or report.get("replacement_count") != 1
        or report.get("kernel_check_status") != "passed"
    ):
        raise CallKwGuardTransitionEvaluationError(
            "CALL_KW guard transition did not pass"
        )
    if (
        not isinstance(report.get("source_version"), str)
        or not report.get("source_version")
        or not isinstance(report.get("source_commit"), str)
        or not report.get("source_commit")
        or not _is_sha256(report.get("mutated_source_sha256"))
        or not isinstance(report.get("kernel_checker"), str)
        or not report.get("kernel_checker")
    ):
        raise CallKwGuardTransitionEvaluationError(
            "CALL_KW transition provenance is malformed"
        )
    before = report.get("before")
    after = report.get("after")
    if not isinstance(before, dict) or not isinstance(after, dict):
        raise CallKwGuardTransitionEvaluationError(
            "CALL_KW transition endpoints are missing"
        )
    if (
        before.get("construction_variant")
        != "keyword-bound-missing-recursion"
        or before.get("template_id")
        != "call.frame-entry-missing-recursion-guard.v1"
        or before.get("claim_kind") != "refinement-refutation"
    ):
        raise CallKwGuardTransitionEvaluationError(
            "CALL_KW negative endpoint changed"
        )
    if (
        after.get("construction_variant") != "keyword-bound-python"
        or after.get("template_id")
        != "call.keyword-python-frame-entry.v1"
        or after.get("claim_kind") != "refinement"
        or not str(after.get("artifact_identity", "")).startswith(
            "artifact-v1-"
        )
    ):
        raise CallKwGuardTransitionEvaluationError(
            "CALL_KW positive endpoint changed"
        )
    compiled = report.get("compiled_modules")
    if not isinstance(compiled, list) or len(compiled) != 3:
        raise CallKwGuardTransitionEvaluationError(
            "CALL_KW kernel dependency slice is incomplete"
        )
    artifact_identity = after["artifact_identity"]
    artifact_suffix = artifact_identity.removeprefix("artifact-v1-")
    expected_sources = {
        (
            "sequential/cpython_call/generated/"
            f"CallKwBoundMethodConstructionExtracted__artifact_{artifact_suffix}.v"
        ),
        (
            "sequential/cpython_call/generated/"
            f"CallKwBoundMethodExtracted__artifact_{artifact_suffix}.v"
        ),
        (
            "sequential/cpython_call/"
            f"CallKwRuleCRISProof__artifact_{artifact_suffix}.v"
        ),
    }
    if any(
        not isinstance(item, dict)
        or set(item) != {"source", "source_sha256", "kernel_artifact"}
        or not isinstance(item.get("source"), str)
        or not isinstance(item.get("kernel_artifact"), str)
        or not _is_sha256(item.get("source_sha256"))
        or item["kernel_artifact"] != str(Path(item["source"]).with_suffix(".vo"))
        for item in compiled
    ):
        raise CallKwGuardTransitionEvaluationError(
            "CALL_KW compiled module binding is malformed"
        )
    paths = {item["source"] for item in compiled}
    if paths != expected_sources:
        raise CallKwGuardTransitionEvaluationError(
            "CALL_KW compiled module roles changed"
        )
    adapter_source = next(
        path
        for path in expected_sources
        if "/generated/CallKwBoundMethodExtracted__" in path
    )
    certificate_source = next(
        path
        for path in expected_sources
        if "/CallKwRuleCRISProof__" in path
    )
    if (
        after.get("generated_rocq") != adapter_source
        or after.get("kernel_artifact")
        != str(Path(certificate_source).with_suffix(".vo"))
    ):
        raise CallKwGuardTransitionEvaluationError(
            "CALL_KW positive endpoint is not bound to the compiled slice"
        )
    evaluation_id = report.get("evaluation_id")
    if evaluation_id and evaluation_id != _identity(report):
        raise CallKwGuardTransitionEvaluationError(
            "CALL_KW guard-transition identity mismatch"
        )
