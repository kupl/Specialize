from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from .extractor import analyze_cpython, extract_from_session
from .ir import FlushPart, GuardAtom, SkipPart, SpecializationRule, UopPart
from .legacy_rocq_codegen import has_legacy_rocq_backend
from .verification_status import known_verification_failure_region


PATTERN_SCHEMA_VERSION = 5


@dataclass(frozen=True)
class GuardShape:
    exit_kind: str
    predicate: str | None
    expression: str | None
    stack_offsets: tuple[int, ...]
    stack_offset_expressions: tuple[str, ...]


@dataclass(frozen=True)
class PatternSignature:
    family: str
    action_kind: str
    semantic_boundary: str
    helper_family: str | None
    guard_shape: tuple[GuardShape, ...]
    stack_shape: tuple[str, ...]
    exit_profile: tuple[str, ...]
    runtime_effect_profile: tuple[str, ...]


@dataclass(frozen=True)
class PatternMember:
    name: str
    opcode: int
    source_line: int
    helper: str | None
    semantic_operation: str | None
    trusted_contract: str
    semantic_backend: str


@dataclass(frozen=True)
class SpecializationPattern:
    pattern_id: str
    signature: PatternSignature
    member_count: int
    registered_members: int
    refuted_members: int
    open_members: int
    members: tuple[PatternMember, ...]


@dataclass(frozen=True)
class PatternReport:
    schema_version: int
    cpython_version: str
    commit: str
    source_file: str
    total_specializations: int
    total_patterns: int
    reusable_patterns: int
    specializations_in_reusable_patterns: int
    patterns: tuple[SpecializationPattern, ...]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _helper_family(rule: SpecializationRule) -> str | None:
    helper = rule.fast_action.helper
    if helper is None:
        return None
    if helper in {
        "_PyCompactLong_Add",
        "_PyCompactLong_Multiply",
        "_PyCompactLong_Subtract",
    }:
        # These helpers share the same exact-compact-int binary contract
        # schema.  The concrete operation remains visible on PatternMember.
        return "_PyCompactLong_<binary-op>"
    return helper


def _semantic_boundary(rule: SpecializationRule) -> str:
    if rule.fast_action.helper is not None:
        return "helper-call"
    if rule.fast_action.kind == "macro":
        return "expanded-macro"
    return "direct-uop"


def _guard_shape(guard: GuardAtom) -> GuardShape:
    # A recognized predicate is the stable semantic part of a guard.  For a
    # compound expression the complete condition is retained, preventing two
    # unrelated cache/layout checks from being grouped accidentally.
    return GuardShape(
        exit_kind=guard.exit_kind,
        predicate=guard.predicate,
        expression=None if guard.predicate is not None else guard.condition,
        stack_offsets=guard.stack_offsets,
        stack_offset_expressions=guard.stack_offset_expressions,
    )


def _slot_shape(size: str, peek: bool, used: bool) -> str:
    return f"size={size};peek={str(peek).lower()};used={str(used).lower()}"


def _uop_stack_shape(part: UopPart) -> str:
    inputs = ",".join(
        _slot_shape(slot.size, slot.peek, slot.used) for slot in part.stack.inputs
    )
    outputs = ",".join(
        _slot_shape(slot.size, slot.peek, slot.used) for slot in part.stack.outputs
    )
    # Deliberately omit the uop and variable names.  This records the stack
    # protocol while allowing operation-specific uops to share a template.
    caches = ",".join(str(cache.size) for cache in part.caches)
    return f"uop:cache[{caches}]:in[{inputs}]:out[{outputs}]"


def _stack_shape(rule: SpecializationRule) -> tuple[str, ...]:
    result: list[str] = []
    for part in rule.parts:
        if isinstance(part, UopPart):
            result.append(_uop_stack_shape(part))
        elif isinstance(part, SkipPart):
            result.append(f"skip:{part.size}")
        elif isinstance(part, FlushPart):
            result.append("flush")
        else:  # pragma: no cover - the IR union is intentionally exhaustive.
            raise TypeError(f"unknown specialization part: {type(part).__name__}")
    return tuple(result)


def signature_for_rule(rule: SpecializationRule) -> PatternSignature:
    return PatternSignature(
        family=rule.family,
        action_kind=rule.fast_action.kind,
        semantic_boundary=_semantic_boundary(rule),
        helper_family=_helper_family(rule),
        guard_shape=tuple(_guard_shape(guard) for guard in rule.guards),
        stack_shape=_stack_shape(rule),
        exit_profile=tuple(
            f"{exit_condition.exit_kind}:{exit_condition.classification}"
            for exit_condition in rule.exits
        ),
        runtime_effect_profile=tuple(
            f"{effect.primitive}:{effect.classification}"
            for effect in rule.runtime_effects
        ),
    )


def _signature_key(signature: PatternSignature) -> str:
    return json.dumps(asdict(signature), sort_keys=True, separators=(",", ":"))


def _pattern_id(signature: PatternSignature) -> str:
    digest = hashlib.sha256(_signature_key(signature).encode()).hexdigest()[:12]
    return f"pattern-{digest}"


def _member(rule: SpecializationRule) -> PatternMember:
    failure_region = known_verification_failure_region(rule.name)
    return PatternMember(
        name=rule.name,
        opcode=rule.opcode,
        source_line=rule.source.line,
        helper=rule.fast_action.helper,
        semantic_operation=rule.fast_action.semantic_operation,
        trusted_contract=rule.fast_action.trusted_contract,
        semantic_backend=(
            "registered"
            if has_legacy_rocq_backend(rule.name)
            else "refuted" if failure_region is not None else "open"
        ),
    )


def build_pattern_report(cpython_root: Path) -> PatternReport:
    session = analyze_cpython(cpython_root)
    grouped: dict[PatternSignature, list[SpecializationRule]] = {}
    for name in session.specialization_names():
        rule = extract_from_session(session, name)
        grouped.setdefault(signature_for_rule(rule), []).append(rule)

    patterns: list[SpecializationPattern] = []
    for signature, rules in grouped.items():
        members = tuple(_member(rule) for rule in sorted(rules, key=lambda item: item.name))
        registered_members = sum(
            member.semantic_backend == "registered" for member in members
        )
        refuted_members = sum(
            member.semantic_backend == "refuted" for member in members
        )
        patterns.append(
            SpecializationPattern(
                pattern_id=_pattern_id(signature),
                signature=signature,
                member_count=len(members),
                registered_members=registered_members,
                refuted_members=refuted_members,
                open_members=len(members) - registered_members - refuted_members,
                members=members,
            )
        )

    ordered = tuple(sorted(patterns, key=lambda pattern: pattern.pattern_id))
    if len({pattern.pattern_id for pattern in ordered}) != len(ordered):
        raise RuntimeError("specialization pattern id collision")
    reusable = tuple(pattern for pattern in ordered if pattern.member_count > 1)
    return PatternReport(
        schema_version=PATTERN_SCHEMA_VERSION,
        cpython_version=session.cpython_version,
        commit=session.commit,
        source_file="Python/bytecodes.c",
        total_specializations=sum(pattern.member_count for pattern in ordered),
        total_patterns=len(ordered),
        reusable_patterns=len(reusable),
        specializations_in_reusable_patterns=sum(
            pattern.member_count for pattern in reusable
        ),
        patterns=ordered,
    )
