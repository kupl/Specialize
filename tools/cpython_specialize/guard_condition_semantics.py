"""Typed semantics for guard conditions that are not predicate calls.

The predicate catalog covers source forms such as ``PyLong_CheckExact(x)``.
Some CPython guards instead compare a typed structure member directly.  This
module recognizes those expressions by syntax and records the meaning of the
*successful* guard path (the negation of ``EXIT_IF``/``DEOPT_IF``), without
using an opcode, macro, or uop name as a selector.

Only reviewed members are admitted.  An unknown member comparison remains
unresolved and therefore fails closed in the proof-effect grammar.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
import hashlib
import json
import re


GUARD_CONDITION_SEMANTIC_SCHEMA_VERSION = 1


class GuardConditionSemanticError(ValueError):
    pass


@dataclass(frozen=True)
class GuardConditionSemanticEntry:
    entry_id: str
    member: str
    member_kind: str
    successful_relation: str
    rocq_predicate: str
    semantic_kind: str
    source_contexts: tuple[str, ...] = ("guard",)

    @property
    def semantic_sha256(self) -> str:
        payload = {
            "schema_version": GUARD_CONDITION_SEMANTIC_SCHEMA_VERSION,
            **asdict(self),
        }
        return hashlib.sha256(
            json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest()


@dataclass(frozen=True)
class GuardConditionSemanticBinding:
    entry_id: str
    semantic_sha256: str
    semantic_kind: str
    source_context: str
    member: str
    successful_relation: str


_MEMBER_NULL_COMPARISON = re.compile(
    r"^[A-Za-z_][A-Za-z0-9_]*\s*->\s*"
    r"(?P<member>[A-Za-z_][A-Za-z0-9_]*)\s*"
    r"(?P<operator>==|!=)\s*NULL$"
)

_MEMBER_INTEGER_COMPARISON = re.compile(
    r"^[A-Za-z_][A-Za-z0-9_]*\s*->\s*"
    r"(?P<member>[A-Za-z_][A-Za-z0-9_]*)\s*"
    r"(?P<operator><=)\s*(?P<bound>-?[0-9]+)$"
)


_ENTRIES = (
    GuardConditionSemanticEntry(
        entry_id="cpython.guard.virtual-iteritem-slot-absent.v1",
        member="_tp_iteritem",
        member_kind="PyTypeObject iterator-item function pointer",
        successful_relation="null",
        rocq_predicate="virtual_iteritem_slot_absent",
        semantic_kind="virtual-iteritem-slot-absent",
    ),
    GuardConditionSemanticEntry(
        entry_id="cpython.guard.virtual-iteritem-slot-present.v1",
        member="_tp_iteritem",
        member_kind="PyTypeObject iterator-item function pointer",
        successful_relation="nonnull",
        rocq_predicate="virtual_iteritem_slot_present",
        semantic_kind="virtual-iteritem-slot",
    ),
    GuardConditionSemanticEntry(
        entry_id="cpython.guard.python-recursion-budget-available.v1",
        member="py_recursion_remaining",
        member_kind="PyThreadState Python-frame recursion counter",
        successful_relation="greater-than-one",
        rocq_predicate="python_recursion_budget_available",
        semantic_kind="recursion-budget",
    ),
)


_BY_KEY = {
    (entry.member, entry.successful_relation): entry for entry in _ENTRIES
}
_BY_ID = {entry.entry_id: entry for entry in _ENTRIES}
if len(_BY_KEY) != len(_ENTRIES) or len(_BY_ID) != len(_ENTRIES):
    raise GuardConditionSemanticError(
        "duplicate guard-condition semantic catalog entry"
    )


def bind_guard_condition_semantics(
    condition: str,
    exit_kind: str,
    *,
    source_context: str = "guard",
) -> GuardConditionSemanticBinding | None:
    """Bind a direct member/null comparison to its successful-path meaning."""

    normalized = " ".join(condition.split())
    if exit_kind not in {"EXIT_IF", "DEOPT_IF"}:
        raise GuardConditionSemanticError(
            f"unsupported guard exit for member/null comparison: {exit_kind}"
        )
    match = _MEMBER_NULL_COMPARISON.fullmatch(normalized)
    if match is not None:
        # Both CPython primitives leave the specialized path when the
        # rendered condition is true.  The continuing path therefore has the
        # opposite relation.
        successful_relation = (
            "null" if match.group("operator") == "!=" else "nonnull"
        )
    else:
        match = _MEMBER_INTEGER_COMPARISON.fullmatch(normalized)
        if match is None:
            return None
        if (
            match.group("operator") != "<="
            or match.group("bound") != "1"
        ):
            return None
        successful_relation = "greater-than-one"
    entry = _BY_KEY.get((match.group("member"), successful_relation))
    if entry is None:
        return None
    if source_context not in entry.source_contexts:
        raise GuardConditionSemanticError(
            f"{entry.entry_id} is not registered for {source_context}"
        )
    return GuardConditionSemanticBinding(
        entry_id=entry.entry_id,
        semantic_sha256=entry.semantic_sha256,
        semantic_kind=entry.semantic_kind,
        source_context=source_context,
        member=entry.member,
        successful_relation=entry.successful_relation,
    )


def validate_guard_condition_semantic_binding(
    condition: str,
    exit_kind: str,
    binding: GuardConditionSemanticBinding,
) -> None:
    try:
        entry = _BY_ID[binding.entry_id]
    except KeyError as error:
        raise GuardConditionSemanticError(
            f"unknown guard-condition semantic id: {binding.entry_id}"
        ) from error
    rebuilt = bind_guard_condition_semantics(
        condition,
        exit_kind,
        source_context=binding.source_context,
    )
    if (
        rebuilt != binding
        or binding.semantic_sha256 != entry.semantic_sha256
        or binding.semantic_kind != entry.semantic_kind
    ):
        raise GuardConditionSemanticError(
            f"guard-condition semantic binding drift: {binding.entry_id}"
        )
