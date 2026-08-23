"""Common, content-addressed catalogs for reviewed atomic semantics.

The catalog is deliberately smaller than an opcode/family profile.  One
entry gives one semantic atom a reviewed identity and records the renderer
scopes or concrete source spellings in which that atom may be consumed.  A
catalog therefore cannot approve a conjunction of installer, cache, frame,
iterator, and action facts: proof blueprints assemble those conjunctions from
the current source.
"""

from __future__ import annotations

import ast
from dataclasses import asdict, dataclass, replace
import hashlib
import json
import re
from typing import Iterable


ATOMIC_CONTRACT_CATALOG_SCHEMA_VERSION = 3


class AtomicContractCatalogError(ValueError):
    pass


def _digest(value: object) -> str:
    return hashlib.sha256(
        json.dumps(
            value,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=True,
        ).encode()
    ).hexdigest()


_PARAMETER_KINDS = {
    "arity-mode": "enum",
    "cache-width": "integer",
    "cache-read-widths": "integer-vector",
    "conditional": "boolean",
    "container": "symbol",
    "delta": "integer",
    "domain": "symbol",
    "effect-kind": "effect-kind",
    "exit": "exit-kind",
    "fixed-arity": "integer",
    "inputs": "integer",
    "kind": "symbol",
    "logical-offsets": "offset-vector",
    "input-constant": "integer",
    "input-oparg": "integer",
    "input-oparg-low-bit": "integer",
    "meaning-sha256": "digest-prefix",
    "observable": "boolean",
    "offsets": "offset-vector",
    "outputs": "integer",
    "output-constant": "integer",
    "output-oparg": "integer",
    "output-oparg-low-bit": "integer",
    "parts": "protocol-sequence",
    "physical-offsets": "offset-vector",
    "primitive": "symbol",
    "protocol": "protocol",
    "role": "semantic-role",
    "selector-invariant": "symbol",
    "selector-semantic-id": "symbol",
    "variant": "symbol",
}


def _parameter_value_is_valid(
    slot: "SemanticParameterSlot", value: str
) -> bool:
    """Check the concrete syntax owned by one semantic parameter kind.

    Instances deliberately store canonical strings so that their identities
    remain language-neutral.  The schema still owns the value grammar: a
    string such as ``truth`` must not silently inhabit a Boolean slot and a
    malformed tuple must not become an offset or protocol witness.
    """

    if not isinstance(value, str) or not value:
        return False
    if slot.value_kind == "boolean":
        return value in {"false", "true"}
    if slot.value_kind == "integer":
        return (
            value == "none" and slot.name in {"cache-width", "fixed-arity"}
        ) or re.fullmatch(r"-?(?:0|[1-9][0-9]*)", value) is not None
    if slot.value_kind == "integer-vector":
        try:
            decoded = ast.literal_eval(value)
        except (SyntaxError, ValueError):
            return False
        return isinstance(decoded, tuple) and all(
            isinstance(item, int)
            and not isinstance(item, bool)
            and item > 0
            for item in decoded
        )
    if slot.value_kind == "digest-prefix":
        return re.fullmatch(r"[0-9a-f]{12,64}", value) is not None
    if slot.value_kind == "exit-kind":
        return value in {"DEOPT_IF", "EXIT_IF"}
    if slot.value_kind == "enum":
        return value in {"dynamic", "fixed"}
    if slot.value_kind == "offset-vector":
        try:
            decoded = ast.literal_eval(value)
        except (SyntaxError, ValueError):
            return False
        return isinstance(decoded, tuple) and all(
            (
                isinstance(item, int)
                and not isinstance(item, bool)
                and item >= 0
            )
            or (
                isinstance(item, str)
                and re.fullmatch(r"(?:0|[1-9][0-9]*)", item) is not None
            )
            for item in decoded
        )
    if slot.value_kind == "protocol-sequence":
        try:
            decoded = ast.literal_eval(value)
        except (SyntaxError, ValueError):
            return False
        return (
            isinstance(decoded, tuple)
            and bool(decoded)
            and all(isinstance(item, str) and bool(item) for item in decoded)
        )
    if slot.value_kind == "protocol":
        return re.fullmatch(r"[A-Za-z0-9_.:+*/-]+", value) is not None
    if slot.value_kind in {
        "symbol",
        "effect-kind",
        "semantic-role",
    }:
        return re.fullmatch(r"[A-Za-z0-9_.:+*/-]+", value) is not None
    return False


def _validate_parameter_value(
    slot: "SemanticParameterSlot", value: str, *, contract_id: str
) -> None:
    if not _parameter_value_is_valid(slot, value):
        raise AtomicContractCatalogError(
            "invalid atomic schema argument "
            f"{slot.name}:{slot.value_kind}={value!r}: {contract_id}"
        )


@dataclass(frozen=True)
class SemanticParameterSlot:
    """One typed, positional parameter of a reusable semantic schema."""

    name: str
    value_kind: str


@dataclass(frozen=True)
class ParameterizedSemanticSchema:
    """Reviewed semantic shape shared by many concrete atomic bindings.

    A schema owns the semantic kind, the typed parameter layout, and the
    policy for rendering the review statement.  Concrete CPython names,
    offsets, effects, and scopes live only in :class:`AtomicContractInstance`.
    """

    schema_version: int
    schema_id: str
    semantic_kind: str
    parameter_slots: tuple[SemanticParameterSlot, ...]
    meaning_mode: str
    semantic_sha256: str = ""

    def with_identity(self) -> "ParameterizedSemanticSchema":
        payload = {
            "schema_version": self.schema_version,
            "schema_id": self.schema_id,
            "semantic_kind": self.semantic_kind,
            "parameter_slots": tuple(asdict(slot) for slot in self.parameter_slots),
            "meaning_mode": self.meaning_mode,
        }
        return replace(self, semantic_sha256=_digest(payload))

    def validate(self) -> None:
        if self.schema_version != ATOMIC_CONTRACT_CATALOG_SCHEMA_VERSION:
            raise AtomicContractCatalogError(
                f"semantic schema version drift: {self.schema_id}"
            )
        if (
            not self.schema_id
            or not self.semantic_kind
            or self.meaning_mode
            not in {"common", "cpython-3.14-dialect", "literal"}
            or any(
                not slot.name or slot.value_kind not in set(_PARAMETER_KINDS.values())
                for slot in self.parameter_slots
            )
            or len({slot.name for slot in self.parameter_slots})
            != len(self.parameter_slots)
        ):
            raise AtomicContractCatalogError(
                f"invalid parameterized semantic schema: {self.schema_id}"
            )
        if self != self.with_identity():
            raise AtomicContractCatalogError(
                f"semantic schema identity drift: {self.schema_id}"
            )


@dataclass(frozen=True)
class AtomicContractInstance:
    """Concrete source/scope binding of a parameterized semantic schema."""

    schema_version: int
    contract_id: str
    schema_id: str
    semantic_id: str
    arguments: tuple[str, ...]
    scopes: tuple[str, ...]
    source_spellings: tuple[str, ...] = ()
    source_bindings: tuple[str, ...] = ()
    reviewed_meaning: str = ""
    instance_sha256: str = ""

    def with_identity(self) -> "AtomicContractInstance":
        payload = {
            "schema_version": self.schema_version,
            "contract_id": self.contract_id,
            "schema_id": self.schema_id,
            "semantic_id": self.semantic_id,
            "arguments": self.arguments,
            "scopes": tuple(sorted(set(self.scopes))),
            "source_spellings": tuple(sorted(set(self.source_spellings))),
            "source_bindings": tuple(sorted(set(self.source_bindings))),
            "reviewed_meaning": self.reviewed_meaning,
        }
        return replace(
            self,
            scopes=payload["scopes"],
            source_spellings=payload["source_spellings"],
            source_bindings=payload["source_bindings"],
            instance_sha256=_digest(payload),
        )


def _meaning_mode(entry: "ReviewedAtomicContractEntry") -> str:
    if entry.reviewed_meaning == (
        f"reviewed common semantic atom {entry.semantic_kind}/{entry.semantic_id}"
    ):
        return "common"
    if entry.reviewed_meaning == (
        "reviewed CPython 3.14 dialect semantic atom "
        f"{entry.semantic_kind}/{entry.semantic_id}"
    ):
        return "cpython-3.14-dialect"
    return "literal"


def _schema_id(
    semantic_kind: str,
    slots: tuple[SemanticParameterSlot, ...],
    meaning_mode: str,
) -> str:
    shape = {
        "semantic_kind": semantic_kind,
        "parameter_slots": tuple(asdict(slot) for slot in slots),
        "meaning_mode": meaning_mode,
    }
    readable = semantic_kind.replace("_", "-").replace(":", "-")
    return f"atomic-schema.{readable}.{_digest(shape)[:20]}.v1"


def parameterize_atomic_entries(
    entries: Iterable["ReviewedAtomicContractEntry"],
) -> tuple[
    tuple[ParameterizedSemanticSchema, ...],
    tuple[AtomicContractInstance, ...],
]:
    """Factor materialized atoms into canonical typed schemas and bindings."""

    schemas: dict[str, ParameterizedSemanticSchema] = {}
    instances: list[AtomicContractInstance] = []
    for entry in entries:
        unknown_parameters = tuple(
            name for name, _value in entry.parameters if name not in _PARAMETER_KINDS
        )
        if unknown_parameters:
            raise AtomicContractCatalogError(
                "atomic contract uses untyped parameters "
                f"{unknown_parameters!r}: {entry.contract_id}"
            )
        slots = tuple(
            SemanticParameterSlot(name, _PARAMETER_KINDS[name])
            for name, _value in entry.parameters
        )
        for slot, (_name, value) in zip(slots, entry.parameters, strict=True):
            _validate_parameter_value(slot, value, contract_id=entry.contract_id)
        mode = _meaning_mode(entry)
        schema_id = _schema_id(entry.semantic_kind, slots, mode)
        schema = ParameterizedSemanticSchema(
            schema_version=ATOMIC_CONTRACT_CATALOG_SCHEMA_VERSION,
            schema_id=schema_id,
            semantic_kind=entry.semantic_kind,
            parameter_slots=slots,
            meaning_mode=mode,
        ).with_identity()
        previous = schemas.get(schema_id)
        if previous is not None and previous != schema:
            raise AtomicContractCatalogError(
                f"parameterized semantic schema collision: {schema_id}"
            )
        schemas[schema_id] = schema
        instances.append(
            AtomicContractInstance(
                schema_version=ATOMIC_CONTRACT_CATALOG_SCHEMA_VERSION,
                contract_id=entry.contract_id,
                schema_id=schema_id,
                semantic_id=entry.semantic_id,
                arguments=tuple(value for _name, value in entry.parameters),
                scopes=entry.scopes,
                source_spellings=entry.source_spellings,
                source_bindings=entry.source_bindings,
                reviewed_meaning=(
                    entry.reviewed_meaning if mode == "literal" else ""
                ),
            ).with_identity()
        )
    return (
        tuple(sorted(schemas.values(), key=lambda item: item.schema_id)),
        tuple(
            sorted(
                instances,
                key=lambda item: (
                    item.schema_id,
                    item.semantic_id,
                    item.arguments,
                    item.contract_id,
                ),
            )
        ),
    )


def materialize_atomic_instances(
    schemas: Iterable[ParameterizedSemanticSchema],
    instances: Iterable[AtomicContractInstance],
) -> tuple["ReviewedAtomicContractEntry", ...]:
    """Expand the compact catalog view consumed by existing analyzers."""

    by_id = {schema.schema_id: schema for schema in schemas}
    entries: list[ReviewedAtomicContractEntry] = []
    for instance in instances:
        schema = by_id.get(instance.schema_id)
        if schema is None:
            raise AtomicContractCatalogError(
                f"atomic instance references unknown schema: {instance.schema_id}"
            )
        schema.validate()
        if instance.schema_version != ATOMIC_CONTRACT_CATALOG_SCHEMA_VERSION:
            raise AtomicContractCatalogError(
                f"atomic instance version drift: {instance.contract_id}"
            )
        if instance != instance.with_identity():
            raise AtomicContractCatalogError(
                f"atomic instance identity drift: {instance.contract_id}"
            )
        if len(instance.arguments) != len(schema.parameter_slots):
            raise AtomicContractCatalogError(
                f"atomic instance arity drift: {instance.contract_id}"
            )
        for slot, value in zip(
            schema.parameter_slots, instance.arguments, strict=True
        ):
            _validate_parameter_value(
                slot, value, contract_id=instance.contract_id
            )
        parameters = tuple(
            (slot.name, value)
            for slot, value in zip(schema.parameter_slots, instance.arguments)
        )
        parameter_map = dict(parameters)
        if schema.meaning_mode == "common":
            meaning = (
                "reviewed common semantic atom "
                f"{schema.semantic_kind}/{instance.semantic_id}"
            )
        elif schema.meaning_mode == "cpython-3.14-dialect":
            meaning = (
                "reviewed CPython 3.14 dialect semantic atom "
                f"{schema.semantic_kind}/{instance.semantic_id}"
            )
        else:
            meaning = instance.reviewed_meaning
        effect_kind = parameter_map.get("effect-kind")
        observable_value = parameter_map.get("observable")
        observable = (
            None
            if observable_value is None
            else observable_value.lower() == "true"
        )
        entries.append(
            ReviewedAtomicContractEntry(
                schema_version=ATOMIC_CONTRACT_CATALOG_SCHEMA_VERSION,
                contract_id=instance.contract_id,
                semantic_kind=schema.semantic_kind,
                semantic_id=instance.semantic_id,
                parameters=parameters,
                scopes=instance.scopes,
                source_spellings=instance.source_spellings,
                source_bindings=instance.source_bindings,
                effect_kind=effect_kind,
                observable=observable,
                reviewed_meaning=meaning,
            ).with_identity()
        )
    return tuple(
        sorted(
            entries,
            key=lambda entry: (
                entry.key(),
                entry.contract_id,
                entry.semantic_sha256,
            ),
        )
    )


@dataclass(frozen=True)
class ReviewedAtomicContractEntry:
    """One human-reviewed primitive meaning, independent of leaf profiles."""

    schema_version: int
    contract_id: str
    semantic_kind: str
    semantic_id: str
    parameters: tuple[tuple[str, str], ...] = ()
    scopes: tuple[str, ...] = ()
    source_spellings: tuple[str, ...] = ()
    source_bindings: tuple[str, ...] = ()
    effect_kind: str | None = None
    observable: bool | None = None
    reviewed_meaning: str = ""
    semantic_sha256: str = ""

    def key(self) -> tuple[str, str, tuple[tuple[str, str], ...]]:
        return (
            self.semantic_kind,
            self.semantic_id,
            tuple(sorted(self.parameters)),
        )

    def with_identity(self) -> "ReviewedAtomicContractEntry":
        parameters = tuple(sorted(self.parameters))
        scopes = tuple(sorted(set(self.scopes)))
        source_spellings = tuple(sorted(set(self.source_spellings)))
        source_bindings = tuple(sorted(set(self.source_bindings)))
        payload = {
            "schema_version": self.schema_version,
            "contract_id": self.contract_id,
            "semantic_kind": self.semantic_kind,
            "semantic_id": self.semantic_id,
            "parameters": parameters,
            "scopes": scopes,
            "source_spellings": source_spellings,
            "source_bindings": source_bindings,
            "effect_kind": self.effect_kind,
            "observable": self.observable,
            "reviewed_meaning": self.reviewed_meaning,
        }
        return replace(
            self,
            parameters=parameters,
            scopes=scopes,
            source_spellings=source_spellings,
            source_bindings=source_bindings,
            semantic_sha256=_digest(payload),
        )


@dataclass(frozen=True)
class SourcePrimitivePattern:
    """Declarative fallback for a family of equivalent source spellings."""

    match_kind: str
    pattern: str
    contract_id: str

    def matches(self, spelling: str) -> bool:
        if self.match_kind == "prefix":
            return spelling.startswith(self.pattern)
        if self.match_kind == "suffix":
            return spelling.endswith(self.pattern)
        if self.match_kind == "contains":
            return self.pattern in spelling
        if self.match_kind == "regex":
            return re.fullmatch(self.pattern, spelling) is not None
        raise AtomicContractCatalogError(
            f"unknown source primitive pattern kind: {self.match_kind}"
        )


@dataclass(frozen=True)
class AtomicContractCatalog:
    """Validated catalog shared by stateful, direct, and source primitives."""

    schema_version: int
    catalog_id: str
    entries: tuple[ReviewedAtomicContractEntry, ...]
    source_patterns: tuple[SourcePrimitivePattern, ...] = ()
    semantic_schemas: tuple[ParameterizedSemanticSchema, ...] = ()
    instances: tuple[AtomicContractInstance, ...] = ()
    semantic_sha256: str = ""

    def with_identity(self) -> "AtomicContractCatalog":
        entries = tuple(
            sorted(
                (entry.with_identity() for entry in self.entries),
                key=lambda entry: (
                    entry.key(),
                    entry.contract_id,
                    entry.semantic_sha256,
                ),
            )
        )
        patterns = tuple(
            sorted(
                self.source_patterns,
                key=lambda item: (
                    item.match_kind,
                    item.pattern,
                    item.contract_id,
                ),
            )
        )
        schemas, instances = parameterize_atomic_entries(entries)
        payload = {
            "schema_version": self.schema_version,
            "catalog_id": self.catalog_id,
            "semantic_schemas": tuple(asdict(schema) for schema in schemas),
            "instances": tuple(asdict(instance) for instance in instances),
            "source_patterns": tuple(asdict(pattern) for pattern in patterns),
        }
        return replace(
            self,
            entries=entries,
            source_patterns=patterns,
            semantic_schemas=schemas,
            instances=instances,
            semantic_sha256=_digest(payload),
        )

    def validate(self) -> None:
        if self.schema_version != ATOMIC_CONTRACT_CATALOG_SCHEMA_VERSION:
            raise AtomicContractCatalogError(
                f"unsupported atomic catalog schema: {self.catalog_id}"
            )
        if not self.catalog_id or not self.entries:
            raise AtomicContractCatalogError("atomic catalog lacks identity or entries")
        identified = self.with_identity()
        if self.semantic_sha256 != identified.semantic_sha256:
            raise AtomicContractCatalogError(
                f"atomic catalog identity drift: {self.catalog_id}"
            )
        if self.semantic_schemas != identified.semantic_schemas:
            raise AtomicContractCatalogError(
                f"atomic semantic schema drift: {self.catalog_id}"
            )
        if self.instances != identified.instances:
            raise AtomicContractCatalogError(
                f"atomic contract instance drift: {self.catalog_id}"
            )
        materialized = materialize_atomic_instances(
            self.semantic_schemas, self.instances
        )
        if materialized != identified.entries:
            raise AtomicContractCatalogError(
                f"atomic parameterization round-trip drift: {self.catalog_id}"
            )
        by_contract: dict[str, ReviewedAtomicContractEntry] = {}
        by_atom: dict[
            tuple[str, str, tuple[tuple[str, str], ...]],
            ReviewedAtomicContractEntry,
        ] = {}
        by_source: dict[str, ReviewedAtomicContractEntry] = {}
        by_binding: dict[str, ReviewedAtomicContractEntry] = {}
        pattern_contract_ids = {
            pattern.contract_id for pattern in self.source_patterns
        }
        for entry in self.entries:
            if entry != entry.with_identity():
                raise AtomicContractCatalogError(
                    f"atomic entry identity drift: {entry.contract_id}"
                )
            if entry.schema_version != self.schema_version:
                raise AtomicContractCatalogError(
                    f"atomic entry schema drift: {entry.contract_id}"
                )
            if (
                not entry.contract_id
                or not entry.semantic_kind
                or not entry.semantic_id
                or not entry.scopes
                or not entry.reviewed_meaning
            ):
                raise AtomicContractCatalogError(
                    f"incomplete atomic contract entry: {entry.contract_id}"
                )
            if entry.semantic_kind == "source-primitive":
                if (
                    entry.effect_kind is None
                    or entry.observable is None
                    or "source-effect" not in entry.scopes
                    or not (
                        entry.source_spellings
                        or entry.source_bindings
                        or entry.contract_id in pattern_contract_ids
                    )
                ):
                    raise AtomicContractCatalogError(
                        f"incomplete source primitive entry: {entry.contract_id}"
                    )
            elif (
                entry.source_spellings
                or entry.source_bindings
                or entry.effect_kind is not None
                or entry.observable is not None
            ):
                raise AtomicContractCatalogError(
                    f"non-source atom carries source semantics: {entry.contract_id}"
                )
            previous = by_contract.get(entry.contract_id)
            if previous is not None:
                raise AtomicContractCatalogError(
                    f"duplicate atomic contract id: {entry.contract_id}"
                )
            by_contract[entry.contract_id] = entry
            previous_atom = by_atom.get(entry.key())
            if previous_atom is not None:
                raise AtomicContractCatalogError(
                    f"duplicate atomic semantic key: {entry.key()!r}"
                )
            by_atom[entry.key()] = entry
            for spelling in entry.source_spellings:
                prior_source = by_source.get(spelling)
                if prior_source is not None and prior_source != entry:
                    raise AtomicContractCatalogError(
                        f"conflicting source primitive spelling: {spelling}"
                    )
                by_source[spelling] = entry
            for binding in entry.source_bindings:
                prior_binding = by_binding.get(binding)
                if prior_binding is not None and prior_binding != entry:
                    raise AtomicContractCatalogError(
                        f"conflicting source evidence binding: {binding}"
                    )
                by_binding[binding] = entry
        for pattern in self.source_patterns:
            if (
                pattern.match_kind not in {"prefix", "suffix", "contains", "regex"}
                or not pattern.pattern
                or not pattern.contract_id
            ):
                raise AtomicContractCatalogError("invalid source primitive pattern")
            if pattern.contract_id not in by_contract:
                raise AtomicContractCatalogError(
                    f"source pattern references unknown contract: {pattern.contract_id}"
                )

    def entries_for_scope(
        self, scope: str
    ) -> tuple[ReviewedAtomicContractEntry, ...]:
        return tuple(entry for entry in self.entries if scope in entry.scopes)

    def resolve_atom(
        self,
        semantic_kind: str,
        semantic_id: str,
        parameters: Iterable[tuple[str, str]] = (),
        *,
        scope: str | None = None,
    ) -> ReviewedAtomicContractEntry | None:
        key = (semantic_kind, semantic_id, tuple(sorted(parameters)))
        candidates = tuple(
            entry
            for entry in self.entries
            if entry.key() == key
            and (scope is None or scope in entry.scopes)
        )
        if not candidates:
            return None
        if len(candidates) != 1:
            raise AtomicContractCatalogError(
                f"ambiguous atomic meaning in {self.catalog_id}: {key!r}"
            )
        return candidates[0]

    def resolve_source(
        self, spelling: str
    ) -> ReviewedAtomicContractEntry | None:
        candidates = tuple(
            entry for entry in self.entries if spelling in entry.source_spellings
        )
        if len(candidates) > 1:
            raise AtomicContractCatalogError(
                f"ambiguous source primitive in {self.catalog_id}: {spelling}"
            )
        if candidates:
            return candidates[0]
        pattern_matches = tuple(
            pattern for pattern in self.source_patterns if pattern.matches(spelling)
        )
        if not pattern_matches:
            return None
        contract_ids = {pattern.contract_id for pattern in pattern_matches}
        if len(contract_ids) != 1:
            raise AtomicContractCatalogError(
                f"ambiguous source primitive patterns: {spelling}"
            )
        contract_id = next(iter(contract_ids))
        return next(
            entry for entry in self.entries if entry.contract_id == contract_id
        )

    def resolve_source_binding(
        self, binding: str
    ) -> ReviewedAtomicContractEntry | None:
        candidates = tuple(
            entry for entry in self.entries if binding in entry.source_bindings
        )
        if not candidates:
            return None
        if len(candidates) != 1:
            raise AtomicContractCatalogError(
                f"ambiguous source evidence binding: {binding}"
            )
        return candidates[0]
