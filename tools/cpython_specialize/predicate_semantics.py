"""Typed, fail-closed semantic catalog for extracted C predicates."""

from __future__ import annotations

from dataclasses import asdict, dataclass
import hashlib
import json
import re
from typing import Iterable


class PredicateSemanticError(ValueError):
    pass


@dataclass(frozen=True)
class PredicateSemanticEntry:
    entry_id: str
    c_predicate: str
    arity: int
    operand_kind: str
    rocq_predicate: str
    semantic_kind: str
    logical_binding_constraint: str
    physical_binding_constraint: str
    source_contexts: tuple[str, ...]

    @property
    def semantic_sha256(self) -> str:
        payload = json.dumps(
            asdict(self), sort_keys=True, separators=(",", ":")
        )
        return hashlib.sha256(payload.encode()).hexdigest()


@dataclass(frozen=True)
class PredicateSemanticBinding:
    entry_id: str
    semantic_sha256: str
    c_predicate: str
    arity: int
    source_context: str
    operands: tuple[str, ...]
    logical_bindings: tuple[str, ...]
    physical_bindings: tuple[str, ...]


class PredicateSemanticCatalog:
    def __init__(self, entries: Iterable[PredicateSemanticEntry]) -> None:
        by_key: dict[tuple[str, int], PredicateSemanticEntry] = {}
        by_name: dict[str, PredicateSemanticEntry] = {}
        by_id: dict[str, PredicateSemanticEntry] = {}
        for entry in entries:
            key = (entry.c_predicate, entry.arity)
            if key in by_key and by_key[key] != entry:
                raise PredicateSemanticError(
                    f"conflicting semantics for {entry.c_predicate}/{entry.arity}"
                )
            previous = by_name.get(entry.c_predicate)
            if previous is not None and previous.arity != entry.arity:
                raise PredicateSemanticError(
                    f"conflicting arity for {entry.c_predicate}: "
                    f"{previous.arity} != {entry.arity}"
                )
            if entry.entry_id in by_id and by_id[entry.entry_id] != entry:
                raise PredicateSemanticError(
                    f"duplicate predicate catalog id: {entry.entry_id}"
                )
            by_key[key] = entry
            by_name[entry.c_predicate] = entry
            by_id[entry.entry_id] = entry
        self._by_key = by_key
        self._by_name = by_name
        self._by_id = by_id

    def resolve(
        self, predicate: str | None, arity: int, source_context: str
    ) -> PredicateSemanticEntry | None:
        if predicate is None:
            return None
        named = self._by_name.get(predicate)
        if named is not None and named.arity != arity:
            raise PredicateSemanticError(
                f"catalog arity mismatch for {predicate}: {arity} != {named.arity}"
            )
        entry = self._by_key.get((predicate, arity))
        if entry is None:
            return None
        if source_context not in entry.source_contexts:
            raise PredicateSemanticError(
                f"{predicate}/{arity} is not registered for {source_context}"
            )
        return entry

    def bind(
        self,
        *,
        predicate: str | None,
        arity: int,
        source_context: str,
        operands: tuple[str, ...],
        logical_bindings: tuple[str, ...],
        physical_bindings: tuple[str, ...],
    ) -> PredicateSemanticBinding | None:
        entry = self.resolve(predicate, arity, source_context)
        if entry is None:
            return None
        if len(operands) != arity or len(logical_bindings) != arity:
            raise PredicateSemanticError(
                f"bad logical binding for {predicate}/{arity}"
            )
        if source_context in {"guard", "fast-action-assert"}:
            contextual_guard = (
                source_context == "guard"
                and entry.physical_binding_constraint.startswith(
                    "zero or one"
                )
                and not physical_bindings
            )
            if not contextual_guard and (
                len(physical_bindings) != arity
                or any(not item for item in physical_bindings)
            ):
                raise PredicateSemanticError(
                    f"bad physical stack binding for {predicate}/{arity}"
                )
        elif physical_bindings:
            raise PredicateSemanticError(
                f"installation binding for {predicate}/{arity} must be source-local"
            )
        return PredicateSemanticBinding(
            entry_id=entry.entry_id,
            semantic_sha256=entry.semantic_sha256,
            c_predicate=entry.c_predicate,
            arity=entry.arity,
            source_context=source_context,
            operands=operands,
            logical_bindings=logical_bindings,
            physical_bindings=physical_bindings,
        )

    def entry(self, entry_id: str) -> PredicateSemanticEntry:
        try:
            return self._by_id[entry_id]
        except KeyError as error:
            raise PredicateSemanticError(
                f"unknown predicate catalog id: {entry_id}"
            ) from error

    def unique_entry_for_semantics(
        self, semantic_kind: str, source_context: str
    ) -> PredicateSemanticEntry:
        """Resolve one reviewed spelling from meaning, not source identity.

        Contract construction uses this direction so an extracted catalog id
        cannot select its own expected atom. Ambiguous semantic spellings are
        rejected until the contract states which distinction is relevant.
        """

        candidates = tuple(
            entry
            for entry in self._by_id.values()
            if entry.semantic_kind == semantic_kind
            and source_context in entry.source_contexts
        )
        if len(candidates) != 1:
            raise PredicateSemanticError(
                f"{semantic_kind!r} has {len(candidates)} reviewed predicates "
                f"for {source_context}, expected exactly one"
            )
        return candidates[0]

    def validate_binding(self, binding: PredicateSemanticBinding) -> None:
        entry = self.entry(binding.entry_id)
        if (
            binding.c_predicate != entry.c_predicate
            or binding.arity != entry.arity
            or binding.semantic_sha256 != entry.semantic_sha256
        ):
            raise PredicateSemanticError(
                f"predicate semantic binding drift: {binding.entry_id}"
            )
        rebuilt = self.bind(
            predicate=binding.c_predicate,
            arity=binding.arity,
            source_context=binding.source_context,
            operands=binding.operands,
            logical_bindings=binding.logical_bindings,
            physical_bindings=binding.physical_bindings,
        )
        if rebuilt != binding:
            raise PredicateSemanticError(
                f"predicate semantic operand binding drift: {binding.entry_id}"
            )


_ALL_CONTEXTS = ("guard", "installation", "fast-action-assert")

PREDICATE_SEMANTIC_CATALOG = PredicateSemanticCatalog(
    (
        PredicateSemanticEntry(
            "cpython.predicate.exact-compact-int.v1",
            "_PyLong_CheckExactAndCompact",
            1,
            "PyObject*",
            "is_exact_compact_int",
            "exact-compact-int",
            "one ordered source operand",
            "one authoritative physical stack offset outside installation",
            _ALL_CONTEXTS,
        ),
        PredicateSemanticEntry(
            "cpython.predicate.exact-int.v1",
            "PyLong_CheckExact",
            1,
            "PyObject*",
            "is_exact_int",
            "exact-int",
            "one ordered source operand",
            "one authoritative physical stack offset outside installation",
            _ALL_CONTEXTS,
        ),
        PredicateSemanticEntry(
            "cpython.predicate.exact-bool-stackref.v1",
            "PyStackRef_BoolCheck",
            1,
            "PyStackRef",
            "is_exact_bool",
            "exact-bool",
            "one ordered source operand",
            "one authoritative physical stack offset outside installation",
            ("guard", "fast-action-assert"),
        ),
        PredicateSemanticEntry(
            "cpython.predicate.exact-bool-object.v1",
            "PyBool_Check",
            1,
            "PyObject*",
            "is_exact_bool",
            "exact-bool",
            "one ordered source operand",
            "installation predicates have no physical stack binding",
            ("guard", "installation"),
        ),
        PredicateSemanticEntry(
            "cpython.predicate.none-stackref.v1",
            "PyStackRef_IsNone",
            1,
            "PyStackRef",
            "is_none_singleton",
            "none-singleton",
            "one ordered source operand",
            "one authoritative physical stack offset outside installation",
            ("guard", "fast-action-assert"),
        ),
        PredicateSemanticEntry(
            "cpython.predicate.none-object.v1",
            "Py_IsNone",
            1,
            "PyObject*",
            "is_none_singleton",
            "none-singleton",
            "one ordered source operand",
            "installation predicates have no physical stack binding",
            ("guard", "installation"),
        ),
        PredicateSemanticEntry(
            "cpython.predicate.exact-float.v1",
            "PyFloat_CheckExact",
            1,
            "PyObject*",
            "is_exact_float",
            "exact-float",
            "one ordered source operand",
            "one authoritative physical stack offset outside installation",
            _ALL_CONTEXTS,
        ),
        PredicateSemanticEntry(
            "cpython.predicate.compact-int-pair.v1",
            "_PyLong_BothAreCompact",
            2,
            "ordered pair of PyObject*",
            "is_compact_int_pair",
            "compact-int-pair",
            "two ordered source operands",
            "two authoritative physical stack offsets outside installation",
            ("fast-action-assert",),
        ),
        PredicateSemanticEntry(
            "cpython.predicate.compact-int.v1",
            "_PyLong_IsCompact",
            1,
            "PyLongObject*",
            "is_compact_int",
            "compact-int",
            "one ordered source operand",
            "one authoritative physical stack offset outside installation",
            _ALL_CONTEXTS,
        ),
        PredicateSemanticEntry(
            "cpython.predicate.exact-string.v1",
            "PyUnicode_CheckExact",
            1,
            "PyObject*",
            "is_exact_string",
            "exact-string",
            "one ordered source operand",
            "one authoritative physical stack offset outside installation",
            _ALL_CONTEXTS,
        ),
        PredicateSemanticEntry(
            "cpython.predicate.exact-list.v1",
            "PyList_CheckExact",
            1,
            "PyObject*",
            "is_exact_list",
            "exact-list",
            "one ordered source operand",
            "one authoritative physical stack offset outside installation",
            _ALL_CONTEXTS,
        ),
        PredicateSemanticEntry(
            "cpython.predicate.exact-tuple.v1",
            "PyTuple_CheckExact",
            1,
            "PyObject*",
            "is_exact_tuple",
            "exact-tuple",
            "one ordered source operand",
            "one authoritative physical stack offset outside installation",
            _ALL_CONTEXTS,
        ),
        PredicateSemanticEntry(
            "cpython.predicate.slice.v1",
            "PySlice_Check",
            1,
            "PyObject*",
            "is_slice",
            "slice",
            "one ordered source operand",
            "one authoritative physical stack offset outside installation",
            _ALL_CONTEXTS,
        ),
        PredicateSemanticEntry(
            "cpython.predicate.exact-dict.v1",
            "PyDict_CheckExact",
            1,
            "PyObject*",
            "is_exact_dict",
            "exact-dict",
            "one ordered source operand",
            "zero or one authoritative physical stack offset outside installation",
            _ALL_CONTEXTS,
        ),
        PredicateSemanticEntry(
            "cpython.predicate.exact-dict-family.v1",
            "PyAnyDict_CheckExact",
            1,
            "PyObject*",
            "is_exact_dict_family",
            "exact-dict-family",
            "one ordered source operand",
            "one authoritative physical stack offset outside installation",
            _ALL_CONTEXTS,
        ),
        PredicateSemanticEntry(
            "cpython.predicate.exact-set.v1",
            "PySet_CheckExact",
            1,
            "PyObject*",
            "is_exact_set",
            "exact-set",
            "one ordered source operand",
            "one authoritative physical stack offset outside installation",
            _ALL_CONTEXTS,
        ),
        PredicateSemanticEntry(
            "cpython.predicate.exact-frozenset.v1",
            "PyFrozenSet_CheckExact",
            1,
            "PyObject*",
            "is_exact_frozenset",
            "exact-frozenset",
            "one ordered source operand",
            "one authoritative physical stack offset outside installation",
            _ALL_CONTEXTS,
        ),
        PredicateSemanticEntry(
            "cpython.predicate.exact-set-family.v1",
            "PyAnySet_CheckExact",
            1,
            "PyObject*",
            "is_exact_set_family",
            "exact-set-family",
            "one ordered source operand",
            "one authoritative physical stack offset outside installation",
            _ALL_CONTEXTS,
        ),
        PredicateSemanticEntry(
            "cpython.predicate.exact-async-generator-send.v1",
            "PyAsyncGenASend_CheckExact",
            1,
            "PyObject*",
            "is_exact_async_generator_send",
            "exact-async-generator-asend",
            "one ordered source operand",
            "one authoritative physical stack offset outside installation",
            _ALL_CONTEXTS,
        ),
    )
)


def rule_predicate_semantic_bindings(
    rule: object,
) -> tuple[PredicateSemanticBinding, ...]:
    """Reconstruct and validate catalog bindings stored in source IR."""

    results: list[PredicateSemanticBinding] = []
    for guard in getattr(rule, "guards", ()):
        entry_id = getattr(guard, "predicate_semantic_id", None)
        semantic_hash = getattr(guard, "predicate_semantic_sha256", None)
        if entry_id is None and semantic_hash is None:
            continue
        predicate_operands = tuple(
            getattr(guard, "predicate_operands", ())
        )
        binding = PREDICATE_SEMANTIC_CATALOG.bind(
            predicate=getattr(guard, "predicate", None),
            arity=len(predicate_operands),
            source_context="guard",
            operands=predicate_operands,
            logical_bindings=tuple(
                getattr(guard, "predicate_logical_bindings", ())
            ),
            physical_bindings=tuple(
                getattr(guard, "predicate_physical_bindings", ())
            ),
        )
        if (
            binding is None
            or binding.entry_id != entry_id
            or binding.semantic_sha256 != semantic_hash
        ):
            raise PredicateSemanticError("guard predicate catalog binding drift")
        results.append(binding)
    action = getattr(rule, "fast_action", None)
    for precondition in getattr(action, "preconditions", ()):
        entry_id = getattr(precondition, "predicate_semantic_id", None)
        semantic_hash = getattr(
            precondition, "predicate_semantic_sha256", None
        )
        if entry_id is None and semantic_hash is None:
            continue
        binding = PREDICATE_SEMANTIC_CATALOG.bind(
            predicate=getattr(precondition, "predicate", None),
            arity=len(getattr(precondition, "operands", ())),
            source_context="fast-action-assert",
            operands=tuple(getattr(precondition, "operands", ())),
            logical_bindings=tuple(
                getattr(precondition, "stack_operands", ())
            ),
            physical_bindings=tuple(
                getattr(precondition, "stack_offset_expressions", ())
            ),
        )
        if (
            binding is None
            or binding.entry_id != entry_id
            or binding.semantic_sha256 != semantic_hash
        ):
            raise PredicateSemanticError(
                "fast-action predicate catalog binding drift"
            )
        results.append(binding)
    return tuple(results)


def scan_c_predicate_bindings(
    expression: str, *, source_context: str
) -> tuple[PredicateSemanticBinding, ...]:
    """Find registered direct calls in a rendered C condition.

    Unknown calls remain absent/unresolved.  A known predicate used with the
    wrong arity raises instead of silently selecting another meaning.
    """

    results: list[PredicateSemanticBinding] = []
    names = sorted(
        PREDICATE_SEMANTIC_CATALOG._by_name, key=len, reverse=True
    )
    for name in names:
        pattern = re.compile(rf"(?<![A-Za-z0-9_]){re.escape(name)}\s*\(")
        for match in pattern.finditer(expression):
            cursor = match.end()
            depth = 1
            start = cursor
            while cursor < len(expression) and depth:
                if expression[cursor] == "(":
                    depth += 1
                elif expression[cursor] == ")":
                    depth -= 1
                cursor += 1
            if depth:
                raise PredicateSemanticError(f"unterminated call to {name}")
            payload = expression[start : cursor - 1]
            args: list[str] = []
            piece_start = 0
            nested = 0
            for index, character in enumerate(payload):
                if character in "([{":
                    nested += 1
                elif character in ")]}":
                    nested -= 1
                elif character == "," and nested == 0:
                    args.append(payload[piece_start:index].strip())
                    piece_start = index + 1
            if payload.strip() or args:
                args.append(payload[piece_start:].strip())
            operands = tuple(args)
            binding = PREDICATE_SEMANTIC_CATALOG.bind(
                predicate=name,
                arity=len(operands),
                source_context=source_context,
                operands=operands,
                logical_bindings=operands,
                physical_bindings=(),
            )
            assert binding is not None
            results.append(binding)
    return tuple(results)
