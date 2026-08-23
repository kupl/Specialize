from __future__ import annotations

from dataclasses import asdict, dataclass, is_dataclass
from enum import Enum
from typing import Any

from ..effect_ir import AdapterEffectIR
from ..generic_path_ir import GenericPathIR
from ..predicate_semantics import PredicateSemanticBinding
from .semantic_atoms import SemanticBindingIR


TEMPLATE_SCHEMA_VERSION = 4
PROOF_PLAN_SCHEMA_VERSION = 17

GOAL_SYNTHESIS_SCHEMA_VERSION = 3

FAILURE_MODEL_BOUNDARY_SCHEMA_VERSION = 1
FAILURE_MODEL_ID = "cpython-specialization-extracted-nsir.v1"
FAILURE_OBSERVATION_BOUNDARY_ID = "cris-conditional-contextual-refinement.v1"


class _ValueEnum(str, Enum):
    def __str__(self) -> str:
        return self.value


class ExtractionStatus(_ValueEnum):
    OK = "ok"
    FAILURE = "extraction-failure"
    NOT_RUN = "not-run"


class MatchStatus(_ValueEnum):
    UNIQUE = "unique"
    UNSUPPORTED = "unsupported-pattern"
    AMBIGUOUS = "ambiguous-pattern"
    NOT_RUN = "not-run"


class ProofStatus(_ValueEnum):
    PROVED = "proved"
    OPEN = "open-obligation"
    FAILURE_REGION = "verification-failure-region"
    NOT_RUN = "not-run"


class ProofClaimKind(_ValueEnum):
    REFINEMENT = "refinement"
    REFINEMENT_REFUTATION = "refinement-refutation"
    NOT_APPLICABLE = "not-applicable"


class TrustStatus(_ValueEnum):
    SOURCE_DERIVED = "source-derived"
    CONTRACTS_USED = "trusted-contracts-used"
    CONTRACT_REQUIRED = "trusted-contract-required"
    NOT_APPLICABLE = "not-applicable"


class GoalSynthesisStatus(_ValueEnum):
    READY = "ready"
    OPEN = "open"
    REJECTED = "rejected"


class RuntimeReproductionStatus(_ValueEnum):
    NOT_ASSESSED = "not-assessed"
    OBSERVED = "observed"
    NOT_OBSERVED = "not-observed"


@dataclass(frozen=True)
class FailureModelBoundary:
    """Explicit scope separating a formal model witness from runtime evidence."""

    schema_version: int
    model_id: str
    observation_boundary_id: str
    profile_exclusions: tuple[str, ...]


@dataclass(frozen=True)
class SourceSpanBinding:
    """Content-addressed CPython source span supporting one proof fact."""

    source_file: str
    start_line: int
    end_line: int
    content_sha256: str


@dataclass(frozen=True)
class FactProvenance:
    """Typed provenance for one proof-relevant semantic fact.

    Source-derived facts carry at least one content-addressed source span.
    Contract-derived facts instead name the reviewed contract that supplies
    the premise.  The fact value itself is hashed so that provenance cannot be
    silently moved to a different claim.
    """

    fact_path: str
    origin: str
    value_sha256: str
    source_spans: tuple[SourceSpanBinding, ...] = ()
    contract_id: str | None = None


@dataclass(frozen=True)
class ContractPredicate:
    """A small, canonical atom used to audit trusted contract semantics.

    ``subject`` and ``relation`` form the property key.  Two atoms with the
    same key and different values are contradictory whenever their contract
    preconditions overlap.  Keeping this deliberately small makes the report
    independently lintable without pretending to solve arbitrary prose.
    """

    subject: str
    relation: str
    value: str


@dataclass(frozen=True)
class ContractRequirement:
    contract_id: str
    source_contract: str
    semantic_boundary: str
    provenance: str
    exclusions: tuple[str, ...]
    preconditions: tuple[ContractPredicate, ...] = ()
    postconditions: tuple[ContractPredicate, ...] = ()


@dataclass(frozen=True)
class SemanticCapability:
    """One name-independent fact available to goal-directed proof search.

    ``kind`` belongs to the small capability vocabulary in
    :mod:`proof_synthesis`.  Parameter values are evidence bindings, never
    dispatch keys; ``semantic_sha256`` identifies the reusable capability
    shape after those values and all CPython source names are erased.
    """

    kind: str
    parameters: tuple[tuple[str, str], ...]
    evidence_paths: tuple[str, ...]
    semantic_sha256: str


@dataclass(frozen=True)
class TypedProofObligation:
    """A proof goal produced from capabilities instead of a leaf template."""

    obligation_id: str
    kind: str
    required_capabilities: tuple[str, ...]
    semantic_contract_schema_ids: tuple[str, ...]
    parameters: tuple[tuple[str, str], ...]
    conclusion: str
    semantic_sha256: str


@dataclass(frozen=True)
class GoalDirectedProof:
    """Opcode-free proof-search result attached to every ProofPlan."""

    schema_version: int
    status: GoalSynthesisStatus
    proof_schema_id: str | None
    claim_kind: ProofClaimKind
    capabilities: tuple[SemanticCapability, ...]
    obligations: tuple[TypedProofObligation, ...]
    semantic_contract_schema_ids: tuple[str, ...]
    composition_theorem: str | None
    semantic_sha256: str
    diagnostics: tuple[str, ...] = ()


@dataclass(frozen=True)
class AutomaticAdapterSpec:
    """Effect-derived recipe for one generated extraction adapter.

    This record contains semantic parameters and structural facts only.  The
    concrete helper spelling remains in source provenance and its separately
    reviewed ``binding_sha256``.
    """

    schema_version: int
    adapter_schema_id: str
    semantic_profile_id: str
    effect_ir: AdapterEffectIR
    semantic_binding_ir: SemanticBindingIR
    helper_semantic_id: str
    helper_semantic_sha256: str
    helper_binding_sha256: str
    operation: str
    value_domain: str
    semantic_boundary: str
    stack_protocol: str
    input_arity: int
    output_arity: int
    soundness_template_id: str
    rocq_backend: str
    semantic_sha256: str


@dataclass(frozen=True)
class StructuralAutomaticAdapterSpec:
    """Effect-derived stateful adapter backed by an assembled blueprint.

    Independent reviewed atoms establish the semantic design and a renderer
    capability supplies only its Rocq layout witness.  Source opcode, family,
    uop, and variant spellings are absent from this recipe.
    """

    schema_version: int
    adapter_schema_id: str
    semantic_profile_id: str
    effect_ir: AdapterEffectIR
    semantic_binding_ir: SemanticBindingIR
    semantic_contract_id: str
    semantic_contract_sha256: str
    binding_sha256: str
    profile_kind: str
    construction_kind: str
    generic_operation: str
    selector_operation: str | None
    installation_invariant: str
    producer_consumer_protocol: str
    stability_protocol: str
    execution_protocol: str
    action_kind: str
    semantic_boundary: str
    input_arity: int
    output_arity: int
    soundness_template_id: str
    rocq_backend: str
    semantic_sha256: str

    @property
    def blueprint_id(self) -> str:
        """The assembled blueprint id (legacy field name kept on the wire)."""

        return self.semantic_profile_id


@dataclass(frozen=True)
class DirectAutomaticAdapterSpec:
    """Atom-composed adapter for direct/composite semantic transitions.

    Unlike the legacy leaf record, this recipe is selected by exact coverage
    of independent semantic atoms.  The historical adapter id remains only as
    a separately hashed typed-grammar renderer terminal.
    """

    schema_version: int
    adapter_schema_id: str
    semantic_profile_id: str
    effect_ir: AdapterEffectIR
    semantic_binding_ir: SemanticBindingIR
    semantic_contract_id: str
    semantic_contract_sha256: str
    binding_sha256: str
    profile_kind: str
    soundness_adapter_id: str
    rocq_backend: str
    semantic_sha256: str


@dataclass(frozen=True)
class FailureWitnessBinding:
    """Canonical evidence bundle for a generated refinement refutation.

    This record is deliberately more concrete than the human-readable
    diagnostics in ``ProofPlan``.  An independent validator reconstructs its
    digest and checks the generated Rocq adapter against every field.
    """

    schema_version: int
    template_id: str
    template_bindings: tuple[tuple[str, str], ...]
    nsir_fingerprint: str
    source_version: str
    source_commit: str
    source_file: str
    source_line: int
    opcode: str
    opcode_number: int
    family: str
    deopt_target: str
    construction_variant_id: str
    macro_parts: tuple[str, ...]
    guard_conditions: tuple[str, ...]
    fast_action_body: str
    source_evidence: tuple[str, ...]
    source_witness_theorem: str
    state_predicate: str
    generic_observation: str
    specialized_observation: str
    bug_classification: bool
    fact_provenance: tuple[FactProvenance, ...] = ()
    fact_provenance_sha256: str = ""
    predicate_semantics: tuple[PredicateSemanticBinding, ...] = ()


@dataclass(frozen=True)
class PositiveProofBinding:
    """Canonical source/NSIR evidence for a generated positive refinement.

    The binding intentionally contains both the name-independent normalized
    semantics hashes and the concrete extracted rule identity.  A separate
    validator checks this record against ``ProofPlan`` and against the Rocq
    module; the proof generator is not trusted to declare its own success.
    """

    schema_version: int
    template_id: str
    template_bindings: tuple[tuple[str, str], ...]
    nsir_fingerprint: str
    nsir_semantic_sha256: str
    nsir_payload_sha256: str
    source_rule_sha256: str
    source_version: str
    source_commit: str
    source_file: str
    source_line: int
    opcode: str
    opcode_number: int
    family: str
    deopt_target: str
    macro_parts: tuple[str, ...]
    guard_facts: tuple[tuple[str, str, str, str, str, str], ...]
    fast_action_kind: str
    fast_action_uop: str
    fast_action_helper: str
    fast_action_operation: str
    fast_action_body_sha256: str
    action_precondition_facts: tuple[
        tuple[str, str, str, str, str, str, str, int], ...
    ]
    obligations: tuple[str, ...]
    contracts: tuple[ContractRequirement, ...]
    profile_exclusions: tuple[str, ...]
    source_evidence: tuple[str, ...]
    fact_provenance: tuple[FactProvenance, ...] = ()
    fact_provenance_sha256: str = ""
    state_counter_access_facts: tuple[
        tuple[str, str, str, str, int, str, int, str], ...
    ] = ()
    predicate_semantics: tuple[PredicateSemanticBinding, ...] = ()


@dataclass(frozen=True)
class ComparisonVariantSpec:
    value_domain: str
    guard_predicate: str
    guard_semantic_kind: str
    selector_invariant: str
    action_features: tuple[str, ...]
    consuming_action_features: tuple[str, ...]
    rocq_kind: str
    consuming_guard_predicates: tuple[str, ...]
    consuming_guard_semantic_kinds: tuple[str, ...]
    consuming_guard_exit_kinds: tuple[str, ...]
    consuming_guard_offsets: tuple[tuple[int, ...], ...]
    consuming_guard_physical_offsets: tuple[tuple[str, ...], ...]
    consuming_exit_protocol: tuple[tuple[str, str, str], ...]


@dataclass(frozen=True)
class SubscriptVariantSpec:
    variant_id: str
    value_domain: str
    model_kind: str
    guard_predicates: tuple[str | None, ...]
    guard_semantic_kinds: tuple[str, ...]
    guard_exit_kinds: tuple[str, ...]
    guard_offsets: tuple[tuple[int, ...], ...]
    exit_roles: tuple[str, ...]
    part_protocol: str
    action_input_arity: int
    action_output_arity: int
    action_features: tuple[str, ...]
    runtime_effects: tuple[tuple[str, str], ...]


@dataclass(frozen=True)
class GetitemVariantSpec:
    variant_id: str
    construction_kind: str
    installation_invariant: str
    cache_protocol: str
    invalidation_protocol: str
    frame_protocol: str
    guard_predicates: tuple[str | None, ...]
    guard_semantic_kinds: tuple[str, ...]
    guard_exit_kinds: tuple[str, ...]
    guard_offsets: tuple[tuple[int, ...], ...]
    part_protocol: str
    action_input_arity: int
    action_output_arity: int
    action_features: tuple[str, ...]
    exit_protocol: tuple[tuple[str, str, str], ...]


@dataclass(frozen=True)
class LoadGlobalVariantSpec:
    variant_id: str
    rocq_kind: str
    installation_invariant: str
    cache_protocol: str
    stability_protocol: str
    execution_protocol: str
    guard_predicates: tuple[str | None, ...]
    guard_semantic_kinds: tuple[str, ...]
    guard_exit_kinds: tuple[str, ...]
    action_kind: str
    action_boundary: str
    action_input_arity: int
    action_output_arity: int
    action_features: tuple[str, ...]
    part_protocol: str
    exit_protocol: tuple[tuple[str, str, str], ...]


@dataclass(frozen=True)
class LoadAttrVariantSpec:
    variant_id: str
    rocq_kind: str
    installation_invariant: str
    cache_protocol: str
    stability_protocol: str
    execution_protocol: str
    guard_predicates: tuple[str | None, ...]
    guard_semantic_kinds: tuple[str, ...]
    guard_exit_kinds: tuple[str, ...]
    guard_offsets: tuple[tuple[int, ...], ...]
    action_kind: str
    action_boundary: str
    action_input_arity: int
    action_output_arity: int
    action_features: tuple[str, ...]
    part_protocol: str
    exit_protocol: tuple[tuple[str, str, str], ...]


@dataclass(frozen=True)
class LoadAttrCallableVariantSpec:
    variant_id: str
    rocq_kind: str
    installation_invariant: str
    cache_protocol: str
    stability_protocol: str
    execution_protocol: str
    guard_predicates: tuple[str | None, ...]
    guard_semantic_kinds: tuple[str, ...]
    guard_exit_kinds: tuple[str, ...]
    guard_offsets: tuple[tuple[int, ...], ...]
    action_kind: str
    action_boundary: str
    action_input_arity: int
    action_output_arity: int
    action_features: tuple[str, ...]
    part_protocol: str
    exit_protocol: tuple[tuple[str, str, str], ...]


@dataclass(frozen=True)
class LoadAttrMethodVariantSpec:
    variant_id: str
    rocq_kind: str
    installation_invariant: str
    cache_protocol: str
    stability_protocol: str
    execution_protocol: str
    guard_predicates: tuple[str | None, ...]
    guard_semantic_kinds: tuple[str, ...]
    guard_exit_kinds: tuple[str, ...]
    guard_offsets: tuple[tuple[int, ...], ...]
    action_output_arity: int
    action_features: tuple[str, ...]
    part_protocol: str
    exit_protocol: tuple[tuple[str, str, str], ...]


@dataclass(frozen=True)
class LoadAttrClassVariantSpec:
    variant_id: str
    rocq_kind: str
    installation_invariant: str
    cache_protocol: str
    stability_protocol: str
    execution_protocol: str
    guard_predicates: tuple[str | None, ...]
    guard_semantic_kinds: tuple[str, ...]
    guard_exit_kinds: tuple[str, ...]
    guard_offsets: tuple[tuple[int, ...], ...]
    action_kind: str
    action_boundary: str
    action_features: tuple[str, ...]
    part_protocol: str
    exit_protocol: tuple[tuple[str, str, str], ...]


@dataclass(frozen=True)
class StoreAttrVariantSpec:
    variant_id: str
    rocq_kind: str
    installation_invariant: str
    cache_protocol: str
    stability_protocol: str
    execution_protocol: str
    guard_predicates: tuple[str | None, ...]
    guard_semantic_kinds: tuple[str, ...]
    guard_exit_kinds: tuple[str, ...]
    guard_offsets: tuple[tuple[int, ...], ...]
    action_features: tuple[str, ...]
    part_protocol: str
    exit_protocol: tuple[tuple[str, str, str], ...]


@dataclass(frozen=True)
class CallFrameVariantSpec:
    variant_id: str
    rocq_kind: str
    installation_invariant: str
    cache_protocol: str
    stability_protocol: str
    execution_protocol: str
    guard_predicates: tuple[str | None, ...]
    guard_conditions: tuple[str | None, ...]
    guard_semantic_kinds: tuple[str, ...]
    guard_exit_kinds: tuple[str, ...]
    guard_offsets: tuple[tuple[int, ...], ...]
    guard_physical_offsets: tuple[tuple[str, ...], ...]
    action_input_arity: int
    action_output_arity: int
    action_features: tuple[str, ...]
    runtime_effects: tuple[tuple[str, str], ...]
    part_protocol: str
    exit_protocol: tuple[tuple[str, str, str], ...]


@dataclass(frozen=True)
class CallExtendedVariantSpec:
    variant_id: str
    rocq_kind: str
    family: str
    deopt_target: str
    construction_kind: str
    installation_invariant: str
    cache_protocol: str
    stability_protocol: str
    execution_protocol: str
    guard_predicates: tuple[str | None, ...]
    guard_semantic_kinds: tuple[str, ...]
    guard_exit_kinds: tuple[str, ...]
    guard_offsets: tuple[tuple[int, ...], ...]
    guard_physical_offsets: tuple[tuple[str, ...], ...]
    action_input_arity: int
    action_output_arity: int
    action_kind: str
    action_boundary: str
    action_features: tuple[str, ...]
    runtime_effects: tuple[tuple[str, str], ...]
    part_protocol: str
    exit_protocol: tuple[tuple[str, str, str], ...]
    witness_theorem: str | None = None
    witness_state_predicate: str | None = None
    generic_observation: str | None = None
    specialized_observation: str | None = None
    guard_conditions: tuple[str | None, ...] = ()


@dataclass(frozen=True)
class CallNonPythonVariantSpec:
    variant_id: str
    rocq_kind: str
    construction_kind: str
    installation_invariant: str
    cache_protocol: str
    stability_protocol: str
    execution_protocol: str
    guard_predicates: tuple[str | None, ...]
    guard_semantic_kinds: tuple[str, ...]
    guard_exit_kinds: tuple[str, ...]
    guard_offsets: tuple[tuple[int, ...], ...]
    guard_physical_offsets: tuple[tuple[str, ...], ...]
    action_input_arity: int
    action_output_arity: int
    action_features: tuple[str, ...]
    runtime_effects: tuple[tuple[str, str], ...]
    part_protocol: str
    exit_protocol: tuple[tuple[str, str, str], ...]
    guard_conditions: tuple[str | None, ...] = ()


@dataclass(frozen=True)
class CallBuiltinVariantSpec:
    variant_id: str
    rocq_kind: str
    construction_kind: str
    installation_invariant: str
    cache_protocol: str
    stability_protocol: str
    execution_protocol: str
    guard_predicates: tuple[str | None, ...]
    guard_conditions: tuple[str | None, ...]
    guard_semantic_kinds: tuple[str, ...]
    guard_exit_kinds: tuple[str, ...]
    guard_offsets: tuple[tuple[int, ...], ...]
    guard_physical_offsets: tuple[tuple[str, ...], ...]
    action_input_arity: int
    action_output_arity: int
    action_features: tuple[str, ...]
    runtime_effects: tuple[tuple[str, str], ...]
    part_protocol: str
    exit_protocol: tuple[tuple[str, str, str], ...]


@dataclass(frozen=True)
class CallMethodDescriptorVariantSpec:
    variant_id: str
    rocq_kind: str
    construction_kind: str
    installation_invariant: str
    cache_protocol: str
    stability_protocol: str
    execution_protocol: str
    guard_predicates: tuple[str | None, ...]
    guard_conditions: tuple[str | None, ...]
    guard_semantic_kinds: tuple[str, ...]
    guard_exit_kinds: tuple[str, ...]
    guard_offsets: tuple[tuple[int, ...], ...]
    guard_physical_offsets: tuple[tuple[str, ...], ...]
    action_input_arity: int
    action_output_arity: int
    action_features: tuple[str, ...]
    runtime_effects: tuple[tuple[str, str], ...]
    part_protocol: str
    exit_protocol: tuple[tuple[str, str, str], ...]


@dataclass(frozen=True)
class CallFixedPurposeVariantSpec:
    variant_id: str
    rocq_kind: str
    construction_kind: str
    installation_invariant: str
    cache_protocol: str
    stability_protocol: str
    execution_protocol: str
    guard_predicates: tuple[str | None, ...]
    guard_conditions: tuple[str | None, ...]
    guard_semantic_kinds: tuple[str, ...]
    guard_exit_kinds: tuple[str, ...]
    guard_offsets: tuple[tuple[int, ...], ...]
    guard_physical_offsets: tuple[tuple[str, ...], ...]
    action_input_arity: int
    action_output_arity: int
    action_features: tuple[str, ...]
    runtime_effects: tuple[tuple[str, str, str], ...]
    part_protocol: str
    exit_protocol: tuple[tuple[str, str, str], ...]


@dataclass(frozen=True)
class CallAllocInitVariantSpec:
    variant_id: str
    rocq_kind: str
    construction_kind: str
    installation_invariant: str
    producer_consumer_protocol: str
    stability_protocol: str
    execution_protocol: str
    generic_operation: str
    guard_predicates: tuple[str | None, ...]
    guard_conditions: tuple[str | None, ...]
    guard_semantic_kinds: tuple[str, ...]
    guard_exit_kinds: tuple[str, ...]
    guard_offsets: tuple[tuple[int, ...], ...]
    guard_physical_offsets: tuple[tuple[str, ...], ...]
    action_input_arity: int
    action_output_arity: int
    action_features: tuple[str, ...]
    runtime_effects: tuple[tuple[str, str, str], ...]
    part_protocol: str
    exit_protocol: tuple[tuple[str, str, str], ...]


@dataclass(frozen=True)
class ControlTransferVariantSpec:
    variant_id: str
    rocq_kind: str
    construction_kind: str
    installation_invariant: str
    producer_consumer_protocol: str
    stability_protocol: str
    execution_protocol: str
    guard_predicates: tuple[str | None, ...]
    guard_conditions: tuple[str | None, ...]
    guard_semantic_kinds: tuple[str, ...]
    guard_exit_kinds: tuple[str, ...]
    guard_offsets: tuple[tuple[int, ...], ...]
    action_kind: str
    action_input_arity: int
    action_output_arity: int
    action_features: tuple[str, ...]
    runtime_effects: tuple[tuple[str, str, str], ...]
    part_protocol: str
    exit_protocol: tuple[tuple[str, str, str], ...]


@dataclass(frozen=True)
class SendVariantSpec:
    variant_id: str
    rocq_kind: str
    construction_kind: str
    installation_invariant: str
    producer_consumer_protocol: str
    stability_protocol: str
    execution_protocol: str
    guard_predicates: tuple[str | None, ...]
    guard_conditions: tuple[str | None, ...]
    guard_semantic_kinds: tuple[str, ...]
    guard_exit_kinds: tuple[str, ...]
    guard_offsets: tuple[tuple[int, ...], ...]
    guard_physical_offsets: tuple[tuple[str, ...], ...]
    action_kind: str
    action_input_arity: int
    action_output_arity: int
    action_features: tuple[str, ...]
    runtime_effects: tuple[tuple[str, str, str], ...]
    part_protocol: str
    exit_protocol: tuple[tuple[str, str, str], ...]


@dataclass(frozen=True)
class IteratorVariantSpec:
    variant_id: str
    rocq_kind: str
    construction_kind: str
    installation_invariant: str
    producer_consumer_protocol: str
    stability_protocol: str
    execution_protocol: str
    guard_predicates: tuple[str | None, ...]
    guard_conditions: tuple[str | None, ...]
    guard_semantic_kinds: tuple[str, ...]
    guard_exit_kinds: tuple[str, ...]
    guard_offsets: tuple[tuple[int, ...], ...]
    guard_physical_offsets: tuple[tuple[str, ...], ...]
    action_kind: str
    action_input_arity: int
    action_output_arity: int
    action_features: tuple[str, ...]
    runtime_effects: tuple[tuple[str, str, str], ...]
    part_protocol: str
    exit_protocol: tuple[tuple[str, str, str], ...]


@dataclass(frozen=True)
class StoreSubscrVariantSpec:
    variant_id: str
    rocq_kind: str
    construction_kind: str
    installation_invariant: str
    producer_consumer_protocol: str
    stability_protocol: str
    execution_protocol: str
    guard_predicates: tuple[str | None, ...]
    guard_conditions: tuple[str | None, ...]
    guard_semantic_kinds: tuple[str, ...]
    guard_exit_kinds: tuple[str, ...]
    guard_offsets: tuple[tuple[int, ...], ...]
    guard_physical_offsets: tuple[tuple[str, ...], ...]
    action_input_arity: int
    action_output_arity: int
    action_features: tuple[str, ...]
    runtime_effects: tuple[tuple[str, str, str], ...]
    part_protocol: str
    exit_protocol: tuple[tuple[str, str, str], ...]


@dataclass(frozen=True)
class ContainsOpVariantSpec:
    variant_id: str
    rocq_kind: str
    construction_kind: str
    installation_invariant: str
    producer_consumer_protocol: str
    stability_protocol: str
    execution_protocol: str
    guard_predicates: tuple[str | None, ...]
    guard_conditions: tuple[str | None, ...]
    guard_semantic_kinds: tuple[str, ...]
    guard_exit_kinds: tuple[str, ...]
    guard_offsets: tuple[tuple[int, ...], ...]
    guard_physical_offsets: tuple[tuple[str, ...], ...]
    action_input_arity: int
    action_output_arity: int
    action_features: tuple[str, ...]
    runtime_effects: tuple[tuple[str, str, str], ...]
    part_protocol: str
    exit_protocol: tuple[tuple[str, str, str], ...]


@dataclass(frozen=True)
class UnicodeAddVariantSpec:
    variant_id: str
    rocq_kind: str
    construction_kind: str
    installation_invariant: str
    producer_consumer_protocol: str
    stability_protocol: str
    execution_protocol: str
    generic_operation: str
    guard_predicates: tuple[str | None, ...]
    guard_conditions: tuple[str | None, ...]
    guard_semantic_kinds: tuple[str, ...]
    guard_exit_kinds: tuple[str, ...]
    guard_offsets: tuple[tuple[int, ...], ...]
    guard_physical_offsets: tuple[tuple[str, ...], ...]
    action_input_arity: int
    action_output_arity: int
    action_features: tuple[str, ...]
    runtime_effects: tuple[tuple[str, str, str], ...]
    part_protocol: str
    exit_protocol: tuple[tuple[str, str, str], ...]


@dataclass(frozen=True)
class BinaryExtendVariantSpec:
    variant_id: str
    rocq_kind: str
    construction_kind: str
    installation_invariant: str
    producer_consumer_protocol: str
    stability_protocol: str
    execution_protocol: str
    generic_operation: str
    descriptor_table_sha256: str
    guard_conditions: tuple[str | None, ...]
    guard_semantic_kinds: tuple[str, ...]
    guard_exit_kinds: tuple[str, ...]
    guard_offsets: tuple[tuple[int, ...], ...]
    guard_physical_offsets: tuple[tuple[str, ...], ...]
    action_input_arity: int
    action_output_arity: int
    action_features: tuple[str, ...]
    runtime_effects: tuple[tuple[str, str, str], ...]
    part_protocol: str
    exit_protocol: tuple[tuple[str, str, str], ...]


@dataclass(frozen=True)
class AlwaysTrueVariantSpec:
    variant_id: str
    rocq_kind: str
    construction_kind: str
    installation_invariant: str
    producer_consumer_protocol: str
    stability_protocol: str
    execution_protocol: str
    generic_operation: str
    guard_conditions: tuple[str | None, ...]
    guard_semantic_kinds: tuple[str, ...]
    guard_exit_kinds: tuple[str, ...]
    guard_offsets: tuple[tuple[int, ...], ...]
    guard_physical_offsets: tuple[tuple[str, ...], ...]
    action_input_arity: int
    action_output_arity: int
    action_features: tuple[str, ...]
    runtime_effects: tuple[tuple[str, str, str], ...]
    part_protocol: str
    exit_protocol: tuple[tuple[str, str, str], ...]


@dataclass(frozen=True)
class LoadSuperAttrVariantSpec:
    variant_id: str
    rocq_kind: str
    construction_kind: str
    installation_invariant: str
    producer_consumer_protocol: str
    stability_protocol: str
    execution_protocol: str
    generic_operation: str
    observation_boundary: str
    guard_predicates: tuple[str | None, ...]
    guard_conditions: tuple[str | None, ...]
    guard_semantic_kinds: tuple[str, ...]
    guard_exit_kinds: tuple[str, ...]
    guard_offsets: tuple[tuple[int, ...], ...]
    guard_physical_offsets: tuple[tuple[str, ...], ...]
    action_input_arity: int
    action_output_arity: int
    action_features: tuple[str, ...]
    runtime_effects: tuple[tuple[str, str, str], ...]
    part_protocol: str
    exit_protocol: tuple[tuple[str, str, str], ...]


@dataclass(frozen=True)
class LoadConstVariantSpec:
    variant_id: str
    rocq_kind: str
    construction_kind: str
    installation_invariant: str
    producer_consumer_protocol: str
    stability_protocol: str
    execution_protocol: str
    generic_operation: str
    action_features: tuple[str, ...]
    part_protocol: str


@dataclass(frozen=True)
class RendererTerminalWitnessSpec:
    """Compatibility payload for one typed-grammar renderer terminal.

    Typed EffectIR selects one of three grammar productions and the common
    layout grammar validates the source before this object is consulted.  This
    compatibility payload identifies a renderer and claim kind only; it cannot
    validate an exact source profile, select a semantic production, or select
    the top-level theorem.

    The template_id and proof_backend fields retain their historical names
    only because they are serialized in checked-in reports. Runtime code
    should use adapter_id and rocq_renderer.
    """

    schema_version: int
    template_id: str
    family: str
    value_domain: str
    semantic_boundary: str
    action_kind: str
    guard_predicate: str
    operations: tuple[str, ...]
    helper_by_operation: tuple[tuple[str, str], ...]
    required_runtime_effects: tuple[tuple[str, str], ...]
    required_action_exit: tuple[str, str] | None
    proof_backend: str
    specificity: int
    negative_witness: str | None = None
    sequence_arity_mode: str | None = None
    sequence_fixed_arity: int | None = None
    required_action_features: tuple[str, ...] = ()
    action_input_arity: int | None = None
    action_output_arity: int | None = None
    stack_protocol: str | None = None
    requires_installation_evidence: bool = False
    comparison_variants: tuple[ComparisonVariantSpec, ...] = ()
    subscript_variants: tuple[SubscriptVariantSpec, ...] = ()
    getitem_variants: tuple[GetitemVariantSpec, ...] = ()
    load_global_variants: tuple[LoadGlobalVariantSpec, ...] = ()
    load_attr_variants: tuple[LoadAttrVariantSpec, ...] = ()
    load_attr_callable_variants: tuple[LoadAttrCallableVariantSpec, ...] = ()
    load_attr_method_variants: tuple[LoadAttrMethodVariantSpec, ...] = ()
    load_attr_class_variants: tuple[LoadAttrClassVariantSpec, ...] = ()
    store_attr_variants: tuple[StoreAttrVariantSpec, ...] = ()
    call_frame_variants: tuple[CallFrameVariantSpec, ...] = ()
    call_extended_variants: tuple[CallExtendedVariantSpec, ...] = ()
    call_non_python_variants: tuple[CallNonPythonVariantSpec, ...] = ()
    call_builtin_variants: tuple[CallBuiltinVariantSpec, ...] = ()
    call_method_descriptor_variants: tuple[
        CallMethodDescriptorVariantSpec, ...
    ] = ()
    call_fixed_purpose_variants: tuple[CallFixedPurposeVariantSpec, ...] = ()
    call_alloc_init_variants: tuple[CallAllocInitVariantSpec, ...] = ()
    control_transfer_variants: tuple[ControlTransferVariantSpec, ...] = ()
    send_variants: tuple[SendVariantSpec, ...] = ()
    iterator_variants: tuple[IteratorVariantSpec, ...] = ()
    store_subscr_variants: tuple[StoreSubscrVariantSpec, ...] = ()
    contains_op_variants: tuple[ContainsOpVariantSpec, ...] = ()
    unicode_add_variants: tuple[UnicodeAddVariantSpec, ...] = ()
    binary_extend_variants: tuple[BinaryExtendVariantSpec, ...] = ()
    always_true_variants: tuple[AlwaysTrueVariantSpec, ...] = ()
    load_super_attr_variants: tuple[LoadSuperAttrVariantSpec, ...] = ()
    load_const_variants: tuple[LoadConstVariantSpec, ...] = ()
    required_action_preconditions: tuple[
        tuple[str, tuple[int, ...], tuple[str, ...]], ...
    ] = ()
    claim_kind: ProofClaimKind = ProofClaimKind.REFINEMENT


    @property
    def adapter_id(self) -> str:
        return self.template_id


    @property
    def rocq_renderer(self) -> str:
        return self.proof_backend

    def to_dict(self) -> dict[str, Any]:
        return _json_value(self)


# Wire/API compatibility for checked-in reports and mature renderer code.
# New code should use ``RendererTerminalWitnessSpec``.
ExtractionAdapterSpec = RendererTerminalWitnessSpec


@dataclass(frozen=True)
class ExtractionAdapterRejection:
    template_id: str
    reason: str

    @property
    def adapter_id(self) -> str:
        return self.template_id


@dataclass(frozen=True)
class ExtractionAdapterCandidate:
    template_id: str
    specificity: int
    bindings: tuple[tuple[str, str], ...]

    @property
    def adapter_id(self) -> str:
        return self.template_id


@dataclass(frozen=True)
class MatchResult:
    status: MatchStatus
    fingerprint: str
    selected_template: str | None
    bindings: tuple[tuple[str, str], ...]
    candidates: tuple[ExtractionAdapterCandidate, ...]
    rejections: tuple[ExtractionAdapterRejection, ...]


    @property
    def selected_adapter_id(self) -> str | None:
        return self.selected_template

    def to_dict(self) -> dict[str, Any]:
        return _json_value(self)


@dataclass(frozen=True)
class ProofPlan:
    schema_version: int
    opcode: str
    opcode_number: int
    source_version: str
    source_commit: str
    source_file: str
    source_line: int
    nsir_fingerprint: str
    template_id: str | None
    template_bindings: tuple[tuple[str, str], ...]
    extraction_status: ExtractionStatus
    match_status: MatchStatus
    proof_status: ProofStatus
    trust_status: TrustStatus
    obligations: tuple[str, ...]
    contracts: tuple[ContractRequirement, ...]
    profile_exclusions: tuple[str, ...]
    source_evidence: tuple[str, ...]
    diagnostics: tuple[str, ...]
    rocq_backend: str | None
    generated_rocq: str | None
    kernel_artifact: str | None
    shadow_status: str
    generated_rocq_sha256: str | None = None
    kernel_artifact_sha256: str | None = None
    kernel_check_status: str = "not-run"
    kernel_checker: str | None = None
    generated_kernel_artifact: str | None = None
    generated_kernel_artifact_sha256: str | None = None
    kernel_dependency_path: tuple[str, ...] = ()
    kernel_dependency_path_sha256: str | None = None
    goal_kernel_dependency_path: tuple[str, ...] = ()
    goal_kernel_dependency_path_sha256: str | None = None
    kernel_binding_validation_status: str = "not-run"
    negative_witness: str | None = None
    negative_witness_sha256: str | None = None
    claim_kind: ProofClaimKind = ProofClaimKind.NOT_APPLICABLE
    negative_witness_theorem: str | None = None
    bug_classification: bool | None = None
    failure_state_predicate: str | None = None
    failure_generic_observation: str | None = None
    failure_specialized_observation: str | None = None
    runtime_reproduction_status: RuntimeReproductionStatus | None = None
    runtime_reproduction_artifact: str | None = None
    runtime_reproduction_artifact_sha256: str | None = None
    failure_model_boundary: FailureModelBoundary | None = None
    failure_witness_binding: FailureWitnessBinding | None = None
    failure_evidence_bundle_sha256: str | None = None
    failure_theorem_statement_sha256: str | None = None
    failure_binding_validation_status: str = "not-run"
    failure_adapter_theorem: str | None = None
    positive_proof_binding: PositiveProofBinding | None = None
    positive_evidence_bundle_sha256: str | None = None
    positive_theorem_statement_sha256: str | None = None
    positive_binding_validation_status: str = "not-run"
    positive_refinement_theorem: str | None = None
    artifact_identity: str | None = None
    fact_provenance: tuple[FactProvenance, ...] = ()
    fact_provenance_sha256: str | None = None
    fact_provenance_validation_status: str = "not-run"
    predicate_semantics: tuple[PredicateSemanticBinding, ...] = ()
    goal_directed_proof: GoalDirectedProof | None = None
    extraction_adapter_id: str | None = None
    automatic_adapter: (
        AutomaticAdapterSpec
        | StructuralAutomaticAdapterSpec
        | DirectAutomaticAdapterSpec
        | None
    ) = None
    generic_path_ir: GenericPathIR | None = None

    def to_dict(self) -> dict[str, Any]:
        return _json_value(self)


def _json_value(value: Any) -> Any:
    if isinstance(value, Enum):
        return value.value
    if is_dataclass(value):
        return {key: _json_value(item) for key, item in asdict(value).items()}
    if isinstance(value, dict):
        return {key: _json_value(item) for key, item in value.items()}
    if isinstance(value, (tuple, list)):
        return [_json_value(item) for item in value]
    return value
