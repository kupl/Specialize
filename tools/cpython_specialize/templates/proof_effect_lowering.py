"""Lower normalized CPython rules to the typed, name-erased ProofEffectIR."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ..effect_ir import (
    PROOF_EFFECT_IR_SCHEMA_VERSION,
    Effect,
    EffectKind,
    EffectPhase,
    ProofEffectIR,
    identified_effects,
)
from .action_precondition_semantics import classify_action_precondition
from .normalize import NormalizedRule

if TYPE_CHECKING:
    from ..generic_path_ir import GenericPathIR


def _effect(
    kind: EffectKind,
    phase: EffectPhase,
    subject: str,
    *,
    relation: str | None = None,
    value: int | str | bool | None = None,
    operands: tuple[str, ...] = (),
) -> Effect:
    return Effect(
        kind=kind,
        phase=phase,
        subject=subject,
        relation=relation,
        value=value,
        operands=operands,
        origin="normalized-source-effect",
    )


def _has_generic_evidence(rule: NormalizedRule) -> bool:
    return bool(
        rule.generic_operation is not None
        or rule.sequence_evidence_provenance
        or rule.truth_evidence_provenance
        or rule.comparison_evidence_provenance
        or rule.subscript_evidence_provenance
        or rule.construction_kind is not None
    )


def lower_proof_effect_ir(
    rule: NormalizedRule,
    generic_path_ir: "GenericPathIR | None" = None,
) -> ProofEffectIR:
    """Produce proof-relevant effects; concrete source names never cross."""

    effects: list[Effect] = [
        _effect(
            EffectKind.SPECIALIZED_TRANSITION,
            EffectPhase.SPECIALIZED,
            "fast-transition",
            relation=rule.action.kind,
            value=rule.action.semantic_boundary,
            operands=(
                f"inputs:{rule.action.input_arity}",
                f"outputs:{rule.action.output_arity}",
            ),
        ),
        _effect(
            EffectKind.DEOPT,
            EffectPhase.SPECIALIZED,
            "deopt-transition",
            relation="guard-failure",
            value=len(rule.exits),
            operands=tuple(sorted(item.classification for item in rule.exits)),
        ),
    ]
    if _has_generic_evidence(rule):
        effects.append(
            _effect(
                EffectKind.GENERIC_TRANSITION,
                EffectPhase.GENERIC,
                "generic-transition",
                relation=(
                    "guard-directed-source-path"
                    if generic_path_ir is not None
                    else "legacy-source-evidence"
                ),
            )
        )
    if generic_path_ir is not None:
        if not generic_path_ir.resolved:
            raise ValueError(
                "guard-directed generic path has an unresolved semantic frontier"
            )
        if generic_path_ir.semantic_operation != rule.generic_operation:
            raise ValueError(
                "guard-directed generic path operation differs from normalized "
                "generic operation"
            )
        effects.append(
            _effect(
                EffectKind.GUARD_DIRECTED_GENERIC_PATH,
                EffectPhase.GENERIC,
                "relevant-generic-path",
                relation=generic_path_ir.extraction_kind,
                value=generic_path_ir.semantic_operation,
                operands=(
                    f"context:{generic_path_ir.context.semantic_sha256}",
                    f"path:{generic_path_ir.semantic_sha256}",
                    f"binding:{generic_path_ir.binding_sha256}",
                    f"steps:{len(generic_path_ir.steps)}",
                    f"frontier:{len(generic_path_ir.semantic_frontier)}",
                ),
            )
        )

    for guard in rule.guards:
        effects.append(
            _effect(
                EffectKind.GUARD_PREDICATE,
                EffectPhase.GUARD,
                "runtime-guard",
                relation=guard.semantic_kind,
                operands=(
                    f"logical:{guard.stack_offsets!r}",
                    f"physical:{guard.physical_offsets!r}",
                ),
            )
        )
    if not rule.guards and rule.construction_kind is not None:
        effects.append(
            _effect(
                EffectKind.PRODUCER_SELECTION,
                EffectPhase.INSTALLER,
                "producer-selection",
                relation="source-derived",
            )
        )

    for precondition in rule.action.preconditions:
        domain = classify_action_precondition(precondition)
        effects.append(
            _effect(
                EffectKind.ACTION_DOMAIN,
                EffectPhase.PRECONDITION,
                "action-domain",
                relation=(
                    "unresolved"
                    if domain is None
                    else domain.effect_relation
                ),
                operands=(
                    f"logical:{precondition.stack_offsets!r}",
                    f"physical:{precondition.physical_offsets!r}",
                ),
            )
        )

    action_parts = tuple(part for part in rule.parts if part.role == "action")
    is_pure = bool(action_parts) and all(
        "pure" in part.annotations for part in action_parts
    ) and all(
        effect.classification == "allocation_failure"
        for effect in rule.runtime_effects
    )
    effects.append(
        _effect(
            EffectKind.PURE_ACTION if is_pure else EffectKind.OBSERVABLE,
            EffectPhase.SPECIALIZED,
            "action-observation-boundary",
            relation="pure" if is_pure else "observable",
            value=len(rule.runtime_effects),
        )
    )

    cache_widths = tuple(
        width
        for part in rule.parts
        for width in part.cache_widths
    )
    if cache_widths and rule.construction_kind is not None:
        for width in cache_widths:
            effects.append(
                _effect(
                    EffectKind.CACHE_READ,
                    EffectPhase.SPECIALIZED,
                    "cache-field",
                    relation="typed-width",
                    value=width,
                )
            )
    if rule.construction_kind is not None:
        protocol_slots = (
            ("installation", rule.construction_installation_invariant),
            ("producer-consumer", rule.construction_producer_consumer_protocol),
            ("stability", rule.construction_stability_protocol),
            ("execution", rule.construction_execution_protocol),
        )
        effects.append(
            _effect(
                EffectKind.INSTALLER_PROTOCOL,
                EffectPhase.INSTALLER,
                "installer-protocol",
                relation="source-derived",
                operands=tuple(
                    f"{slot}:{str(bool(value)).lower()}"
                    for slot, value in protocol_slots
                ),
            )
        )

    # Exact-value truthiness is lowered as independent typed components.  A
    # malformed component composition is left to the fail-closed leaf matcher
    # instead of being approximated here.
    if rule.truth_value_domain is not None:
        from .families.truthiness import analyze_truthiness_composition

        truth = analyze_truthiness_composition(rule)
        if truth.ready:
            composition = truth.composition
            assert composition is not None
            effects.extend(
                (
                    _effect(
                        EffectKind.SEMANTIC_PRIMITIVE,
                        EffectPhase.SPECIALIZED,
                        "truth-action",
                        relation=composition.action.semantic_id,
                        value=composition.action.required_domain,
                        operands=(
                            f"result-mode:{composition.action.result_mode}",
                            f"inputs:{composition.stack.action_input_arity}",
                            f"outputs:{composition.stack.action_output_arity}",
                        ),
                    ),
                    _effect(
                        EffectKind.CLEANUP_TRANSITION,
                        EffectPhase.SPECIALIZED,
                        "post-action-cleanup",
                        relation="pop-retained-inputs",
                        value=composition.stack.cleanup_pop_count,
                        operands=("after-action:true", "resource-neutral:true"),
                    ),
                    _effect(
                        EffectKind.STACK_PROTOCOL,
                        EffectPhase.SPECIALIZED,
                        "net-stack-transition",
                        relation="replace-one-with-one",
                        value=composition.stack.protocol,
                        operands=(
                            f"action-inputs:{composition.stack.action_input_arity}",
                            f"action-outputs:{composition.stack.action_output_arity}",
                            f"cleanup-pops:{composition.stack.cleanup_pop_count}",
                        ),
                    ),
                    _effect(
                        EffectKind.GUARD_PREFIX,
                        EffectPhase.GUARD,
                        "pre-action-prefix",
                        relation="effect-free",
                        value=composition.stack.guard_part_count,
                        operands=(
                            "guard-before-action:true",
                            f"cache-skip-width:{composition.stack.cache_skip_width}",
                        ),
                    ),
                    _effect(
                        EffectKind.INSTALLER_PROTOCOL,
                        EffectPhase.INSTALLER,
                        "installed-value-domain",
                        relation="selector-establishes-domain",
                        value=composition.installed_domain or "missing",
                        operands=(f"runtime-guard:{composition.guard_domain}",),
                    ),
                )
            )

    has_version_guard = any(
        "version" in guard.semantic_kind for guard in rule.guards
    )
    if has_version_guard or (
        cache_widths
        and rule.construction_kind is not None
        and rule.construction_stability_protocol is not None
    ):
        effects.append(
            _effect(
                EffectKind.VERSION_STABILITY,
                EffectPhase.MUTATION,
                "version-stability",
                relation="guard-or-invalidation",
            )
        )

    for counter in rule.counter_effects:
        effects.append(
            _effect(
                EffectKind.COUNTER_TRANSITION,
                EffectPhase.SPECIALIZED,
                "state-counter",
                relation=counter.access_kind,
                value=counter.delta,
                operands=(f"conditional:{str(counter.conditional).lower()}",),
            )
        )
    for runtime in rule.runtime_effects:
        effects.append(
            _effect(
                EffectKind.EXCEPTION_BOUNDARY,
                EffectPhase.SPECIALIZED,
                "runtime-boundary",
                relation=runtime.classification,
            )
        )

    protocol = " ".join(
        value
        for value in (
            rule.construction_installation_invariant,
            rule.construction_producer_consumer_protocol,
            rule.construction_stability_protocol,
            rule.construction_execution_protocol,
        )
        if value
    ).lower()
    if any(
        token in protocol
        for token in ("ordered", "selector", "tagged", "marker", "dispatch")
    ):
        effects.append(
            _effect(
                EffectKind.SELECTOR_PROTOCOL,
                EffectPhase.INSTALLER,
                "selector-protocol",
                relation="ordered-or-tagged",
            )
        )
    if rule.counter_effects and "frame" in protocol:
        effects.append(
            _effect(
                EffectKind.FRAME_ENTRY,
                EffectPhase.SPECIALIZED,
                "frame-entry",
                relation="counter-sensitive",
            )
        )

    has_failure_witness = any(
        (
            rule.construction_failure_witness_theorem,
            rule.construction_failure_state_predicate,
            rule.construction_failure_generic_observation,
            rule.construction_failure_specialized_observation,
        )
    )
    if has_failure_witness:
        effects.append(
            _effect(
                EffectKind.OBSERVATION_DIFFERENCE,
                EffectPhase.SPECIALIZED,
                "source-bound-witness",
                relation="refinement-refutation",
                operands=(
                    f"state:{str(bool(rule.construction_failure_state_predicate)).lower()}",
                    f"generic:{str(bool(rule.construction_failure_generic_observation)).lower()}",
                    f"specialized:{str(bool(rule.construction_failure_specialized_observation)).lower()}",
                ),
            )
        )

    # Source order is irrelevant to proof planning.  Sorting also makes guard
    # and macro reordering mutations stable by construction.
    identified = identified_effects(effects)
    ordered = tuple(
        sorted(
            identified,
            key=lambda effect: (
                effect.kind.value,
                effect.phase.value,
                effect.relation or "",
                repr(effect.value),
                effect.operands,
            ),
        )
    )
    return ProofEffectIR(
        schema_version=PROOF_EFFECT_IR_SCHEMA_VERSION,
        effects=ordered,
    )
