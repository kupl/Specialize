from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any


SCHEMA_VERSION = 11


@dataclass(frozen=True)
class SourceRef:
    cpython_version: str
    commit: str
    file: str
    line: int


@dataclass(frozen=True)
class StackSlot:
    name: str
    size: str
    peek: bool
    used: bool


@dataclass(frozen=True)
class StackEffect:
    inputs: tuple[StackSlot, ...]
    outputs: tuple[StackSlot, ...]


@dataclass(frozen=True)
class CacheEntry:
    name: str
    size: int


@dataclass(frozen=True)
class StateCounterAccess:
    """One source-extracted direct access to an interpreter state counter."""

    target: str
    access_kind: str
    delta: int
    condition: str
    source_line: int
    statement_sha256: str


@dataclass(frozen=True)
class UopPart:
    kind: str
    name: str
    source_line: int
    annotations: tuple[str, ...]
    stack: StackEffect
    caches: tuple[CacheEntry, ...]
    body_sha256: str = ""
    state_counter_accesses: tuple[StateCounterAccess, ...] = ()
    # Token-normalized source is retained alongside the digest so downstream
    # consistency checks can distinguish harmless local alpha-renaming from a
    # changed helper, field, operator, exit, or runtime effect.
    body_text: str = ""


@dataclass(frozen=True)
class SkipPart:
    kind: str
    name: str
    size: int


@dataclass(frozen=True)
class FlushPart:
    """A cases-generator stack materialization boundary inside a macro."""

    kind: str


@dataclass(frozen=True)
class GuardAtom:
    uop: str
    exit_kind: str
    condition: str
    predicate: str | None
    operands: tuple[str, ...]
    # Ordinal offsets in the cases-generator's logical slot list.  These are
    # sufficient for fixed-width stacks and retained for existing backends.
    stack_offsets: tuple[int, ...]
    # Physical stack offsets after expanding variable-width slots such as
    # [args[oparg]].  Expressions are the authoritative representation for
    # parameterized CALL-family layouts.
    stack_offset_expressions: tuple[str, ...]
    source_line: int
    predicate_semantic_id: str | None = None
    predicate_semantic_sha256: str | None = None
    # Direct structure-member conditions have their own typed catalog.  They
    # are not fabricated as C predicate calls and therefore remain separate
    # from ``predicate_semantic_*``.
    condition_semantic_id: str | None = None
    condition_semantic_sha256: str | None = None
    # A guard uop can keep more stack values live than the predicate itself
    # consumes.  Keep the legacy uop-wide footprint above, but bind catalog
    # semantics to these predicate-local definition/use edges.
    predicate_operands: tuple[str, ...] = ()
    predicate_logical_bindings: tuple[str, ...] = ()
    predicate_physical_bindings: tuple[str, ...] = ()


@dataclass(frozen=True)
class ExitCondition:
    uop: str
    exit_kind: str
    condition: str
    classification: str
    source_line: int


@dataclass(frozen=True)
class RuntimeEffect:
    uop: str
    primitive: str
    condition: str | None
    classification: str
    source_line: int


@dataclass(frozen=True)
class ActionPrecondition:
    """One explicit source assertion required by a fast-action uop.

    ``operands`` preserves the local names used by the assertion while
    ``stack_operands`` records the result of following simple local aliases
    back to the cases-generator stack inputs.  The logical and physical
    offsets make that binding independent of source variable spelling.

    Unknown assertions are preserved with ``semantic_kind="unresolved"``.
    A proof template must reject them unless it has an explicit meaning for
    the predicate; silently dropping a new assertion would make the derived
    guard-sufficiency theorem unsound.
    """

    predicate: str | None
    condition: str
    semantic_kind: str
    operands: tuple[str, ...]
    stack_operands: tuple[str, ...]
    stack_offsets: tuple[int, ...]
    stack_offset_expressions: tuple[str, ...]
    source_line: int
    predicate_semantic_id: str | None = None
    predicate_semantic_sha256: str | None = None


@dataclass(frozen=True)
class FastAction:
    kind: str
    uop: str
    helper: str | None
    semantic_operation: str | None
    inputs: tuple[str, ...]
    outputs: tuple[str, ...]
    source_line: int
    body: str
    trusted_contract: str
    preconditions: tuple[ActionPrecondition, ...] = ()


@dataclass(frozen=True)
class DeoptEdge:
    target: str
    reason: str


@dataclass(frozen=True)
class SpecializationRule:
    schema_version: int
    name: str
    opcode: int
    family: str
    source: SourceRef
    parts: tuple[UopPart | SkipPart | FlushPart, ...]
    exits: tuple[ExitCondition, ...]
    runtime_effects: tuple[RuntimeEffect, ...]
    guards: tuple[GuardAtom, ...]
    fast_action: FastAction
    deopt: DeoptEdge

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
