from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from .extractor import analyze_cpython, extract_from_session
from .ir import SpecializationRule
from .legacy_rocq_codegen import has_legacy_rocq_backend
from .verification_status import known_verification_failure_region


OBLIGATION_SCHEMA_VERSION = 4


@dataclass(frozen=True)
class ProofObligation:
    kind: str
    premise: tuple[str, ...]
    conclusion: str
    dependencies: tuple[str, ...]
    discharge: str


@dataclass(frozen=True)
class RuleObligations:
    name: str
    family: str
    opcode: int
    source_line: int
    semantic_backend: str
    trusted_contract: str
    semantic_operation: str | None
    runtime_effect_obligations: tuple[str, ...]
    verification_status: str
    verification_evidence: str | None
    verification_reason: str | None
    obligations: tuple[ProofObligation, ...]


@dataclass(frozen=True)
class ObligationReport:
    schema_version: int
    cpython_version: str
    commit: str
    source_file: str
    total_specializations: int
    total_obligations: int
    registered_semantic_backends: int
    refuted_semantic_backends: int
    open_semantic_backends: int
    rules: tuple[RuleObligations, ...]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _successful_guard_premises(rule: SpecializationRule) -> tuple[str, ...]:
    if not rule.guards:
        return ("guard = true (unconditional specialization)",)
    return tuple(
        f"{guard.uop}: not ({guard.condition})" for guard in rule.guards
    )


def obligations_for_rule(rule: SpecializationRule) -> RuleObligations:
    guard_premises = _successful_guard_premises(rule)
    failure_region = known_verification_failure_region(rule.name)
    backend = (
        "registered"
        if has_legacy_rocq_backend(rule.name)
        else "refuted" if failure_region is not None else "open"
    )
    backend_discharge = (
        "opcode Rocq backend"
        if backend == "registered"
        else "Rocq counterexample certificate"
        if backend == "refuted"
        else "open semantic backend"
    )
    runtime_effect_obligations = tuple(
        f"{effect.uop}:{effect.primitive}:{effect.classification} must be modeled or excluded"
        for effect in rule.runtime_effects
    )
    obligations = (
        ProofObligation(
            kind="guard_sufficiency",
            premise=guard_premises,
            conclusion="fast_path_precondition(s)",
            dependencies=(),
            discharge=backend_discharge,
        ),
        ProofObligation(
            kind="guarded_refinement",
            premise=(
                "guard(s) = true",
                rule.fast_action.trusted_contract,
                *runtime_effect_obligations,
            ),
            conclusion="specialized(s) ⊑ generic(s)",
            dependencies=("guard_sufficiency",),
            discharge=backend_discharge,
        ),
        ProofObligation(
            kind="deopt_preservation",
            premise=("guard(s) = false",),
            conclusion="generic(deopt(s)) ⊑ generic(s)",
            dependencies=(),
            discharge="family re-entry semantics",
        ),
        ProofObligation(
            kind="conditional_dispatch_refinement",
            premise=(),
            conclusion="dispatch(s) ⊑ generic(s)",
            dependencies=("guarded_refinement", "deopt_preservation"),
            discharge="CPythonSpecialization.conditional_contextual_refinement",
        ),
    )
    return RuleObligations(
        name=rule.name,
        family=rule.family,
        opcode=rule.opcode,
        source_line=rule.source.line,
        semantic_backend=backend,
        trusted_contract=rule.fast_action.trusted_contract,
        semantic_operation=rule.fast_action.semantic_operation,
        runtime_effect_obligations=runtime_effect_obligations,
        verification_status=(
            "proved" if backend == "registered" else backend
        ),
        verification_evidence=(
            "source-linked Rocq backend"
            if backend == "registered"
            else failure_region.counterexample_theorem
            if failure_region is not None
            else None
        ),
        verification_reason=(
            failure_region.reason if failure_region is not None else None
        ),
        obligations=obligations,
    )


def build_obligation_report(cpython_root: Path) -> ObligationReport:
    session = analyze_cpython(cpython_root)
    rules = tuple(
        obligations_for_rule(extract_from_session(session, name))
        for name in session.specialization_names()
    )
    return ObligationReport(
        schema_version=OBLIGATION_SCHEMA_VERSION,
        cpython_version=session.cpython_version,
        commit=session.commit,
        source_file="Python/bytecodes.c",
        total_specializations=len(rules),
        total_obligations=sum(len(rule.obligations) for rule in rules),
        registered_semantic_backends=sum(
            rule.semantic_backend == "registered" for rule in rules
        ),
        refuted_semantic_backends=sum(
            rule.semantic_backend == "refuted" for rule in rules
        ),
        open_semantic_backends=sum(rule.semantic_backend == "open" for rule in rules),
        rules=rules,
    )
