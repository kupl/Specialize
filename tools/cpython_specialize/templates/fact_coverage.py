from __future__ import annotations

from dataclasses import asdict
import hashlib
import json

from ..ir import SpecializationRule
from ..predicate_semantics import (
    PREDICATE_SEMANTIC_CATALOG,
    PredicateSemanticBinding,
    PredicateSemanticError,
)
from .normalize import NormalizedRule
from .schema import (
    ContractRequirement,
    FactProvenance,
    FailureWitnessBinding,
    PositiveProofBinding,
    ProofPlan,
)


SOURCE_DERIVED = "source-derived"
CONTRACT_DERIVED = "contract-derived"

_CORE_SOURCE_FACT_PATHS = frozenset(
    {
        "rule.payload",
        "rule.source_identity",
        "rule.family",
        "rule.deopt",
        "rule.macro_parts",
        "rule.guards",
        "rule.fast_action",
        "rule.exits",
        "rule.runtime_effects",
        "nsir.payload",
        "nsir.semantic",
        "predicate_semantics",
    }
)


class FactCoverageError(ValueError):
    """A proof input is missing from, or inconsistent with, its fact ledger."""


def _canonical_json(value: object) -> str:
    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
    )


def _sha256_value(value: object) -> str:
    return hashlib.sha256(_canonical_json(value).encode("utf-8")).hexdigest()


def _sha256_text(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def _ledger_sha256(facts: tuple[FactProvenance, ...]) -> str:
    return _sha256_value([asdict(fact) for fact in facts])


def _expected_fact_values(
    rule: SpecializationRule,
    nsir: NormalizedRule,
    contracts: tuple[ContractRequirement, ...],
    source_evidence: tuple[str, ...],
    predicate_semantics: tuple[PredicateSemanticBinding, ...] = (),
) -> dict[str, object]:
    values: dict[str, object] = {
        "rule.payload": asdict(rule),
        "rule.source_identity": asdict(rule.source),
        "rule.family": rule.family,
        "rule.deopt": asdict(rule.deopt),
        "rule.macro_parts": [asdict(part) for part in rule.parts],
        "rule.guards": [asdict(guard) for guard in rule.guards],
        "rule.fast_action": asdict(rule.fast_action),
        "rule.exits": [asdict(exit_condition) for exit_condition in rule.exits],
        "rule.runtime_effects": [asdict(effect) for effect in rule.runtime_effects],
        "nsir.payload": asdict(nsir),
        "nsir.semantic": nsir.semantic_dict(),
        "predicate_semantics": [
            asdict(binding) for binding in predicate_semantics
        ],
    }
    values.update(
        {
            f"source_evidence[{index}]": evidence
            for index, evidence in enumerate(source_evidence)
        }
    )
    values.update(
        {
            f"contracts[{requirement.contract_id}]": asdict(requirement)
            for requirement in contracts
        }
    )
    return values


def _expected_paths(
    contracts: tuple[ContractRequirement, ...],
    source_evidence: tuple[str, ...],
) -> set[str]:
    paths = set(_CORE_SOURCE_FACT_PATHS)
    paths.update(
        f"source_evidence[{index}]" for index in range(len(source_evidence))
    )
    paths.update(
        f"contracts[{requirement.contract_id}]" for requirement in contracts
    )
    return paths


def _fact_map(
    facts: tuple[FactProvenance, ...],
) -> dict[str, FactProvenance]:
    by_path = {fact.fact_path: fact for fact in facts}
    if len(by_path) != len(facts):
        raise FactCoverageError("proof fact coverage contains duplicate paths")
    return by_path


def _validate_exact_paths(
    facts: tuple[FactProvenance, ...],
    *,
    contracts: tuple[ContractRequirement, ...],
    source_evidence: tuple[str, ...],
) -> dict[str, FactProvenance]:
    by_path = _fact_map(facts)
    expected = _expected_paths(contracts, source_evidence)
    actual = set(by_path)
    if actual != expected:
        missing = sorted(expected - actual)
        extra = sorted(actual - expected)
        raise FactCoverageError(
            f"proof fact coverage path mismatch: missing={missing}, extra={extra}"
        )
    for path in _CORE_SOURCE_FACT_PATHS:
        if by_path[path].origin != SOURCE_DERIVED:
            raise FactCoverageError(f"proof source fact has wrong origin: {path}")
    for index in range(len(source_evidence)):
        path = f"source_evidence[{index}]"
        if by_path[path].origin != SOURCE_DERIVED:
            raise FactCoverageError(f"proof source evidence has wrong origin: {path}")
    for requirement in contracts:
        path = f"contracts[{requirement.contract_id}]"
        fact = by_path[path]
        if (
            fact.origin != CONTRACT_DERIVED
            or fact.contract_id != requirement.contract_id
        ):
            raise FactCoverageError(f"proof contract fact has wrong origin: {path}")
    return by_path


def _macro_parts(rule: SpecializationRule) -> tuple[str, ...]:
    return tuple(getattr(part, "name", "flush") for part in rule.parts)


def _guard_facts(
    rule: SpecializationRule,
) -> tuple[tuple[str, str, str, str, str, str], ...]:
    return tuple(
        (
            guard.uop,
            guard.exit_kind,
            guard.predicate or "",
            guard.condition,
            _canonical_json(guard.stack_offsets),
            _canonical_json(guard.stack_offset_expressions),
        )
        for guard in rule.guards
    )


def _action_precondition_facts(
    rule: SpecializationRule,
) -> tuple[tuple[str, str, str, str, str, str, str, int], ...]:
    return tuple(
        (
            precondition.predicate or "",
            precondition.condition,
            precondition.semantic_kind,
            _canonical_json(precondition.operands),
            _canonical_json(precondition.stack_operands),
            _canonical_json(precondition.stack_offsets),
            _canonical_json(precondition.stack_offset_expressions),
            precondition.source_line,
        )
        for precondition in rule.fast_action.preconditions
    )


def _validate_common_binding(
    binding: PositiveProofBinding | FailureWitnessBinding,
    *,
    rule: SpecializationRule,
    nsir: NormalizedRule,
    facts: tuple[FactProvenance, ...],
    predicate_semantics: tuple[PredicateSemanticBinding, ...],
) -> None:
    expected = (
        ("NSIR fingerprint", binding.nsir_fingerprint, nsir.fingerprint()),
        ("source version", binding.source_version, rule.source.cpython_version),
        ("source commit", binding.source_commit, rule.source.commit),
        ("source file", binding.source_file, rule.source.file),
        ("source line", binding.source_line, rule.source.line),
        ("opcode", binding.opcode, rule.name),
        ("opcode number", binding.opcode_number, rule.opcode),
        ("family", binding.family, rule.family),
        ("deopt target", binding.deopt_target, rule.deopt.target),
        ("macro parts", binding.macro_parts, _macro_parts(rule)),
        ("fact ledger", binding.fact_provenance, facts),
        ("fact ledger hash", binding.fact_provenance_sha256, _ledger_sha256(facts)),
        (
            "predicate semantics",
            binding.predicate_semantics,
            predicate_semantics,
        ),
    )
    for label, bundled, live in expected:
        if bundled != live:
            raise FactCoverageError(f"proof {label} is not covered by live NSIR/source")


def _validate_positive_binding(
    binding: PositiveProofBinding,
    *,
    rule: SpecializationRule,
    nsir: NormalizedRule,
    contracts: tuple[ContractRequirement, ...],
    source_evidence: tuple[str, ...],
    facts: tuple[FactProvenance, ...],
    predicate_semantics: tuple[PredicateSemanticBinding, ...],
) -> None:
    _validate_common_binding(
        binding,
        rule=rule,
        nsir=nsir,
        facts=facts,
        predicate_semantics=predicate_semantics,
    )
    expected = (
        ("source rule hash", binding.source_rule_sha256, _sha256_value(asdict(rule))),
        ("NSIR payload hash", binding.nsir_payload_sha256, _sha256_value(asdict(nsir))),
        (
            "NSIR semantic hash",
            binding.nsir_semantic_sha256,
            _sha256_value(nsir.semantic_dict()),
        ),
        ("guards", binding.guard_facts, _guard_facts(rule)),
        ("fast action kind", binding.fast_action_kind, rule.fast_action.kind),
        ("fast action uop", binding.fast_action_uop, rule.fast_action.uop),
        (
            "fast action helper",
            binding.fast_action_helper,
            rule.fast_action.helper or "",
        ),
        (
            "fast action operation",
            binding.fast_action_operation,
            rule.fast_action.semantic_operation or "",
        ),
        (
            "fast action body hash",
            binding.fast_action_body_sha256,
            _sha256_text(rule.fast_action.body),
        ),
        (
            "fast action preconditions",
            binding.action_precondition_facts,
            _action_precondition_facts(rule),
        ),
        ("contracts", binding.contracts, contracts),
        ("source evidence", binding.source_evidence, source_evidence),
    )
    for label, bundled, live in expected:
        if bundled != live:
            raise FactCoverageError(f"positive proof {label} lacks exact fact coverage")


def _validate_failure_binding(
    binding: FailureWitnessBinding,
    *,
    rule: SpecializationRule,
    nsir: NormalizedRule,
    source_evidence: tuple[str, ...],
    facts: tuple[FactProvenance, ...],
    predicate_semantics: tuple[PredicateSemanticBinding, ...],
) -> None:
    _validate_common_binding(
        binding,
        rule=rule,
        nsir=nsir,
        facts=facts,
        predicate_semantics=predicate_semantics,
    )
    expected = (
        (
            "construction variant",
            binding.construction_variant_id,
            nsir.construction_variant_id,
        ),
        (
            "guard conditions",
            binding.guard_conditions,
            tuple(guard.condition for guard in rule.guards),
        ),
        ("fast action body", binding.fast_action_body, rule.fast_action.body),
        ("source evidence", binding.source_evidence, source_evidence),
        (
            "source witness theorem",
            binding.source_witness_theorem,
            nsir.construction_failure_witness_theorem,
        ),
        (
            "failure predicate",
            binding.state_predicate,
            nsir.construction_failure_state_predicate,
        ),
        (
            "generic observation",
            binding.generic_observation,
            nsir.construction_failure_generic_observation,
        ),
        (
            "specialized observation",
            binding.specialized_observation,
            nsir.construction_failure_specialized_observation,
        ),
        (
            "bug classification",
            binding.bug_classification,
            nsir.construction_bug_classification,
        ),
    )
    for label, bundled, live in expected:
        if bundled != live:
            raise FactCoverageError(f"failure proof {label} lacks exact fact coverage")


def validate_live_fact_coverage(
    rule: SpecializationRule,
    nsir: NormalizedRule,
    *,
    contracts: tuple[ContractRequirement, ...],
    source_evidence: tuple[str, ...],
    facts: tuple[FactProvenance, ...],
    positive_binding: PositiveProofBinding | None = None,
    failure_binding: FailureWitnessBinding | None = None,
    predicate_semantics: tuple[PredicateSemanticBinding, ...] = (),
) -> None:
    """Reconstruct every proof-consumed fact independently and compare it."""

    if (positive_binding is None) == (failure_binding is None):
        raise FactCoverageError("proof coverage needs exactly one proof binding")
    by_path = _validate_exact_paths(
        facts,
        contracts=contracts,
        source_evidence=source_evidence,
    )
    for path, value in _expected_fact_values(
        rule, nsir, contracts, source_evidence, predicate_semantics
    ).items():
        if by_path[path].value_sha256 != _sha256_value(value):
            raise FactCoverageError(f"proof fact value is not covered: {path}")

    if positive_binding is not None:
        _validate_positive_binding(
            positive_binding,
            rule=rule,
            nsir=nsir,
            contracts=contracts,
            source_evidence=source_evidence,
            facts=facts,
            predicate_semantics=predicate_semantics,
        )
    else:
        assert failure_binding is not None
        _validate_failure_binding(
            failure_binding,
            rule=rule,
            nsir=nsir,
            source_evidence=source_evidence,
            facts=facts,
            predicate_semantics=predicate_semantics,
        )


def validate_plan_fact_coverage(plan: ProofPlan) -> None:
    """Fail closed when a persisted plan omits a proof-consumed fact class."""

    binding = plan.positive_proof_binding or plan.failure_witness_binding
    if binding is None:
        raise FactCoverageError("proved plan has no proof binding to cover")
    try:
        for semantic_binding in plan.predicate_semantics:
            PREDICATE_SEMANTIC_CATALOG.validate_binding(semantic_binding)
    except PredicateSemanticError as error:
        raise FactCoverageError(str(error)) from error
    by_path = _validate_exact_paths(
        plan.fact_provenance,
        contracts=plan.contracts,
        source_evidence=plan.source_evidence,
    )
    if binding.fact_provenance != plan.fact_provenance:
        raise FactCoverageError("proof binding ledger differs from ProofPlan")
    if binding.fact_provenance_sha256 != _ledger_sha256(plan.fact_provenance):
        raise FactCoverageError("proof binding ledger digest differs from ProofPlan")
    if plan.fact_provenance_sha256 != binding.fact_provenance_sha256:
        raise FactCoverageError("ProofPlan ledger digest differs from proof binding")
    if binding.predicate_semantics != plan.predicate_semantics:
        raise FactCoverageError(
            "proof binding predicate semantics differ from ProofPlan"
        )

    if plan.positive_proof_binding is not None:
        positive = plan.positive_proof_binding
        expected_hashes = (
            ("rule.payload", positive.source_rule_sha256),
            ("nsir.payload", positive.nsir_payload_sha256),
            ("nsir.semantic", positive.nsir_semantic_sha256),
        )
        for path, expected_hash in expected_hashes:
            if by_path[path].value_sha256 != expected_hash:
                raise FactCoverageError(
                    f"persisted positive proof hash is not covered by {path}"
                )
    if by_path["predicate_semantics"].value_sha256 != _sha256_value(
        [asdict(binding) for binding in plan.predicate_semantics]
    ):
        raise FactCoverageError(
            "persisted predicate semantics are not covered by provenance"
        )
