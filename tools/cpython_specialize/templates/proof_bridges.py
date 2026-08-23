"""Capability-parameterized bridges from leaf obligations to proof stages.

The goal synthesizer decides *which* obligations exist from ``ProofEffectIR``.
This module performs the next, deliberately name-independent step: it groups
those obligations under the three premises of conditional specialization and
then records their final composition.  There is no CALL/cache/iterator family
table and no whitelist of complete effect combinations.

Adding another instance of a known lower obligation therefore changes only a
bridge parameter.  A genuinely new obligation kind fails closed until its
parent proof stage is declared here.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from hashlib import sha256
import json
from typing import Iterable

from .schema import (
    GoalDirectedProof,
    GoalSynthesisStatus,
    ProofClaimKind,
    TypedProofObligation,
)


CAPABILITY_BRIDGE_SCHEMA_VERSION = 1
CAPABILITY_CONJUNCTION_BRIDGE = "proof-bridge.capability-conjunction.v1"
CONDITIONAL_DISPATCH_BRIDGE = "proof-bridge.conditional-dispatch.v1"
CAPABILITY_BRIDGE_THEOREM = (
    "CPythonEffectBridges.typed_conditional_contextual_refinement"
)


class CapabilityBridgeError(ValueError):
    pass


@dataclass(frozen=True)
class CapabilityBridge:
    """One generic conjunction bridge targeting a middle proof premise."""

    schema_version: int
    bridge_schema_id: str
    target_obligation: str
    component_obligation_ids: tuple[str, ...]
    component_kinds: tuple[str, ...]
    required_capabilities: tuple[str, ...]
    semantic_contract_schema_ids: tuple[str, ...]
    semantic_sha256: str

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


@dataclass(frozen=True)
class CapabilityBridgePlan:
    """A small DAG assembled solely from a ``GoalDirectedProof``."""

    schema_version: int
    bridges: tuple[CapabilityBridge, ...]
    composition_theorem: str
    semantic_sha256: str

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


_MIDDLE_OBLIGATIONS = (
    "guard-sufficiency",
    "fast-generic-agreement",
    "effect-free-deopt",
)
_FINAL_OBLIGATION = "conditional-dispatch-refinement"

# This is a parent relation between *typed obligation kinds*, not a family or
# whole-combination whitelist.  Every subset assigned to the same parent is
# accepted by the one capability-conjunction bridge schema.
_LEAF_PARENT = {
    "guard-entails-action-domain": "guard-sufficiency",
    "contract-establishes-action-domain": "guard-sufficiency",
    "source-establishes-action-domain": "guard-sufficiency",
    "installer-guard-compatibility": "guard-sufficiency",
    "action-contract-compatibility": "fast-generic-agreement",
    "stack-transition-safety": "fast-generic-agreement",
    "installer-establishes-cache-invariant": "fast-generic-agreement",
    "cache-stability-or-invalidation": "fast-generic-agreement",
    "counter-transition-safety": "fast-generic-agreement",
    "frame-entry-safety": "fast-generic-agreement",
    "exception-observation-preservation": "fast-generic-agreement",
    "selector-order-agreement": "fast-generic-agreement",
}

# The Rocq constructors are indexed by their proof stage.  Keeping this map
# next to the parent relation makes it impossible for code generation to label
# a selected leaf without also choosing the corresponding kernel type.
_ROCQ_LOWER_OBLIGATION_CONSTRUCTOR = {
    "guard-entails-action-domain": "GuardEntailsActionDomain",
    "contract-establishes-action-domain": "ContractEstablishesActionDomain",
    "source-establishes-action-domain": "SourceEstablishesActionDomain",
    "installer-guard-compatibility": "InstallerGuardCompatibility",
    "action-contract-compatibility": "ActionContractCompatibility",
    "stack-transition-safety": "StackTransitionSafety",
    "installer-establishes-cache-invariant": (
        "InstallerEstablishesCacheInvariant"
    ),
    "cache-stability-or-invalidation": "CacheStabilityOrInvalidation",
    "counter-transition-safety": "CounterTransitionSafety",
    "frame-entry-safety": "FrameEntrySafety",
    "exception-observation-preservation": (
        "ExceptionObservationPreservation"
    ),
    "selector-order-agreement": "SelectorOrderAgreement",
}


def _digest(value: object) -> str:
    return sha256(
        json.dumps(
            value,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=True,
        ).encode()
    ).hexdigest()


def _bridge(
    *,
    bridge_schema_id: str,
    target_obligation: str,
    component_obligation_ids: Iterable[str],
    component_kinds: Iterable[str],
    required_capabilities: Iterable[str],
    semantic_contract_schema_ids: Iterable[str],
) -> CapabilityBridge:
    component_ids = tuple(sorted(component_obligation_ids))
    kinds = tuple(sorted(component_kinds))
    capabilities = tuple(sorted(set(required_capabilities)))
    contracts = tuple(sorted(set(semantic_contract_schema_ids)))
    semantic_sha256 = _digest({
        "schema_version": CAPABILITY_BRIDGE_SCHEMA_VERSION,
        "bridge_schema_id": bridge_schema_id,
        "target_obligation": target_obligation,
        # IDs distinguish repeated parameterized obligations.  Their source
        # bindings do not occur in the IDs or in obligation semantic hashes.
        "component_obligation_ids": component_ids,
        "component_kinds": kinds,
        "required_capabilities": capabilities,
        "semantic_contract_schema_ids": contracts,
    })
    return CapabilityBridge(
        schema_version=CAPABILITY_BRIDGE_SCHEMA_VERSION,
        bridge_schema_id=bridge_schema_id,
        target_obligation=target_obligation,
        component_obligation_ids=component_ids,
        component_kinds=kinds,
        required_capabilities=capabilities,
        semantic_contract_schema_ids=contracts,
        semantic_sha256=semantic_sha256,
    )


def synthesize_capability_bridge_plan(
    goal: GoalDirectedProof,
) -> CapabilityBridgePlan:
    """Group all selected positive obligations without consulting names."""

    if goal.status is not GoalSynthesisStatus.READY:
        raise CapabilityBridgeError("cannot bridge a non-ready proof goal")
    if goal.claim_kind is not ProofClaimKind.REFINEMENT:
        raise CapabilityBridgeError(
            "capability bridges currently require a refinement goal"
        )

    by_kind: dict[str, list[TypedProofObligation]] = {}
    for obligation in goal.obligations:
        by_kind.setdefault(obligation.kind, []).append(obligation)
    for required in (*_MIDDLE_OBLIGATIONS, _FINAL_OBLIGATION):
        if len(by_kind.get(required, ())) != 1:
            raise CapabilityBridgeError(
                f"proof goal lacks unique {required} obligation"
            )

    unknown = sorted(
        kind
        for kind in by_kind
        if kind not in _LEAF_PARENT
        and kind not in {*_MIDDLE_OBLIGATIONS, _FINAL_OBLIGATION}
    )
    if unknown:
        raise CapabilityBridgeError(
            "unclassified lower proof obligations: " + ", ".join(unknown)
        )

    bridges: list[CapabilityBridge] = []
    for target in _MIDDLE_OBLIGATIONS:
        target_obligation = by_kind[target][0]
        components = tuple(
            obligation
            for obligation in goal.obligations
            if _LEAF_PARENT.get(obligation.kind) == target
        )
        bridges.append(
            _bridge(
                bridge_schema_id=CAPABILITY_CONJUNCTION_BRIDGE,
                target_obligation=target,
                component_obligation_ids=(
                    obligation.obligation_id for obligation in components
                ),
                component_kinds=(obligation.kind for obligation in components),
                required_capabilities=(
                    capability
                    for obligation in (target_obligation, *components)
                    for capability in obligation.required_capabilities
                ),
                semantic_contract_schema_ids=(
                    contract
                    for obligation in (target_obligation, *components)
                    for contract in obligation.semantic_contract_schema_ids
                ),
            )
        )

    final_obligation = by_kind[_FINAL_OBLIGATION][0]
    bridges.append(
        _bridge(
            bridge_schema_id=CONDITIONAL_DISPATCH_BRIDGE,
            target_obligation=_FINAL_OBLIGATION,
            component_obligation_ids=_MIDDLE_OBLIGATIONS,
            component_kinds=_MIDDLE_OBLIGATIONS,
            required_capabilities=final_obligation.required_capabilities,
            semantic_contract_schema_ids=(
                contract
                for bridge in bridges
                for contract in bridge.semantic_contract_schema_ids
            ),
        )
    )
    bridge_tuple = tuple(bridges)
    semantic_sha256 = _digest({
        "schema_version": CAPABILITY_BRIDGE_SCHEMA_VERSION,
        "bridges": tuple(bridge.semantic_sha256 for bridge in bridge_tuple),
        "composition_theorem": CAPABILITY_BRIDGE_THEOREM,
    })
    return CapabilityBridgePlan(
        schema_version=CAPABILITY_BRIDGE_SCHEMA_VERSION,
        bridges=bridge_tuple,
        composition_theorem=CAPABILITY_BRIDGE_THEOREM,
        semantic_sha256=semantic_sha256,
    )


def validate_capability_bridge_plan(
    goal: GoalDirectedProof,
    plan: CapabilityBridgePlan,
) -> tuple[str, ...]:
    """Re-synthesize the canonical DAG and reject missing/extra leaves."""

    try:
        expected = synthesize_capability_bridge_plan(goal)
    except CapabilityBridgeError as error:
        return (str(error),)
    errors: list[str] = []
    if plan.schema_version != CAPABILITY_BRIDGE_SCHEMA_VERSION:
        errors.append("capability bridge schema mismatch")
    if plan != expected:
        errors.append("capability bridge plan differs from selected obligations")
    return tuple(errors)


def bridge_component_kinds(
    plan: CapabilityBridgePlan,
    target_obligation: str,
) -> tuple[str, ...]:
    """Return the exact, multiplicity-preserving leaves for one stage."""

    matches = tuple(
        bridge
        for bridge in plan.bridges
        if bridge.target_obligation == target_obligation
    )
    if len(matches) != 1:
        raise CapabilityBridgeError(
            f"capability bridge plan lacks unique {target_obligation} stage"
        )
    return matches[0].component_kinds


def rocq_obligation_constructor(kind: str) -> str:
    """Translate one known typed obligation into its indexed Rocq constructor."""

    try:
        constructor = _ROCQ_LOWER_OBLIGATION_CONSTRUCTOR[kind]
    except KeyError as error:
        raise CapabilityBridgeError(
            f"lower obligation has no Rocq witness constructor: {kind}"
        ) from error
    return f"CPythonEffectBridges.{constructor}"


def rocq_obligation_list(kinds: Iterable[str]) -> str:
    """Render a constructor list without relying on notation imports."""

    constructors = tuple(rocq_obligation_constructor(kind) for kind in kinds)
    if not constructors:
        return "nil"
    return " :: ".join((*constructors, "nil"))
