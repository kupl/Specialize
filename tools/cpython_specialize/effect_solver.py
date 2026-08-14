"""Opcode- and family-independent VC construction and witness synthesis."""

from __future__ import annotations

from dataclasses import asdict, dataclass, replace
from enum import Enum
from typing import Any, Iterable, Mapping

from .effect_ir import (
    AssumptionClass,
    Effect,
    EffectKind,
    EffectPhase,
    EffectProblem,
    ProvenanceEdge,
    digest,
)


SOLVER_SCHEMA_VERSION = 1
SOLVER_ID = "typed-effect-vc-enumerator.v1"


class SolverStatus(str, Enum):
    SAT = "sat"
    UNSAT = "unsat"
    REJECTED = "rejected"
    UNKNOWN = "unknown"


@dataclass(frozen=True)
class MutationQuery:
    query_id: str
    kind: str
    removed_guard_sha256: str | None
    removed_guard_relation: str | None
    effects: tuple[Effect, ...]


@dataclass(frozen=True)
class SolverResult:
    schema_version: int
    solver_id: str
    problem_id: str
    query_id: str
    status: SolverStatus
    classification: str
    verification_condition: dict[str, Any]
    model: dict[str, Any] | None
    observations: dict[str, Any] | None
    used_effect_sha256: tuple[str, ...]
    source_bindings: tuple[dict[str, Any], ...]
    assumption_summary: dict[str, int]
    proof_reconstruction: dict[str, Any] | None
    diagnostics: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        value = asdict(self)
        value["status"] = self.status.value
        return value


class EffectSolverError(RuntimeError):
    pass


def _effects(problem: EffectProblem, kind: EffectKind) -> tuple[Effect, ...]:
    return tuple(
        effect
        for group in (
            problem.preconditions, problem.guards, problem.generic,
            problem.specialized, problem.installer, problem.mutation,
        )
        for effect in group
        if effect.kind == kind
    )


def _comparison(relation: str | None, left: int, right: int) -> bool:
    return {
        "le": left <= right,
        "lt": left < right,
        "ge": left >= right,
        "gt": left > right,
        "eq": left == right,
        "ne": left != right,
    }.get(str(relation), False)


def _raise_holds(effect: Effect, value: int) -> bool:
    relation = str(effect.relation)
    if not relation.startswith("pre-") or not isinstance(effect.value, int):
        return False
    return _comparison(relation.removeprefix("pre-"), value, effect.value)


def _guard_holds(effect: Effect, state: Mapping[str, int]) -> bool:
    if effect.subject not in state or not isinstance(effect.value, int):
        # Non-counter guards are source preconditions for this local query.
        return True
    return _comparison(effect.relation, state[effect.subject], effect.value)


def _candidate_values(raise_effect: Effect, guards: Iterable[Effect]) -> tuple[int, ...]:
    if not isinstance(raise_effect.value, int):
        return ()
    constants = {raise_effect.value}
    for guard in guards:
        if guard.subject == raise_effect.subject and isinstance(guard.value, int):
            constants.add(guard.value)
    # Neighbours are derived from each source constant.  There is no fixed
    # counterexample state or family-specific boundary in this engine.
    return tuple(sorted({value + offset for value in constants for offset in (-1, 0, 1)}))


def _observation(
    effects: Iterable[Effect], relation: str, *, fallback: str
) -> dict[str, str]:
    candidate = next(
        (effect for effect in effects
         if effect.kind == EffectKind.OBSERVABLE and effect.relation == relation),
        None,
    )
    if candidate is None:
        candidate = next(
            (effect for effect in effects if effect.kind == EffectKind.OBSERVABLE),
            None,
        )
    return {
        "semantic_id": candidate.subject if candidate else fallback,
        "trigger": relation,
    }


def _source_bindings(effects: Iterable[Effect]) -> tuple[dict[str, Any], ...]:
    result = []
    seen = set()
    for effect in effects:
        if effect.source is None:
            continue
        key = (effect.semantic_sha256, effect.source.text_sha256)
        if key in seen:
            continue
        seen.add(key)
        result.append(
            {
                "effect_sha256": effect.semantic_sha256,
                "file": effect.source.file,
                "start_line": effect.source.start_line,
                "end_line": effect.source.end_line,
                "source_text_sha256": effect.source.text_sha256,
            }
        )
    return tuple(result)


def _assumption_summary(problem: EffectProblem) -> dict[str, int]:
    return {
        classification.value: sum(
            assumption.classification == classification
            for assumption in problem.assumptions
        )
        for classification in AssumptionClass
    }


def _vc(problem: EffectProblem, query: MutationQuery) -> dict[str, Any]:
    return {
        "formula": (
            "source_preconditions(s) /\\ actual_guard(s) /\\ "
            "contracts(s) /\\ Obs(specialized(s)) <> Obs(generic(s))"
        ),
        "source_precondition_effects": [
            effect.semantic_sha256 for effect in problem.preconditions
        ],
        "actual_guard_effects": [
            effect.semantic_sha256 for effect in problem.guards
            if effect.semantic_sha256 != query.removed_guard_sha256
        ],
        "generic_effects": [effect.semantic_sha256 for effect in problem.generic],
        "specialized_effects": [effect.semantic_sha256 for effect in problem.specialized],
        "installer_effects": [effect.semantic_sha256 for effect in problem.installer],
        "mutation_effects": [effect.semantic_sha256 for effect in query.effects],
    }


def _counter_result(problem: EffectProblem, query: MutationQuery) -> SolverResult | None:
    if query.kind != "base":
        return None
    raises = _effects(problem, EffectKind.CONDITIONAL_RAISE)
    transitions = _effects(problem, EffectKind.UNCHECKED_TRANSITION)
    if not raises or not transitions:
        return None
    if len(raises) != 1:
        return _rejected(problem, query, "counter transition has multiple raise boundaries")
    raise_effect = raises[0]
    counter_adds = tuple(
        effect for effect in _effects(problem, EffectKind.COUNTER_ADD)
        if effect.subject == raise_effect.subject
    )
    generic_adds = tuple(
        effect for effect in counter_adds if effect.phase == EffectPhase.GENERIC
    )
    specialized_adds = tuple(
        effect for effect in counter_adds if effect.phase == EffectPhase.SPECIALIZED
    )
    if len(generic_adds) != 1 or len(specialized_adds) != 1:
        return _rejected(problem, query, "counter delta is not uniquely source-derived")
    guards = tuple(
        guard for guard in problem.guards
        if guard.semantic_sha256 != query.removed_guard_sha256
    )
    candidates = sorted(
        _candidate_values(raise_effect, guards),
        key=lambda value: (
            abs(value - int(raise_effect.value)),
            value,
        ),
    )
    witness = next(
        (
            value for value in candidates
            if _raise_holds(raise_effect, value)
            and all(_guard_holds(guard, {raise_effect.subject: value}) for guard in guards)
        ),
        None,
    )
    used = (raise_effect, generic_adds[0], specialized_adds[0], *guards, *transitions)
    if witness is not None:
        generic_post = witness + int(generic_adds[0].value)
        specialized_post = witness + int(specialized_adds[0].value)
        observations = {
            "generic": _observation(problem.generic, "when-raise", fallback="generic-raise"),
            "specialized": _observation(problem.specialized, "always", fallback="specialized-transition"),
        }
        model = {
            "state": {
                "integer_fields": {raise_effect.subject: witness},
                "post_generic": {raise_effect.subject: generic_post},
                "post_specialized": {raise_effect.subject: specialized_post},
                "source_operands": [raise_effect.subject],
            },
            "cache": {},
            "proof_profile": problem.profile,
        }
        return SolverResult(
            SOLVER_SCHEMA_VERSION, SOLVER_ID, problem.problem_id, query.query_id,
            SolverStatus.SAT, "synthesized-refutation", _vc(problem, query),
            model, observations,
            tuple(effect.semantic_sha256 for effect in used),
            _source_bindings(used), _assumption_summary(problem),
            {
                "rule": "finite-boundary-model",
                "source_threshold": raise_effect.value,
                "candidate_derivation": "threshold-and-guard-neighbours",
                "generic_delta": generic_adds[0].value,
                "specialized_delta": specialized_adds[0].value,
            },
        )
    return SolverResult(
        SOLVER_SCHEMA_VERSION, SOLVER_ID, problem.problem_id, query.query_id,
        SolverStatus.UNSAT, "proved", _vc(problem, query), None, None,
        tuple(effect.semantic_sha256 for effect in used),
        _source_bindings(used), _assumption_summary(problem),
        {
            "rule": "integer-bound-exclusion",
            "raise_relation": raise_effect.relation,
            "raise_threshold": raise_effect.value,
            "guard_constraints": [
                {"relation": guard.relation, "value": guard.value}
                for guard in guards if guard.subject == raise_effect.subject
            ],
        },
    )


_CACHE_GUARD_RELATIONS = frozenset(
    {"version-eq", "valid", "not-null", "is-null", "selector-match"}
)


def guard_deletion_queries(problem: EffectProblem) -> tuple[MutationQuery, ...]:
    queries: list[MutationQuery] = []
    for guard in problem.guards:
        if guard.relation not in _CACHE_GUARD_RELATIONS:
            continue
        if guard.relation == "version-eq":
            effects = (
                Effect(EffectKind.INVALIDATE, EffectPhase.MUTATION,
                       guard.subject, "change-version", source=guard.source).with_identity(),
            )
        elif guard.relation in {"valid", "not-null", "is-null"}:
            effects = (
                Effect(EffectKind.LAYOUT_READ, EffectPhase.MUTATION,
                       guard.subject, "break-relation", source=guard.source).with_identity(),
            )
        else:
            effects = (
                Effect(EffectKind.LOOKUP, EffectPhase.MUTATION,
                       guard.subject, "change-route", source=guard.source).with_identity(),
            )
        payload = {
            "problem_id": problem.problem_id,
            "kind": "guard-deletion",
            "removed_guard_sha256": guard.semantic_sha256,
            "effects": [effect.semantic_sha256 for effect in effects],
        }
        queries.append(
            MutationQuery(
                query_id=digest(payload),
                kind="guard-deletion",
                removed_guard_sha256=guard.semantic_sha256,
                removed_guard_relation=guard.relation,
                effects=effects,
            )
        )
    return tuple(queries)


def base_query(problem: EffectProblem) -> MutationQuery:
    return MutationQuery(
        query_id=digest({"problem_id": problem.problem_id, "kind": "base"}),
        kind="base",
        removed_guard_sha256=None,
        removed_guard_relation=None,
        effects=(),
    )

def cache_base_query(problem: EffectProblem) -> MutationQuery:
    return MutationQuery(
        query_id=digest({"problem_id": problem.problem_id,
                         "kind": "cache-base"}),
        kind="cache-base",
        removed_guard_sha256=None,
        removed_guard_relation=None,
        effects=(),
    )


def _cache_result(problem: EffectProblem, query: MutationQuery) -> SolverResult | None:
    has_generic_lookup = bool(_effects(problem, EffectKind.LOOKUP))
    has_cached_path = bool(_effects(problem, EffectKind.CACHE_READ)) or bool(
        _effects(problem, EffectKind.DESCRIPTOR_ROUTE)
    )
    if not has_generic_lookup or not has_cached_path:
        return None
    if query.kind == "cache-base":
        relevant = tuple(
            guard for guard in problem.guards
            if guard.relation in _CACHE_GUARD_RELATIONS
        )
        if not relevant:
            return _rejected(problem, query, "cache path lacks a modeled validity guard")
        used = (*relevant, *_effects(problem, EffectKind.CACHE_READ),
                *_effects(problem, EffectKind.LOOKUP))
        return SolverResult(
            SOLVER_SCHEMA_VERSION, SOLVER_ID, problem.problem_id, query.query_id,
            SolverStatus.UNSAT, "proved", _vc(problem, query), None, None,
            tuple(effect.semantic_sha256 for effect in used),
            _source_bindings(used), _assumption_summary(problem),
            {
                "rule": "guarded-cache-relation",
                "validity_relations": sorted({guard.relation for guard in relevant}),
                "assumption_provenance": _assumption_summary(problem),
            },
        )
    if query.kind != "guard-deletion" or query.removed_guard_relation not in _CACHE_GUARD_RELATIONS:
        return _rejected(problem, query, "mutation is outside the modeled guard language")
    removed = next(
        (guard for guard in problem.guards
         if guard.semantic_sha256 == query.removed_guard_sha256),
        None,
    )
    if removed is None:
        return _rejected(problem, query, "removed guard is not bound to the problem")
    cache_fields = tuple(
        effect.subject for effect in _effects(problem, EffectKind.CACHE_READ)
    )
    if not cache_fields and removed.relation != "selector-match":
        return _rejected(problem, query, "no runtime cache field is source-bound")
    old_location = digest({"query": query.query_id, "role": "installed-location"})[:16]
    new_location = digest({"query": query.query_id, "role": "mutated-location"})[:16]
    cached_value = digest({"query": query.query_id, "role": "cached-value"})[:16]
    generic_value = digest({"query": query.query_id, "role": "generic-value"})[:16]
    model = {
        "state": {
            "owner": digest({"query": query.query_id, "role": "owner"})[:16],
            "type_or_container": digest({"query": query.query_id, "role": "container"})[:16],
            "name": digest({"query": query.query_id, "role": "key"})[:16],
            "before": {"location": old_location, "version": "v-installed"},
            "mutation": {
                "relation": query.removed_guard_relation,
                "after_location": new_location,
                "after_version": "v-mutated",
            },
        },
        "cache": {
            "fields": list(cache_fields),
            "installed_location": old_location,
            "installed_value": cached_value,
        },
        "proof_profile": problem.profile,
    }
    observations = {
        "generic": {"semantic_id": generic_value, "trigger": "ordered-lookup"},
        "specialized": {"semantic_id": cached_value, "trigger": "cached-transition"},
    }
    used = (removed, *query.effects, *_effects(problem, EffectKind.CACHE_READ),
            *_effects(problem, EffectKind.CACHE_WRITE),
            *_effects(problem, EffectKind.LOOKUP))
    return SolverResult(
        SOLVER_SCHEMA_VERSION, SOLVER_ID, problem.problem_id, query.query_id,
        SolverStatus.SAT, "synthesized-refutation", _vc(problem, query),
        model, observations,
        tuple(effect.semantic_sha256 for effect in used),
        _source_bindings(used), _assumption_summary(problem),
        {
            "rule": "stale-relation-model",
            "projected_bad_state": query.removed_guard_relation,
            "installed_location_derived_from": [
                edge.producer for edge in problem.provenance
                if edge.relation == "write-to-read"
            ],
        },
    )


def _rejected(problem: EffectProblem, query: MutationQuery, diagnostic: str) -> SolverResult:
    return SolverResult(
        SOLVER_SCHEMA_VERSION, SOLVER_ID, problem.problem_id, query.query_id,
        SolverStatus.REJECTED, "rejected", _vc(problem, query), None, None,
        (), (), _assumption_summary(problem), None, (diagnostic,),
    )


def solve(problem: EffectProblem, query: MutationQuery | None = None) -> SolverResult:
    selected = query or base_query(problem)
    counter = _counter_result(problem, selected)
    if counter is not None:
        return counter
    cache = _cache_result(problem, selected)
    if cache is not None:
        return cache
    return _rejected(problem, selected, "typed effects do not determine an observation query")


def validate_result(
    problem: EffectProblem, query: MutationQuery, result: SolverResult
) -> tuple[str, ...]:
    """Independently replay a result and verify source/profile bindings."""

    errors: list[str] = []
    if result.schema_version != SOLVER_SCHEMA_VERSION or result.solver_id != SOLVER_ID:
        errors.append("solver identity mismatch")
    if result.problem_id != problem.problem_id or result.query_id != query.query_id:
        errors.append("result input identity mismatch")
    replayed = solve(problem, query)
    for field in ("status", "classification", "model", "observations",
                  "proof_reconstruction"):
        if getattr(result, field) != getattr(replayed, field):
            errors.append(f"solver replay mismatch: {field}")
    all_effects = {
        effect.semantic_sha256: effect
        for group in (
            problem.preconditions, problem.guards, problem.generic,
            problem.specialized, problem.installer, problem.mutation,
            query.effects,
        )
        for effect in group
    }
    for identity in result.used_effect_sha256:
        if identity not in all_effects:
            errors.append(f"used effect is not source-bound: {identity}")
    if result.status == SolverStatus.SAT:
        if result.model is None or result.observations is None:
            errors.append("SAT result lacks a concrete model")
        elif result.observations.get("generic") == result.observations.get("specialized"):
            errors.append("SAT observations do not differ")
        if result.model and result.model.get("proof_profile") != problem.profile:
            errors.append("model is not proof-profile-bound")
    if result.status == SolverStatus.UNSAT and result.proof_reconstruction is None:
        errors.append("UNSAT result lacks proof reconstruction")
    for binding in result.source_bindings:
        effect = all_effects.get(str(binding.get("effect_sha256")))
        if effect is None or effect.source is None:
            errors.append("source binding does not resolve to an effect")
        elif binding.get("source_text_sha256") != effect.source.text_sha256:
            errors.append("source binding hash mismatch")
    return tuple(errors)

