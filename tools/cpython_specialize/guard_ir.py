"""Name-independent semantic IR and lattice for CPython specialization guards.

The source extractor records the raw condition passed to ``EXIT_IF`` or
``DEOPT_IF``.  This module lowers that condition to the *fast-path admission*
predicate and constructs a finite, reviewed relaxation lattice.  It never
consults an opcode, family, macro, or template name.  Source spellings are
used only by the atomic predicate contracts below; those contracts are the
small human-reviewed boundary between C predicates and semantic atoms.

The lattice order is implication on admission predicates.  Thus ``a <= b``
means that ``a`` is at least as restrictive as ``b`` and relaxation moves
upward.  ``False`` is the strongest guard and ``True`` is the weakest.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import hashlib
import json
import re
from typing import Iterable, Mapping


GUARD_IR_SCHEMA_VERSION = 1
ATOMIC_PREDICATE_CONTRACT_SCHEMA_VERSION = 1


class GuardIRLoweringError(ValueError):
    """The source predicate cannot be lowered without guessing."""


class GuardExprKind(str, Enum):
    FALSE = "false"
    TRUE = "true"
    ATOM = "atom"
    AND = "and"
    OR = "or"


class GuardAtomKind(str, Enum):
    TYPE_EXACT = "type-exact"
    TYPE_SUBTYPE = "type-subtype"
    COMPACTNESS = "compactness"
    INTEGER_THRESHOLD = "integer-threshold"
    IDENTITY = "identity"
    ROUTING = "routing"
    CAPACITY = "capacity"
    OPAQUE = "opaque"


@dataclass(frozen=True, order=True)
class GuardAtom:
    kind: GuardAtomKind
    subject: str
    relation: str = "holds"
    value: str = "true"
    contract_id: str = ""

    def semantic_key(self) -> tuple[str, str, str, str]:
        return (self.kind.value, self.subject, self.relation, self.value)

    def to_dict(self) -> dict[str, str]:
        return {
            "kind": self.kind.value,
            "subject": self.subject,
            "relation": self.relation,
            "value": self.value,
            "contract_id": self.contract_id,
        }


@dataclass(frozen=True)
class GuardExpr:
    kind: GuardExprKind
    atom: GuardAtom | None = None
    children: tuple["GuardExpr", ...] = ()

    def semantic_key(self) -> tuple[object, ...]:
        if self.kind is GuardExprKind.ATOM:
            if self.atom is None:
                raise GuardIRLoweringError("atom expression has no atom")
            return (self.kind.value, *self.atom.semantic_key())
        return (
            self.kind.value,
            *(child.semantic_key() for child in self.children),
        )

    @property
    def semantic_sha256(self) -> str:
        encoded = json.dumps(
            self.semantic_key(), separators=(",", ":"), ensure_ascii=True
        ).encode()
        return hashlib.sha256(encoded).hexdigest()

    def to_dict(self) -> dict[str, object]:
        result: dict[str, object] = {"kind": self.kind.value}
        if self.atom is not None:
            result["atom"] = self.atom.to_dict()
        if self.children:
            result["children"] = [child.to_dict() for child in self.children]
        return result


FALSE = GuardExpr(GuardExprKind.FALSE)
TRUE = GuardExpr(GuardExprKind.TRUE)


def atom(value: GuardAtom) -> GuardExpr:
    return GuardExpr(GuardExprKind.ATOM, atom=value)


def _compose(kind: GuardExprKind, values: Iterable[GuardExpr]) -> GuardExpr:
    if kind not in {GuardExprKind.AND, GuardExprKind.OR}:
        raise ValueError(f"unsupported guard composition: {kind}")
    flattened: list[GuardExpr] = []
    for value in values:
        if value.kind is kind:
            flattened.extend(value.children)
        else:
            flattened.append(value)
    if kind is GuardExprKind.AND:
        if any(value.kind is GuardExprKind.FALSE for value in flattened):
            return FALSE
        flattened = [
            value for value in flattened if value.kind is not GuardExprKind.TRUE
        ]
    else:
        if any(value.kind is GuardExprKind.TRUE for value in flattened):
            return TRUE
        flattened = [
            value for value in flattened if value.kind is not GuardExprKind.FALSE
        ]
    unique = {value.semantic_key(): value for value in flattened}
    ordered = tuple(unique[key] for key in sorted(unique, key=repr))
    if not ordered:
        return TRUE if kind is GuardExprKind.AND else FALSE
    if len(ordered) == 1:
        return ordered[0]
    return GuardExpr(kind, children=ordered)


def guard_and(*values: GuardExpr) -> GuardExpr:
    return _compose(GuardExprKind.AND, values)


def guard_or(*values: GuardExpr) -> GuardExpr:
    return _compose(GuardExprKind.OR, values)


def meet(left: GuardExpr, right: GuardExpr) -> GuardExpr:
    """Greatest common restriction in the admission-set order."""

    return guard_and(left, right)


def join(left: GuardExpr, right: GuardExpr) -> GuardExpr:
    """Least common relaxation in the admission-set order."""

    return guard_or(left, right)


def _integer(value: str) -> int | None:
    try:
        return int(value, 10)
    except ValueError:
        return None


def _atom_implies(left: GuardAtom, right: GuardAtom) -> bool:
    if left.semantic_key() == right.semantic_key():
        return True
    if (
        left.kind is GuardAtomKind.TYPE_EXACT
        and right.kind is GuardAtomKind.TYPE_SUBTYPE
        and left.subject == right.subject
        and left.value == right.value
    ):
        return True
    if (
        left.kind is GuardAtomKind.INTEGER_THRESHOLD
        and right.kind is GuardAtomKind.INTEGER_THRESHOLD
        and left.subject == right.subject
        and left.relation == right.relation == ">"
    ):
        left_value = _integer(left.value)
        right_value = _integer(right.value)
        return (
            left_value is not None
            and right_value is not None
            and left_value >= right_value
        )
    return False


def implies(left: GuardExpr, right: GuardExpr) -> bool:
    """Decide implication in the reviewed finite GuardIR theory.

    Unknown atomic relations return ``False`` rather than being guessed.  The
    function is complete for the constructors and atomic relations exported
    by this module.
    """

    if left == right or right.kind is GuardExprKind.TRUE:
        return True
    if left.kind is GuardExprKind.FALSE:
        return True
    if right.kind is GuardExprKind.FALSE:
        return left.kind is GuardExprKind.FALSE
    if left.kind is GuardExprKind.ATOM and right.kind is GuardExprKind.ATOM:
        assert left.atom is not None and right.atom is not None
        return _atom_implies(left.atom, right.atom)
    if right.kind is GuardExprKind.AND:
        return all(implies(left, child) for child in right.children)
    if right.kind is GuardExprKind.OR:
        return any(implies(left, child) for child in right.children)
    if left.kind is GuardExprKind.OR:
        return all(implies(child, right) for child in left.children)
    if left.kind is GuardExprKind.AND:
        # A conjunction entails any fact entailed by one of its conjuncts.
        return any(implies(child, right) for child in left.children)
    return False


def strictly_weaker(original: GuardExpr, candidate: GuardExpr) -> bool:
    return implies(original, candidate) and not implies(candidate, original)


@dataclass(frozen=True)
class AtomicPredicateContract:
    contract_id: str
    atom_kind: GuardAtomKind
    description: str
    source_markers: tuple[str, ...]
    relaxation_kinds: tuple[str, ...]

    def matches(self, text: str) -> bool:
        upper = text.upper()
        return any(marker.upper() in upper for marker in self.source_markers)


# This catalog contains semantic primitive contracts, never opcode/family
# identities.  A new C helper spelling is admitted only after adding or
# deriving one reviewed atomic contract here.
ATOMIC_PREDICATE_CONTRACTS: tuple[AtomicPredicateContract, ...] = (
    AtomicPredicateContract(
        "guard-atom.long-exact-compact.v1",
        GuardAtomKind.COMPACTNESS,
        "exact PyLong representation with a compact payload",
        ("_PyLong_CheckExactAndCompact",),
        (
            "compactness-deletion",
            "exact-type-to-subclass",
            "exact-and-compact-deletion",
        ),
    ),
    AtomicPredicateContract(
        "guard-atom.recursion-counter-threshold.v1",
        GuardAtomKind.INTEGER_THRESHOLD,
        "integer threshold over a recursion counter",
        ("recursion_remaining", "remaining_recursion"),
        ("integer-threshold-relaxation", "conjunct-deletion"),
    ),
    AtomicPredicateContract(
        "guard-atom.type-exactness.v1",
        GuardAtomKind.TYPE_EXACT,
        "exact implementation type identity",
        (
            "CheckExact",
            "_CheckExact",
            "Py_IS_TYPE",
            "Py_TYPE",
        ),
        ("exact-type-to-subclass",),
    ),
    AtomicPredicateContract(
        "guard-atom.singleton-identity.v1",
        GuardAtomKind.IDENTITY,
        "closed singleton identity",
        ("PyStackRef_IsNone", "PyStackRef_BoolCheck"),
        ("singleton-identity-deletion",),
    ),
    AtomicPredicateContract(
        "guard-atom.protocol-routing.v1",
        GuardAtomKind.ROUTING,
        "slot or protocol routing predicate",
        ("tp_getattro", "Py_TYPE"),
        ("routing-predicate-deletion",),
    ),
    AtomicPredicateContract(
        "guard-atom.stack-capacity.v1",
        GuardAtomKind.CAPACITY,
        "interpreter stack-capacity predicate",
        ("_PyThreadState_HasStackSpace",),
        ("capacity-predicate-deletion",),
    ),
    AtomicPredicateContract(
        "guard-atom.opaque-source-predicate.v1",
        GuardAtomKind.OPAQUE,
        "source predicate whose internal semantics remain family-oracle owned",
        (),
        ("conjunct-deletion",),
    ),
)


_BLOCKED_CLASSES: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("version-equality", ("VERSION",)),
    ("descriptor-predicate", ("DESCRIPTOR", "GETATTRIBUTE", "PROPERTY")),
    ("layout-predicate", ("LAYOUT", "SLOT", "VALUES", "HINT")),
)


@dataclass(frozen=True)
class GuardRelaxation:
    mutation_kind: str
    exit_predicate: str
    admission: GuardExpr
    removed_atoms: tuple[str, ...]
    contract_ids: tuple[str, ...]
    source_lowering: str

    @property
    def semantic_sha256(self) -> str:
        payload = {
            "schema_version": GUARD_IR_SCHEMA_VERSION,
            "mutation_kind": self.mutation_kind,
            "exit_predicate": _normalize_source(self.exit_predicate),
            "admission": self.admission.semantic_key(),
            "removed_atoms": self.removed_atoms,
            "contract_ids": self.contract_ids,
            "source_lowering": self.source_lowering,
        }
        return hashlib.sha256(
            json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest()

    def to_dict(self) -> dict[str, object]:
        return {
            "schema_version": GUARD_IR_SCHEMA_VERSION,
            "semantic_sha256": self.semantic_sha256,
            "mutation_kind": self.mutation_kind,
            "exit_predicate": self.exit_predicate,
            "admission": self.admission.to_dict(),
            "removed_atoms": list(self.removed_atoms),
            "contract_ids": list(self.contract_ids),
            "source_lowering": self.source_lowering,
        }


@dataclass(frozen=True)
class GuardLattice:
    original_exit_predicate: str
    original_admission: GuardExpr
    relaxations: tuple[GuardRelaxation, ...]
    atomic_contract_ids: tuple[str, ...]
    excluded_guard_class: str | None = None
    diagnostic: str | None = None

    def broader_than(
        self, broader: GuardRelaxation, narrower: GuardRelaxation
    ) -> bool:
        return (
            implies(narrower.admission, broader.admission)
            and not implies(broader.admission, narrower.admission)
        )

    def maximal(self, candidates: Iterable[GuardRelaxation]) -> tuple[GuardRelaxation, ...]:
        values = tuple(candidates)
        return tuple(
            sorted(
                (
                    candidate
                    for candidate in values
                    if not any(
                        other is not candidate
                        and self.broader_than(other, candidate)
                        for other in values
                    )
                ),
                key=lambda item: item.semantic_sha256,
            )
        )

    def to_dict(self) -> dict[str, object]:
        relations = []
        for narrower in self.relaxations:
            for broader in self.relaxations:
                if self.broader_than(broader, narrower):
                    relations.append(
                        {
                            "narrower": narrower.semantic_sha256,
                            "broader": broader.semantic_sha256,
                            "relation": "strict-admission-set-inclusion",
                        }
                    )
        return {
            "schema_version": GUARD_IR_SCHEMA_VERSION,
            "original_exit_predicate": self.original_exit_predicate,
            "original_admission": self.original_admission.to_dict(),
            "atomic_contract_ids": list(self.atomic_contract_ids),
            "excluded_guard_class": self.excluded_guard_class,
            "diagnostic": self.diagnostic,
            "relaxations": [item.to_dict() for item in self.relaxations],
            "strict_order": sorted(
                relations, key=lambda item: (item["narrower"], item["broader"])
            ),
        }


def _normalize_source(value: str) -> str:
    return " ".join(value.split())


def _strip_outer_parentheses(value: str) -> str:
    value = value.strip()
    while value.startswith("(") and value.endswith(")"):
        depth = 0
        balanced = True
        for index, character in enumerate(value):
            if character == "(":
                depth += 1
            elif character == ")":
                depth -= 1
                if depth == 0 and index != len(value) - 1:
                    balanced = False
                    break
            if depth < 0:
                balanced = False
                break
        if not balanced or depth != 0:
            break
        value = value[1:-1].strip()
    return value


def _split_top_level(value: str, operator: str) -> tuple[str, ...]:
    pieces: list[str] = []
    depth = 0
    start = 0
    index = 0
    while index < len(value):
        character = value[index]
        if character == "(":
            depth += 1
        elif character == ")":
            depth -= 1
            if depth < 0:
                raise GuardIRLoweringError("unbalanced source predicate")
        elif depth == 0 and value.startswith(operator, index):
            pieces.append(value[start:index].strip())
            index += len(operator)
            start = index
            continue
        index += 1
    if depth != 0:
        raise GuardIRLoweringError("unbalanced source predicate")
    if not pieces:
        return (value.strip(),)
    pieces.append(value[start:].strip())
    if any(not piece for piece in pieces):
        raise GuardIRLoweringError("empty Boolean source operand")
    return tuple(pieces)


def _leaf_admission(exit_leaf: str) -> GuardExpr:
    leaf = _strip_outer_parentheses(exit_leaf)
    positive = False
    if leaf.startswith("!") and not leaf.startswith("!="):
        positive = True
        leaf = _strip_outer_parentheses(leaf[1:])
    normalized = _normalize_source(leaf)
    upper = normalized.upper()
    contract_id = ""
    kind = GuardAtomKind.OPAQUE
    relation = "holds" if positive else "not-exit-condition"
    value = "true"
    if "_PYLONG_CHECKEXACTANDCOMPACT" in upper:
        # Composite exact+compact helpers are expanded by the dedicated
        # lattice builder; retaining an opaque leaf here is fail-closed.
        contract_id = "guard-atom.long-exact-compact.v1"
    elif "_PYTHREADSTATE_HASSTACKSPACE" in upper:
        kind = GuardAtomKind.CAPACITY
        contract_id = "guard-atom.stack-capacity.v1"
    elif "PYSTACKREF_ISNONE" in upper or "PYSTACKREF_BOOLCHECK" in upper:
        kind = GuardAtomKind.IDENTITY
        contract_id = "guard-atom.singleton-identity.v1"
    elif "TP_GETATTRO" in upper or ("PY_TYPE" in upper and "->" in normalized):
        kind = GuardAtomKind.ROUTING
        contract_id = "guard-atom.protocol-routing.v1"
    elif any(
        marker.upper() in upper
        for marker in _contract("guard-atom.type-exactness.v1").source_markers
    ):
        kind = GuardAtomKind.TYPE_EXACT
        value = _type_target(normalized)
        contract_id = "guard-atom.type-exactness.v1"
    else:
        threshold = _THRESHOLD_RE.fullmatch(normalized)
        if threshold is not None:
            kind = GuardAtomKind.INTEGER_THRESHOLD
            subject = _normalize_source(threshold.group("subject"))
            bound = int(threshold.group("value"), 10)
            # The admission predicate negates ``subject <= bound``.
            return atom(
                GuardAtom(
                    kind,
                    subject,
                    relation=">" if not positive else "<=",
                    value=str(bound),
                    contract_id="guard-atom.recursion-counter-threshold.v1",
                )
            )
    return atom(
        GuardAtom(
            kind,
            normalized,
            relation=relation,
            value=value,
            contract_id=contract_id,
        )
    )


def parse_exit_admission(predicate: str) -> GuardExpr:
    """Parse a C-like exit condition into its fast-path admission formula.

    Only balanced ``&&``, ``||``, parentheses, and leaf negation are handled.
    Leaves remain semantic atoms; unsupported C syntax is not evaluated.
    De Morgan conversion means source conjunct order cannot affect identity.
    """

    value = _strip_outer_parentheses(predicate)
    if value == "false":
        return TRUE
    if value == "true":
        return FALSE
    disjuncts = _split_top_level(value, "||")
    if len(disjuncts) > 1:
        return guard_and(*(parse_exit_admission(part) for part in disjuncts))
    conjuncts = _split_top_level(value, "&&")
    if len(conjuncts) > 1:
        return guard_or(*(parse_exit_admission(part) for part in conjuncts))
    return _leaf_admission(value)


def _contract(contract_id: str) -> AtomicPredicateContract:
    for contract in ATOMIC_PREDICATE_CONTRACTS:
        if contract.contract_id == contract_id:
            return contract
    raise GuardIRLoweringError(f"unknown atomic predicate contract: {contract_id}")


def _source_text(conjunct: Mapping[str, object]) -> str:
    return " ".join(
        str(conjunct.get(key, ""))
        for key in ("semantic_helper", "predicate")
    )


def _subject(text: str) -> str:
    compact = _normalize_source(text)
    compact = re.sub(r"0x[0-9a-fA-F]+", "<address>", compact)
    return compact


def _type_target(predicate: str) -> str:
    match = re.search(r"&\s*([A-Za-z_][A-Za-z0-9_]*)", predicate)
    if match is not None:
        return match.group(1)
    for marker in ("Long", "Float", "Unicode", "List", "Tuple", "Dict", "Set"):
        if marker.upper() in predicate.upper():
            return marker.lower()
    return "source-type"


def _relax_py_type_inequalities(predicate: str) -> str:
    marker = "Py_TYPE"
    cursor = 0
    pieces: list[str] = []
    changed = False
    while True:
        start = predicate.find(marker, cursor)
        if start < 0:
            pieces.append(predicate[cursor:])
            break
        pieces.append(predicate[cursor:start])
        open_paren = start + len(marker)
        while open_paren < len(predicate) and predicate[open_paren].isspace():
            open_paren += 1
        if open_paren >= len(predicate) or predicate[open_paren] != "(":
            pieces.append(marker)
            cursor = start + len(marker)
            continue
        depth = 0
        close_paren = open_paren
        while close_paren < len(predicate):
            character = predicate[close_paren]
            if character == "(":
                depth += 1
            elif character == ")":
                depth -= 1
                if depth == 0:
                    break
            close_paren += 1
        if close_paren >= len(predicate) or depth != 0:
            pieces.append(predicate[start:])
            break
        comparison = re.match(
            r"\s*!=\s*&\s*([A-Za-z_][A-Za-z0-9_]*)",
            predicate[close_paren + 1 :],
        )
        if comparison is None:
            pieces.append(predicate[start : close_paren + 1])
            cursor = close_paren + 1
            continue
        expression = predicate[open_paren + 1 : close_paren].strip()
        type_name = comparison.group(1)
        pieces.append(f"! PyObject_TypeCheck ( {expression} , & {type_name} )")
        cursor = close_paren + 1 + comparison.end()
        changed = True
    return "".join(pieces) if changed else predicate


def _relax_exact_type_source(predicate: str) -> str:
    replacements = (
        ("_PyLong_CheckExactAndCompact", "PyLong_Check && compact-payload"),
        ("PyFloat_CheckExact", "PyFloat_Check"),
        ("PyUnicode_CheckExact", "PyUnicode_Check"),
        ("PyList_CheckExact", "PyList_Check"),
        ("PyTuple_CheckExact", "PyTuple_Check"),
        ("PyCFunction_CheckExact", "PyCFunction_Check"),
        ("PyAnyDict_CheckExact", "PyAnyDict_Check"),
        ("PyAnySet_CheckExact", "PyAnySet_Check"),
        ("Py_IS_TYPE", "PyObject_TypeCheck"),
    )
    relaxed = predicate
    for old, new in replacements:
        relaxed = relaxed.replace(old, new)
    relaxed = _relax_py_type_inequalities(relaxed)
    if relaxed == predicate:
        # Predicate contracts cover CPython's open-ended ``*_CheckExact``
        # helper convention without enumerating every concrete type helper.
        relaxed = re.sub(r"([A-Za-z_][A-Za-z0-9_]*)_CheckExact\b", r"\1_Check", predicate)
    return relaxed


def _blocked_class(text: str) -> str | None:
    upper = text.upper()
    for kind, markers in _BLOCKED_CLASSES:
        if any(marker in upper for marker in markers):
            return kind
    return None


def _exact_compact_lattice(predicate: str) -> GuardLattice:
    contract = _contract("guard-atom.long-exact-compact.v1")
    subject = _subject(predicate)
    target = _type_target(predicate)
    exact = atom(
        GuardAtom(
            GuardAtomKind.TYPE_EXACT,
            subject,
            value=target,
            contract_id=contract.contract_id,
        )
    )
    subtype = atom(
        GuardAtom(
            GuardAtomKind.TYPE_SUBTYPE,
            subject,
            value=target,
            contract_id=contract.contract_id,
        )
    )
    compact = atom(
        GuardAtom(
            GuardAtomKind.COMPACTNESS,
            subject,
            contract_id=contract.contract_id,
        )
    )
    original = guard_and(exact, compact)
    relaxations = (
        GuardRelaxation(
            "compactness-deletion",
            predicate.replace("_PyLong_CheckExactAndCompact", "PyLong_CheckExact"),
            exact,
            ("compactness",),
            (contract.contract_id,),
            "atomic-contract-rewrite",
        ),
        GuardRelaxation(
            "exact-type-to-subclass",
            predicate.replace(
                "_PyLong_CheckExactAndCompact", "PyLong_Check && compact-payload"
            ),
            guard_and(subtype, compact),
            ("exactness",),
            (contract.contract_id,),
            "atomic-contract-rewrite",
        ),
        GuardRelaxation(
            "exact-and-compact-deletion",
            predicate.replace("_PyLong_CheckExactAndCompact", "PyLong_Check"),
            subtype,
            ("compactness", "exactness"),
            (contract.contract_id,),
            "atomic-contract-rewrite",
        ),
    )
    return GuardLattice(
        predicate,
        original,
        tuple(sorted(relaxations, key=lambda item: item.semantic_sha256)),
        (contract.contract_id,),
    )


_THRESHOLD_RE = re.compile(
    r"(?P<subject>[A-Za-z_][A-Za-z0-9_\s>\-\.]*)\s*<=\s*(?P<value>-?[0-9]+)\b"
)


def _threshold_lattice(predicate: str, match: re.Match[str]) -> GuardLattice:
    contract = _contract("guard-atom.recursion-counter-threshold.v1")
    subject = _normalize_source(match.group("subject"))
    value = int(match.group("value"), 10)
    original = atom(
        GuardAtom(
            GuardAtomKind.INTEGER_THRESHOLD,
            subject,
            relation=">",
            value=str(value),
            contract_id=contract.contract_id,
        )
    )
    relaxed_value = value - 1
    relaxed_source = (
        predicate[: match.start("value")]
        + str(relaxed_value)
        + predicate[match.end("value") :]
    )
    threshold = GuardRelaxation(
        "recursion-threshold-relaxation",
        relaxed_source,
        atom(
            GuardAtom(
                GuardAtomKind.INTEGER_THRESHOLD,
                subject,
                relation=">",
                value=str(relaxed_value),
                contract_id=contract.contract_id,
            )
        ),
        (f"integer-threshold:{value}",),
        (contract.contract_id,),
        "integer-threshold-rewrite",
    )
    deletion = GuardRelaxation(
        "conjunct-deletion",
        "false",
        TRUE,
        ("integer-threshold",),
        (contract.contract_id,),
        "delete-exit-condition",
    )
    return GuardLattice(
        predicate,
        original,
        (threshold, deletion),
        (contract.contract_id,),
    )


def _single_atom_lattice(
    predicate: str,
    *,
    contract: AtomicPredicateContract | None,
    atom_kind: GuardAtomKind,
    mutation_kind: str,
    mutated_predicate: str,
) -> GuardLattice:
    contract_id = contract.contract_id if contract is not None else ""
    parsed = parse_exit_admission(predicate)
    target = _type_target(predicate)
    if (
        parsed.kind is GuardExprKind.ATOM
        and parsed.atom is not None
        and parsed.atom.kind is atom_kind
    ):
        original = parsed
        subject = parsed.atom.subject
        target = parsed.atom.value
    else:
        subject = _subject(predicate)
        original = atom(
            GuardAtom(
                atom_kind,
                subject,
                value=(
                    target if atom_kind is GuardAtomKind.TYPE_EXACT else "true"
                ),
                contract_id=contract_id,
            )
        )
    if mutation_kind == "exact-type-to-subclass":
        admission = atom(
            GuardAtom(
                GuardAtomKind.TYPE_SUBTYPE,
                subject,
                value=target,
                contract_id=contract_id,
            )
        )
        removed = ("exactness",)
        lowering = "atomic-contract-rewrite"
    else:
        admission = TRUE
        removed = (mutation_kind.removesuffix("-deletion"),)
        lowering = "delete-exit-condition"
    relaxation = GuardRelaxation(
        mutation_kind,
        mutated_predicate,
        admission,
        removed,
        (contract_id,) if contract_id else (),
        lowering,
    )
    return GuardLattice(
        predicate,
        original,
        (relaxation,),
        (contract_id,) if contract_id else (),
    )


def build_guard_lattice(conjunct: Mapping[str, object]) -> GuardLattice:
    """Lower one extracted guard conjunct to a finite relaxation lattice.

    Selection is entirely source-semantic.  ``opcode``, ``family``, ``uop``,
    and template identities are deliberately ignored.
    """

    predicate = str(conjunct.get("predicate", ""))
    if not predicate:
        return GuardLattice(
            predicate,
            FALSE,
            (),
            (),
            diagnostic="missing source predicate",
        )
    text = _source_text(conjunct)
    blocked = _blocked_class(text)
    # More precise reviewed contracts take precedence over broad layout and
    # routing words that may occur in a source expression.
    if "_PyLong_CheckExactAndCompact" in text:
        return _exact_compact_lattice(predicate)
    threshold_contract = _contract("guard-atom.recursion-counter-threshold.v1")
    threshold_match = _THRESHOLD_RE.search(predicate)
    if threshold_contract.matches(text) and threshold_match is not None:
        return _threshold_lattice(predicate, threshold_match)
    upper = text.upper()
    if "_PYTHREADSTATE_HASSTACKSPACE" in upper:
        contract = _contract("guard-atom.stack-capacity.v1")
        return _single_atom_lattice(
            predicate,
            contract=contract,
            atom_kind=GuardAtomKind.CAPACITY,
            mutation_kind="capacity-predicate-deletion",
            mutated_predicate="false",
        )
    if ("PY_TYPE" in upper and "->" in text) or "TP_GETATTRO" in upper:
        contract = _contract("guard-atom.protocol-routing.v1")
        return _single_atom_lattice(
            predicate,
            contract=contract,
            atom_kind=GuardAtomKind.ROUTING,
            mutation_kind="routing-predicate-deletion",
            mutated_predicate="false",
        )
    if "PYSTACKREF_ISNONE" in upper or "PYSTACKREF_BOOLCHECK" in upper:
        contract = _contract("guard-atom.singleton-identity.v1")
        return _single_atom_lattice(
            predicate,
            contract=contract,
            atom_kind=GuardAtomKind.IDENTITY,
            mutation_kind="singleton-identity-deletion",
            mutated_predicate="false",
        )
    exact_contract = _contract("guard-atom.type-exactness.v1")
    exact = exact_contract.matches(text)
    if exact:
        # Closed CPython implementation types have no strict subtype domain.
        if "PYMETHOD_TYPE" in upper or "PYMETHODDESCR_TYPE" in upper:
            return _single_atom_lattice(
                predicate,
                contract=exact_contract,
                atom_kind=GuardAtomKind.IDENTITY,
                mutation_kind="conjunct-deletion",
                mutated_predicate="false",
            )
        relaxed = _relax_exact_type_source(predicate)
        if relaxed != predicate:
            return _single_atom_lattice(
                predicate,
                contract=exact_contract,
                atom_kind=GuardAtomKind.TYPE_EXACT,
                mutation_kind="exact-type-to-subclass",
                mutated_predicate=relaxed,
            )
    if blocked is not None:
        return GuardLattice(
            predicate,
            atom(
                GuardAtom(
                    GuardAtomKind.OPAQUE,
                    _subject(predicate),
                    contract_id=f"guard-atom.blocked.{blocked}.v1",
                )
            ),
            (),
            (),
            excluded_guard_class=blocked,
            diagnostic="no reviewed source-realizable relaxation contract",
        )
    # Generic deletion is itself a reviewed lattice operation.  Its semantic
    # safety is never assumed: the family Rocq oracle must prove or refute it.
    return _single_atom_lattice(
        predicate,
        contract=_contract("guard-atom.opaque-source-predicate.v1"),
        atom_kind=GuardAtomKind.OPAQUE,
        mutation_kind="conjunct-deletion",
        mutated_predicate="false",
    )
