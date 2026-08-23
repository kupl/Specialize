"""Independent semantic atoms for reviewed helper-backed fast actions."""

from __future__ import annotations

from typing import Iterable

from ..effect_ir import ProofEffectIR, digest
from ..helper_semantics import HelperSemanticContract
from .macro_effect_ir import (
    StackExtent,
    compose_macro_effect,
    macro_extent_parameters,
    macro_effect_parameters,
)
from .normalize import NormalizedRule
from .semantic_atoms import (
    AtomicSemanticContract,
    SemanticAtom,
    SemanticAtomKind,
    SemanticBindingResult,
    atomic_contract,
    bind_semantic_atoms,
    semantic_atom,
)


def extracted_helper_atoms(rule: NormalizedRule) -> tuple[SemanticAtom, ...]:
    """Lower one helper-backed rule without consulting an adapter profile."""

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
            SemanticAtomKind.SOURCE_BINDING,
            "helper-contract",
            origin="normalized-source",
            parameters=(
                ("helper", rule.action.helper or "missing"),
                ("trusted-contract", rule.action.trusted_contract or "missing"),
            ),
        ),
        semantic_atom(
            SemanticAtomKind.ACTION_PRIMITIVE,
            rule.action.semantic_operation or "unresolved",
            origin="normalized-source",
            parameters=(("value-domain", _guard_domain(rule)),),
        ),
        semantic_atom(
            SemanticAtomKind.MACRO_EFFECT,
            "canonical-stack-transition",
            origin="normalized-source",
            parameters=macro_effect_parameters(macro_result.effect),
        ),
        semantic_atom(
            SemanticAtomKind.GENERIC_OPERATION,
            rule.generic_operation or "unresolved",
            origin="normalized-source",
        ),
        semantic_atom(
            SemanticAtomKind.DEOPT,
            "generic-target" if rule.deopt_target == rule.family else "different-target",
            origin="normalized-source",
        ),
        semantic_atom(
            SemanticAtomKind.PURITY,
            (
                "pure"
                if any(
                    part.role == "action" and "pure" in part.annotations
                    for part in rule.parts
                )
                else "observable"
            ),
            origin="normalized-source",
        ),
    ]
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
            SemanticAtomKind.ACTION_PRECONDITION,
            precondition.semantic_kind,
            origin="normalized-source",
            parameters=(("offsets", repr(precondition.stack_offsets)),),
        )
        for precondition in rule.action.preconditions
    )
    atoms.extend(
        semantic_atom(
            SemanticAtomKind.RUNTIME_EFFECT,
            effect.classification,
            origin="normalized-source",
            parameters=(("role", effect.role), ("primitive", effect.primitive)),
        )
        for effect in rule.runtime_effects
    )
    atoms.extend(
        semantic_atom(
            SemanticAtomKind.EXIT,
            exit.classification,
            origin="normalized-source",
            parameters=(("role", exit.role), ("kind", exit.exit_kind)),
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


def _guard_domain(rule: NormalizedRule) -> str:
    domains = tuple(sorted({guard.semantic_kind for guard in rule.guards}))
    return domains[0] if len(domains) == 1 else repr(domains)


def reviewed_helper_atoms(
    contract: HelperSemanticContract,
) -> tuple[AtomicSemanticContract, ...]:
    """Split a human helper contract into reusable, auditable facts."""

    atoms: list[SemanticAtom] = [
        semantic_atom(
            SemanticAtomKind.SOURCE_BINDING,
            "helper-contract",
            origin="reviewed-contract",
            parameters=(
                ("helper", contract.source_helper),
                ("trusted-contract", contract.source_contract),
            ),
        ),
        semantic_atom(
            SemanticAtomKind.ACTION_PRIMITIVE,
            contract.operation,
            origin="reviewed-contract",
            parameters=(("value-domain", contract.guard_semantic_kind),),
        ),
        semantic_atom(
            SemanticAtomKind.MACRO_EFFECT,
            "canonical-stack-transition",
            origin="reviewed-contract",
            parameters=macro_extent_parameters(
                StackExtent(*contract.macro_input_extent),
                StackExtent(*contract.macro_output_extent),
            ),
        ),
        semantic_atom(
            SemanticAtomKind.GENERIC_OPERATION,
            contract.operation,
            origin="reviewed-contract",
        ),
        semantic_atom(
            SemanticAtomKind.DEOPT,
            "generic-target",
            origin="reviewed-contract",
        ),
        semantic_atom(
            SemanticAtomKind.PURITY,
            "pure",
            origin="reviewed-contract",
        ),
    ]
    atoms.extend(
        semantic_atom(
            SemanticAtomKind.ACTION_PRIMITIVE,
            feature,
            origin="reviewed-contract",
            parameters=(("role", "feature"),),
        )
        for feature in contract.required_action_features
    )
    atoms.extend(
        semantic_atom(
            SemanticAtomKind.GUARD,
            contract.guard_semantic_kind,
            origin="reviewed-contract",
            parameters=(("offsets", repr((offset,))), ("exit", "EXIT_IF")),
        )
        for offset in contract.guard_offsets
    )
    atoms.extend(
        semantic_atom(
            SemanticAtomKind.ACTION_PRECONDITION,
            kind,
            origin="reviewed-contract",
            parameters=(("offsets", repr(offsets)),),
        )
        for kind, offsets in contract.action_preconditions
    )
    atoms.extend(
        semantic_atom(
            SemanticAtomKind.RUNTIME_EFFECT,
            classification,
            origin="reviewed-contract",
            parameters=(("role", "action"), ("primitive", primitive)),
        )
        for primitive, classification in contract.runtime_effects
    )
    atoms.extend(
        semantic_atom(
            SemanticAtomKind.EXIT,
            "specialization_guard",
            origin="reviewed-contract",
            parameters=(("role", "guard"), ("kind", "EXIT_IF")),
        )
        for _offset in contract.guard_offsets
    )
    atoms.extend(
        semantic_atom(
            SemanticAtomKind.EXIT,
            classification,
            origin="reviewed-contract",
            parameters=(("role", "action"), ("kind", kind)),
        )
        for kind, classification in contract.action_exits
    )
    parent_id = contract.semantic_id
    return tuple(
        atomic_contract(
            atom,
            parent_contract_id=parent_id,
            provenance_sha256=contract.binding_sha256,
            ordinal=index,
        )
        for index, atom in enumerate(atoms)
    )


def bind_helper_semantics(
    rule: NormalizedRule,
    proof_effect_ir: ProofEffectIR,
    contract: HelperSemanticContract,
) -> SemanticBindingResult:
    extracted = tuple(
        atom for atom in extracted_helper_atoms(rule)
        if atom.kind is not SemanticAtomKind.SOURCE_BINDING
    )
    reviewed = tuple(
        item for item in reviewed_helper_atoms(contract)
        if item.atom.kind is not SemanticAtomKind.SOURCE_BINDING
    )
    return bind_semantic_atoms(
        extracted,
        reviewed,
        proof_effect_ir_sha256=digest(proof_effect_ir.to_dict()),
    )
