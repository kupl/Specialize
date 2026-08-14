"""Fail-closed policy and outcome reconstruction for frozen transfer runs."""

from __future__ import annotations

from dataclasses import replace
from enum import Enum
from collections.abc import Mapping, Sequence
from pathlib import Path

from .contract_identity import semantic_contract_schema_id
from .manifest import (
    _contract_registry_hash,
    _implementation_hash,
    _template_registry_hash,
    semantic_backend_hash,
)
from .schema import ProofPlan, ProofStatus, TrustStatus


FROZEN_POLICY_SCHEMA_VERSION = 1
FROZEN_CLASSIFIER_ID = "fail-closed-four-way.v1"
FROZEN_REJECTION_PREFIX = "frozen-policy-rejected: "


class FrozenResult(str, Enum):
    PROVED = "proved"
    REFUTED = "refuted"
    REJECTED = "rejected"
    OPEN = "open"


class FrozenPolicyError(RuntimeError):
    pass


def current_policy_hashes(project_root: Path) -> dict[str, str]:
    return {
        "proof_implementation_sha256": _implementation_hash(project_root),
        "template_registry_sha256": _template_registry_hash(),
        "contract_registry_sha256": _contract_registry_hash(project_root),
        "semantic_backend_sha256": semantic_backend_hash(project_root),
    }


def source_rule_identity(plan: Mapping[str, object]) -> str | None:
    for binding_key in ("positive_proof_binding", "failure_witness_binding"):
        binding = plan.get(binding_key)
        if isinstance(binding, Mapping):
            identity = binding.get("source_rule_sha256")
            if isinstance(identity, str) and identity:
                return identity
    # Older failure bindings do not carry source_rule_sha256.  Their concrete
    # source identity remains auditable and rejects exact snapshot reuse.
    source_file = plan.get("source_file")
    source_line = plan.get("source_line")
    fingerprint = plan.get("nsir_fingerprint")
    if isinstance(source_file, str) and source_file and fingerprint:
        from .manifest import canonical_json, sha256_text

        return sha256_text(
            canonical_json(
                {
                    "source_file": source_file,
                    "source_line": source_line,
                    "nsir_fingerprint": fingerprint,
                }
            )
        )
    return None


def frozen_policy_errors(
    policy: Mapping[str, object], *, project_root: Path
) -> tuple[str, ...]:
    errors: list[str] = []
    if policy.get("frozen_policy_schema_version") != FROZEN_POLICY_SCHEMA_VERSION:
        errors.append("unsupported frozen policy schema")
    if policy.get("result_classifier_id") != FROZEN_CLASSIFIER_ID:
        errors.append("frozen result classifier is not recognized")
    for key, value in current_policy_hashes(project_root).items():
        if policy.get(key) != value:
            errors.append(f"frozen policy {key} differs from current state")
    if policy.get("opcode_specific_fallback_policy") != "forbidden":
        errors.append("frozen policy does not forbid opcode-specific fallback")
    for key in (
        "template_ids",
        "semantic_contract_schema_ids",
        "proof_backend_ids",
        "development_source_rule_ids",
    ):
        value = policy.get(key)
        if not isinstance(value, list) or any(not isinstance(item, str) for item in value):
            errors.append(f"frozen policy {key} is not a string list")
    return tuple(errors)


def target_identity_errors(
    policy: Mapping[str, object],
    *,
    source_version: str,
    source_commit: str,
) -> tuple[str, ...]:
    errors: list[str] = []
    if not source_commit:
        errors.append("held-out target source commit is unavailable")
    if source_commit == policy.get("development_source_commit"):
        errors.append("held-out target commit equals the development commit")
    if (
        source_version == policy.get("development_source_version")
        and source_commit == policy.get("development_source_commit")
    ):
        errors.append("held-out target source identity overlaps development")
    return tuple(errors)


def provisional_policy_errors(
    plan: ProofPlan, policy: Mapping[str, object]
) -> tuple[str, ...]:
    errors: list[str] = []
    template_ids = set(map(str, policy.get("template_ids", ())))
    contract_schemas = set(map(str, policy.get("semantic_contract_schema_ids", ())))
    backend_ids = set(map(str, policy.get("proof_backend_ids", ())))
    if plan.template_id is not None and plan.template_id not in template_ids:
        errors.append(f"template is not frozen: {plan.template_id}")
    if plan.rocq_backend is not None and plan.rocq_backend not in backend_ids:
        errors.append(f"proof backend is not frozen: {plan.rocq_backend}")
    for contract in plan.contracts:
        schema_id = semantic_contract_schema_id(contract)
        if schema_id not in contract_schemas:
            errors.append(f"semantic contract schema is not frozen: {schema_id}")
    return tuple(errors)


def reject_provisional_plan(plan: ProofPlan, reasons: Sequence[str]) -> ProofPlan:
    """Stop before Rocq generation while retaining a valid open ProofPlan."""

    if not reasons:
        return plan
    return replace(
        plan,
        proof_status=ProofStatus.OPEN,
        trust_status=TrustStatus.CONTRACT_REQUIRED,
        contracts=(),
        diagnostics=plan.diagnostics
        + tuple(FROZEN_REJECTION_PREFIX + reason for reason in reasons),
        generated_rocq=None,
        generated_rocq_sha256=None,
        kernel_artifact=None,
        artifact_identity=None,
        shadow_status="not-run",
    )


def classify_plan(plan: Mapping[str, object]) -> FrozenResult:
    extraction = plan.get("extraction_status")
    match = plan.get("match_status")
    proof = plan.get("proof_status")
    kernel = plan.get("kernel_check_status")
    claim = plan.get("claim_kind")
    diagnostics = plan.get("diagnostics", ())
    if (
        extraction == "ok"
        and match == "unique"
        and proof == "proved"
        and kernel == "passed"
        and claim == "refinement"
        and plan.get("positive_binding_validation_status") == "passed"
        and plan.get("kernel_binding_validation_status") == "passed"
    ):
        return FrozenResult.PROVED
    if (
        extraction == "ok"
        and match == "unique"
        and proof == "verification-failure-region"
        and kernel == "passed"
        and claim == "refinement-refutation"
        and plan.get("failure_binding_validation_status") == "passed"
        and plan.get("kernel_binding_validation_status") == "passed"
        and isinstance(plan.get("negative_witness"), str)
        and bool(plan.get("negative_witness"))
    ):
        return FrozenResult.REFUTED
    if (
        extraction == "ok"
        and match == "unique"
        and proof == "open-obligation"
        and not any(
            isinstance(item, str) and item.startswith(FROZEN_REJECTION_PREFIX)
            for item in diagnostics
        )
    ):
        return FrozenResult.OPEN
    return FrozenResult.REJECTED


def classify_report(
    report: Mapping[str, object], policy: Mapping[str, object]
) -> dict[str, object]:
    plans = report.get("plans")
    if not isinstance(plans, list):
        raise FrozenPolicyError("held-out report lacks plans")
    development_ids = set(map(str, policy.get("development_source_rule_ids", ())))
    entries: list[dict[str, object]] = []
    counts = Counter({result.value: 0 for result in FrozenResult})
    for raw in plans:
        if not isinstance(raw, Mapping):
            raise FrozenPolicyError("held-out report plan is not an object")
        result = classify_plan(raw)
        identity = source_rule_identity(raw)
        overlap = identity is not None and identity in development_ids
        if overlap:
            result = FrozenResult.REJECTED
        counts[result.value] += 1
        entries.append(
            {
                "opcode": raw.get("opcode"),
                "source_rule_identity": identity,
                "development_identity_overlap": overlap,
                "result": result.value,
            }
        )
    return {
        "classifier_id": FROZEN_CLASSIFIER_ID,
        "counts": dict(sorted(counts.items())),
        "entries": entries,
    }


def frozen_classification_errors(
    recorded: Mapping[str, object],
    *,
    report: Mapping[str, object],
    policy: Mapping[str, object],
) -> tuple[str, ...]:
    try:
        expected = classify_report(report, policy)
    except FrozenPolicyError as error:
        return (str(error),)
    if dict(recorded) != expected:
        return ("frozen four-way classification differs from recomputation",)
    return ()


# Imported late above only for the older-binding fallback; kept at module scope
# for type checkers and to make the dependency explicit.
from collections import Counter

