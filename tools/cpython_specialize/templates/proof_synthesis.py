"""Goal-directed proof planning over normalized, typed specialization effects.

This module is intentionally unable to import the leaf-template registry, the
family matchers, or the Rocq backend table.  It receives one ``ProofEffectIR``
and produces capabilities plus proof obligations.  Concrete opcode, uop,
helper, family, and contract identifiers are evidence bindings only and are
never consulted when selecting the proof schema.
"""

from __future__ import annotations

from dataclasses import replace
from hashlib import sha256
import json
from typing import Iterable

from ..effect_ir import (
    PROOF_EFFECT_IR_SCHEMA_VERSION,
    Effect,
    EffectKind,
    ProofEffectIR,
)
from .contract_identity import semantic_contract_schema_id
from .schema import (
    GOAL_SYNTHESIS_SCHEMA_VERSION,
    ContractRequirement,
    GoalDirectedProof,
    GoalSynthesisStatus,
    ProofClaimKind,
    SemanticCapability,
    TypedProofObligation,
)


CONDITIONAL_DISPATCH_SCHEMA = "proof-schema.conditional-dispatch.v1"
OBSERVATION_REFUTATION_SCHEMA = "proof-schema.observation-refutation.v1"
CONDITIONAL_DISPATCH_THEOREM = (
    "CPythonSpecialization.conditional_contextual_refinement"
)
OBSERVATION_REFUTATION_THEOREM = (
    "GoalDirectedRefutation.observation_difference"
)


def _digest(value: object) -> str:
    return sha256(
        json.dumps(
            value,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=True,
        ).encode()
    ).hexdigest()


def _shape_parameters(
    parameters: Iterable[tuple[str, str]],
) -> tuple[str, ...]:
    """Erase concrete bindings while retaining typed parameter positions."""

    return tuple(name for name, _value in parameters)


def _capability(
    kind: str,
    *,
    parameters: Iterable[tuple[str, str]] = (),
    evidence_paths: Iterable[str] = (),
) -> SemanticCapability:
    bindings = tuple(parameters)
    paths = tuple(evidence_paths)
    return SemanticCapability(
        kind=kind,
        parameters=bindings,
        evidence_paths=paths,
        semantic_sha256=_digest(
            {
                "kind": kind,
                "parameter_slots": _shape_parameters(bindings),
                "evidence_roles": paths,
            }
        ),
    )


def _obligation(
    kind: str,
    *,
    ordinal: int,
    required_capabilities: Iterable[str],
    contract_schema_ids: Iterable[str] = (),
    parameters: Iterable[tuple[str, str]] = (),
    conclusion: str,
) -> TypedProofObligation:
    capabilities = tuple(sorted(set(required_capabilities)))
    schemas = tuple(sorted(set(contract_schema_ids)))
    bindings = tuple(parameters)
    shape = {
        "kind": kind,
        "required_capabilities": capabilities,
        "semantic_contract_schema_slots": len(schemas),
        "parameter_slots": _shape_parameters(bindings),
        "conclusion": conclusion,
    }
    semantic_sha256 = _digest(shape)
    return TypedProofObligation(
        obligation_id=f"obligation.{kind}.{ordinal}",
        kind=kind,
        required_capabilities=capabilities,
        semantic_contract_schema_ids=schemas,
        parameters=bindings,
        conclusion=conclusion,
        semantic_sha256=semantic_sha256,
    )


def _effects(ir: ProofEffectIR, kind: EffectKind) -> tuple[Effect, ...]:
    return tuple(effect for effect in ir.effects if effect.kind is kind)


def _capabilities(ir: ProofEffectIR) -> tuple[SemanticCapability, ...]:
    result: list[SemanticCapability] = []
    specialized = _effects(ir, EffectKind.SPECIALIZED_TRANSITION)
    if len(specialized) == 1:
        action = specialized[0]
        result.append(
            _capability(
                "specialized-transition",
                parameters=(
                    ("action-kind", action.relation or "unknown"),
                    ("semantic-boundary", str(action.value)),
                    ("arity-shape", repr(action.operands)),
                ),
                evidence_paths=("effects[SpecializedTransition]",),
            )
        )
    if _effects(ir, EffectKind.GENERIC_TRANSITION):
        result.append(
            _capability(
                "generic-transition",
                parameters=(("evidence-present", "true"),),
                evidence_paths=("effects[GenericTransition]",),
            )
        )
    generic_paths = _effects(ir, EffectKind.GUARD_DIRECTED_GENERIC_PATH)
    if len(generic_paths) == 1:
        path = generic_paths[0]
        result.append(
            _capability(
                "source-derived-generic-path",
                parameters=(
                    ("extraction-kind", str(path.relation)),
                    ("semantic-operation", str(path.value)),
                    ("path-shape", repr(path.operands)),
                ),
                evidence_paths=("effects[GuardDirectedGenericPath]",),
            )
        )

    guards = _effects(ir, EffectKind.GUARD_PREDICATE)
    if guards:
        result.append(
            _capability(
                "runtime-guard",
                parameters=(
                    ("atom-count", str(len(guards))),
                    (
                        "semantic-kinds",
                        ",".join(sorted(str(guard.relation) for guard in guards)),
                    ),
                ),
                evidence_paths=("effects[GuardPredicate]",),
            )
        )
    elif _effects(ir, EffectKind.PRODUCER_SELECTION):
        result.append(
            _capability(
                "producer-selected-fast-path",
                parameters=(("construction-evidence", "present"),),
                evidence_paths=("effects[ProducerSelection]",),
            )
        )

    domains = _effects(ir, EffectKind.ACTION_DOMAIN)
    for index, precondition in enumerate(domains):
        result.append(
            _capability(
                "action-domain",
                parameters=(
                    ("semantic-kind", str(precondition.relation)),
                    ("operand-shape", repr(precondition.operands)),
                ),
                evidence_paths=(f"effects[ActionDomain][{index}]",),
            )
        )

    semantic_actions = _effects(ir, EffectKind.SEMANTIC_PRIMITIVE)
    if len(semantic_actions) == 1:
        action = semantic_actions[0]
        result.append(
            _capability(
                "semantic-action",
                parameters=(
                    ("semantic-contract", str(action.relation)),
                    ("required-domain", str(action.value)),
                    ("action-shape", repr(action.operands)),
                ),
                evidence_paths=("effects[SemanticPrimitive]",),
            )
        )

    stacks = _effects(ir, EffectKind.STACK_PROTOCOL)
    if len(stacks) == 1:
        stack = stacks[0]
        result.append(
            _capability(
                "stack-transition",
                parameters=(
                    ("net-transition", str(stack.relation)),
                    ("physical-protocol", str(stack.value)),
                    ("composition-shape", repr(stack.operands)),
                ),
                evidence_paths=("effects[StackProtocol]",),
            )
        )

    cleanups = _effects(ir, EffectKind.CLEANUP_TRANSITION)
    if len(cleanups) == 1:
        cleanup = cleanups[0]
        result.append(
            _capability(
                "cleanup-transition",
                parameters=(
                    ("transition", str(cleanup.relation)),
                    ("pop-count", str(cleanup.value)),
                    ("ordering", repr(cleanup.operands)),
                ),
                evidence_paths=("effects[CleanupTransition]",),
            )
        )

    prefixes = _effects(ir, EffectKind.GUARD_PREFIX)
    if len(prefixes) == 1:
        prefix = prefixes[0]
        result.append(
            _capability(
                "effect-free-guard-prefix",
                parameters=(
                    ("observation", str(prefix.relation)),
                    ("prefix-shape", repr(prefix.operands)),
                ),
                evidence_paths=("effects[GuardPrefix]",),
            )
        )

    deopts = _effects(ir, EffectKind.DEOPT)
    if len(deopts) == 1:
        deopt = deopts[0]
        result.append(
            _capability(
                "deopt-transition",
                parameters=(
                    ("guard-exit-count", str(deopt.value)),
                    ("exit-classes", ",".join(deopt.operands)),
                ),
                evidence_paths=("effects[Deopt]",),
            )
        )

    pure = _effects(ir, EffectKind.PURE_ACTION)
    observation = _effects(ir, EffectKind.OBSERVABLE)
    result.append(
        _capability(
            "pure-action" if pure else "observable-action",
            parameters=((
                "runtime-effect-count",
                str((pure or observation)[0].value) if (pure or observation) else "0",
            ),),
            evidence_paths=("effects[PureAction|Observable]",),
        )
    )

    cache_reads = _effects(ir, EffectKind.CACHE_READ)
    if cache_reads:
        result.append(
            _capability(
                "cache-backed-transition",
                parameters=(("cache-field-count", str(len(cache_reads))),),
                evidence_paths=("effects[CacheRead]",),
            )
        )
    installers = _effects(ir, EffectKind.INSTALLER_PROTOCOL)
    if installers:
        result.append(
            _capability(
                "installer-protocol",
                parameters=(("protocol-slots", repr(installers[0].operands)),),
                evidence_paths=("effects[InstallerProtocol]",),
            )
        )

    if _effects(ir, EffectKind.VERSION_STABILITY):
        result.append(
            _capability(
                "version-stability",
                parameters=(("source-bound", "true"),),
                evidence_paths=("effects[VersionStability]",),
            )
        )

    counters = _effects(ir, EffectKind.COUNTER_TRANSITION)
    if counters:
        result.append(
            _capability(
                "counter-transition",
                parameters=(
                    ("access-count", str(len(counters))),
                    (
                        "deltas",
                        ",".join(str(item.value) for item in counters),
                    ),
                    (
                        "conditional",
                        str(any("conditional:true" in item.operands for item in counters)).lower(),
                    ),
                ),
                evidence_paths=("effects[CounterTransition]",),
            )
        )

    exceptions = _effects(ir, EffectKind.EXCEPTION_BOUNDARY)
    if exceptions:
        result.append(
            _capability(
                "exception-boundary",
                parameters=(
                    (
                        "classifications",
                        ",".join(sorted({str(effect.relation) for effect in exceptions})),
                    ),
                ),
                evidence_paths=("effects[ExceptionBoundary]",),
            )
        )

    if _effects(ir, EffectKind.SELECTOR_PROTOCOL):
        result.append(
            _capability(
                "ordered-selector-protocol",
                parameters=(("protocol-evidence", "present"),),
                evidence_paths=("effects[SelectorProtocol]",),
            )
        )
    if _effects(ir, EffectKind.FRAME_ENTRY):
        result.append(
            _capability(
                "frame-entry-transition",
                parameters=(("counter-safety-relevant", "true"),),
                evidence_paths=("effects[FrameEntry]",),
            )
        )

    differences = _effects(ir, EffectKind.OBSERVATION_DIFFERENCE)
    if differences:
        result.append(
            _capability(
                "observation-difference-witness",
                parameters=(("source-witness-present", "true"),),
                evidence_paths=("effects[ObservationDifference]",),
            )
        )

    # Capability order is semantic and independent of macro/guard order.
    return tuple(
        sorted(
            result,
            key=lambda item: (item.kind, item.semantic_sha256, item.parameters),
        )
    )


def _obligations(
    ir: ProofEffectIR,
    capabilities: tuple[SemanticCapability, ...],
    contract_schema_ids: tuple[str, ...],
    claim_kind: ProofClaimKind,
) -> tuple[TypedProofObligation, ...]:
    kinds = {capability.kind for capability in capabilities}
    if claim_kind is ProofClaimKind.REFINEMENT_REFUTATION:
        difference = _effects(ir, EffectKind.OBSERVATION_DIFFERENCE)[0]
        return (
            _obligation(
                "observation-difference",
                ordinal=0,
                required_capabilities=("observation-difference-witness",),
                parameters=tuple(
                    (f"has-{slot.split(':', 1)[0]}", slot.split(':', 1)[1])
                    for slot in difference.operands
                ),
                conclusion="not-contextual-refinement-on-source-bound-state",
            ),
        )

    guard_capability = (
        "runtime-guard"
        if "runtime-guard" in kinds
        else "producer-selected-fast-path"
    )
    result = [
        _obligation(
            "guard-sufficiency",
            ordinal=0,
            required_capabilities=(guard_capability, "specialized-transition"),
            conclusion="fast-path-precondition",
        ),
        _obligation(
            "fast-generic-agreement",
            ordinal=0,
            required_capabilities=(
                "specialized-transition",
                "generic-transition",
                *(
                    ("source-derived-generic-path",)
                    if "source-derived-generic-path" in kinds
                    else ()
                ),
            ),
            contract_schema_ids=contract_schema_ids,
            conclusion="guarded-contextual-refinement",
        ),
        _obligation(
            "effect-free-deopt",
            ordinal=0,
            required_capabilities=(guard_capability, "deopt-transition"),
            conclusion="generic-observation-preserved",
        ),
    ]
    if "semantic-action" in kinds:
        result.extend(
            (
                _obligation(
                    "installer-guard-compatibility",
                    ordinal=0,
                    required_capabilities=(
                        guard_capability,
                        "installer-protocol",
                        "semantic-action",
                    ),
                    conclusion="installed-domain-implies-fast-action-domain",
                ),
                _obligation(
                    "action-contract-compatibility",
                    ordinal=0,
                    required_capabilities=(
                        guard_capability,
                        "semantic-action",
                    ),
                    contract_schema_ids=contract_schema_ids,
                    conclusion="guarded-action-denotes-generic-truth-test",
                ),
                _obligation(
                    "stack-transition-safety",
                    ordinal=0,
                    required_capabilities=(
                        "semantic-action",
                        "stack-transition",
                        "cleanup-transition",
                    ),
                    conclusion="logical-replace-one-with-one",
                ),
            )
        )
        result[0] = _obligation(
            "guard-sufficiency",
            ordinal=0,
            required_capabilities=(
                guard_capability,
                "semantic-action",
                "installer-protocol",
            ),
            conclusion="fast-path-precondition",
        )
        result[1] = _obligation(
            "fast-generic-agreement",
            ordinal=0,
            required_capabilities=(
                "semantic-action",
                "stack-transition",
                "generic-transition",
            ),
            contract_schema_ids=contract_schema_ids,
            conclusion="guarded-contextual-refinement",
        )
        result[2] = _obligation(
            "effect-free-deopt",
            ordinal=0,
            required_capabilities=(
                guard_capability,
                "effect-free-guard-prefix",
                "deopt-transition",
            ),
            conclusion="generic-observation-preserved",
        )
    action_domains = tuple(
        capability for capability in capabilities
        if capability.kind == "action-domain"
    )
    for index, capability in enumerate(action_domains):
        semantic_kind = dict(capability.parameters).get(
            "semantic-kind", "unresolved"
        )
        discharge, _separator, _meaning = semantic_kind.partition(":")
        if discharge == "guard":
            obligation_kind = "guard-entails-action-domain"
            required = (guard_capability, "action-domain")
            schemas: tuple[str, ...] = ()
            conclusion = "action-precondition"
        elif discharge == "contract":
            obligation_kind = "contract-establishes-action-domain"
            required = ("specialized-transition", "action-domain")
            schemas = contract_schema_ids
            conclusion = "contract-boundary-covers-action-assertion"
        elif discharge == "source":
            obligation_kind = "source-establishes-action-domain"
            required = ("action-domain",)
            schemas = ()
            conclusion = "source-static-action-precondition"
        else:
            obligation_kind = "unresolved-action-domain"
            required = ("action-domain",)
            schemas = ()
            conclusion = "unresolved"
        result.append(
            _obligation(
                obligation_kind,
                ordinal=index,
                required_capabilities=required,
                contract_schema_ids=schemas,
                parameters=capability.parameters,
                conclusion=conclusion,
            )
        )
    if "cache-backed-transition" in kinds:
        result.extend(
            (
                _obligation(
                    "installer-establishes-cache-invariant",
                    ordinal=0,
                    required_capabilities=(
                        "cache-backed-transition",
                        "installer-protocol",
                    ),
                    contract_schema_ids=contract_schema_ids,
                    conclusion="cache-invariant-after-installation",
                ),
                _obligation(
                    "cache-stability-or-invalidation",
                    ordinal=0,
                    required_capabilities=(
                        "cache-backed-transition",
                        "version-stability",
                    ),
                    contract_schema_ids=contract_schema_ids,
                    conclusion="cache-invariant-or-guard-failure",
                ),
            )
        )
    if "counter-transition" in kinds:
        result.append(
            _obligation(
                "counter-transition-safety",
                ordinal=0,
                required_capabilities=("counter-transition",),
                contract_schema_ids=contract_schema_ids,
                conclusion="generic-counter-boundary-covered",
            )
        )
    if "frame-entry-transition" in kinds:
        result.append(
            _obligation(
                "frame-entry-safety",
                ordinal=0,
                required_capabilities=(
                    "counter-transition",
                    "frame-entry-transition",
                ),
                contract_schema_ids=contract_schema_ids,
                conclusion="direct-frame-entry-preserves-call-observation",
            )
        )
    if "exception-boundary" in kinds:
        result.append(
            _obligation(
                "exception-observation-preservation",
                ordinal=0,
                required_capabilities=("exception-boundary",),
                contract_schema_ids=contract_schema_ids,
                conclusion="generic-exception-boundary-preserved-or-excluded",
            )
        )
    if "ordered-selector-protocol" in kinds:
        result.append(
            _obligation(
                "selector-order-agreement",
                ordinal=0,
                required_capabilities=("ordered-selector-protocol",),
                contract_schema_ids=contract_schema_ids,
                conclusion="fast-branch-equals-generic-selected-branch",
            )
        )
    result.append(
        _obligation(
            "conditional-dispatch-refinement",
            ordinal=0,
            required_capabilities=(
                (
                    "stack-transition",
                    "generic-transition",
                    "deopt-transition",
                )
                if "semantic-action" in kinds
                else (
                    "specialized-transition",
                    "generic-transition",
                    "deopt-transition",
                )
            ),
            conclusion="contextual-refinement",
        )
    )
    return tuple(result)


def _goal_identity(
    *,
    status: GoalSynthesisStatus,
    proof_schema_id: str | None,
    claim_kind: ProofClaimKind,
    capabilities: tuple[SemanticCapability, ...],
    obligations: tuple[TypedProofObligation, ...],
    contract_schema_ids: tuple[str, ...],
    composition_theorem: str | None,
) -> str:
    # Parameter values, source paths, opcode/family/helper/uop spellings, and
    # provenance are deliberately absent.  Alpha renaming and guard order
    # therefore cannot alter the proof-plan shape.
    return _digest(
        {
            "schema_version": GOAL_SYNTHESIS_SCHEMA_VERSION,
            "status": status.value,
            "proof_schema_id": proof_schema_id,
            "claim_kind": claim_kind.value,
            "capability_shapes": [
                (capability.kind, capability.semantic_sha256)
                for capability in capabilities
            ],
            "obligation_shapes": [
                (obligation.kind, obligation.semantic_sha256)
                for obligation in obligations
            ],
            "semantic_contract_schema_ids": contract_schema_ids,
            "composition_theorem": composition_theorem,
        }
    )


def synthesize_proof_goal(
    effect_ir: ProofEffectIR,
    contracts: Iterable[ContractRequirement] = (),
) -> GoalDirectedProof:
    """Synthesize a proof plan from typed effects and no name registry."""

    contract_schema_ids = tuple(
        sorted({semantic_contract_schema_id(contract) for contract in contracts})
    )
    capabilities = _capabilities(effect_ir)
    capability_kinds = {capability.kind for capability in capabilities}
    diagnostics: list[str] = list(effect_ir.lowering_diagnostics)

    if effect_ir.schema_version != PROOF_EFFECT_IR_SCHEMA_VERSION:
        diagnostics.append("unsupported proof Effect IR schema")
    unresolved = tuple(
        effect
        for effect in _effects(effect_ir, EffectKind.ACTION_DOMAIN)
        if effect.relation == "unresolved"
    )
    if unresolved:
        diagnostics.append("unresolved action-precondition semantics")
    if any(
        effect.relation == "predicate-semantic-binding-mismatch"
        for effect in _effects(effect_ir, EffectKind.GUARD_PREDICATE)
    ):
        diagnostics.append("guard predicate semantic binding mismatch")
    if "specialized-transition" not in capability_kinds:
        diagnostics.append("missing unique specialized transition")
    if "generic-transition" not in capability_kinds:
        diagnostics.append("missing source-derived generic transition")
    if not ({"runtime-guard", "producer-selected-fast-path"} & capability_kinds):
        diagnostics.append("missing runtime guard or source producer selection")
    if "deopt-transition" not in capability_kinds:
        diagnostics.append("missing unique deopt transition")

    differences = _effects(effect_ir, EffectKind.OBSERVATION_DIFFERENCE)
    refutation = bool(differences)
    claim_kind = (
        ProofClaimKind.REFINEMENT_REFUTATION
        if refutation
        else ProofClaimKind.REFINEMENT
    )
    if len(differences) > 1:
        diagnostics.append("multiple observation-difference witnesses")
    if refutation and not all(
        operand.endswith(":true") for operand in differences[0].operands
    ):
        diagnostics.append("incomplete source-bound observation witness")

    status = (
        GoalSynthesisStatus.REJECTED
        if diagnostics
        else GoalSynthesisStatus.READY
    )
    proof_schema_id = (
        OBSERVATION_REFUTATION_SCHEMA
        if refutation
        else CONDITIONAL_DISPATCH_SCHEMA
    )
    composition_theorem = (
        OBSERVATION_REFUTATION_THEOREM
        if refutation
        else CONDITIONAL_DISPATCH_THEOREM
    )
    obligations = _obligations(
        effect_ir,
        capabilities,
        contract_schema_ids,
        claim_kind,
    )
    identity = _goal_identity(
        status=status,
        proof_schema_id=proof_schema_id,
        claim_kind=claim_kind,
        capabilities=capabilities,
        obligations=obligations,
        contract_schema_ids=contract_schema_ids,
        composition_theorem=composition_theorem,
    )
    return GoalDirectedProof(
        schema_version=GOAL_SYNTHESIS_SCHEMA_VERSION,
        status=status,
        proof_schema_id=proof_schema_id,
        claim_kind=claim_kind,
        capabilities=capabilities,
        obligations=obligations,
        semantic_contract_schema_ids=contract_schema_ids,
        composition_theorem=composition_theorem,
        semantic_sha256=identity,
        diagnostics=tuple(diagnostics),
    )


def bind_semantic_contracts(
    goal: GoalDirectedProof,
    contracts: Iterable[ContractRequirement],
) -> GoalDirectedProof:
    """Bind contracts by provenance-free semantic schema, never exact ID."""

    schemas = tuple(
        sorted({semantic_contract_schema_id(contract) for contract in contracts})
    )
    requires_contract = any(
        obligation.kind
        in {
            "fast-generic-agreement",
            "action-contract-compatibility",
            "contract-establishes-action-domain",
            "installer-establishes-cache-invariant",
            "cache-stability-or-invalidation",
            "counter-transition-safety",
            "frame-entry-safety",
            "exception-observation-preservation",
            "selector-order-agreement",
        }
        for obligation in goal.obligations
    )
    status = goal.status
    diagnostics = goal.diagnostics
    if requires_contract and not schemas:
        status = GoalSynthesisStatus.REJECTED
        diagnostics = diagnostics + (
            "no semantic contract schema discharges contract obligations",
        )
    obligations = tuple(
        replace(
            obligation,
            semantic_contract_schema_ids=(
                schemas
                if obligation.kind
                in {
                    "fast-generic-agreement",
                    "action-contract-compatibility",
                    "contract-establishes-action-domain",
                    "installer-establishes-cache-invariant",
                    "cache-stability-or-invalidation",
                    "counter-transition-safety",
                    "frame-entry-safety",
                    "exception-observation-preservation",
                    "selector-order-agreement",
                }
                else obligation.semantic_contract_schema_ids
            ),
        )
        for obligation in goal.obligations
    )
    # Reconstruct obligation identities now that their semantic contract slots
    # are populated.  Exact contract IDs remain solely in provenance records.
    rebound = tuple(
        replace(
            obligation,
            semantic_sha256=_digest(
                {
                    "kind": obligation.kind,
                    "required_capabilities": obligation.required_capabilities,
                    "semantic_contract_schema_slots": len(
                        obligation.semantic_contract_schema_ids
                    ),
                    "parameter_slots": _shape_parameters(obligation.parameters),
                    "conclusion": obligation.conclusion,
                }
            ),
        )
        for obligation in obligations
    )
    return replace(
        goal,
        status=status,
        diagnostics=diagnostics,
        obligations=rebound,
        semantic_contract_schema_ids=schemas,
        semantic_sha256=_goal_identity(
            status=status,
            proof_schema_id=goal.proof_schema_id,
            claim_kind=goal.claim_kind,
            capabilities=goal.capabilities,
            obligations=rebound,
            contract_schema_ids=schemas,
            composition_theorem=goal.composition_theorem,
        ),
    )


def select_contracts_by_semantic_schema(
    candidates: Iterable[ContractRequirement],
) -> tuple[ContractRequirement, ...]:
    """Resolve extracted contracts without consulting exact contract IDs.

    The extraction adapter may expose source-bound candidate records.  Proof
    planning sees them only through their provenance-free semantic schema.
    Two candidates for the same schema are deliberately rejected: choosing
    one by registry order or concrete ID would reintroduce hidden dispatch.
    """

    by_schema: dict[str, ContractRequirement] = {}
    for candidate in candidates:
        schema_id = semantic_contract_schema_id(candidate)
        if schema_id in by_schema:
            raise ValueError(
                "ambiguous semantic contract schema: " + schema_id
            )
        by_schema[schema_id] = candidate
    return tuple(by_schema[schema_id] for schema_id in sorted(by_schema))


def validate_goal(goal: GoalDirectedProof) -> tuple[str, ...]:
    """Independent fail-closed consistency checks for serialized plans."""

    errors: list[str] = []
    capability_kinds = {capability.kind for capability in goal.capabilities}
    if goal.schema_version != GOAL_SYNTHESIS_SCHEMA_VERSION:
        errors.append("goal synthesis schema mismatch")
    if len(capability_kinds) != len(goal.capabilities):
        # Multiple action-domain capabilities are the sole intentionally
        # repeatable kind and are distinguished by operand bindings.
        repeats = [
            kind
            for kind in capability_kinds
            if sum(item.kind == kind for item in goal.capabilities) > 1
            and kind != "action-domain"
        ]
        if repeats:
            errors.append("duplicate non-parameter capability")
    for obligation in goal.obligations:
        missing = set(obligation.required_capabilities) - capability_kinds
        if missing:
            errors.append(
                f"{obligation.obligation_id}: missing capabilities "
                + ", ".join(sorted(missing))
            )
    if (
        goal.status is GoalSynthesisStatus.READY
        and goal.claim_kind is ProofClaimKind.REFINEMENT
    ):
        # Local import keeps goal synthesis independent of the bridge layer,
        # while validation ensures an emitted lower obligation cannot bypass
        # the common parent-stage DAG.
        from .proof_bridges import (
            CapabilityBridgeError,
            synthesize_capability_bridge_plan,
        )

        try:
            synthesize_capability_bridge_plan(goal)
        except CapabilityBridgeError as error:
            errors.append(str(error))
    if goal.status is GoalSynthesisStatus.READY and errors:
        errors.append("ready goal has unresolved consistency errors")
    return tuple(errors)
