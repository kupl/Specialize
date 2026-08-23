"""Frozen-registry and held-out evaluation records for the template prover."""

from __future__ import annotations

from collections import Counter
from pathlib import Path
from typing import Mapping, Sequence

from .manifest import (
    OBSERVATION_BOUNDARY_ID,
    PROOF_PROFILE_ID,
    _contract_registry_hash,
    _implementation_hash,
    _template_registry_hash,
    canonical_json,
    semantic_backend_hash,
    sha256_file,
    sha256_text,
)
from .contract_identity import semantic_contract_schema_id
from .frozen_mode import (
    FROZEN_CLASSIFIER_ID,
    FROZEN_POLICY_SCHEMA_VERSION,
    classify_report,
    frozen_classification_errors,
    source_rule_identity,
    target_identity_errors,
)
from .registry import registered_extraction_adapters


REGISTRY_FREEZE_SCHEMA_VERSION = 3
HELD_OUT_EVALUATION_SCHEMA_VERSION = 3
RUN_FAILURE_EVALUATION_SCHEMA_VERSION = 1
PARENT_OUTCOME_COMPARISON_SCHEMA_VERSION = 1

_OUTCOME_AXES = (
    "extraction_status",
    "match_status",
    "proof_status",
    "trust_status",
    "kernel_check_status",
)


class EvaluationError(RuntimeError):
    pass


def _object(value: object, label: str) -> dict[str, object]:
    if not isinstance(value, dict):
        raise EvaluationError(f"{label} must be a JSON object")
    return value


def _sequence(value: object, label: str) -> list[object]:
    if not isinstance(value, list):
        raise EvaluationError(f"{label} must be a JSON array")
    return value


def _manifest(report: Mapping[str, object]) -> dict[str, object]:
    return _object(report.get("run_manifest"), "run_manifest")


def _discovery(report: Mapping[str, object]) -> dict[str, object]:
    return _object(report.get("discovery"), "discovery")


def _plans(report: Mapping[str, object]) -> list[dict[str, object]]:
    return [
        _object(value, f"plans[{index}]")
        for index, value in enumerate(_sequence(report.get("plans"), "plans"))
    ]


def _plans_by_opcode(
    report: Mapping[str, object], label: str
) -> dict[str, dict[str, object]]:
    indexed: dict[str, dict[str, object]] = {}
    for plan in _plans(report):
        opcode = plan.get("opcode")
        if not isinstance(opcode, str) or not opcode:
            raise EvaluationError(f"{label} plan lacks opcode")
        if opcode in indexed:
            raise EvaluationError(f"{label} contains duplicate opcode: {opcode}")
        indexed[opcode] = plan
    return indexed


def _contract_ids(report: Mapping[str, object]) -> tuple[str, ...]:
    identifiers: set[str] = set()
    for plan in _plans(report):
        for contract in _sequence(plan.get("contracts"), "plan contracts"):
            record = _object(contract, "contract")
            identifier = record.get("contract_id")
            if not isinstance(identifier, str):
                raise EvaluationError("contract lacks contract_id")
            identifiers.add(identifier)
    return tuple(sorted(identifiers))


def _contract_schema_ids(report: Mapping[str, object]) -> tuple[str, ...]:
    identifiers: set[str] = set()
    for plan in _plans(report):
        for contract in _sequence(plan.get("contracts"), "plan contracts"):
            identifiers.add(semantic_contract_schema_id(_object(contract, "contract")))
    return tuple(sorted(identifiers))


def _source_rule_ids(report: Mapping[str, object]) -> tuple[str, ...]:
    identifiers: set[str] = set()
    for plan in _plans(report):
        identity = source_rule_identity(plan)
        if identity is not None:
            identifiers.add(identity)
    return tuple(sorted(identifiers))


def _proof_backend_ids() -> tuple[str, ...]:
    return tuple(
        sorted({template.proof_backend for template in registered_extraction_adapters()})
    )


def _expected_identity(record: Mapping[str, object], id_key: str) -> str:
    payload = dict(record)
    payload.pop(id_key, None)
    return sha256_text(canonical_json(payload))


def build_registry_freeze(
    *,
    development_report: Mapping[str, object],
    development_report_path: Path,
    project_root: Path,
) -> dict[str, object]:
    manifest = _manifest(development_report)
    discovery = _discovery(development_report)
    if discovery.get("source_complete") is not True:
        raise EvaluationError("development report is not source-complete")
    if manifest.get("selection_mode") != "all-discovered":
        raise EvaluationError("development report is not an all-discovered run")
    template_ids = tuple(
        sorted(template.template_id for template in registered_extraction_adapters())
    )
    freeze: dict[str, object] = {
        "schema_version": REGISTRY_FREEZE_SCHEMA_VERSION,
        "frozen_policy_schema_version": FROZEN_POLICY_SCHEMA_VERSION,
        "result_classifier_id": FROZEN_CLASSIFIER_ID,
        "opcode_specific_fallback_policy": "forbidden",
        "freeze_id": "",
        "development_report": development_report_path.name,
        "development_report_sha256": sha256_file(development_report_path),
        "development_run_id": manifest.get("run_id"),
        "development_source_version": manifest.get("source_version"),
        "development_source_commit": manifest.get("source_commit"),
        "proof_implementation_sha256": manifest.get(
            "proof_implementation_sha256"
        ),
        "template_registry_sha256": manifest.get("template_registry_sha256"),
        "contract_registry_sha256": manifest.get("contract_registry_sha256"),
        "semantic_backend_sha256": manifest.get("semantic_backend_sha256"),
        "proof_profile_id": manifest.get("proof_profile_id"),
        "proof_profile_sha256": manifest.get("proof_profile_sha256"),
        "observation_boundary_id": manifest.get("observation_boundary_id"),
        "template_count": len(template_ids),
        "template_ids": list(template_ids),
        "proof_backend_count": len(_proof_backend_ids()),
        "proof_backend_ids": list(_proof_backend_ids()),
        "selected_contract_count": len(_contract_ids(development_report)),
        "selected_contract_ids": list(_contract_ids(development_report)),
        "semantic_contract_schema_count": len(_contract_schema_ids(development_report)),
        "semantic_contract_schema_ids": list(_contract_schema_ids(development_report)),
        "development_source_rule_count": len(_source_rule_ids(development_report)),
        "development_source_rule_ids": list(_source_rule_ids(development_report)),
    }
    freeze["freeze_id"] = _expected_identity(freeze, "freeze_id")
    errors = registry_freeze_errors(
        freeze=freeze,
        development_report=development_report,
        development_report_path=development_report_path,
        project_root=project_root,
    )
    if errors:
        raise EvaluationError("\n".join(errors))
    return freeze


def build_adapted_registry_freeze(
    *,
    development_report: Mapping[str, object],
    development_report_path: Path,
    project_root: Path,
    parent_freeze: Mapping[str, object],
    parent_evaluation: Mapping[str, object],
    adaptation_kind: str,
    adaptation_summary: str,
    changed_files: Sequence[str],
    parent_held_out_report: Mapping[str, object] | None = None,
    parent_held_out_report_path: Path | None = None,
) -> dict[str, object]:
    """Create a new immutable freeze linked to a failed held-out attempt."""

    allowed = {
        "extractor-assisted",
        "infrastructure-assisted",
        "contract-assisted",
        "template-assisted",
    }
    if adaptation_kind not in allowed:
        raise EvaluationError(f"unsupported adaptation kind: {adaptation_kind}")
    if parent_evaluation.get("freeze_id") != parent_freeze.get("freeze_id"):
        raise EvaluationError("parent evaluation and parent freeze do not match")
    if (parent_held_out_report is None) != (parent_held_out_report_path is None):
        raise EvaluationError(
            "parent held-out report and its path must be supplied together"
        )
    freeze = build_registry_freeze(
        development_report=development_report,
        development_report_path=development_report_path,
        project_root=project_root,
    )
    if adaptation_kind in {"extractor-assisted", "infrastructure-assisted"}:
        if (
            freeze.get("template_registry_sha256")
            != parent_freeze.get("template_registry_sha256")
            or freeze.get("contract_registry_sha256")
            != parent_freeze.get("contract_registry_sha256")
        ):
            raise EvaluationError(
                f"{adaptation_kind} adaptation changed template or contract registry"
            )
    freeze.update(
        {
            "schema_version": REGISTRY_FREEZE_SCHEMA_VERSION,
            "adaptation_kind": adaptation_kind,
            "adaptation_summary": adaptation_summary,
            "changed_files": sorted(set(changed_files)),
            "parent_freeze_id": parent_freeze.get("freeze_id"),
            "parent_evaluation_id": parent_evaluation.get("evaluation_id"),
            "original_freeze_id": parent_freeze.get(
                "original_freeze_id", parent_freeze.get("freeze_id")
            ),
            "previous_proof_implementation_sha256": parent_freeze.get(
                "proof_implementation_sha256"
            ),
        }
    )
    if parent_held_out_report is not None and parent_held_out_report_path is not None:
        parent_manifest = _manifest(parent_held_out_report)
        expected_sha256 = parent_evaluation.get("held_out_report_sha256")
        actual_sha256 = sha256_file(parent_held_out_report_path)
        if expected_sha256 != actual_sha256:
            raise EvaluationError(
                "parent held-out report does not match parent evaluation hash"
            )
        if parent_evaluation.get("held_out_run_id") != parent_manifest.get("run_id"):
            raise EvaluationError(
                "parent held-out report does not match parent evaluation run"
            )
        freeze.update(
            {
                "parent_outcome_comparison_required": True,
                "parent_held_out_report": parent_held_out_report_path.name,
                "parent_held_out_report_sha256": actual_sha256,
                "parent_held_out_run_id": parent_manifest.get("run_id"),
                "parent_held_out_source_commit": parent_manifest.get(
                    "source_commit"
                ),
            }
        )
    freeze["freeze_id"] = _expected_identity(freeze, "freeze_id")
    errors = registry_freeze_errors(
        freeze=freeze,
        development_report=development_report,
        development_report_path=development_report_path,
        project_root=project_root,
    )
    if errors:
        raise EvaluationError("\n".join(errors))
    return freeze


def registry_freeze_errors(
    *,
    freeze: Mapping[str, object],
    development_report: Mapping[str, object],
    development_report_path: Path,
    project_root: Path,
) -> tuple[str, ...]:
    errors: list[str] = []
    manifest = _manifest(development_report)
    expected = {
        "schema_version": REGISTRY_FREEZE_SCHEMA_VERSION,
        "frozen_policy_schema_version": FROZEN_POLICY_SCHEMA_VERSION,
        "result_classifier_id": FROZEN_CLASSIFIER_ID,
        "opcode_specific_fallback_policy": "forbidden",
        "proof_implementation_sha256": _implementation_hash(project_root),
        "template_registry_sha256": _template_registry_hash(),
        "contract_registry_sha256": _contract_registry_hash(project_root),
        "semantic_backend_sha256": semantic_backend_hash(project_root),
        "proof_profile_id": PROOF_PROFILE_ID,
        "observation_boundary_id": OBSERVATION_BOUNDARY_ID,
        "development_report_sha256": sha256_file(development_report_path),
        "development_run_id": manifest.get("run_id"),
    }
    if freeze.get("freeze_id") != _expected_identity(freeze, "freeze_id"):
        errors.append("registry freeze id does not match its canonical payload")
    for key, value in expected.items():
        if freeze.get(key) != value:
            errors.append(f"registry freeze {key} differs from current state")
    template_ids = tuple(
        sorted(template.template_id for template in registered_extraction_adapters())
    )
    if freeze.get("template_ids") != list(template_ids):
        errors.append("registry freeze template ids differ from current registry")
    if freeze.get("template_count") != len(template_ids):
        errors.append("registry freeze template count is inconsistent")
    backend_ids = _proof_backend_ids()
    if freeze.get("proof_backend_ids") != list(backend_ids):
        errors.append("registry freeze backend ids differ from current registry")
    if freeze.get("proof_backend_count") != len(backend_ids):
        errors.append("registry freeze backend count is inconsistent")
    contract_ids = _contract_ids(development_report)
    if freeze.get("selected_contract_ids") != list(contract_ids):
        errors.append("registry freeze contract ids differ from development report")
    if freeze.get("selected_contract_count") != len(contract_ids):
        errors.append("registry freeze contract count is inconsistent")
    schema_ids = _contract_schema_ids(development_report)
    if freeze.get("semantic_contract_schema_ids") != list(schema_ids):
        errors.append("registry freeze semantic contract schemas differ from development")
    if freeze.get("semantic_contract_schema_count") != len(schema_ids):
        errors.append("registry freeze semantic contract schema count is inconsistent")
    source_ids = _source_rule_ids(development_report)
    if freeze.get("development_source_rule_ids") != list(source_ids):
        errors.append("registry freeze source rule identities differ from development")
    if freeze.get("development_source_rule_count") != len(source_ids):
        errors.append("registry freeze source rule identity count is inconsistent")
    return tuple(errors)


def _semantic_signature(plan: Mapping[str, object]) -> str:
    positive = plan.get("positive_proof_binding")
    if isinstance(positive, dict):
        semantic = positive.get("nsir_semantic_sha256")
        if isinstance(semantic, str):
            return semantic
    payload = {
        "nsir_fingerprint": plan.get("nsir_fingerprint"),
        "template_bindings": plan.get("template_bindings"),
        "contracts": plan.get("contracts"),
        "claim_kind": plan.get("claim_kind"),
    }
    return sha256_text(canonical_json(payload))


def _status_counts(
    plans: Sequence[Mapping[str, object]], key: str
) -> dict[str, int]:
    counts = Counter(str(plan.get(key)) for plan in plans)
    return dict(sorted(counts.items()))


def _proof_trust_cross_tab(
    plans: Sequence[Mapping[str, object]],
) -> dict[str, dict[str, int]]:
    rows: dict[str, Counter[str]] = {}
    for plan in plans:
        proof = str(plan.get("proof_status"))
        trust = str(plan.get("trust_status"))
        rows.setdefault(proof, Counter())[trust] += 1
    return {
        proof: dict(sorted(counts.items()))
        for proof, counts in sorted(rows.items())
    }


def _outcome(plan: Mapping[str, object]) -> dict[str, object]:
    return {axis: plan.get(axis) for axis in _OUTCOME_AXES}


def _kernel_claim(outcome: Mapping[str, object]) -> str | None:
    if outcome.get("kernel_check_status") != "passed":
        return None
    proof_status = outcome.get("proof_status")
    if proof_status in {"proved", "verification-failure-region"}:
        return str(proof_status)
    return None


def build_parent_outcome_comparison(
    *,
    parent_held_out_report: Mapping[str, object],
    held_out_report: Mapping[str, object],
) -> dict[str, object]:
    """Compare an assisted run with its parent on the identical source rules.

    This is intentionally independent of the development-vs-held-out semantic
    cohort.  It records whether adaptation changed the pipeline outcome for a
    rule even when the normalized CPython semantics are unchanged.
    """

    parent_manifest = _manifest(parent_held_out_report)
    current_manifest = _manifest(held_out_report)
    if parent_manifest.get("source_commit") != current_manifest.get("source_commit"):
        raise EvaluationError(
            "parent outcome comparison requires the same held-out source commit"
        )
    parent = _plans_by_opcode(parent_held_out_report, "parent held-out report")
    current = _plans_by_opcode(held_out_report, "held-out report")
    added = sorted(set(current) - set(parent))
    removed = sorted(set(parent) - set(current))
    if added or removed:
        raise EvaluationError(
            "parent outcome comparison requires identical discovered rule sets"
        )

    transitions: list[dict[str, object]] = []
    recovered_to_proved: list[str] = []
    new_failure_regions: list[str] = []
    kernel_acceptance_losses: list[str] = []
    kernel_claim_kind_changes: list[str] = []
    for opcode in sorted(current):
        before = _outcome(parent[opcode])
        after = _outcome(current[opcode])
        if before == after:
            continue
        before_claim = _kernel_claim(before)
        after_claim = _kernel_claim(after)
        transitions.append(
            {
                "opcode": opcode,
                "before": before,
                "after": after,
                "changed_axes": [
                    axis for axis in _OUTCOME_AXES if before[axis] != after[axis]
                ],
            }
        )
        if before_claim is None and after_claim == "proved":
            recovered_to_proved.append(opcode)
        if before_claim is None and after_claim == "verification-failure-region":
            new_failure_regions.append(opcode)
        if before_claim is not None and after_claim is None:
            kernel_acceptance_losses.append(opcode)
        if (
            before_claim is not None
            and after_claim is not None
            and before_claim != after_claim
        ):
            kernel_claim_kind_changes.append(opcode)

    return {
        "schema_version": PARENT_OUTCOME_COMPARISON_SCHEMA_VERSION,
        "rule_identity_algorithm": "opcode-within-identical-source-commit.v1",
        "parent_held_out_run_id": parent_manifest.get("run_id"),
        "held_out_run_id": current_manifest.get("run_id"),
        "held_out_source_commit": current_manifest.get("source_commit"),
        "compared_rule_count": len(current),
        "unchanged_outcome_count": len(current) - len(transitions),
        "changed_outcome_count": len(transitions),
        "transitions": transitions,
        "recovered_to_proved": recovered_to_proved,
        "new_failure_regions": new_failure_regions,
        "kernel_acceptance_losses": kernel_acceptance_losses,
        "kernel_claim_kind_changes": kernel_claim_kind_changes,
    }


def build_held_out_evaluation(
    *,
    freeze: Mapping[str, object],
    development_report: Mapping[str, object],
    held_out_report: Mapping[str, object],
    held_out_report_path: Path,
    pipeline_exit_code: int,
    parent_held_out_report: Mapping[str, object] | None = None,
    parent_held_out_report_path: Path | None = None,
) -> dict[str, object]:
    baseline_plans = _plans_by_opcode(development_report, "development report")
    heldout_plans = _plans(held_out_report)
    heldout_manifest = _manifest(held_out_report)
    identity_errors = target_identity_errors(
        freeze,
        source_version=str(heldout_manifest.get("source_version", "")),
        source_commit=str(heldout_manifest.get("source_commit", "")),
    )
    if identity_errors:
        raise EvaluationError("held-out target rejected: " + "; ".join(identity_errors))
    frozen_classification = classify_report(held_out_report, freeze)
    heldout_by_name = _plans_by_opcode(held_out_report, "held-out report")
    new_rules: list[str] = []
    changed_rules: list[str] = []
    unchanged_rules: list[str] = []
    for name, plan in sorted(heldout_by_name.items()):
        baseline = baseline_plans.get(name)
        if baseline is None:
            new_rules.append(name)
        elif _semantic_signature(plan) != _semantic_signature(baseline):
            changed_rules.append(name)
        else:
            unchanged_rules.append(name)
    removed_rules = sorted(set(baseline_plans) - set(heldout_by_name))
    eligible = set(new_rules) | set(changed_rules)
    eligible_proved = sorted(
        name
        for name in eligible
        if heldout_by_name[name].get("proof_status") == "proved"
        and heldout_by_name[name].get("kernel_check_status") == "passed"
    )
    eligible_failures = sorted(
        name
        for name in eligible
        if heldout_by_name[name].get("proof_status")
        == "verification-failure-region"
        and heldout_by_name[name].get("kernel_check_status") == "passed"
    )
    discovery = _discovery(held_out_report)
    automatically_triaged = sum(
        plan.get("extraction_status") is not None
        and plan.get("match_status") is not None
        and plan.get("proof_status") is not None
        and plan.get("trust_status") is not None
        for plan in heldout_plans
    )
    denominator = len(eligible)
    adaptation_kind = str(freeze.get("adaptation_kind", "zero-touch"))
    is_zero_touch = adaptation_kind == "zero-touch"
    zero_touch_proved = eligible_proved if is_zero_touch else []
    zero_touch_failures = eligible_failures if is_zero_touch else []
    assisted_proved = [] if is_zero_touch else eligible_proved
    assisted_failures = [] if is_zero_touch else eligible_failures
    metrics = {
        "held_out_discovered": discovery.get("discovered_total"),
        "held_out_reported": len(heldout_plans),
        "discovery_complete": discovery.get("source_complete") is True,
        "new_rule_count": len(new_rules),
        "changed_rule_count": len(changed_rules),
        "unchanged_rule_count": len(unchanged_rules),
        "removed_rule_count": len(removed_rules),
        "eligible_changed_or_new_denominator": denominator,
        "zero_touch_denominator": denominator if is_zero_touch else None,
        "zero_touch_proved_count": len(zero_touch_proved),
        "zero_touch_proof_rate": (
            len(zero_touch_proved) / denominator if denominator and is_zero_touch else None
        ),
        "zero_touch_failure_region_count": len(zero_touch_failures),
        "assisted_proved_count": len(assisted_proved),
        "assisted_proof_rate": (
            (
                len(assisted_proved) / denominator
                if denominator and not is_zero_touch
                else None
            )
        ),
        "assisted_failure_region_count": len(assisted_failures),
        "automatic_triage_count": automatically_triaged,
        "automatic_triage_rate": (
            automatically_triaged / len(heldout_plans) if heldout_plans else None
        ),
        "triage_accuracy": None,
        "triage_oracle_status": "unreviewed",
        "false_acceptance_count": None,
        "false_acceptance_oracle_status": "not-applicable-to-unmutated-source",
        "extraction_status": _status_counts(heldout_plans, "extraction_status"),
        "match_status": _status_counts(heldout_plans, "match_status"),
        "proof_status": _status_counts(heldout_plans, "proof_status"),
        "trust_status": _status_counts(heldout_plans, "trust_status"),
        "frozen_result": frozen_classification["counts"],
        "proof_status_by_trust_status": _proof_trust_cross_tab(heldout_plans),
    }
    evaluation: dict[str, object] = {
        "schema_version": HELD_OUT_EVALUATION_SCHEMA_VERSION,
        "evaluation_id": "",
        "freeze_id": freeze.get("freeze_id"),
        "adaptation_kind": adaptation_kind,
        "parent_evaluation_id": freeze.get("parent_evaluation_id"),
        "original_freeze_id": freeze.get("original_freeze_id", freeze.get("freeze_id")),
        "first_run": is_zero_touch,
        "registry_modified_since_original_freeze": not is_zero_touch,
        "registry_modified_since_freeze": False,
        "pipeline_exit_code": pipeline_exit_code,
        "development_run_id": _manifest(development_report).get("run_id"),
        "held_out_run_id": _manifest(held_out_report).get("run_id"),
        "held_out_source_version": _manifest(held_out_report).get("source_version"),
        "held_out_source_commit": _manifest(held_out_report).get("source_commit"),
        "held_out_report": held_out_report_path.name,
        "held_out_report_sha256": sha256_file(held_out_report_path),
        "frozen_classification": frozen_classification,
        "cohorts": {
            "new": new_rules,
            "changed": changed_rules,
            "unchanged": unchanged_rules,
            "removed": removed_rules,
            "zero_touch_proved": zero_touch_proved,
            "zero_touch_failure_regions": zero_touch_failures,
            "assisted_proved": assisted_proved,
            "assisted_failure_regions": assisted_failures,
        },
        "metrics": metrics,
    }
    comparison_required = freeze.get("parent_outcome_comparison_required") is True
    if comparison_required:
        if parent_held_out_report is None or parent_held_out_report_path is None:
            raise EvaluationError(
                "assisted freeze requires its parent held-out report"
            )
        parent_sha256 = sha256_file(parent_held_out_report_path)
        if parent_sha256 != freeze.get("parent_held_out_report_sha256"):
            raise EvaluationError(
                "parent held-out report differs from adapted registry freeze"
            )
        comparison = build_parent_outcome_comparison(
            parent_held_out_report=parent_held_out_report,
            held_out_report=held_out_report,
        )
        evaluation.update(
            {
                "schema_version": HELD_OUT_EVALUATION_SCHEMA_VERSION,
                "parent_held_out_report": parent_held_out_report_path.name,
                "parent_held_out_report_sha256": parent_sha256,
                "parent_outcome_comparison": comparison,
            }
        )
        metrics.update(
            {
                "parent_outcome_changed_count": comparison[
                    "changed_outcome_count"
                ],
                "parent_outcome_recovered_to_proved_count": len(
                    comparison["recovered_to_proved"]
                ),
                "parent_outcome_new_failure_region_count": len(
                    comparison["new_failure_regions"]
                ),
                "parent_outcome_kernel_acceptance_loss_count": len(
                    comparison["kernel_acceptance_losses"]
                ),
            }
        )
    evaluation["evaluation_id"] = _expected_identity(
        evaluation, "evaluation_id"
    )
    return evaluation


def held_out_evaluation_errors(
    evaluation: Mapping[str, object],
    freeze: Mapping[str, object],
    *,
    parent_held_out_report: Mapping[str, object] | None = None,
    held_out_report: Mapping[str, object] | None = None,
) -> tuple[str, ...]:
    errors: list[str] = []
    if evaluation.get("evaluation_id") != _expected_identity(
        evaluation, "evaluation_id"
    ):
        errors.append("held-out evaluation id does not match its canonical payload")
    if evaluation.get("freeze_id") != freeze.get("freeze_id"):
        errors.append("held-out evaluation references a different registry freeze")
    if evaluation.get("registry_modified_since_freeze") is not False:
        errors.append("evaluation reports drift from its selected freeze")
    if evaluation.get("schema_version") != HELD_OUT_EVALUATION_SCHEMA_VERSION:
        errors.append("unsupported held-out evaluation schema")
    recorded_classification = evaluation.get("frozen_classification")
    if held_out_report is None:
        errors.append("held-out report was not supplied for classification recomputation")
    elif not isinstance(recorded_classification, Mapping):
        errors.append("held-out evaluation lacks frozen four-way classification")
    else:
        errors.extend(
            frozen_classification_errors(
                recorded_classification,
                report=held_out_report,
                policy=freeze,
            )
        )
        heldout_manifest = _manifest(held_out_report)
        errors.extend(
            target_identity_errors(
                freeze,
                source_version=str(heldout_manifest.get("source_version", "")),
                source_commit=str(heldout_manifest.get("source_commit", "")),
            )
        )
        metrics = evaluation.get("metrics")
        if not isinstance(metrics, Mapping):
            errors.append("held-out evaluation lacks metrics")
        elif metrics.get("frozen_result") != recorded_classification.get("counts"):
            errors.append("held-out frozen result counts differ from classification")
    if evaluation.get("adaptation_kind") == "zero-touch":
        if evaluation.get("first_run") is not True:
            errors.append("zero-touch baseline must be marked as the first run")
        if evaluation.get("parent_evaluation_id") is not None:
            errors.append("zero-touch baseline cannot have a parent evaluation")
    else:
        if evaluation.get("first_run") is not False:
            errors.append("assisted evaluation cannot be marked as the first run")
        if not evaluation.get("parent_evaluation_id"):
            errors.append("assisted evaluation lacks parent lineage")
    comparison_required = freeze.get("parent_outcome_comparison_required") is True
    comparison = evaluation.get("parent_outcome_comparison")
    if comparison_required:
        if not isinstance(comparison, dict):
            errors.append("assisted evaluation lacks parent outcome comparison")
        if (
            evaluation.get("parent_held_out_report_sha256")
            != freeze.get("parent_held_out_report_sha256")
        ):
            errors.append("assisted evaluation parent report hash differs from freeze")
        if parent_held_out_report is None or held_out_report is None:
            errors.append("parent outcome comparison reports were not supplied")
        else:
            try:
                expected_comparison = build_parent_outcome_comparison(
                    parent_held_out_report=parent_held_out_report,
                    held_out_report=held_out_report,
                )
            except EvaluationError as error:
                errors.append(str(error))
            else:
                if comparison != expected_comparison:
                    errors.append("parent outcome comparison is inconsistent")
                metrics = evaluation.get("metrics")
                if not isinstance(metrics, dict):
                    errors.append("assisted evaluation lacks metrics")
                else:
                    expected_metrics = {
                        "parent_outcome_changed_count": expected_comparison[
                            "changed_outcome_count"
                        ],
                        "parent_outcome_recovered_to_proved_count": len(
                            expected_comparison["recovered_to_proved"]
                        ),
                        "parent_outcome_new_failure_region_count": len(
                            expected_comparison["new_failure_regions"]
                        ),
                        "parent_outcome_kernel_acceptance_loss_count": len(
                            expected_comparison["kernel_acceptance_losses"]
                        ),
                    }
                    for key, value in expected_metrics.items():
                        if metrics.get(key) != value:
                            errors.append(
                                f"assisted evaluation {key} is inconsistent"
                            )
    elif comparison is not None:
        errors.append("evaluation has an unbound parent outcome comparison")
    return tuple(errors)


def build_run_failure_evaluation(
    *,
    freeze: Mapping[str, object],
    development_report: Mapping[str, object],
    pipeline_failure: Mapping[str, object],
    pipeline_exit_code: int,
    command: Sequence[str],
    output_presence: Mapping[str, bool],
) -> dict[str, object]:
    """Build an auditable evaluation result when no rule report exists.

    The denominator is deliberately undefined.  A pipeline crash is neither
    a zero-proof result nor a collection of synthetic rule-level failures.
    """

    adaptation_kind = str(freeze.get("adaptation_kind", "zero-touch"))
    is_zero_touch = adaptation_kind == "zero-touch"
    failure = {
        "stage": pipeline_failure.get("stage"),
        "provider_id": pipeline_failure.get("provider_id"),
        "exception_type": pipeline_failure.get("exception_type"),
        "diagnostic": pipeline_failure.get("diagnostic"),
        "diagnostic_source": pipeline_failure.get("diagnostic_source"),
        "selection_mode": pipeline_failure.get("selection_mode"),
    }
    metrics = {
        "held_out_discovered": None,
        "held_out_reported": None,
        "discovery_complete": False,
        "eligible_changed_or_new_denominator": None,
        "zero_touch_denominator": None,
        "zero_touch_proved_count": 0,
        "zero_touch_proof_rate": None,
        "zero_touch_failure_region_count": 0,
        "assisted_proved_count": 0,
        "assisted_proof_rate": None,
        "assisted_failure_region_count": 0,
        "automatic_triage_count": None,
        "automatic_triage_rate": None,
        "triage_accuracy": None,
        "triage_oracle_status": "unavailable-pipeline-failure",
        "false_acceptance_count": None,
        "false_acceptance_oracle_status": "unavailable-pipeline-failure",
    }
    evaluation: dict[str, object] = {
        "schema_version": RUN_FAILURE_EVALUATION_SCHEMA_VERSION,
        "evaluation_id": "",
        "status": "pipeline-failure",
        "auditable_report_produced": False,
        "freeze_id": freeze.get("freeze_id"),
        "adaptation_kind": adaptation_kind,
        "parent_evaluation_id": freeze.get("parent_evaluation_id"),
        "original_freeze_id": freeze.get(
            "original_freeze_id", freeze.get("freeze_id")
        ),
        "first_run": is_zero_touch,
        "registry_modified_since_original_freeze": not is_zero_touch,
        "registry_modified_since_freeze": False,
        "pipeline_exit_code": pipeline_exit_code,
        "evaluation_wrapper_exit_code": 2,
        "development_run_id": _manifest(development_report).get("run_id"),
        "held_out_source_version": pipeline_failure.get("source_version"),
        "held_out_source_commit": pipeline_failure.get("source_commit"),
        "command": list(command),
        "output_presence": dict(sorted(output_presence.items())),
        "pipeline_failure": failure,
        "metrics": metrics,
    }
    evaluation["evaluation_id"] = _expected_identity(
        evaluation, "evaluation_id"
    )
    return evaluation


def run_failure_evaluation_errors(
    evaluation: Mapping[str, object], freeze: Mapping[str, object]
) -> tuple[str, ...]:
    errors: list[str] = []
    if evaluation.get("evaluation_id") != _expected_identity(
        evaluation, "evaluation_id"
    ):
        errors.append("run failure evaluation id does not match its canonical payload")
    if evaluation.get("status") != "pipeline-failure":
        errors.append("run failure evaluation has the wrong status")
    if evaluation.get("auditable_report_produced") is not False:
        errors.append("run failure evaluation cannot claim an auditable rule report")
    if evaluation.get("freeze_id") != freeze.get("freeze_id"):
        errors.append("run failure evaluation references a different registry freeze")
    if evaluation.get("registry_modified_since_freeze") is not False:
        errors.append("run failure evaluation reports drift from its selected freeze")
    for key in ("held_out_source_version", "held_out_source_commit"):
        if not isinstance(evaluation.get(key), str) or not evaluation.get(key):
            errors.append(f"run failure evaluation lacks {key}")
    failure = evaluation.get("pipeline_failure")
    if not isinstance(failure, dict):
        errors.append("run failure evaluation lacks a typed pipeline failure")
    else:
        for key in ("stage", "exception_type", "diagnostic"):
            if not isinstance(failure.get(key), str) or not failure.get(key):
                errors.append(f"pipeline failure lacks {key}")
    presence = evaluation.get("output_presence")
    if not isinstance(presence, dict) or not presence:
        errors.append("run failure evaluation lacks output presence evidence")
    elif all(value is True for value in presence.values()):
        errors.append("run failure evaluation claims every rule artifact was produced")
    metrics = evaluation.get("metrics")
    if not isinstance(metrics, dict):
        errors.append("run failure evaluation lacks metrics")
    else:
        if metrics.get("zero_touch_denominator") is not None:
            errors.append("pipeline failure must leave zero-touch denominator undefined")
        if metrics.get("zero_touch_proof_rate") is not None:
            errors.append("pipeline failure must leave zero-touch proof rate undefined")
        if metrics.get("zero_touch_proved_count") != 0:
            errors.append("pipeline failure cannot claim zero-touch proofs")
        if metrics.get("assisted_proof_rate") is not None:
            errors.append("pipeline failure must leave assisted proof rate undefined")
        if metrics.get("assisted_proved_count") != 0:
            errors.append("pipeline failure cannot claim assisted proofs")
    if evaluation.get("adaptation_kind") == "zero-touch":
        if evaluation.get("first_run") is not True:
            errors.append("zero-touch run failure must be marked as the first run")
        if evaluation.get("parent_evaluation_id") is not None:
            errors.append("zero-touch run failure cannot have a parent evaluation")
    else:
        if evaluation.get("first_run") is not False:
            errors.append("assisted run failure cannot be marked as the first run")
        if not evaluation.get("parent_evaluation_id"):
            errors.append("assisted run failure lacks parent lineage")
    return tuple(errors)
