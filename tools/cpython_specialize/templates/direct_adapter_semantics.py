"""Reviewed atomic contracts for direct/composite extraction adapters.

The records in this module bind independently matched semantic atoms to a
Rocq renderer.  The renderer binding is intentionally outside the semantic
identity: two source layouts with the same atoms denote the same transition,
even if they need different pretty-printers.
"""

from __future__ import annotations

from dataclasses import dataclass, replace

from ..effect_ir import digest
from ..predicate_semantics import PREDICATE_SEMANTIC_CATALOG
from ..reviewed_atomic_catalog import direct_renderer_capability_payloads
from .direct_atomic_semantics import (
    contract_atoms_from_components,
)
from .families.truthiness import (
    EXACT_VALUE_TRUTHINESS,
    analyze_truthiness_composition,
)
from .macro_effect_ir import compose_macro_effect
from .macro_effect_ir import MacroEffectConstraint, StackExtent
from .semantic_capability import semantic_capability_scope_by_id
from .normalize import (
    NormalizedActionPrecondition,
    NormalizedExit,
    NormalizedGuard,
    NormalizedRule,
)
from .schema import ExtractionAdapterSpec
from .semantic_atoms import SemanticAtom, SemanticAtomKind, semantic_atom


DIRECT_ADAPTER_CONTRACT_SCHEMA_VERSION = 1
DIRECT_RENDERER_CAPABILITY_SCHEMA_VERSION = 2


class DirectAdapterContractError(ValueError):
    pass


@dataclass(frozen=True)
class DirectAdapterContract:
    """One atom-composed meaning plus a separately reviewed renderer binding."""

    schema_version: int
    semantic_id: str
    profile_kind: str
    expected_atoms: tuple[SemanticAtom, ...]
    source_binding_kind: str
    source_helper: str | None
    soundness_adapter_id: str
    rocq_backend: str
    claim_kind: str
    source_variant_id: str
    rocq_kind: str
    semantic_sha256: str = ""
    binding_sha256: str = ""

    def with_identity(self) -> "DirectAdapterContract":
        atoms = tuple(
            sorted(
                (atom.with_identity() for atom in self.expected_atoms),
                key=lambda item: (item.key(), item.semantic_sha256),
            )
        )
        semantic_payload = {
            "schema_version": self.schema_version,
            "atoms": tuple(atom.semantic_sha256 for atom in atoms),
        }
        semantic_sha256 = digest(semantic_payload)
        semantic_id = f"direct.atomic.{semantic_sha256[:20]}.v1"
        binding_sha256 = digest(
            {
                "semantic_id": semantic_id,
                "semantic_sha256": semantic_sha256,
                "source_binding_kind": self.source_binding_kind,
                "source_helper": self.source_helper,
                "soundness_adapter_id": self.soundness_adapter_id,
                "rocq_backend": self.rocq_backend,
                "claim_kind": self.claim_kind,
                "source_variant_id": self.source_variant_id,
                "rocq_kind": self.rocq_kind,
            }
        )
        return replace(
            self,
            semantic_id=semantic_id,
            expected_atoms=atoms,
            semantic_sha256=semantic_sha256,
            binding_sha256=binding_sha256,
        )


@dataclass(frozen=True)
class DirectRendererCapability:
    """Renderer vocabulary that cannot encode a complete direct atom bundle."""

    schema_version: int
    capability_id: str
    profile_kind: str
    operation_bindings: tuple[tuple[str, str, str, str], ...]
    semantic_scope_id: str
    macro_effects: tuple[MacroEffectConstraint, ...]
    action_exit_signatures: tuple[tuple[tuple[str, str], ...], ...]
    claim_kind: str
    renderer_id: str
    rocq_backend: str
    model_kinds: tuple[str, ...]
    semantic_sha256: str = ""

    def with_identity(self) -> "DirectRendererCapability":
        operation_bindings = tuple(sorted(set(self.operation_bindings)))
        macro_effects = tuple(
            sorted(
                {constraint.canonical() for constraint in self.macro_effects},
                key=lambda item: repr(item.payload()),
            )
        )
        action_exit_signatures = tuple(
            sorted(set(self.action_exit_signatures))
        )
        model_kinds = tuple(sorted(set(self.model_kinds)))
        payload = {
            "schema_version": self.schema_version,
            "profile_kind": self.profile_kind,
            "operation_bindings": operation_bindings,
            "semantic_scope_id": self.semantic_scope_id,
            "macro_effects": tuple(item.payload() for item in macro_effects),
            "action_exit_signatures": action_exit_signatures,
            "claim_kind": self.claim_kind,
            "renderer_id": self.renderer_id,
            "rocq_backend": self.rocq_backend,
            "model_kinds": model_kinds,
        }
        semantic_sha256 = digest(payload)
        return replace(
            self,
            capability_id=(
                "direct-renderer-capability."
                f"{semantic_sha256[:20]}.v1"
            ),
            operation_bindings=operation_bindings,
            macro_effects=macro_effects,
            action_exit_signatures=action_exit_signatures,
            model_kinds=model_kinds,
            semantic_sha256=semantic_sha256,
        )


def validate_direct_renderer_capability(
    capability: DirectRendererCapability,
) -> None:
    if capability.schema_version != DIRECT_RENDERER_CAPABILITY_SCHEMA_VERSION:
        raise DirectAdapterContractError(
            "unsupported direct renderer capability schema"
        )
    if capability != capability.with_identity():
        raise DirectAdapterContractError(
            f"direct renderer capability identity drift: "
            f"{capability.capability_id}"
        )


def validate_direct_adapter_contract(contract: DirectAdapterContract) -> None:
    if contract.schema_version != DIRECT_ADAPTER_CONTRACT_SCHEMA_VERSION:
        raise DirectAdapterContractError("unsupported direct adapter contract schema")
    if contract.source_binding_kind not in {"direct-uop", "helper-call"}:
        raise DirectAdapterContractError("unknown direct source binding kind")
    if contract.source_binding_kind == "helper-call" and not contract.source_helper:
        raise DirectAdapterContractError("helper-backed direct contract lacks a helper")
    if not contract.expected_atoms:
        raise DirectAdapterContractError("direct adapter contract has no semantic atoms")
    if not contract.soundness_adapter_id or not contract.rocq_backend:
        raise DirectAdapterContractError("direct adapter contract lacks a Rocq binding")
    identified = contract.with_identity()
    if (
        contract.semantic_id != identified.semantic_id
        or contract.semantic_sha256 != identified.semantic_sha256
        or contract.binding_sha256 != identified.binding_sha256
        or tuple(a.semantic_sha256 for a in contract.expected_atoms)
        != tuple(a.semantic_sha256 for a in identified.expected_atoms)
    ):
        raise DirectAdapterContractError("direct adapter contract identity drift")


def _guard(
    semantic_kind: str,
    exit_kind: str,
    offsets: tuple[int, ...],
    physical_offsets: tuple[str, ...] | None = None,
) -> NormalizedGuard:
    return NormalizedGuard(
        exit_kind=exit_kind,
        predicate=None,
        condition=None,
        stack_offsets=offsets,
        physical_offsets=(
            tuple(str(item) for item in offsets)
            if physical_offsets is None
            else physical_offsets
        ),
        semantic_kind=semantic_kind,
    )


def _precondition(
    semantic_relation: str, offsets: tuple[int, ...] = ()
) -> NormalizedActionPrecondition:
    return NormalizedActionPrecondition(
        predicate=None,
        semantic_kind=semantic_relation,
        stack_offsets=offsets,
        physical_offsets=tuple(str(item) for item in offsets),
        condition=None,
    )


def _installer(
    semantic_id: str, parameters: tuple[tuple[str, object], ...]
) -> SemanticAtom:
    return semantic_atom(
        SemanticAtomKind.INSTALLER,
        semantic_id,
        origin="reviewed-contract",
        parameters=parameters,
    )


def _contract(
    adapter: ExtractionAdapterSpec,
    *,
    profile_kind: str,
    source_variant_id: str,
    rocq_kind: str,
    expected_atoms: tuple[SemanticAtom, ...],
    source_helper: str | None = None,
) -> DirectAdapterContract:
    return DirectAdapterContract(
        schema_version=DIRECT_ADAPTER_CONTRACT_SCHEMA_VERSION,
        semantic_id="",
        profile_kind=profile_kind,
        expected_atoms=expected_atoms,
        source_binding_kind=("helper-call" if source_helper else "direct-uop"),
        source_helper=source_helper,
        soundness_adapter_id=adapter.adapter_id,
        rocq_backend=adapter.rocq_renderer,
        claim_kind=adapter.claim_kind.value,
        source_variant_id=source_variant_id,
        rocq_kind=rocq_kind,
    ).with_identity()



def truthiness_contract_for(rule: NormalizedRule) -> DirectAdapterContract | None:
    """Compose a direct contract from independently reviewed truth components."""

    result = analyze_truthiness_composition(rule)
    if not result.ready:
        return None
    assert result.composition is not None
    composition = result.composition
    if composition.installed_domain is None:
        return None
    selector = PREDICATE_SEMANTIC_CATALOG.unique_entry_for_semantics(
        composition.installed_domain, "installation"
    )
    consuming = composition.stack.protocol == "consuming-replace"
    exit_role = (
        composition.action.consuming_exit_role
        if consuming
        else composition.action.retaining_exit_role
    )
    resource_features = (
        composition.action.consuming_resource_features
        if consuming
        else composition.action.retaining_resource_features
    )
    source_resource_features = tuple(
        feature
        for feature in resource_features
        if feature in {"close-input", "decref-inputs"}
    )
    reviewed_preconditions = (
        composition.action.required_preconditions
        + (
            tuple(
                (relation, (0,))
                for relation in composition.action.allowed_internal_preconditions
            )
            if consuming
            else ()
        )
    )
    macro_result = compose_macro_effect(rule)
    if macro_result.effect is None:
        return None
    atoms = contract_atoms_from_components(
        generic_operation="truth-test",
        deopt_is_generic=True,
        action_operation=None,
        action_features=(
            composition.action.required_features + source_resource_features
        ),
        macro_effect=macro_result.effect,
        guards=(_guard(composition.guard_domain, "EXIT_IF", (0,)),),
        parts=(),
        exits=(
            NormalizedExit(
                exit_role, "EXIT_IF", "specialization_guard"
            ),
        ),
        runtime_effects=(),
        installers=(
            _installer(
                "truth-domain",
                (
                    ("domain", composition.installed_domain),
                    ("selector-semantic-id", selector.entry_id),
                ),
            ),
        ),
        preconditions=tuple(
            _precondition(relation, offsets)
            for relation, offsets in reviewed_preconditions
        ),
    )
    atoms = tuple(
        atom for atom in atoms if atom.kind is not SemanticAtomKind.STACK
    ) + (
        semantic_atom(
            SemanticAtomKind.STACK,
            "truth-linear-stack",
            origin="reviewed-contract",
            parameters=(
                ("protocol", composition.stack.protocol),
                ("cache-width", composition.stack.cache_skip_width),
            ),
        ),
    )
    contract = _contract(
        EXACT_VALUE_TRUTHINESS,
        profile_kind="truthiness",
        source_variant_id=composition.action.semantic_id,
        rocq_kind=composition.rocq_kind,
        expected_atoms=atoms,
        source_helper=composition.action.source_helper,
    )
    validate_direct_adapter_contract(contract)
    return contract


def _independent_direct_renderer_capability(
    payload: dict[str, object],
) -> DirectRendererCapability:
    capability = DirectRendererCapability(
        schema_version=int(payload["schema_version"]),
        capability_id=str(payload["capability_id"]),
        profile_kind=str(payload["profile_kind"]),
        operation_bindings=tuple(
            tuple(str(item) for item in binding)
            for binding in payload["operation_bindings"]  # type: ignore[union-attr]
        ),
        semantic_scope_id=str(payload["semantic_scope_id"]),
        macro_effects=tuple(
            MacroEffectConstraint(
                input_extent=StackExtent(
                    *(int(value) for value in item["input_extent"])
                ),
                output_extent=StackExtent(
                    *(int(value) for value in item["output_extent"])
                ),
                realization_kinds=tuple(
                    str(value) for value in item["realization_kinds"]
                ),
            )
            for item in payload["macro_effects"]  # type: ignore[union-attr]
        ),
        action_exit_signatures=tuple(
            tuple((str(item[0]), str(item[1])) for item in signature)
            for signature in payload["action_exit_signatures"]  # type: ignore[union-attr]
        ),
        claim_kind=str(payload["claim_kind"]),
        renderer_id=str(payload["renderer_id"]),
        rocq_backend=str(payload["rocq_backend"]),
        model_kinds=tuple(
            str(item) for item in payload["model_kinds"]  # type: ignore[union-attr]
        ),
        semantic_sha256=str(payload["semantic_sha256"]),
    )
    validate_direct_renderer_capability(capability)
    scope = semantic_capability_scope_by_id(capability.semantic_scope_id)
    if (
        scope.production != "direct"
        or scope.profile_kind != capability.profile_kind
        or scope.claim_kind != capability.claim_kind
        or scope.value_domain != "|".join(sorted(capability.model_kinds))
        or set(scope.macro_effects)
        != {
            (
                constraint.input_extent.key(),
                constraint.output_extent.key(),
            )
            for constraint in capability.macro_effects
        }
        or set(scope.operation_domain)
        != {
            f"operation:{binding[0]}:{binding[1]}"
            for binding in capability.operation_bindings
        }
    ):
        raise DirectAdapterContractError(
            "direct renderer references an incompatible semantic scope: "
            f"{capability.renderer_id}"
        )
    return capability


DEFAULT_DIRECT_RENDERER_CAPABILITIES = tuple(
    _independent_direct_renderer_capability(payload)
    for payload in direct_renderer_capability_payloads()
)
