"""Family-neutral semantic atoms and exact, auditable contract composition.

The old extraction adapters describe whole combinations of guards, actions,
stack protocols, fallback routes, and runtime effects.  This module gives the
automatic path a smaller unit of reuse: one independently identified semantic
fact.  A binding succeeds only when every extracted fact has exactly one
reviewed contract fact and every required contract fact is present.

Concrete source spellings are allowed only in ``source-binding`` atoms.  They
are evidence that a reviewed contract was attached to the source; proof-schema
selection continues to consume the name-erased ``ProofEffectIR``.
"""

from __future__ import annotations

from collections import defaultdict, deque
from dataclasses import asdict, dataclass, replace
from enum import Enum
from typing import Iterable

from ..effect_ir import digest


SEMANTIC_ATOM_SCHEMA_VERSION = 1
SEMANTIC_BINDING_IR_SCHEMA_VERSION = 1
ATOMIC_ADAPTER_SCHEMA_ID = "effect-ir.semantic-atoms.v1"


class SemanticAtomKind(str, Enum):
    SOURCE_BINDING = "source-binding"
    GUARD = "guard"
    ACTION_PRECONDITION = "action-precondition"
    ACTION_PRIMITIVE = "action-primitive"
    # Whole-macro transition after action/cleanup/auxiliary composition.
    MACRO_EFFECT = "macro-effect"
    GENERIC_OPERATION = "generic-operation"
    DEOPT = "deopt"
    STACK = "stack"
    PURITY = "purity"
    RUNTIME_EFFECT = "runtime-effect"
    EXIT = "exit"
    CONSTRUCTION = "construction"
    INSTALLER = "installer"
    PRODUCER_CONSUMER = "producer-consumer"
    STABILITY = "stability"
    EXECUTION = "execution"
    COUNTER = "counter"
    CACHE = "cache"
    FRAME = "frame"
    OBSERVATION = "observation"


@dataclass(frozen=True)
class SemanticAtom:
    """One extracted or reviewed semantic fact.

    ``semantic_id`` names one meaning in the reviewed vocabulary.  Parameters
    instantiate that meaning (for example, operand offset or stack arity) and
    are sorted so source order cannot influence matching.
    """

    schema_version: int
    kind: SemanticAtomKind
    semantic_id: str
    parameters: tuple[tuple[str, str], ...] = ()
    origin: str = "source"
    semantic_sha256: str = ""

    def with_identity(self) -> "SemanticAtom":
        parameters = tuple(sorted(self.parameters))
        payload = {
            "schema_version": self.schema_version,
            "kind": self.kind.value,
            "semantic_id": self.semantic_id,
            "parameters": parameters,
        }
        return replace(
            self,
            parameters=parameters,
            semantic_sha256=digest(payload),
        )

    def key(self) -> tuple[str, str, tuple[tuple[str, str], ...]]:
        identified = self if self.semantic_sha256 else self.with_identity()
        return (
            identified.kind.value,
            identified.semantic_id,
            identified.parameters,
        )


@dataclass(frozen=True)
class AtomicSemanticContract:
    """A reviewed contract for exactly one semantic atom."""

    schema_version: int
    contract_id: str
    parent_contract_id: str
    atom: SemanticAtom
    provenance_sha256: str
    semantic_sha256: str = ""

    def with_identity(self) -> "AtomicSemanticContract":
        atom = self.atom.with_identity()
        payload = {
            "schema_version": self.schema_version,
            "contract_id": self.contract_id,
            "parent_contract_id": self.parent_contract_id,
            "atom_sha256": atom.semantic_sha256,
            "provenance_sha256": self.provenance_sha256,
        }
        return replace(self, atom=atom, semantic_sha256=digest(payload))


@dataclass(frozen=True)
class SemanticBindingEdge:
    extracted_atom_sha256: str
    contract_atom_sha256: str
    relation: str = "exact"


@dataclass(frozen=True)
class SemanticBindingIR:
    """Content-addressed result of composing independent semantic atoms."""

    schema_version: int
    proof_effect_ir_sha256: str
    extracted_atoms: tuple[SemanticAtom, ...]
    contracts: tuple[AtomicSemanticContract, ...]
    bindings: tuple[SemanticBindingEdge, ...]
    semantic_sha256: str = ""

    def with_identity(self) -> "SemanticBindingIR":
        atoms = tuple(
            sorted(
                (atom.with_identity() for atom in self.extracted_atoms),
                key=lambda atom: (atom.key(), atom.semantic_sha256),
            )
        )
        contracts = tuple(
            sorted(
                (contract.with_identity() for contract in self.contracts),
                key=lambda contract: (
                    contract.atom.key(),
                    contract.contract_id,
                    contract.semantic_sha256,
                ),
            )
        )
        bindings = tuple(
            sorted(
                self.bindings,
                key=lambda edge: (
                    edge.extracted_atom_sha256,
                    edge.contract_atom_sha256,
                    edge.relation,
                ),
            )
        )
        payload = {
            "schema_version": self.schema_version,
            "proof_effect_ir_sha256": self.proof_effect_ir_sha256,
            "extracted_atoms": [atom.semantic_sha256 for atom in atoms],
            "contracts": [contract.semantic_sha256 for contract in contracts],
            "bindings": [asdict(edge) for edge in bindings],
        }
        return replace(
            self,
            extracted_atoms=atoms,
            contracts=contracts,
            bindings=bindings,
            semantic_sha256=digest(payload),
        )


@dataclass(frozen=True)
class SemanticBindingResult:
    status: str
    binding_ir: SemanticBindingIR | None
    diagnostics: tuple[str, ...] = ()


def semantic_atom(
    kind: SemanticAtomKind,
    semantic_id: str,
    *,
    origin: str,
    parameters: Iterable[tuple[str, object]] = (),
) -> SemanticAtom:
    """Construct a canonical atom without exposing ordering conventions."""

    return SemanticAtom(
        schema_version=SEMANTIC_ATOM_SCHEMA_VERSION,
        kind=kind,
        semantic_id=str(semantic_id),
        parameters=tuple((str(key), str(value)) for key, value in parameters),
        origin=origin,
    ).with_identity()


def atomic_contract(
    atom: SemanticAtom,
    *,
    parent_contract_id: str,
    provenance_sha256: str,
    ordinal: int,
) -> AtomicSemanticContract:
    """Split one reviewed profile into an independently identified fact."""

    contract_id = (
        f"{parent_contract_id}.atom.{atom.kind.value}.{ordinal}.v1"
    )
    return AtomicSemanticContract(
        schema_version=SEMANTIC_ATOM_SCHEMA_VERSION,
        contract_id=contract_id,
        parent_contract_id=parent_contract_id,
        atom=replace(atom, origin="reviewed-contract", semantic_sha256=""),
        provenance_sha256=provenance_sha256,
    ).with_identity()


def bind_semantic_atoms(
    extracted_atoms: Iterable[SemanticAtom],
    contract_atoms: Iterable[AtomicSemanticContract],
    *,
    proof_effect_ir_sha256: str,
    require_exact_coverage: bool = True,
) -> SemanticBindingResult:
    """Compose atoms by meaning, independently of family/adapter identity.

    Multiplicity is significant: two operand guards require two reviewed guard
    facts.  Matching is deterministic and rejects missing, ambiguous, or
    unexpected facts instead of selecting the first compatible profile.
    """

    extracted = tuple(atom.with_identity() for atom in extracted_atoms)
    contracts = tuple(contract.with_identity() for contract in contract_atoms)
    by_key: dict[
        tuple[str, str, tuple[tuple[str, str], ...]],
        deque[AtomicSemanticContract],
    ] = defaultdict(deque)
    for contract in sorted(
        contracts,
        key=lambda item: (item.atom.key(), item.contract_id),
    ):
        by_key[contract.atom.key()].append(contract)

    edges: list[SemanticBindingEdge] = []
    unmatched_extracted: list[SemanticAtom] = []
    for atom in sorted(extracted, key=lambda item: (item.key(), item.semantic_sha256)):
        candidates = by_key.get(atom.key())
        if not candidates:
            unmatched_extracted.append(atom)
            continue
        contract = candidates.popleft()
        edges.append(
            SemanticBindingEdge(
                extracted_atom_sha256=atom.semantic_sha256,
                contract_atom_sha256=contract.semantic_sha256,
            )
        )

    unmatched_contracts = tuple(
        contract for queue in by_key.values() for contract in queue
    )
    diagnostics: list[str] = []
    if unmatched_extracted and require_exact_coverage:
        diagnostics.extend(
            "unreviewed extracted semantic atom: "
            f"{atom.kind.value}/{atom.semantic_id}/{dict(atom.parameters)!r}"
            for atom in unmatched_extracted
        )
    if unmatched_contracts:
        diagnostics.extend(
            "required semantic atom is absent from source: "
            f"{contract.atom.kind.value}/{contract.atom.semantic_id}/"
            f"{dict(contract.atom.parameters)!r}"
            for contract in unmatched_contracts
        )
    if diagnostics:
        return SemanticBindingResult(
            "rejected", None, tuple(dict.fromkeys(diagnostics))
        )

    binding_ir = SemanticBindingIR(
        schema_version=SEMANTIC_BINDING_IR_SCHEMA_VERSION,
        proof_effect_ir_sha256=proof_effect_ir_sha256,
        extracted_atoms=extracted,
        contracts=contracts,
        bindings=tuple(edges),
    ).with_identity()
    return SemanticBindingResult("ready", binding_ir)


def bind_semantic_atoms_from_scoped_catalog(
    extracted_atoms: Iterable[SemanticAtom],
    catalog_atoms: Iterable[AtomicSemanticContract],
    *,
    proof_effect_ir_sha256: str,
    scope_id: str,
) -> SemanticBindingResult:
    """Bind reusable atoms inside one established relational scope.

    The caller first establishes the relational protocol that makes the
    catalog compatible. Unused catalog entries are alternatives rather than
    simultaneous requirements, while unknown source atoms always fail.
    """

    extracted = tuple(atom.with_identity() for atom in extracted_atoms)
    catalog = tuple(contract.with_identity() for contract in catalog_atoms)
    by_key: dict[
        tuple[str, str, tuple[tuple[str, str], ...]],
        list[AtomicSemanticContract],
    ] = defaultdict(list)
    for contract in catalog:
        by_key[contract.atom.key()].append(contract)

    canonical_by_key: dict[
        tuple[str, str, tuple[tuple[str, str], ...]],
        AtomicSemanticContract,
    ] = {}
    unknown: list[SemanticAtom] = []
    for atom in extracted:
        candidates = by_key.get(atom.key(), ())
        if not candidates:
            unknown.append(atom)
            continue
        provenance_sha256 = digest(
            {
                "scope_id": scope_id,
                "reviewed_contracts": sorted(
                    item.semantic_sha256 for item in candidates
                ),
            }
        )
        canonical_by_key[atom.key()] = AtomicSemanticContract(
            schema_version=SEMANTIC_ATOM_SCHEMA_VERSION,
            contract_id=(
                f"{scope_id}.atom.{atom.kind.value}."
                f"{atom.semantic_sha256[:20]}.v1"
            ),
            parent_contract_id=scope_id,
            atom=replace(
                candidates[0].atom,
                origin="reviewed-contract",
                semantic_sha256="",
            ),
            provenance_sha256=provenance_sha256,
        ).with_identity()

    if unknown:
        return SemanticBindingResult(
            "rejected",
            None,
            tuple(
                dict.fromkeys(
                    "unreviewed extracted semantic atom in relational scope: "
                    f"{atom.kind.value}/{atom.semantic_id}/"
                    f"{dict(atom.parameters)!r}"
                    for atom in unknown
                )
            ),
        )

    used_contracts = tuple(
        sorted(
            canonical_by_key.values(),
            key=lambda item: (item.atom.key(), item.contract_id),
        )
    )
    edges = tuple(
        SemanticBindingEdge(
            extracted_atom_sha256=atom.semantic_sha256,
            contract_atom_sha256=canonical_by_key[atom.key()].semantic_sha256,
        )
        for atom in extracted
    )
    binding_ir = SemanticBindingIR(
        schema_version=SEMANTIC_BINDING_IR_SCHEMA_VERSION,
        proof_effect_ir_sha256=proof_effect_ir_sha256,
        extracted_atoms=extracted,
        contracts=used_contracts,
        bindings=edges,
    ).with_identity()
    return SemanticBindingResult("ready", binding_ir)
