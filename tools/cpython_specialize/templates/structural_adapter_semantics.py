"""Source-assembled stateful blueprints and renderer capabilities.

Atomic meanings live in the common catalog.  This module only describes what
an independently reviewed Rocq renderer can consume and the blueprint built
from the current source-bound atoms.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
import hashlib
import json
from ..reviewed_atomic_catalog import stateful_renderer_capability_payloads
from .macro_effect_ir import (
    MacroEffectConstraint,
    StackExtent,
)
from .semantic_capability import semantic_capability_scope_by_id
from .typed_layout_grammar import LayoutConstraint


STRUCTURAL_RENDERER_CAPABILITY_SCHEMA_VERSION = 2
STRUCTURAL_PROOF_BLUEPRINT_SCHEMA_VERSION = 2


class StructuralAdapterContractError(ValueError):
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


@dataclass(frozen=True)
class StructuralRendererCapability:
    """A renderer's independently reusable semantic input vocabulary.

    This is deliberately not a leaf profile.  It records which construction
    and action *atoms* one Rocq renderer can consume, but never records an
    approved conjunction of installer/cache/execution strings.  Consequently
    it can validate a newly assembled combination without first finding a
    variant record containing that exact combination.
    """

    schema_version: int
    capability_id: str
    profile_kind: str
    construction_operations: tuple[tuple[str, str], ...]
    selector_operations: tuple[str, ...]
    semantic_scope_id: str
    macro_effects: tuple[MacroEffectConstraint, ...]
    action_exit_signatures: tuple[tuple[tuple[str, str], ...], ...]
    layout_constraints: tuple[LayoutConstraint, ...]
    claim_kind: str
    value_domain: str
    renderer_id: str
    rocq_backend: str
    semantic_sha256: str = ""

    def with_identity(self) -> "StructuralRendererCapability":
        construction_operations = tuple(
            sorted(set(self.construction_operations))
        )
        selector_operations = tuple(sorted(set(self.selector_operations)))
        macro_effects = tuple(
            sorted(
                {constraint.canonical() for constraint in self.macro_effects},
                key=lambda item: repr(item.payload()),
            )
        )
        action_exit_signatures = tuple(
            sorted(set(self.action_exit_signatures))
        )
        payload = {
            "schema_version": self.schema_version,
            "profile_kind": self.profile_kind,
            "construction_operations": construction_operations,
            "selector_operations": selector_operations,
            "semantic_scope_id": self.semantic_scope_id,
            "macro_effects": tuple(item.payload() for item in macro_effects),
            "action_exit_signatures": action_exit_signatures,
            "layout_constraints": tuple(
                (constraint.kind, constraint.value)
                for constraint in self.layout_constraints
            ),
            "claim_kind": self.claim_kind,
            "value_domain": self.value_domain,
            "renderer_id": self.renderer_id,
            "rocq_backend": self.rocq_backend,
        }
        semantic_sha256 = _digest(payload)
        return replace(
            self,
            capability_id=(
                "structural-renderer-capability."
                f"{semantic_sha256[:20]}.v1"
            ),
            construction_operations=construction_operations,
            selector_operations=selector_operations,
            macro_effects=macro_effects,
            action_exit_signatures=action_exit_signatures,
            semantic_sha256=semantic_sha256,
        )


@dataclass(frozen=True)
class StructuralProofBlueprint:
    """Source-assembled stateful proof design bound to one renderer capability.

    This record is generated from the current RuleIR/SourceEffect evidence.
    Its identity therefore denotes
    the actual atom combination being proved, not a pre-enumerated family
    variant.
    """

    schema_version: int
    semantic_id: str
    profile_kind: str
    construction_kind: str
    generic_operation: str
    selector_operation: str | None
    installation_components: tuple[str, ...]
    producer_consumer_components: tuple[str, ...]
    stability_components: tuple[str, ...]
    execution_components: tuple[str, ...]
    source_transition_kind: str | None
    source_semantic_atoms: tuple[str, ...]
    source_binding_sha256: str | None
    macro_input_extent: tuple[int, int, int]
    macro_output_extent: tuple[int, int, int]
    macro_realization_kind: str
    macro_effect_semantic_sha256: str
    macro_effect_source_witness_sha256: str
    semantic_capability_scope_id: str
    claim_kind: str
    value_domain: str
    renderer_capability_id: str
    renderer_capability_sha256: str
    soundness_template_id: str
    rocq_backend: str
    semantic_binding_sha256: str
    layout_semantic_sha256: str
    semantic_sha256: str = ""
    binding_sha256: str = ""

    def semantic_payload(self) -> dict[str, object]:
        return {
            "schema_version": self.schema_version,
            "profile_kind": self.profile_kind,
            "construction_kind": self.construction_kind,
            "generic_operation": self.generic_operation,
            "selector_operation": self.selector_operation,
            "installation_components": self.installation_components,
            "producer_consumer_components": self.producer_consumer_components,
            "stability_components": self.stability_components,
            "execution_components": self.execution_components,
            "source_transition_kind": self.source_transition_kind,
            "source_semantic_atoms": self.source_semantic_atoms,
            "source_binding_sha256": self.source_binding_sha256,
            "macro_input_extent": self.macro_input_extent,
            "macro_output_extent": self.macro_output_extent,
            "macro_effect_semantic_sha256": self.macro_effect_semantic_sha256,
            "semantic_capability_scope_id": self.semantic_capability_scope_id,
            "claim_kind": self.claim_kind,
            "value_domain": self.value_domain,
            "semantic_binding_sha256": self.semantic_binding_sha256,
            "layout_semantic_sha256": self.layout_semantic_sha256,
        }

    def with_identity(self) -> "StructuralProofBlueprint":
        semantic_sha256 = _digest(self.semantic_payload())
        semantic_id = f"structural-blueprint.{semantic_sha256[:20]}.v1"
        binding_sha256 = _digest({
            "semantic_id": semantic_id,
            "semantic_sha256": semantic_sha256,
            "renderer_capability_id": self.renderer_capability_id,
            "renderer_capability_sha256": self.renderer_capability_sha256,
            "soundness_template_id": self.soundness_template_id,
            "rocq_backend": self.rocq_backend,
            "macro_realization_kind": self.macro_realization_kind,
            "macro_effect_source_witness_sha256": (
                self.macro_effect_source_witness_sha256
            ),
        })
        return replace(
            self,
            semantic_id=semantic_id,
            semantic_sha256=semantic_sha256,
            binding_sha256=binding_sha256,
        )



def structural_protocol_components(value: str | None) -> tuple[str, ...]:
    """Parse the construction reporters' canonical ``+`` conjunction form.

    The reporters use ``+`` only to join independently named protocol facts.
    Empty or repeated components are rejected so a source change cannot be
    hidden by textual normalization.
    """

    if value is None:
        return ()
    components = tuple(item.strip() for item in value.split("+"))
    if not components or any(not item for item in components):
        raise StructuralAdapterContractError(
            "structural protocol has an empty semantic component"
        )
    if len(set(components)) != len(components):
        raise StructuralAdapterContractError(
            "structural protocol repeats a semantic component"
        )
    return tuple(sorted(components))



def validate_structural_proof_blueprint(
    blueprint: StructuralProofBlueprint,
    capability: StructuralRendererCapability | None = None,
) -> None:
    if blueprint.schema_version != STRUCTURAL_PROOF_BLUEPRINT_SCHEMA_VERSION:
        raise StructuralAdapterContractError(
            "unsupported structural proof blueprint schema"
        )
    identified = blueprint.with_identity()
    if (
        blueprint.semantic_id != identified.semantic_id
        or blueprint.semantic_sha256 != identified.semantic_sha256
        or blueprint.binding_sha256 != identified.binding_sha256
    ):
        raise StructuralAdapterContractError(
            "structural proof blueprint identity drift"
        )
    if not blueprint.semantic_binding_sha256:
        raise StructuralAdapterContractError(
            "structural proof blueprint lacks semantic bindings"
        )
    if not blueprint.layout_semantic_sha256:
        raise StructuralAdapterContractError(
            "structural proof blueprint lacks typed layout binding"
        )
    if capability is not None:
        identified_capability = capability.with_identity()
        if (
            capability != identified_capability
            or blueprint.renderer_capability_id != capability.capability_id
            or blueprint.renderer_capability_sha256
            != capability.semantic_sha256
            or blueprint.soundness_template_id != capability.renderer_id
            or blueprint.rocq_backend != capability.rocq_backend
            or blueprint.semantic_capability_scope_id
            != capability.semantic_scope_id
            or (
                blueprint.construction_kind,
                blueprint.generic_operation,
            )
            not in capability.construction_operations
            or not any(
                constraint.input_extent.key() == blueprint.macro_input_extent
                and constraint.output_extent.key()
                == blueprint.macro_output_extent
                and blueprint.macro_realization_kind
                in constraint.realization_kinds
                for constraint in capability.macro_effects
            )
        ):
            raise StructuralAdapterContractError(
                "structural blueprint exceeds renderer capability"
            )



def _independent_renderer_capability(
    payload: dict[str, object],
) -> StructuralRendererCapability:
    capability = StructuralRendererCapability(
        schema_version=int(payload["schema_version"]),
        capability_id=str(payload["capability_id"]),
        profile_kind=str(payload["profile_kind"]),
        construction_operations=tuple(
            tuple(str(item) for item in pair)
            for pair in payload["construction_operations"]  # type: ignore[union-attr]
        ),
        selector_operations=tuple(
            str(item) for item in payload["selector_operations"]  # type: ignore[union-attr]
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
        layout_constraints=tuple(
            LayoutConstraint(str(item[0]), str(item[1]))
            for item in payload.get("layout_constraints", ())  # type: ignore[arg-type]
        ),
        claim_kind=str(payload["claim_kind"]),
        value_domain=str(payload["value_domain"]),
        renderer_id=str(payload["renderer_id"]),
        rocq_backend=str(payload["rocq_backend"]),
        semantic_sha256=str(payload["semantic_sha256"]),
    )
    if capability != capability.with_identity():
        raise StructuralAdapterContractError(
            "independent renderer capability identity drift: "
            f"{capability.renderer_id}"
        )
    scope = semantic_capability_scope_by_id(capability.semantic_scope_id)
    if (
        scope.production != "structural"
        or scope.profile_kind != capability.profile_kind
        or scope.claim_kind != capability.claim_kind
        or scope.value_domain != capability.value_domain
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
            f"construction:{construction}:{operation}"
            for construction, operation in capability.construction_operations
        }
        | {
            f"selector:{operation}"
            for operation in capability.selector_operations
        }
    ):
        raise StructuralAdapterContractError(
            "structural renderer references an incompatible semantic scope: "
            f"{capability.renderer_id}"
        )
    return capability


DEFAULT_STRUCTURAL_RENDERER_CAPABILITIES = tuple(
    _independent_renderer_capability(payload)
    for payload in stateful_renderer_capability_payloads()
)
