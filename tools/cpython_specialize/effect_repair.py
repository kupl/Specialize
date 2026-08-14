"""Guard/invariant repair synthesis over the common typed predicate language."""

from __future__ import annotations

from dataclasses import asdict, dataclass
import difflib
from pathlib import Path
import re
from typing import Any, Iterable

from .effect_ir import Effect, EffectKind, EffectProblem, digest
from .effect_lowering import EffectLoweringError, _specialized_effects
from .effect_solver import MutationQuery, SolverResult, SolverStatus
from .extractor import ExtractionError, ExtractionSession, extract_from_session
from .ir import SpecializationRule, UopPart


REPAIR_SCHEMA_VERSION = 1
REPAIR_LANGUAGE_ID = "typed-source-predicate-and-invariant.v1"


@dataclass(frozen=True)
class SourcePredicateCandidate:
    extractor_key: str
    predicate: Effect
    source_rule_sha256: str


@dataclass(frozen=True)
class RepairCandidate:
    schema_version: int
    language_id: str
    candidate_id: str
    repair_kind: str
    predicate_sha256: str
    extractor_key: str | None
    bad_state_projection: str
    placement: str
    placement_source_line: int | None
    prefix_effect_safe: bool
    alternative_invariant_repair: str | None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class EffectRepairError(RuntimeError):
    pass


def source_predicate_catalog(
    session: ExtractionSession,
) -> tuple[SourcePredicateCandidate, ...]:
    """Discover candidates from source guards without a failure/opcode table."""

    entries: list[SourcePredicateCandidate] = []
    seen: set[tuple[str, str]] = set()
    for name in session.specialization_names():
        try:
            rule = extract_from_session(session, name)
            _, guards_and_deopts = _specialized_effects(session, rule)
        except (ExtractionError, EffectLoweringError):
            continue
        guards = [
            effect for effect in guards_and_deopts
            if effect.kind == EffectKind.GUARD_PREDICATE
        ]
        for exit_condition, guard in zip(rule.exits, guards, strict=False):
            key = (exit_condition.uop, guard.semantic_sha256)
            if key in seen:
                continue
            seen.add(key)
            entries.append(
                SourcePredicateCandidate(
                    extractor_key=exit_condition.uop,
                    predicate=guard,
                    source_rule_sha256=digest(
                        {
                            "commit": session.commit,
                            "source": asdict(rule.source),
                            "part_hashes": [
                                part.body_sha256 for part in rule.parts
                                if isinstance(part, UopPart)
                            ],
                        }
                    ),
                )
            )
    return tuple(
        sorted(entries, key=lambda item: (
            item.predicate.subject, item.predicate.relation or "",
            str(item.predicate.value), item.extractor_key,
        ))
    )


def _counter_candidate_covers_bad_region(
    candidate: Effect, boundary: Effect
) -> bool:
    if candidate.subject != boundary.subject:
        return False
    if not isinstance(candidate.value, int) or not isinstance(boundary.value, int):
        return False
    relation = str(boundary.relation)
    if relation == "pre-le" and candidate.relation == "gt":
        return candidate.value >= boundary.value
    if relation == "pre-lt" and candidate.relation == "ge":
        return candidate.value >= boundary.value
    if relation == "pre-ge" and candidate.relation == "lt":
        return candidate.value <= boundary.value
    if relation == "pre-gt" and candidate.relation == "le":
        return candidate.value <= boundary.value
    return False


def synthesize_repairs(
    problem: EffectProblem,
    query: MutationQuery,
    result: SolverResult,
    catalog: Iterable[SourcePredicateCandidate],
) -> tuple[RepairCandidate, ...]:
    if result.status != SolverStatus.SAT or result.model is None:
        return ()
    boundaries = tuple(
        effect for effect in problem.generic
        if effect.kind == EffectKind.CONDITIONAL_RAISE
    )
    candidates: list[RepairCandidate] = []
    if len(boundaries) == 1 and query.kind == "base":
        boundary = boundaries[0]
        placement_line = _first_transition_source_line(problem)
        matching = [
            entry for entry in catalog
            if _counter_candidate_covers_bad_region(entry.predicate, boundary)
        ]
        matching.sort(
            key=lambda entry: (
                abs(int(entry.predicate.value) - int(boundary.value)),
                entry.extractor_key,
            )
        )
        for entry in matching[:3]:
            payload = {
                "problem_id": problem.problem_id,
                "query_id": query.query_id,
                "predicate": entry.predicate.semantic_sha256,
                "kind": "local-guard",
            }
            candidates.append(
                RepairCandidate(
                    REPAIR_SCHEMA_VERSION, REPAIR_LANGUAGE_ID,
                    digest(payload), "local-guard",
                    entry.predicate.semantic_sha256, entry.extractor_key,
                    f"not({boundary.relation} {boundary.value})",
                    "before-first-unchecked-transition",
                    placement_line, _prefix_safe(problem, placement_line), None,
                )
            )
        return tuple(candidates)

    removed = next(
        (guard for guard in problem.guards
         if guard.semantic_sha256 == query.removed_guard_sha256),
        None,
    )
    if removed is None:
        return ()
    alternative = None
    if removed.relation == "version-eq":
        alternative = "strengthen-installer-or-mutator-invalidation-invariant"
    payload = {
        "problem_id": problem.problem_id,
        "query_id": query.query_id,
        "predicate": removed.semantic_sha256,
        "kind": "local-guard",
    }
    return (
        RepairCandidate(
            REPAIR_SCHEMA_VERSION, REPAIR_LANGUAGE_ID, digest(payload),
            "local-guard", removed.semantic_sha256, None,
            str(query.removed_guard_relation), "restore-runtime-validity-check",
            None, True, alternative,
        ),
    )


def _first_transition_source_line(problem: EffectProblem) -> int | None:
    return next(
        (effect.source.start_line
        for effect in problem.specialized
        if effect.kind in {EffectKind.COUNTER_ADD,
                           EffectKind.UNCHECKED_TRANSITION}
        and effect.source is not None),
        None,
    )


def _prefix_safe(problem: EffectProblem, placement_line: int | None) -> bool:
    if placement_line is None:
        return False
    changing_lines = tuple(
        effect.source.start_line for effect in problem.specialized
        if effect.kind in {EffectKind.COUNTER_ADD,
                           EffectKind.UNCHECKED_TRANSITION}
        and effect.source is not None
    )
    return bool(changing_lines) and placement_line == changing_lines[0]


def render_guard_patch(
    cpython_root: Path,
    rule: SpecializationRule,
    candidate: RepairCandidate,
) -> str:
    if candidate.repair_kind != "local-guard" or not candidate.extractor_key:
        raise EffectRepairError("candidate is not a materializable source guard")
    transition = next(
        (
            part.name for part in rule.parts
            if isinstance(part, UopPart)
            and part.source_line == candidate.placement_source_line
        ),
        None,
    )
    if transition is None:
        raise EffectRepairError("target has no source-extracted state transition")
    path = cpython_root / rule.source.file
    original = path.read_text().splitlines(keepends=True)
    start_pattern = re.compile(rf"^\s*macro\({re.escape(rule.name)}\)\s*=")
    start = next((index for index, line in enumerate(original)
                  if start_pattern.search(line)), None)
    if start is None:
        raise EffectRepairError("target macro definition not found")
    end = next((index for index in range(start, len(original))
                if ";" in original[index]), None)
    if end is None:
        raise EffectRepairError("target macro terminator not found")
    transition_line = next(
        (index for index in range(start, end + 1)
         if re.search(rf"\b{re.escape(transition)}\b", original[index])),
        None,
    )
    if transition_line is None:
        raise EffectRepairError("transition part not found in macro")
    if any(candidate.extractor_key in original[index]
           for index in range(start, end + 1)):
        return ""
    indent = re.match(r"\s*", original[transition_line]).group()
    modified = list(original)
    modified.insert(
        transition_line,
        f"{indent}{candidate.extractor_key} +\n",
    )
    return "".join(
        difflib.unified_diff(
            original, modified,
            fromfile=f"a/{rule.source.file}",
            tofile=f"b/{rule.source.file}",
        )
    )


def patched_source_text(
    cpython_root: Path,
    rule: SpecializationRule,
    candidate: RepairCandidate,
) -> str:
    """Materialize the same edit in memory for parser/re-extraction tests."""

    patch = render_guard_patch(cpython_root, rule, candidate)
    if not patch:
        return (cpython_root / rule.source.file).read_text()
    lines = (cpython_root / rule.source.file).read_text().splitlines(keepends=True)
    transition = next(
        part.name for part in rule.parts
        if isinstance(part, UopPart)
        and part.source_line == candidate.placement_source_line
    )
    start = next(index for index, line in enumerate(lines)
                 if re.search(rf"^\s*macro\({re.escape(rule.name)}\)\s*=", line))
    end = next(index for index in range(start, len(lines)) if ";" in lines[index])
    insertion = next(index for index in range(start, end + 1)
                     if re.search(rf"\b{re.escape(transition)}\b", lines[index]))
    indent = re.match(r"\s*", lines[insertion]).group()
    lines.insert(insertion, f"{indent}{candidate.extractor_key} +\n")
    return "".join(lines)

