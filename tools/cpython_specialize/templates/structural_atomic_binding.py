"""Semantic-atom composition for source-evidence-backed stateful rules.

Stack-part recognition is still validated by the Rocq renderer witness in the
legacy family module.  Every other protocol field is decomposed here and
matched independently, so installer/action/guard/runtime changes no longer
depend on a hand-written conjunction matcher.
"""

from __future__ import annotations

from ..atomic_contract_catalog import AtomicContractCatalog
from ..effect_ir import ProofEffectIR, digest
from ..guard_prefix_ir import (
    GUARD_EVALUATION_PREFIX_PROTOCOL,
    canonical_exit_role,
)
from ..reviewed_atomic_catalog import DEFAULT_ATOMIC_CONTRACT_CATALOG
from .action_precondition_semantics import classify_action_precondition
from .macro_effect_ir import compose_macro_effect, macro_effect_parameters
from .normalize import NormalizedRule
from .semantic_atoms import (
    AtomicSemanticContract,
    SemanticAtom,
    SemanticAtomKind,
    SemanticBindingResult,
    atomic_contract,
    bind_semantic_atoms_from_scoped_catalog,
    semantic_atom,
)
from .structural_adapter_semantics import (
    structural_protocol_components,
)


def _protocol_atoms(
    kind: SemanticAtomKind,
    value: str | None,
    *,
    origin: str,
) -> tuple[SemanticAtom, ...]:
    return tuple(
        semantic_atom(kind, component, origin=origin)
        for component in structural_protocol_components(value)
    )


def _source_binding_payload(rule: NormalizedRule) -> dict[str, object]:
    return {
        "transition_kind": rule.construction_transition_kind,
        "semantic_atoms": sorted(rule.construction_source_semantic_atoms),
        "frontier_contracts": list(rule.construction_frontier_contracts),
        "source_effect_semantic_hashes": sorted(
            rule.construction_source_effect_semantic_hashes
        ),
        "atomic_contract_hashes": sorted(
            rule.construction_atomic_contract_hashes
        ),
        "source_content_hashes": sorted(
            rule.construction_source_content_hashes
        ),
        "interprocedural_binding_hashes": sorted(
            rule.construction_interprocedural_binding_hashes
        ),
    }


def extracted_structural_atoms(rule: NormalizedRule) -> tuple[SemanticAtom, ...]:
    macro_result = compose_macro_effect(rule)
    if macro_result.effect is None:
        return (
            semantic_atom(
                SemanticAtomKind.MACRO_EFFECT,
                "unresolved",
                origin="normalized-source",
                parameters=(("diagnostics", repr(macro_result.diagnostics)),),
            ),
        )
    atoms: list[SemanticAtom] = [
        semantic_atom(
            SemanticAtomKind.CONSTRUCTION,
            rule.construction_kind or "unresolved",
            origin="normalized-source",
        ),
        semantic_atom(
            SemanticAtomKind.GENERIC_OPERATION,
            rule.generic_operation or "unresolved",
            origin="normalized-source",
        ),
        semantic_atom(
            SemanticAtomKind.MACRO_EFFECT,
            "canonical-stack-transition",
            origin="normalized-source",
            parameters=macro_effect_parameters(macro_result.effect),
        ),
        semantic_atom(
            SemanticAtomKind.DEOPT,
            "generic-target" if rule.deopt_target == rule.family else "different-target",
            origin="normalized-source",
        ),
    ]
    atoms.extend(_protocol_atoms(
        SemanticAtomKind.INSTALLER,
        rule.construction_installation_invariant,
        origin="normalized-source",
    ))
    atoms.extend(_protocol_atoms(
        SemanticAtomKind.PRODUCER_CONSUMER,
        rule.construction_producer_consumer_protocol,
        origin="normalized-source",
    ))
    atoms.extend(_protocol_atoms(
        SemanticAtomKind.STABILITY,
        rule.construction_stability_protocol,
        origin="normalized-source",
    ))
    atoms.extend(_protocol_atoms(
        SemanticAtomKind.EXECUTION,
        rule.construction_execution_protocol,
        origin="normalized-source",
    ))
    atoms.extend(
        semantic_atom(
            SemanticAtomKind.SOURCE_BINDING,
            source_atom,
            origin="source-effect-contract-binding",
        )
        for source_atom in rule.construction_source_semantic_atoms
    )
    if rule.selector_operation is not None:
        atoms.append(
            semantic_atom(
                SemanticAtomKind.GENERIC_OPERATION,
                rule.selector_operation,
                origin="normalized-source",
                parameters=(("role", "selector-operation"),),
            )
        )
    atoms.extend(
        semantic_atom(
            SemanticAtomKind.ACTION_PRIMITIVE,
            feature,
            origin="normalized-source",
            parameters=(("role", "feature"),),
        )
        for feature in rule.action.semantic_features
    )
    atoms.extend(
        semantic_atom(
            SemanticAtomKind.ACTION_PRECONDITION,
            (
                "unresolved"
                if (classified := classify_action_precondition(precondition))
                is None
                else classified.effect_relation
            ),
            origin="normalized-source",
            parameters=(
                ("logical-offsets", repr(precondition.stack_offsets)),
                ("physical-offsets", repr(precondition.physical_offsets)),
            ),
        )
        for precondition in rule.action.preconditions
    )
    atoms.extend(
        semantic_atom(
            SemanticAtomKind.GUARD,
            guard.semantic_kind,
            origin="normalized-source",
            parameters=(
                ("offsets", repr(guard.stack_offsets)),
                ("exit", guard.exit_kind),
            ),
        )
        for guard in rule.guards
    )
    atoms.extend(
        semantic_atom(
            SemanticAtomKind.RUNTIME_EFFECT,
            effect.classification,
            origin="normalized-source",
            parameters=(("primitive", effect.primitive),),
        )
        for effect in rule.runtime_effects
    )
    guard_prefix_proved = (
        GUARD_EVALUATION_PREFIX_PROTOCOL
        in rule.construction_source_semantic_atoms
    )
    atoms.extend(
        semantic_atom(
            SemanticAtomKind.EXIT,
            exit.classification,
            origin="normalized-source",
            parameters=(
                (
                    "role",
                    canonical_exit_role(
                        exit.role,
                        exit.classification,
                        guard_prefix_proved=guard_prefix_proved,
                    ),
                ),
                ("kind", exit.exit_kind),
            ),
        )
        for exit in rule.exits
    )
    atoms.extend(
        semantic_atom(
            SemanticAtomKind.COUNTER,
            counter.access_kind,
            origin="normalized-source",
            parameters=(
                ("role", counter.role),
                ("delta", counter.delta),
                ("conditional", str(counter.conditional).lower()),
            ),
        )
        for counter in rule.counter_effects
    )
    return tuple(atoms)


def bind_structural_semantic_scope(
    rule: NormalizedRule,
    proof_effect_ir: ProofEffectIR,
    *,
    semantic_scope_id: str,
    scope_id: str,
    catalog: AtomicContractCatalog = DEFAULT_ATOMIC_CONTRACT_CATALOG,
) -> SemanticBindingResult:
    if rule.construction_source_semantic_atoms:
        if (
            not rule.construction_source_binding_sha256
            or rule.construction_source_binding_sha256
            != digest(_source_binding_payload(rule))
            or not rule.construction_atomic_contract_hashes
        ):
            return SemanticBindingResult(
                "rejected",
                None,
                ("source-effect semantic atom binding identity drift",),
            )
    catalog_atoms = tuple(
        AtomicSemanticContract(
            schema_version=entry.schema_version,
            contract_id=entry.contract_id,
            parent_contract_id=catalog.catalog_id,
            atom=semantic_atom(
                SemanticAtomKind(entry.semantic_kind),
                entry.semantic_id,
                origin="reviewed-contract",
                parameters=entry.parameters,
            ),
            provenance_sha256=entry.semantic_sha256,
        ).with_identity()
        for entry in catalog.entries_for_scope(semantic_scope_id)
    )
    catalog_atom_keys = {item.atom.key() for item in catalog_atoms}
    guard_prefix_proved = (
        GUARD_EVALUATION_PREFIX_PROTOCOL
        in rule.construction_source_semantic_atoms
    )
    if guard_prefix_proved:
        # SourceEffect has already established that these exits form a pure
        # prefix before the first native/observable action.  Bind their
        # semantic role from that content-addressed ordering proof instead of
        # requiring a reviewed row for each CPython EXIT_IF/DEOPT_IF layout.
        for exit in rule.exits:
            if exit.classification != "specialization_guard":
                continue
            atom = semantic_atom(
                SemanticAtomKind.EXIT,
                exit.classification,
                origin="source-derived-guard-prefix",
                parameters=(("role", "guard"), ("kind", exit.exit_kind)),
            )
            if atom.key() in catalog_atom_keys:
                continue
            catalog_atoms += (
                atomic_contract(
                    atom,
                    parent_contract_id=(
                        "guard-prefix.source-order-semantics.v1"
                    ),
                    provenance_sha256=digest({
                        "protocol": GUARD_EVALUATION_PREFIX_PROTOCOL,
                        "source_binding_sha256": (
                            rule.construction_source_binding_sha256
                        ),
                        "source_effect_semantic_hashes": sorted(
                            rule.construction_source_effect_semantic_hashes
                        ),
                        "exit": {
                            "kind": exit.exit_kind,
                            "classification": exit.classification,
                        },
                    }),
                    ordinal=len(catalog_atoms),
                ),
            )
            catalog_atom_keys.add(atom.key())
    for guard in rule.guards:
        if (
            guard.condition_semantic_id is None
            or guard.condition_semantic_sha256 is None
        ):
            continue
        atom = semantic_atom(
            SemanticAtomKind.GUARD,
            guard.semantic_kind,
            origin="reviewed-guard-condition-catalog",
            parameters=(
                ("offsets", repr(guard.stack_offsets)),
                ("exit", guard.exit_kind),
            ),
        )
        if atom.key() in catalog_atom_keys:
            continue
        catalog_atoms += (
            atomic_contract(
                atom,
                parent_contract_id="guard-condition.semantic-catalog.v1",
                provenance_sha256=digest(
                    {
                        "catalog": "guard-condition.semantic-catalog.v1",
                        "entry_id": guard.condition_semantic_id,
                        "semantic_sha256": guard.condition_semantic_sha256,
                    }
                ),
                ordinal=len(catalog_atoms),
            ),
        )
        catalog_atom_keys.add(atom.key())
    recursion_guards = tuple(
        guard for guard in rule.guards
        if guard.semantic_kind == "recursion-budget"
        and guard.condition_semantic_id is not None
        and guard.condition_semantic_sha256 is not None
    )
    recursion_reads = tuple(
        counter for counter in rule.counter_effects
        if counter.role == "guard"
        and counter.access_kind == "read"
        and counter.delta == 0
        and not counter.conditional
    )
    if recursion_guards or recursion_reads:
        if len(recursion_guards) != 1 or len(recursion_reads) != 1:
            return SemanticBindingResult(
                "rejected",
                None,
                (
                    "recursion-budget guard/counter-read relation is "
                    "missing or ambiguous",
                ),
            )
        counter = recursion_reads[0]
        atom = semantic_atom(
            SemanticAtomKind.COUNTER,
            counter.access_kind,
            origin="reviewed-guard-condition-counter-read",
            parameters=(
                ("role", counter.role),
                ("delta", counter.delta),
                ("conditional", str(counter.conditional).lower()),
            ),
        )
        catalog_atoms += (
            atomic_contract(
                atom,
                parent_contract_id=(
                    "guard-condition.counter-read-semantics.v1"
                ),
                provenance_sha256=digest({
                    "guard_condition_semantic_id": (
                        recursion_guards[0].condition_semantic_id
                    ),
                    "guard_condition_semantic_sha256": (
                        recursion_guards[0].condition_semantic_sha256
                    ),
                    "counter_effect": {
                        "role": counter.role,
                        "access_kind": counter.access_kind,
                        "delta": counter.delta,
                        "conditional": counter.conditional,
                    },
                }),
                ordinal=len(catalog_atoms),
            ),
        )
        catalog_atom_keys.add(atom.key())

    stability_components = structural_protocol_components(
        rule.construction_stability_protocol
    )
    if "recursion-budget" in stability_components:
        if len(recursion_guards) != 1 or len(recursion_reads) != 1:
            return SemanticBindingResult(
                "rejected",
                None,
                (
                    "recursion-budget stability has no unique "
                    "source guard/counter-read witness",
                ),
            )
        atom = semantic_atom(
            SemanticAtomKind.STABILITY,
            "recursion-budget",
            origin="reviewed-guard-condition-stability",
        )
        if atom.key() not in catalog_atom_keys:
            counter = recursion_reads[0]
            catalog_atoms += (
                atomic_contract(
                    atom,
                    parent_contract_id=(
                        "guard-condition.recursion-stability-semantics.v1"
                    ),
                    provenance_sha256=digest({
                        "guard_condition_semantic_id": (
                            recursion_guards[0].condition_semantic_id
                        ),
                        "guard_condition_semantic_sha256": (
                            recursion_guards[0].condition_semantic_sha256
                        ),
                        "counter_effect": {
                            "role": counter.role,
                            "access_kind": counter.access_kind,
                            "delta": counter.delta,
                            "conditional": counter.conditional,
                        },
                        "proof_effect_ir_sha256": digest(
                            proof_effect_ir.to_dict()
                        ),
                    }),
                    ordinal=len(catalog_atoms),
                ),
            )
            catalog_atom_keys.add(atom.key())
    for source_atom in rule.construction_source_semantic_atoms:
        atom = semantic_atom(
            SemanticAtomKind.SOURCE_BINDING,
            source_atom,
            origin="reviewed-source-effect-contract",
        )
        catalog_atoms += (
            atomic_contract(
                atom,
                parent_contract_id="source-effect.atomic-contracts.v1",
                provenance_sha256=digest({
                    "source_binding_sha256": (
                        rule.construction_source_binding_sha256
                    ),
                    "atomic_contract_hashes": sorted(
                        rule.construction_atomic_contract_hashes
                    ),
                    "semantic_atom": source_atom,
                }),
                ordinal=len(catalog_atoms),
            ),
        )
    for precondition in rule.action.preconditions:
        classified = classify_action_precondition(precondition)
        if classified is None:
            continue
        atom = semantic_atom(
            SemanticAtomKind.ACTION_PRECONDITION,
            classified.effect_relation,
            origin="reviewed-contract",
            parameters=(
                ("logical-offsets", repr(precondition.stack_offsets)),
                ("physical-offsets", repr(precondition.physical_offsets)),
            ),
        )
        catalog_atoms += (
            atomic_contract(
                atom,
                parent_contract_id="action-precondition.semantic-catalog.v1",
                provenance_sha256=digest(
                    {
                        "catalog": "action-precondition.semantic-catalog.v1",
                        "relation": classified.effect_relation,
                        "predicate_semantic_sha256": (
                            precondition.predicate_semantic_sha256
                        ),
                        "condition": " ".join(
                            (precondition.condition or "").split()
                        ),
                    }
                ),
                ordinal=len(catalog_atoms),
            ),
        )
    return bind_semantic_atoms_from_scoped_catalog(
        extracted_structural_atoms(rule),
        catalog_atoms,
        proof_effect_ir_sha256=digest(proof_effect_ir.to_dict()),
        scope_id=scope_id,
    )
