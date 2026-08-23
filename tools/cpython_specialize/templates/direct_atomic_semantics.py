"""Family-neutral semantic atoms for direct and composite fast actions.

This module is deliberately ignorant of opcode and family names.  It lowers
the normalized semantic evidence that is already present into independently
matchable facts.  Family modules may construct reviewed contracts from their
human-owned domain records, but they do not get to select a proof schema or a
candidate by running one large conjunction matcher.
"""

from __future__ import annotations

from collections.abc import Iterable

from ..atomic_contract_catalog import AtomicContractCatalog
from ..effect_ir import ProofEffectIR, digest
from ..reviewed_atomic_catalog import DEFAULT_ATOMIC_CONTRACT_CATALOG
from .action_precondition_semantics import classify_action_precondition
from .macro_effect_ir import (
    MacroEffectIR,
    compose_macro_effect,
    macro_effect_parameters,
)
from .normalize import (
    NormalizedActionPrecondition,
    NormalizedCounterEffect,
    NormalizedEffect,
    NormalizedExit,
    NormalizedGuard,
    NormalizedPart,
    NormalizedRule,
)
from .stack_composition import compose_linear_stack
from .semantic_atoms import (
    AtomicSemanticContract,
    SemanticAtom,
    SemanticAtomKind,
    SemanticBindingResult,
    bind_semantic_atoms_from_scoped_catalog,
    semantic_atom,
)


def installer_atoms_from_rule(rule: NormalizedRule) -> tuple[SemanticAtom, ...]:
    """Lower whichever reviewed installer evidence is present.

    The alternatives are selected by populated semantic evidence fields, not
    by family or opcode spelling.  Extraction rejects evidence collisions
    before this stage, so at most one direct installer vocabulary is expected.
    """

    atoms: list[SemanticAtom] = []
    if rule.sequence_container is not None:
        atoms.append(
            semantic_atom(
                SemanticAtomKind.INSTALLER,
                "sequence-domain",
                origin="normalized-source",
                parameters=(
                    ("container", rule.sequence_container),
                    ("arity-mode", rule.sequence_arity_mode or "unresolved"),
                    (
                        "fixed-arity",
                        "none"
                        if rule.sequence_fixed_arity is None
                        else rule.sequence_fixed_arity,
                    ),
                ),
            )
        )
    if rule.truth_value_domain is not None:
        atoms.append(
            semantic_atom(
                SemanticAtomKind.INSTALLER,
                "truth-domain",
                origin="normalized-source",
                parameters=(
                    ("domain", rule.truth_value_domain),
                    (
                        "selector-semantic-id",
                        rule.truth_selector_semantic_id or "unresolved",
                    ),
                ),
            )
        )
    if rule.comparison_value_domain is not None:
        atoms.append(
            semantic_atom(
                SemanticAtomKind.INSTALLER,
                "comparison-domain",
                origin="normalized-source",
                parameters=(
                    ("domain", rule.comparison_value_domain),
                    (
                        "selector-invariant",
                        rule.comparison_selector_invariant or "unresolved",
                    ),
                ),
            )
        )
    if rule.subscript_variant_id is not None:
        atoms.append(
            semantic_atom(
                SemanticAtomKind.INSTALLER,
                "subscript-domain",
                origin="normalized-source",
                parameters=(("variant", rule.subscript_variant_id),),
            )
        )
    return tuple(atoms)


def _precondition_relation(item: NormalizedActionPrecondition) -> str:
    if item.semantic_kind.startswith(("guard:", "contract:", "source:")):
        return item.semantic_kind
    classified = classify_action_precondition(item)
    return "unresolved" if classified is None else classified.effect_relation


def _atoms_from_components(
    *,
    origin: str,
    generic_operation: str | None,
    deopt_is_generic: bool,
    action_operation: str | None,
    action_features: Iterable[str],
    macro_effect: MacroEffectIR,
    guards: Iterable[NormalizedGuard],
    parts: Iterable[NormalizedPart],
    exits: Iterable[NormalizedExit],
    runtime_effects: Iterable[NormalizedEffect],
    preconditions: Iterable[NormalizedActionPrecondition] = (),
    counters: Iterable[NormalizedCounterEffect] = (),
    installers: Iterable[SemanticAtom] = (),
) -> tuple[SemanticAtom, ...]:
    parts = tuple(parts)
    atoms: list[SemanticAtom] = [
        semantic_atom(
            SemanticAtomKind.GENERIC_OPERATION,
            generic_operation or "unresolved",
            origin=origin,
        ),
        semantic_atom(
            SemanticAtomKind.DEOPT,
            "generic-target" if deopt_is_generic else "different-target",
            origin=origin,
        ),
        semantic_atom(
            SemanticAtomKind.MACRO_EFFECT,
            "canonical-stack-transition",
            origin=origin,
            parameters=macro_effect_parameters(macro_effect),
        ),
        semantic_atom(
            SemanticAtomKind.ACTION_PRIMITIVE,
            action_operation or "implicit-direct-transition",
            origin=origin,
            parameters=(("role", "operation"),),
        ),
        semantic_atom(
            SemanticAtomKind.PURITY,
            (
                "pure"
                if any(p.role == "action" and "pure" in p.annotations for p in parts)
                else "unannotated"
            ),
            origin=origin,
        ),
    ]
    atoms.extend(
        semantic_atom(
            SemanticAtomKind.ACTION_PRIMITIVE,
            feature,
            origin=origin,
            parameters=(("role", "feature"),),
        )
        for feature in action_features
    )
    atoms.extend(
        semantic_atom(
            SemanticAtomKind.GUARD,
            guard.semantic_kind,
            origin=origin,
            parameters=(
                ("logical-offsets", repr(guard.stack_offsets)),
                ("physical-offsets", repr(guard.physical_offsets)),
                ("exit", guard.exit_kind),
            ),
        )
        for guard in guards
    )
    atoms.extend(
        semantic_atom(
            SemanticAtomKind.ACTION_PRECONDITION,
            _precondition_relation(item),
            origin=origin,
            parameters=(
                ("logical-offsets", repr(item.stack_offsets)),
                ("physical-offsets", repr(item.physical_offsets)),
            ),
        )
        for item in preconditions
    )
    atoms.extend(
        semantic_atom(
            SemanticAtomKind.RUNTIME_EFFECT,
            item.classification,
            origin=origin,
            parameters=(("role", item.role), ("primitive", item.primitive)),
        )
        for item in runtime_effects
    )
    atoms.extend(
        semantic_atom(
            SemanticAtomKind.EXIT,
            item.classification,
            origin=origin,
            parameters=(("role", item.role), ("kind", item.exit_kind)),
        )
        for item in exits
    )
    atoms.extend(
        semantic_atom(
            SemanticAtomKind.COUNTER,
            item.access_kind,
            origin=origin,
            parameters=(
                ("role", item.role),
                ("delta", item.delta),
                ("conditional", str(item.conditional).lower()),
            ),
        )
        for item in counters
    )
    atoms.extend(
        semantic_atom(
            atom.kind,
            atom.semantic_id,
            origin=origin,
            parameters=atom.parameters,
        )
        for atom in installers
    )
    return tuple(atoms)


def extracted_direct_atoms(rule: NormalizedRule) -> tuple[SemanticAtom, ...]:
    """Lower a direct/composite rule without consulting a family adapter."""

    macro_result = compose_macro_effect(rule)
    if macro_result.effect is None:
        # Keep extraction total: an unresolved atom cannot accidentally bind
        # to a reviewed capability and carries the composition diagnostics.
        unresolved = semantic_atom(
            SemanticAtomKind.MACRO_EFFECT,
            "unresolved",
            origin="normalized-source",
            parameters=(("diagnostics", repr(macro_result.diagnostics)),),
        )
        macro_effect = None
    else:
        unresolved = None
        macro_effect = macro_result.effect

    if macro_effect is None:
        return (unresolved,)  # type: ignore[return-value]
    atoms = _atoms_from_components(
        origin="normalized-source",
        generic_operation=rule.generic_operation,
        deopt_is_generic=rule.deopt_target == rule.family,
        action_operation=rule.action.semantic_operation,
        action_features=rule.action.semantic_features,
        macro_effect=macro_effect,
        guards=rule.guards,
        parts=rule.parts,
        exits=rule.exits,
        runtime_effects=rule.runtime_effects,
        preconditions=rule.action.preconditions,
        counters=rule.counter_effects,
        installers=installer_atoms_from_rule(rule),
    )
    if rule.truth_value_domain is not None:
        stack = compose_linear_stack(rule.parts, rule.action)
        stack_atom = semantic_atom(
            SemanticAtomKind.STACK,
            (
                "unresolved-truth-stack"
                if stack.composition is None
                else "truth-linear-stack"
            ),
            origin="normalized-source",
            parameters=(
                (
                    "protocol",
                    "unresolved"
                    if stack.composition is None
                    else stack.composition.protocol,
                ),
                (
                    "cache-width",
                    -1
                    if stack.composition is None
                    else stack.composition.cache_skip_width,
                ),
            ),
        )
        atoms = tuple(
            atom for atom in atoms if atom.kind is not SemanticAtomKind.STACK
        ) + (stack_atom,)
    return atoms


def bind_direct_semantic_scope(
    rule: NormalizedRule,
    proof_effect_ir: ProofEffectIR,
    *,
    semantic_scope_id: str,
    catalog: AtomicContractCatalog = DEFAULT_ATOMIC_CONTRACT_CATALOG,
) -> SemanticBindingResult:
    """Bind source atoms to independently cataloged renderer vocabulary."""

    reviewed = tuple(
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
    return bind_semantic_atoms_from_scoped_catalog(
        extracted_direct_atoms(rule),
        reviewed,
        proof_effect_ir_sha256=digest(proof_effect_ir.to_dict()),
        scope_id=(
            "direct.atomic-capability-scope."
            f"{catalog.semantic_sha256[:20]}.{semantic_scope_id}"
        ),
    )


def contract_atoms_from_components(**kwargs: object) -> tuple[SemanticAtom, ...]:
    """Build reviewed atoms through the same name-erased lowering vocabulary."""

    return _atoms_from_components(origin="reviewed-contract", **kwargs)  # type: ignore[arg-type]
