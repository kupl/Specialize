from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import asdict, dataclass
from enum import Enum
from typing import Mapping, Sequence

from .manifest import canonical_json, sha256_text
from .schema import (
    ExtractionStatus,
    MatchStatus,
    ProofStatus,
    TrustStatus,
)
from .validation import REPORT_SCHEMA_VERSION
from .template_soundness import TEMPLATE_SOUNDNESS_SCHEMA_VERSION


POLICY_RESULT_SCHEMA_VERSION = 1
RULE_IDENTITY_ALGORITHM = "opcode-then-unique-nsir-fingerprint.v1"


class ReportPolicy(str, Enum):
    TRIAGE_COMPLETE = "triage-complete"
    ALL_PROVED = "all-proved"
    NO_NEW_NON_SUCCESS = "no-new-non-success"
    BASELINE_COMPATIBLE = "baseline-compatible"

    @property
    def requires_baseline(self) -> bool:
        return self in {
            ReportPolicy.NO_NEW_NON_SUCCESS,
            ReportPolicy.BASELINE_COMPATIBLE,
        }


@dataclass(frozen=True)
class PolicyViolation:
    code: str
    message: str
    opcode: str | None = None
    baseline_opcode: str | None = None
    nsir_fingerprint: str | None = None
    proof_status: str | None = None
    baseline_proof_status: str | None = None
    match_kind: str | None = None

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def _mapping(value: object) -> Mapping[str, object] | None:
    return value if isinstance(value, Mapping) else None


def _sequence(value: object) -> Sequence[object] | None:
    if isinstance(value, Sequence) and not isinstance(value, (str, bytes)):
        return value
    return None


def _string_list(value: object) -> list[str] | None:
    items = _sequence(value)
    if items is None or not all(isinstance(item, str) for item in items):
        return None
    return list(items)


def _status_counts(
    plans: Sequence[Mapping[str, object]], field: str
) -> dict[str, int]:
    return dict(
        sorted(Counter(str(plan.get(field)) for plan in plans).items())
    )


def _plan_finality_errors(plan: Mapping[str, object], opcode: str) -> list[str]:
    errors: list[str] = []
    extraction = plan.get("extraction_status")
    match = plan.get("match_status")
    proof = plan.get("proof_status")
    trust = plan.get("trust_status")
    kernel = plan.get("kernel_check_status")
    kernel_binding = plan.get("kernel_binding_validation_status")

    extraction_values = {item.value for item in ExtractionStatus}
    match_values = {item.value for item in MatchStatus}
    proof_values = {item.value for item in ProofStatus}
    trust_values = {item.value for item in TrustStatus}
    if extraction not in extraction_values:
        return [f"{opcode}: unknown extraction_status {extraction!r}"]
    if match not in match_values:
        errors.append(f"{opcode}: unknown match_status {match!r}")
    if proof not in proof_values:
        errors.append(f"{opcode}: unknown proof_status {proof!r}")
    if trust not in trust_values:
        errors.append(f"{opcode}: unknown trust_status {trust!r}")
    if errors:
        return errors

    if extraction == ExtractionStatus.FAILURE.value:
        expected = (
            MatchStatus.NOT_RUN.value,
            ProofStatus.NOT_RUN.value,
            TrustStatus.NOT_APPLICABLE.value,
            "not-run",
        )
        actual = (match, proof, trust, kernel)
        if actual != expected:
            errors.append(
                f"{opcode}: extraction-failure has non-final status tuple {actual!r}"
            )
        return errors
    if extraction == ExtractionStatus.NOT_RUN.value:
        return [f"{opcode}: extraction was not run"]

    if match in {MatchStatus.UNSUPPORTED.value, MatchStatus.AMBIGUOUS.value}:
        expected = (
            ProofStatus.NOT_RUN.value,
            TrustStatus.NOT_APPLICABLE.value,
            "not-run",
        )
        actual = (proof, trust, kernel)
        if actual != expected:
            errors.append(
                f"{opcode}: unmatched rule has non-final status tuple {actual!r}"
            )
        return errors
    if match == MatchStatus.NOT_RUN.value:
        return [f"{opcode}: matching was not run after successful extraction"]
    if match != MatchStatus.UNIQUE.value:
        return errors

    if proof == ProofStatus.OPEN.value:
        if trust != TrustStatus.CONTRACT_REQUIRED.value:
            errors.append(
                f"{opcode}: open obligation is not marked trusted-contract-required"
            )
        if kernel != "not-run":
            errors.append(f"{opcode}: open obligation unexpectedly ran the kernel")
        return errors
    if proof == ProofStatus.NOT_RUN.value:
        return [f"{opcode}: unique match has no final proof classification"]
    if proof not in {
        ProofStatus.PROVED.value,
        ProofStatus.FAILURE_REGION.value,
    }:
        return errors
    if trust not in {
        TrustStatus.SOURCE_DERIVED.value,
        TrustStatus.CONTRACTS_USED.value,
    }:
        errors.append(f"{opcode}: kernel claim has invalid trust status {trust!r}")
    if kernel != "passed":
        errors.append(f"{opcode}: final kernel claim was not kernel-checked")
    if kernel_binding != "passed":
        errors.append(f"{opcode}: final kernel claim lacks dependency binding")
    claim_kind = plan.get("claim_kind")
    if proof == ProofStatus.PROVED.value:
        if claim_kind != "refinement":
            errors.append(f"{opcode}: proved rule is not a refinement claim")
        if plan.get("positive_binding_validation_status") != "passed":
            errors.append(f"{opcode}: proved rule lacks positive source binding")
    else:
        if claim_kind != "refinement-refutation":
            errors.append(
                f"{opcode}: failure region is not a refinement-refutation claim"
            )
        if plan.get("failure_binding_validation_status") != "passed":
            errors.append(f"{opcode}: failure region lacks witness binding")
    return errors


def authoritative_report_errors(report: Mapping[str, object]) -> tuple[str, ...]:
    """Validate the exhaustive denominator and final rule classifications.

    The proof pipeline performs the deeper source/artifact/TCB validation before
    emitting the report.  This independent gate rechecks the facts needed for
    CI policy, especially that a partial selection cannot masquerade as full
    specialization coverage.
    """

    errors: list[str] = []
    if report.get("schema_version") != REPORT_SCHEMA_VERSION:
        errors.append(
            "report schema mismatch: expected "
            f"{REPORT_SCHEMA_VERSION}, got {report.get('schema_version')!r}"
        )
    if report.get("false_acceptance_policy") != "fail-closed":
        errors.append("report is not marked fail-closed")

    manifest = _mapping(report.get("run_manifest"))
    discovery = _mapping(report.get("discovery"))
    tcb = _mapping(report.get("tcb_inventory"))
    soundness = _mapping(report.get("template_soundness"))
    if manifest is None:
        errors.append("run_manifest is missing or malformed")
    if discovery is None:
        errors.append("discovery inventory is missing or malformed")
    if tcb is None:
        errors.append("TCB inventory is missing or malformed")
    soundness_by_template: dict[str, Mapping[str, object]] = {}
    if soundness is None:
        errors.append("template soundness inventory is missing or malformed")
    else:
        if soundness.get("schema_version") != TEMPLATE_SOUNDNESS_SCHEMA_VERSION:
            errors.append("template soundness schema mismatch")
        raw_entries = _sequence(soundness.get("entries"))
        if raw_entries is None or not all(
            isinstance(entry, Mapping) for entry in raw_entries
        ):
            errors.append("template soundness entries must be a list of objects")
        else:
            entries = list(raw_entries)
            payload = {
                "schema_version": soundness.get("schema_version"),
                "entries": entries,
            }
            if soundness.get("report_id") != sha256_text(
                canonical_json(payload)
            ):
                errors.append("template soundness report identity mismatch")
            for entry in entries:
                template_id = entry.get("template_id")
                if not isinstance(template_id, str) or not template_id:
                    errors.append("template soundness entry lacks a template id")
                    continue
                if template_id in soundness_by_template:
                    errors.append(
                        f"duplicate template soundness entry: {template_id}"
                    )
                    continue
                soundness_by_template[template_id] = entry
    if manifest is None or discovery is None:
        return tuple(errors)

    run_id = manifest.get("run_id")
    if not isinstance(run_id, str) or not run_id:
        errors.append("run manifest has no content-addressed run_id")
    if manifest.get("selection_mode") != "all-discovered":
        errors.append("authoritative coverage requires selection_mode=all-discovered")
    if manifest.get("kernel_check_requested") is not True:
        errors.append("authoritative coverage requires --kernel-check")
    if discovery.get("selection_mode") != "all-discovered":
        errors.append("discovery inventory is not all-discovered")
    if discovery.get("status") != "ok":
        errors.append("source discovery did not complete successfully")
    if discovery.get("selection_complete") is not True:
        errors.append("source discovery/report selection is incomplete")
    if discovery.get("source_complete") is not True:
        errors.append("report is not an authoritative source-complete denominator")
    for field in ("source_version", "source_commit"):
        if manifest.get(field) != discovery.get(field):
            errors.append(f"manifest/discovery {field} mismatch")

    discovered = _string_list(discovery.get("discovered"))
    selected = _string_list(discovery.get("selected"))
    reported = _string_list(discovery.get("reported"))
    if discovered is None or selected is None or reported is None:
        errors.append("discovered/selected/reported inventories must be string lists")
        return tuple(errors)
    if discovered != selected:
        errors.append("all-discovered selection does not equal discovery inventory")
    if selected != reported:
        errors.append("reported inventory does not equal exhaustive selection")
    if len(reported) != len(set(reported)):
        errors.append("reported inventory contains duplicate rules")
    for field, items in (
        ("discovered_total", discovered),
        ("selected_total", selected),
        ("reported_total", reported),
    ):
        if discovery.get(field) != len(items):
            errors.append(f"discovery {field} is inconsistent")

    raw_plans = _sequence(report.get("plans"))
    if raw_plans is None or not all(isinstance(plan, Mapping) for plan in raw_plans):
        errors.append("plans must be a list of objects")
        return tuple(errors)
    plans = list(raw_plans)  # type: ignore[arg-type]
    for plan in plans:
        template_id = plan.get("template_id")
        if not isinstance(template_id, str) or not template_id:
            continue
        entry = soundness_by_template.get(template_id)
        if entry is None:
            errors.append(
                f"{plan.get('opcode')}: selected template has no soundness entry"
            )
            continue
        if plan.get("proof_status") in {
            ProofStatus.PROVED.value,
            ProofStatus.FAILURE_REGION.value,
        } and entry.get("validation_status") != "valid":
            errors.append(
                f"{plan.get('opcode')}: final kernel claim uses an invalid "
                "template theorem"
            )
    opcodes = [plan.get("opcode") for plan in plans]
    if not all(isinstance(opcode, str) and opcode for opcode in opcodes):
        errors.append("every proof plan must have a non-empty opcode")
        return tuple(errors)
    if opcodes != reported:
        errors.append("proof-plan order/content does not equal reported inventory")
    if report.get("total") != len(plans):
        errors.append("report total does not equal proof-plan count")
    for field in (
        "extraction_status",
        "match_status",
        "proof_status",
        "trust_status",
    ):
        if report.get(field) != _status_counts(plans, field):
            errors.append(f"report {field} summary is inconsistent")
    for plan, opcode in zip(plans, opcodes):
        errors.extend(_plan_finality_errors(plan, str(opcode)))

    if tcb is not None:
        if tcb.get("run_id") != run_id:
            errors.append("TCB inventory is not bound to the report run_id")
        if not isinstance(tcb.get("inventory_id"), str) or not tcb.get(
            "inventory_id"
        ):
            errors.append("TCB inventory has no content-addressed inventory_id")
    return tuple(errors)


@dataclass(frozen=True)
class _RuleMatch:
    current: Mapping[str, object]
    baseline: Mapping[str, object]
    kind: str


def _match_rules(
    current: Sequence[Mapping[str, object]],
    baseline: Sequence[Mapping[str, object]],
) -> tuple[
    dict[str, _RuleMatch],
    tuple[Mapping[str, object], ...],
    tuple[Mapping[str, object], ...],
]:
    current_by_name = {str(plan["opcode"]): plan for plan in current}
    baseline_by_name = {str(plan["opcode"]): plan for plan in baseline}
    matches: dict[str, _RuleMatch] = {}
    used_baseline: set[str] = set()
    for opcode, plan in current_by_name.items():
        prior = baseline_by_name.get(opcode)
        if prior is not None:
            matches[opcode] = _RuleMatch(plan, prior, "stable-opcode")
            used_baseline.add(opcode)

    current_fingerprints: dict[str, list[Mapping[str, object]]] = defaultdict(list)
    baseline_fingerprints: dict[str, list[Mapping[str, object]]] = defaultdict(list)
    for opcode, plan in current_by_name.items():
        fingerprint = plan.get("nsir_fingerprint")
        if opcode not in matches and isinstance(fingerprint, str) and fingerprint:
            current_fingerprints[fingerprint].append(plan)
    for opcode, plan in baseline_by_name.items():
        fingerprint = plan.get("nsir_fingerprint")
        if opcode not in used_baseline and isinstance(fingerprint, str) and fingerprint:
            baseline_fingerprints[fingerprint].append(plan)
    for fingerprint, candidates in current_fingerprints.items():
        priors = baseline_fingerprints.get(fingerprint, [])
        if len(candidates) == 1 and len(priors) == 1:
            plan = candidates[0]
            prior = priors[0]
            opcode = str(plan["opcode"])
            prior_opcode = str(prior["opcode"])
            matches[opcode] = _RuleMatch(plan, prior, "structural-rename")
            used_baseline.add(prior_opcode)

    new = tuple(
        plan for opcode, plan in current_by_name.items() if opcode not in matches
    )
    removed = tuple(
        plan
        for opcode, plan in baseline_by_name.items()
        if opcode not in used_baseline
    )
    return matches, new, removed


def _violation(
    code: str,
    message: str,
    current: Mapping[str, object] | None = None,
    baseline: Mapping[str, object] | None = None,
    match_kind: str | None = None,
) -> PolicyViolation:
    return PolicyViolation(
        code=code,
        message=message,
        opcode=str(current["opcode"]) if current is not None else None,
        baseline_opcode=(
            str(baseline["opcode"]) if baseline is not None else None
        ),
        nsir_fingerprint=(
            str(current.get("nsir_fingerprint") or "") or None
            if current is not None
            else None
        ),
        proof_status=(
            str(current.get("proof_status")) if current is not None else None
        ),
        baseline_proof_status=(
            str(baseline.get("proof_status")) if baseline is not None else None
        ),
        match_kind=match_kind,
    )


def _all_proved_violations(
    plans: Sequence[Mapping[str, object]],
) -> tuple[PolicyViolation, ...]:
    return tuple(
        _violation(
            "rule-not-proved",
            "all-proved requires proof_status=proved for every discovered rule",
            plan,
        )
        for plan in plans
        if plan.get("proof_status") != ProofStatus.PROVED.value
    )


def _no_new_non_success_violations(
    current: Sequence[Mapping[str, object]],
    baseline: Sequence[Mapping[str, object]],
) -> tuple[PolicyViolation, ...]:
    matches, new, _removed = _match_rules(current, baseline)
    violations: list[PolicyViolation] = []
    for plan in new:
        if plan.get("proof_status") != ProofStatus.PROVED.value:
            violations.append(
                _violation(
                    "new-rule-not-proved",
                    "new rule has no proved refinement",
                    plan,
                )
            )
    for match in matches.values():
        plan, prior = match.current, match.baseline
        if plan.get("proof_status") == ProofStatus.PROVED.value:
            continue
        if prior.get("proof_status") == ProofStatus.PROVED.value:
            violations.append(
                _violation(
                    "proved-rule-regressed",
                    "previously proved rule is now non-success",
                    plan,
                    prior,
                    match.kind,
                )
            )
            continue
        fingerprint = plan.get("nsir_fingerprint")
        prior_fingerprint = prior.get("nsir_fingerprint")
        if (
            isinstance(fingerprint, str)
            and fingerprint
            and isinstance(prior_fingerprint, str)
            and prior_fingerprint
            and fingerprint != prior_fingerprint
        ):
            violations.append(
                _violation(
                    "changed-rule-not-proved",
                    "structurally changed rule remains non-success",
                    plan,
                    prior,
                    match.kind,
                )
            )
    return tuple(violations)


def _evidence_rank(plan: Mapping[str, object]) -> int:
    proof = plan.get("proof_status")
    if proof == ProofStatus.PROVED.value:
        return 4
    if proof == ProofStatus.FAILURE_REGION.value:
        return 3
    if proof == ProofStatus.OPEN.value:
        return 2
    if plan.get("match_status") in {
        MatchStatus.UNSUPPORTED.value,
        MatchStatus.AMBIGUOUS.value,
    }:
        return 1
    return 0


def _baseline_compatible_violations(
    current: Sequence[Mapping[str, object]],
    baseline: Sequence[Mapping[str, object]],
) -> tuple[PolicyViolation, ...]:
    matches, _new, removed = _match_rules(current, baseline)
    violations: list[PolicyViolation] = []
    for plan in removed:
        violations.append(
            _violation(
                "baseline-rule-missing",
                "baseline rule has no stable-opcode or unique structural successor",
                baseline=plan,
            )
        )
    for match in matches.values():
        if _evidence_rank(match.current) < _evidence_rank(match.baseline):
            violations.append(
                _violation(
                    "baseline-evidence-regressed",
                    "current rule has weaker verification evidence than baseline",
                    match.current,
                    match.baseline,
                    match.kind,
                )
            )
    return tuple(violations)


def policy_result_id(payload: Mapping[str, object]) -> str:
    identity = dict(payload)
    identity.pop("result_id", None)
    return sha256_text(canonical_json(identity))


def validate_policy_result(result: Mapping[str, object]) -> tuple[str, ...]:
    errors: list[str] = []
    if result.get("schema_version") != POLICY_RESULT_SCHEMA_VERSION:
        errors.append("policy result schema mismatch")
    if result.get("result_id") != policy_result_id(result):
        errors.append("policy result id mismatch")
    status = result.get("status")
    exit_code = result.get("exit_code")
    expected = {"passed": 0, "failed": 3, "invalid-report": 2}.get(str(status))
    if expected is None or exit_code != expected:
        errors.append("policy result status/exit_code mismatch")
    return tuple(errors)


def evaluate_report_policy(
    report: Mapping[str, object],
    policy: ReportPolicy,
    *,
    baseline: Mapping[str, object] | None = None,
    report_sha256: str | None = None,
    baseline_sha256: str | None = None,
) -> dict[str, object]:
    report_errors = list(authoritative_report_errors(report))
    errors = list(report_errors)
    if policy.requires_baseline:
        if baseline is None:
            errors.append(f"policy {policy.value} requires --baseline")
        else:
            errors.extend(
                f"baseline: {error}"
                for error in authoritative_report_errors(baseline)
            )
    raw_plans = _sequence(report.get("plans")) or ()
    plans = [plan for plan in raw_plans if isinstance(plan, Mapping)]
    baseline_plans: list[Mapping[str, object]] = []
    if baseline is not None:
        baseline_plans = [
            plan
            for plan in (_sequence(baseline.get("plans")) or ())
            if isinstance(plan, Mapping)
        ]

    violations: tuple[PolicyViolation, ...] = ()
    if not errors:
        if policy is ReportPolicy.ALL_PROVED:
            violations = _all_proved_violations(plans)
        elif policy is ReportPolicy.NO_NEW_NON_SUCCESS:
            violations = _no_new_non_success_violations(plans, baseline_plans)
        elif policy is ReportPolicy.BASELINE_COMPATIBLE:
            violations = _baseline_compatible_violations(plans, baseline_plans)

    if errors:
        status, exit_code = "invalid-report", 2
        violation_payload = [
            PolicyViolation("invalid-report", error).to_dict()
            for error in errors
        ]
    elif violations:
        status, exit_code = "failed", 3
        violation_payload = [item.to_dict() for item in violations]
    else:
        status, exit_code = "passed", 0
        violation_payload = []
    manifest = _mapping(report.get("run_manifest")) or {}
    baseline_manifest = (
        _mapping(baseline.get("run_manifest")) if baseline is not None else None
    ) or {}
    payload: dict[str, object] = {
        "schema_version": POLICY_RESULT_SCHEMA_VERSION,
        "result_id": "",
        "policy": policy.value,
        "status": status,
        "exit_code": exit_code,
        "authoritative_denominator": not report_errors,
        "rule_identity_algorithm": RULE_IDENTITY_ALGORITHM,
        "report_run_id": manifest.get("run_id"),
        "report_sha256": report_sha256,
        "baseline_run_id": baseline_manifest.get("run_id"),
        "baseline_sha256": baseline_sha256,
        "total": len(plans) if not errors else None,
        "proved": (
            sum(
                plan.get("proof_status") == ProofStatus.PROVED.value
                for plan in plans
            )
            if not errors
            else None
        ),
        "non_success": (
            sum(
                plan.get("proof_status") != ProofStatus.PROVED.value
                for plan in plans
            )
            if not errors
            else None
        ),
        "violation_count": len(violation_payload),
        "violations": violation_payload,
    }
    payload["result_id"] = policy_result_id(payload)
    return payload
