"""Family-independent, source-bound effects for specialization analysis.

Concrete CPython helper and opcode names are deliberately confined to the
lowering layer.  The witness solver consumes only the types in this module.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from enum import Enum
from hashlib import sha256
import json
from typing import Any, Iterable, Mapping


EFFECT_IR_SCHEMA_VERSION = 1
PROOF_EFFECT_IR_SCHEMA_VERSION = 3
ADAPTER_EFFECT_IR_SCHEMA_VERSION = 2


class EffectKind(str, Enum):
    COUNTER_READ = "CounterRead"
    COUNTER_ADD = "CounterAdd"
    CONDITIONAL_RAISE = "ConditionalRaise"
    UNCHECKED_TRANSITION = "UncheckedTransition"
    GUARD_PREDICATE = "GuardPredicate"
    VERSION_READ = "VersionRead"
    CACHE_READ = "CacheRead"
    CACHE_WRITE = "CacheWrite"
    LOOKUP = "Lookup"
    LAYOUT_READ = "LayoutRead"
    DESCRIPTOR_ROUTE = "DescriptorRoute"
    INVALIDATE = "Invalidate"
    DEOPT = "Deopt"
    OBSERVABLE = "Observable"
    SPECIALIZED_TRANSITION = "SpecializedTransition"
    GENERIC_TRANSITION = "GenericTransition"
    GUARD_DIRECTED_GENERIC_PATH = "GuardDirectedGenericPath"
    ACTION_DOMAIN = "ActionDomain"
    PRODUCER_SELECTION = "ProducerSelection"
    PURE_ACTION = "PureAction"
    INSTALLER_PROTOCOL = "InstallerProtocol"
    VERSION_STABILITY = "VersionStability"
    COUNTER_TRANSITION = "CounterTransition"
    EXCEPTION_BOUNDARY = "ExceptionBoundary"
    SELECTOR_PROTOCOL = "SelectorProtocol"
    FRAME_ENTRY = "FrameEntry"
    OBSERVATION_DIFFERENCE = "ObservationDifference"
    SEMANTIC_PRIMITIVE = "SemanticPrimitive"
    OPERATION_AGREEMENT = "OperationAgreement"
    STACK_PROTOCOL = "StackProtocol"
    CLEANUP_TRANSITION = "CleanupTransition"
    GUARD_PREFIX = "GuardPrefix"


class EffectPhase(str, Enum):
    PRECONDITION = "precondition"
    GENERIC = "generic"
    SPECIALIZED = "specialized"
    GUARD = "guard"
    INSTALLER = "installer"
    MUTATION = "mutation"


class AssumptionClass(str, Enum):
    DERIVED = "derived"
    TRUSTED = "trusted"
    EXCLUDED = "excluded"


@dataclass(frozen=True)
class SourceSpan:
    file: str
    start_line: int
    end_line: int
    text_sha256: str


@dataclass(frozen=True)
class Effect:
    """One typed transition fact.

    ``subject`` and ``operands`` are opaque semantic IDs.  ``relation`` uses a
    small, family-neutral vocabulary (``eq``, ``ne``, ``le``, ``gt``,
    ``ordered``, ``valid``, ...).  A solver must never recover meaning from an
    opcode/helper spelling.
    """

    kind: EffectKind
    phase: EffectPhase
    subject: str
    relation: str | None = None
    value: int | str | bool | None = None
    operands: tuple[str, ...] = ()
    source: SourceSpan | None = None
    origin: str = "source"
    semantic_sha256: str = ""

    def with_identity(self) -> "Effect":
        if self.semantic_sha256:
            return self
        payload = {
            "kind": self.kind.value,
            "phase": self.phase.value,
            "subject": self.subject,
            "relation": self.relation,
            "value": self.value,
            "operands": list(self.operands),
            "source": asdict(self.source) if self.source else None,
            "origin": self.origin,
        }
        return Effect(**{**asdict(self), "kind": self.kind,
                         "phase": self.phase,
                         "source": self.source,
                         "operands": self.operands,
                         "semantic_sha256": digest(payload)})


@dataclass(frozen=True)
class HelperEffectCatalogEntry:
    extractor_key: str
    source: SourceSpan
    effects: tuple[Effect, ...]
    semantic_sha256: str


@dataclass(frozen=True)
class AssumptionLedgerEntry:
    assumption_id: str
    classification: AssumptionClass
    statement: str
    consumed_by: tuple[str, ...]
    source: SourceSpan | None = None
    semantic_sha256: str = ""

    def with_identity(self) -> "AssumptionLedgerEntry":
        if self.semantic_sha256:
            return self
        payload = {
            "assumption_id": self.assumption_id,
            "classification": self.classification.value,
            "statement": self.statement,
            "consumed_by": list(self.consumed_by),
            "source": asdict(self.source) if self.source else None,
        }
        return AssumptionLedgerEntry(
            assumption_id=self.assumption_id,
            classification=self.classification,
            statement=self.statement,
            consumed_by=self.consumed_by,
            source=self.source,
            semantic_sha256=digest(payload),
        )


@dataclass(frozen=True)
class ProvenanceEdge:
    producer: str
    consumer: str
    relation: str
    source: SourceSpan | None = None


@dataclass(frozen=True)
class EffectProblem:
    """Opcode-free input accepted by the discovery engine."""

    problem_id: str
    source_commit: str
    preconditions: tuple[Effect, ...]
    guards: tuple[Effect, ...]
    generic: tuple[Effect, ...]
    specialized: tuple[Effect, ...]
    installer: tuple[Effect, ...] = ()
    mutation: tuple[Effect, ...] = ()
    provenance: tuple[ProvenanceEdge, ...] = ()
    assumptions: tuple[AssumptionLedgerEntry, ...] = ()
    profile: str = "gil-sequential"

    def to_dict(self) -> dict[str, Any]:
        return _jsonable(asdict(self))


@dataclass(frozen=True)
class SourceEffectSummary:
    """Auditable envelope; ``label`` is not passed to the solver."""

    schema_version: int
    label: str
    source_version: str
    source_commit: str
    source_rule_sha256: str
    problem: EffectProblem
    helper_catalog_hashes: tuple[str, ...] = ()
    construction_inputs: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return _jsonable(asdict(self))


@dataclass(frozen=True)
class ProofEffectIR:
    """Name-erased, typed input to specialization proof synthesis.

    Source extraction and family adapters end before this boundary.  Goal
    synthesis may inspect only effect kinds/relations and therefore cannot
    dispatch on CPython opcode, family, uop, helper, or contract identifiers.
    """

    schema_version: int
    effects: tuple[Effect, ...]
    lowering_diagnostics: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return _jsonable(asdict(self))


@dataclass(frozen=True)
class AdapterEffectIR:
    """Name-erased executable evidence used to synthesize an adapter.

    The proof Effect IR intentionally erases operation parameters because they
    do not select a proof schema.  Adapter generation needs those parameters,
    so this second IR binds a reviewed semantic primitive to source-derived
    stack/effect structure without carrying opcode, family, uop, or helper
    spellings.
    """

    schema_version: int
    proof_effect_ir_sha256: str
    semantic_contract_id: str
    semantic_contract_sha256: str
    effects: tuple[Effect, ...]
    lowering_diagnostics: tuple[str, ...] = ()
    semantic_sha256: str = ""

    def with_identity(self) -> "AdapterEffectIR":
        if self.semantic_sha256:
            return self
        payload = {
            "schema_version": self.schema_version,
            "proof_effect_ir_sha256": self.proof_effect_ir_sha256,
            "semantic_contract_id": self.semantic_contract_id,
            "semantic_contract_sha256": self.semantic_contract_sha256,
            "effects": [effect.semantic_sha256 for effect in self.effects],
            "lowering_diagnostics": self.lowering_diagnostics,
        }
        return AdapterEffectIR(
            schema_version=self.schema_version,
            proof_effect_ir_sha256=self.proof_effect_ir_sha256,
            semantic_contract_id=self.semantic_contract_id,
            semantic_contract_sha256=self.semantic_contract_sha256,
            effects=self.effects,
            lowering_diagnostics=self.lowering_diagnostics,
            semantic_sha256=digest(payload),
        )

    def to_dict(self) -> dict[str, Any]:
        return _jsonable(asdict(self))


def digest(value: object) -> str:
    return sha256(
        json.dumps(value, sort_keys=True, separators=(",", ":"),
                   ensure_ascii=True).encode()
    ).hexdigest()


def source_span(file: str, text: str, start_line: int,
                end_line: int | None = None) -> SourceSpan:
    return SourceSpan(
        file=file,
        start_line=start_line,
        end_line=start_line if end_line is None else end_line,
        text_sha256=sha256(text.encode()).hexdigest(),
    )


def identified_effects(effects: Iterable[Effect]) -> tuple[Effect, ...]:
    return tuple(effect.with_identity() for effect in effects)


def _jsonable(value: Any) -> Any:
    if isinstance(value, Enum):
        return value.value
    if isinstance(value, Mapping):
        return {str(key): _jsonable(item) for key, item in value.items()}
    if isinstance(value, (tuple, list)):
        return [_jsonable(item) for item in value]
    return value
