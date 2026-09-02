"""Fail-closed inventory for reusable specialization soundness theorems.

The structural matcher decides *which* template applies.  This module records
the independently checked theorem that justifies turning a generated
``ProofObligations`` certificate into a refinement result.  A template match
without an inventory entry, or generated Rocq that does not instantiate the
recorded certificate/theorem, is never eligible for ``proved``.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from pathlib import Path
import re
from typing import Mapping

from .manifest import canonical_json, sha256_file, sha256_text
from .registry import registered_extraction_adapters
from .schema import ProofClaimKind


TEMPLATE_SOUNDNESS_SCHEMA_VERSION = 4


class TemplateSoundnessError(ValueError):
    pass


class SoundnessKind(str, Enum):
    GENERIC_OBLIGATION_LIFTING = "generic-obligation-lifting"
    STRUCTURAL_PARAMETERIZED = "structural-parameterized"
    GENERATED_REFUTATION = "generated-refutation"


@dataclass(frozen=True)
class TheoremVariant:
    theorem_source: str
    theorem_name: str
    generated_markers: tuple[str, ...]
    dependency_kernel_artifact: str

    def source_sha256(self, project_root: Path) -> str | None:
        path = project_root / self.theorem_source
        return sha256_file(path) if path.is_file() else None


@dataclass(frozen=True)
class TemplateSoundness:
    schema_version: int
    template_id: str
    claim_kind: ProofClaimKind
    soundness_kind: SoundnessKind
    theorem_source: str | None
    theorem_name: str | None
    certificate_kind: str
    generated_markers: tuple[str, ...]
    dependency_kernel_artifact: str | None
    theorem_variants: tuple[TheoremVariant, ...] = ()

    def source_sha256(self, project_root: Path) -> str | None:
        if self.theorem_source is None:
            return None
        path = project_root / self.theorem_source
        return sha256_file(path) if path.is_file() else None


_GENERIC_SOURCE = "sequential/cpython_common/Specialization.v"
_GENERIC_THEOREM = "CPythonSpecialization.conditional_contextual_refinement"
_GENERIC_KERNEL = "sequential/cpython_common/Specialization.vo"


def _entry_for(template_id: str, claim_kind: ProofClaimKind) -> TemplateSoundness:
    if claim_kind is ProofClaimKind.REFINEMENT_REFUTATION:
        return TemplateSoundness(
            schema_version=TEMPLATE_SOUNDNESS_SCHEMA_VERSION,
            template_id=template_id,
            claim_kind=claim_kind,
            soundness_kind=SoundnessKind.GENERATED_REFUTATION,
            theorem_source=None,
            theorem_name=None,
            certificate_kind="FailureWitnessBinding",
            generated_markers=("Theorem extracted_failure_region",),
            dependency_kernel_artifact=None,
        )
    if template_id == "pure.exact-compact-int-binary.v1":
        return TemplateSoundness(
            schema_version=TEMPLATE_SOUNDNESS_SCHEMA_VERSION,
            template_id=template_id,
            claim_kind=claim_kind,
            soundness_kind=SoundnessKind.STRUCTURAL_PARAMETERIZED,
            theorem_source="sequential/cpython_common/PureBinaryTemplate.v",
            theorem_name=(
                "CompactIntBinaryTemplate.conditional_contextual_refinement"
            ),
            certificate_kind="CompactIntBinaryTemplate.Instance",
            generated_markers=(
                "CPythonSpecialization.ProofObligations",
            ),
            dependency_kernel_artifact=(
                "sequential/cpython_common/PureBinaryTemplate.vo"
            ),
            theorem_variants=(
                TheoremVariant(
                    theorem_source=(
                        "sequential/cpython_common/PureBinaryTemplate.v"
                    ),
                    theorem_name=(
                        "CompactIntBinaryTemplate."
                        "conditional_contextual_refinement"
                    ),
                    generated_markers=(
                        "CompactIntBinaryTemplate.Instance",
                        "CompactIntBinaryTemplate.guarded_refinement",
                        "CompactIntBinaryTemplate.proof_obligations",
                        "CompactIntBinaryTemplate."
                        "conditional_contextual_refinement",
                        "CompactIntBinaryTemplate.dispatch_matches_generic",
                    ),
                    dependency_kernel_artifact=(
                        "sequential/cpython_common/PureBinaryTemplate.vo"
                    ),
                ),
                TheoremVariant(
                    theorem_source=_GENERIC_SOURCE,
                    theorem_name=_GENERIC_THEOREM,
                    generated_markers=(
                        "Definition extracted_checked_clight_pair",
                        "Definition extracted_stackref_observation_normalization",
                        "Definition extracted_transient_allocation_failure_counterexample",
                        "Theorem extracted_normalized_pointer_is_stackref_observation",
                        "Definition compcert_common_proof_sha256",
                        "Definition resource_observation_policy",
                        "Definition extracted_fast_clight_contract",
                        "Definition fast_result_exit_classification",
                        "Definition boxer_coupling_source_profile_id",
                        "Definition stackref_observation_source_profile_id",
                        "Definition stackref_observation_source_semantic_sha256",
                        "Definition stackref_observation_normalized_carrier",
                        "Definition boxer_allocator_dispatch_kind",
                        "Definition boxer_allocator_replacement_api",
                        "Definition strict_resource_observation_status",
                        "Definition boxer_normalized_internal_functions",
                        "Definition boxer_runtime_atom_mappings",
                        "Definition boxer_remaining_runtime_atoms",
                        "Definition boxer_remaining_runtime_proof_obligations",
                        "Definition boxer_strict_runtime_proof_obligations",
                        "Definition decoder_source_profile_id",
                        "Definition extracted_decoder_clight_memory_purity",
                        "Definition extracted_release_decoder_clight_shape",
                        "Definition extracted_fast_release_decoder_clight_shape",
                        "Definition extracted_generic_release_decoder_clight_shape",
                        "Definition extracted_fast_decoder_clight_memory_purity",
                        "Definition extracted_generic_decoder_clight_memory_purity",
                        "Definition extracted_fast_small_classifier_clight_shape",
                        "Definition extracted_generic_small_classifier_clight_shape",
                        "Definition extracted_fast_small_provider_clight_shape",
                        "Definition extracted_generic_small_provider_clight_shape",
                        "Definition extracted_fast_medium_classifier_clight_shape",
                        "Definition extracted_generic_medium_classifier_clight_shape",
                        "Definition extracted_fast_boxer_clight_shape",
                        "Definition extracted_generic_medium_clight_shape",
                        "Definition extracted_generic_large_boxer_clight_shape",
                        "Definition extracted_generic_boxer_clight_shape",
                        "Definition extracted_fast_object_header_abi_size",
                        "Definition extracted_fast_long_object_abi_size",
                        "Definition extracted_fast_long_value_abi_offset",
                        "Definition extracted_generic_object_header_abi_size",
                        "Definition extracted_generic_long_object_abi_size",
                        "Definition extracted_generic_long_value_abi_offset",
                        "Definition extracted_fast_boxer_globalenv_binding",
                        "Definition extracted_generic_boxer_globalenv_binding",
                        "Definition extracted_generic_medium_boxer_globalenv_binding",
                        "Definition extracted_generic_large_boxer_globalenv_binding",
                        "Definition extracted_generic_large_writer_globalenv_binding",
                        "Definition extracted_fast_medium_classifier_globalenv_binding",
                        "Definition extracted_generic_medium_classifier_globalenv_binding",
                        "Definition extracted_fast_small_provider_globalenv_binding",
                        "Definition extracted_generic_small_provider_globalenv_binding",
                        "Definition extracted_fast_runtime_freelist_pop_ints_globalenv_binding",
                        "Definition extracted_fast_runtime_object_malloc_globalenv_binding",
                        "Definition extracted_fast_runtime_object_init_long_globalenv_binding",
                        "Definition extracted_generic_runtime_freelist_pop_ints_globalenv_binding",
                        "Definition extracted_generic_runtime_object_malloc_globalenv_binding",
                        "Definition extracted_generic_runtime_object_init_long_globalenv_binding",
                        "Definition extracted_generic_runtime_long_alloc_two_digits_globalenv_binding",
                        "Definition extracted_generic_runtime_no_memory_globalenv_binding",
                        "Clight.function_entry2",
                        "Definition fast_clight_ge",
                        "Definition generic_clight_ge",
                        "Definition output_observer_ge",
                        "extracted_fast_globalenv",
                        "extracted_generic_globalenv",
                        "extracted_output_observer_globalenv",
                        "Definition fast_input_c_value_relation",
                        "Definition generic_input_c_value_relation",
                        "Definition output_c_value_relation",
                        "compact_c_value_relation_union compact_medium_memory_relation",
                        "compact_c_value_relation_union compact_large_memory_relation",
                        "Lemma output_c_value_relation_nonnull",
                        "compact_decoder_observation_relation_establishes_atom_spec",
                        "fast_clight_execution :",
                        "direct_generic_clight_execution :",
                        "fallback_generic_clight_execution :",
                        "fast_clight_result :",
                        "direct_generic_clight_result :",
                        "fallback_generic_clight_result :",
                        "fast_clight_result_binding :",
                        "direct_generic_clight_result_binding :",
                        "fallback_generic_clight_result_binding :",
                        "Definition fast_small_provider_internal_output_contract :",
                        "Definition fast_small_provider_atom_contract :",
                        "Definition fast_medium_writer_internal_output_contract :",
                        "Definition fast_medium_writer_atom_contract :",
                        "extracted_fast_medium_writer_internal_memory_contract",
                        "compact_guarded_write_medium_atom_spec",
                        "Definition fast_medium_classifier_internal_contract",
                        "Definition fast_medium_classifier_atom_contract",
                        "compact_internal_medium_classifier_result_spec_lifts_to_atom",
                        "compact_pointer_projection_atom_spec_from_clight",
                        "Lemma extracted_fast_boxer_locals_well_formed",
                        "Definition fast_internal_boxer_result_contract",
                        "compact_fast_internal_boxer_result_spec_from_clight",
                        "compact_output_observation_relation_nonnull",
                        "Definition generic_small_provider_internal_output_contract :",
                        "Definition generic_small_provider_atom_contract :",
                        "Definition generic_medium_writer_internal_output_contract :",
                        "Definition generic_medium_writer_atom_contract :",
                        "extracted_generic_medium_writer_internal_memory_contract",
                        "Definition generic_large_writer_internal_output_contract :",
                        "Definition generic_large_writer_atom_contract :",
                        "extracted_generic_large_writer_internal_memory_contract",
                        "Definition generic_large_internal_boxer_result_contract :",
                        "Definition generic_large_provider_atom_contract :",
                        "compact_internal_large_boxer_result_spec_lifts_to_unary_atom",
                        "Definition generic_medium_classifier_internal_contract",
                        "Definition generic_medium_classifier_atom_contract",
                        "compact_pointer_projection_atom_spec_from_clight",
                        "Definition generic_medium_internal_boxer_result_contract",
                        "Definition generic_medium_provider_atom_contract",
                        "Definition generic_internal_boxer_result_contract",
                        "compact_generic_medium_internal_boxer_result_spec_from_clight",
                        "compact_internal_guarded_boxer_result_spec_lifts_to_unary_atom",
                        "compact_generic_internal_boxer_result_spec_from_clight",
                        "Definition fast_boxer_observation_contract",
                        "Definition generic_boxer_observation_contract",
                        "compact_internal_boxer_result_spec_lifts_to_call",
                        "compact_result_observation (fast_clight_result s)",
                        "compact_named_execution_builds_observed_contract",
                        "Lemma extracted_fast_clight_observed_contract",
                        "Lemma extracted_direct_generic_clight_observed_contract",
                        "Lemma extracted_fallback_generic_clight_observed_contract",
                        "Lemma extracted_fast_action_contract",
                        "Lemma extracted_generic_action_contract",
                        "Lemma extracted_fallback_generic_action_contract",
                        "compact_binary_resource_abstracted_dispatch_contract",
                        "forall guard_evidence : runtime_guard = true",
                        "compact_payload (left_payload s)",
                        "Lemma extracted_resource_abstracted_dispatch_contract",
                        "Theorem extracted_concrete_generic_refines_selected_spec",
                        "Theorem extracted_selected_fast_generic_agreement",
                        "Theorem extracted_guard_selected_generic_route",
                        "Theorem extracted_conditional_contextual_refinement",
                    ),
                    dependency_kernel_artifact=_GENERIC_KERNEL,
                ),
            ),
        )
    if template_id == "pure.exact-int-consuming-binary.v1":
        return TemplateSoundness(
            schema_version=TEMPLATE_SOUNDNESS_SCHEMA_VERSION,
            template_id=template_id,
            claim_kind=claim_kind,
            soundness_kind=SoundnessKind.STRUCTURAL_PARAMETERIZED,
            theorem_source=(
                "sequential/cpython_common/PureBinaryTemplate.v"
            ),
            theorem_name=(
                "ExactIntBinaryTemplate.conditional_contextual_refinement"
            ),
            certificate_kind="ExactIntBinaryTemplate.Instance",
            generated_markers=(
                "CPythonSpecialization.ProofObligations",
            ),
            dependency_kernel_artifact=(
                "sequential/cpython_common/PureBinaryTemplate.vo"
            ),
            theorem_variants=(
                TheoremVariant(
                    theorem_source=(
                        "sequential/cpython_common/PureBinaryTemplate.v"
                    ),
                    theorem_name=(
                        "ExactIntBinaryTemplate."
                        "conditional_contextual_refinement"
                    ),
                    generated_markers=(
                        "ExactIntBinaryTemplate.Instance",
                        "ExactIntBinaryTemplate.guarded_refinement",
                        "ExactIntBinaryTemplate.proof_obligations",
                        "ExactIntBinaryTemplate."
                        "conditional_contextual_refinement",
                        "ExactIntBinaryTemplate.dispatch_matches_generic",
                    ),
                    dependency_kernel_artifact=(
                        "sequential/cpython_common/PureBinaryTemplate.vo"
                    ),
                ),
                TheoremVariant(
                    theorem_source=_GENERIC_SOURCE,
                    theorem_name=_GENERIC_THEOREM,
                    generated_markers=(
                        "Definition extracted_checked_clight_pair",
                        "Definition compcert_common_proof_sha256",
                        "Definition compcert_generated_postlude_proof_sha256",
                        "Definition generated_postlude_semantic_sha256",
                        "Definition generated_postlude_source_witness_sha256",
                        "Definition extracted_clight_relational_witness",
                        "Clight.function_entry2",
                        "Definition shared_leaf_clight_ge",
                        "Definition extracted_fast_wrapper_globalenv_binding",
                        "Definition extracted_generic_wrapper_globalenv_binding",
                        "Definition extracted_shared_leaf_globalenv_binding",
                        "Definition COutcome : Type := CObservation -> Prop",
                        "Definition extracted_generated_postlude_receipt",
                        "generated_consuming_binary_postlude_valid",
                        "Theorem extracted_generated_postlude_valid_checked",
                        "Definition MacroObservation : Type :=",
                        "Definition extracted_observable_postlude",
                        "generated_exact_int_binary_postlude",
                        "generated_exact_int_binary_postlude_stack_shape",
                        "Theorem extracted_observable_postlude_stack_shape",
                        "Definition selected_macro",
                        "Definition canonical_postlude_profile",
                        "Definition guarded_route_profile",
                        "Definition installed_selector_cases",
                        "relational_observation_bind_congruence",
                        "Theorem extracted_guard_selected_generic_route",
                        "Theorem extracted_conditional_contextual_refinement",
                    ),
                    dependency_kernel_artifact=_GENERIC_KERNEL,
                ),
            ),
        )
    if template_id in {
        "pure.exact-float-binary.v1",
        "pure.exact-float-consuming-binary.v1",
    }:
        return TemplateSoundness(
            schema_version=TEMPLATE_SOUNDNESS_SCHEMA_VERSION,
            template_id=template_id,
            claim_kind=claim_kind,
            soundness_kind=SoundnessKind.STRUCTURAL_PARAMETERIZED,
            theorem_source="sequential/cpython_common/FloatBinaryTemplate.v",
            theorem_name=(
                "ExactFloatBinaryTemplate.conditional_contextual_refinement"
            ),
            certificate_kind="ExactFloatBinaryTemplate.Instance",
            generated_markers=(
                "CPythonSpecialization.ProofObligations",
            ),
            dependency_kernel_artifact=(
                "sequential/cpython_common/FloatBinaryTemplate.vo"
            ),
            theorem_variants=(
                TheoremVariant(
                    theorem_source=(
                        "sequential/cpython_common/FloatBinaryTemplate.v"
                    ),
                    theorem_name=(
                        "ExactFloatBinaryTemplate."
                        "conditional_contextual_refinement"
                    ),
                    generated_markers=(
                        "ExactFloatBinaryTemplate.Instance",
                        "ExactFloatBinaryTemplate.guarded_refinement",
                        "ExactFloatBinaryTemplate.proof_obligations",
                        "ExactFloatBinaryTemplate."
                        "conditional_contextual_refinement",
                        "ExactFloatBinaryTemplate.dispatch_matches_generic",
                    ),
                    dependency_kernel_artifact=(
                        "sequential/cpython_common/FloatBinaryTemplate.vo"
                    ),
                ),
                TheoremVariant(
                    theorem_source=_GENERIC_SOURCE,
                    theorem_name=_GENERIC_THEOREM,
                    generated_markers=(
                        "Definition extracted_checked_clight_pair",
                        "Definition extracted_clight_function_identity",
                        "Definition compcert_common_proof_sha256",
                        "Definition source_normalization_profile",
                        "Definition canonical_postlude_profile",
                        "Definition generated_postlude_semantic_sha256",
                        "Definition generated_postlude_source_witness_sha256",
                        "Definition guarded_route_profile",
                        "Definition installed_selector_cases",
                        "Definition exact_float_clight_ge",
                        "Definition extracted_fast_wrapper_globalenv_binding",
                        "Definition extracted_generic_wrapper_globalenv_binding",
                        "Definition COutcome : Type := CObservation -> Prop",
                        "Definition extracted_generated_postlude_receipt",
                        "generated_retained_binary_postlude_valid",
                        "Theorem extracted_generated_postlude_valid_checked",
                        "Definition MacroObservation : Type :=",
                        "Definition extracted_observable_postlude",
                        "generated_retained_binary_postlude",
                        "generated_retained_binary_postlude_stack_shape",
                        "Theorem extracted_observable_postlude_stack_shape",
                        "Definition selected_macro",
                        "identical_action_observation_bind_congruence",
                        "Theorem extracted_guard_selected_generic_route",
                        "Theorem extracted_conditional_contextual_refinement",
                    ),
                    dependency_kernel_artifact=_GENERIC_KERNEL,
                ),
                TheoremVariant(
                    theorem_source=_GENERIC_SOURCE,
                    theorem_name=_GENERIC_THEOREM,
                    generated_markers=(
                        "Definition extracted_checked_clight_pair",
                        "Definition extracted_clight_function_identity",
                        "Definition compcert_common_proof_sha256",
                        "Definition source_normalization_profile",
                        "Definition resource_observation_policy",
                        "Definition canonical_postlude_profile",
                        "Definition generated_postlude_semantic_sha256",
                        "Definition generated_postlude_source_witness_sha256",
                        "Definition guarded_route_profile",
                        "Definition installed_selector_cases",
                        "Definition exact_float_clight_ge",
                        "Definition extracted_fast_wrapper_globalenv_binding",
                        "Definition extracted_generic_wrapper_globalenv_binding",
                        "Definition COutcome : Type := CObservation -> Prop",
                        "Definition extracted_generated_postlude_receipt",
                        "generated_consuming_binary_postlude_valid",
                        "Theorem extracted_generated_postlude_valid_checked",
                        "Definition MacroObservation : Type :=",
                        "Definition extracted_observable_postlude",
                        "generated_resource_abstracted_float_boxing_postlude",
                        "generated_resource_abstracted_float_boxing_postlude_outcomes",
                        "Theorem extracted_observable_postlude_outcomes",
                        "Definition extracted_success_input_consumption",
                        "Definition selected_macro",
                        "identical_action_observation_bind_congruence",
                        "Theorem extracted_guard_selected_generic_route",
                        "Theorem extracted_conditional_contextual_refinement",
                    ),
                    dependency_kernel_artifact=_GENERIC_KERNEL,
                ),
            ),
        )
    if template_id in {
        "comparison.exact-value.v1",
        "comparison.exact-value-consuming.v1",
    }:
        return TemplateSoundness(
            schema_version=TEMPLATE_SOUNDNESS_SCHEMA_VERSION,
            template_id=template_id,
            claim_kind=claim_kind,
            soundness_kind=SoundnessKind.STRUCTURAL_PARAMETERIZED,
            theorem_source=_GENERIC_SOURCE,
            theorem_name=_GENERIC_THEOREM,
            certificate_kind="ProofObligations+GenericPathIR",
            generated_markers=(
                "Definition extracted_semantics : CPythonSpecialization.Semantics",
                "Theorem extracted_guard_sufficient",
            ),
            dependency_kernel_artifact=_GENERIC_KERNEL,
            theorem_variants=(
                TheoremVariant(
                    theorem_source="sequential/cpython_compare_op/CompareOp.v",
                    theorem_name="CPythonCompareOp.dispatch_matches_generic",
                    generated_markers=("apply compare_refinement",),
                    dependency_kernel_artifact=(
                        "sequential/cpython_compare_op/CompareOp.vo"
                    ),
                ),
                TheoremVariant(
                    theorem_source=_GENERIC_SOURCE,
                    theorem_name=_GENERIC_THEOREM,
                    generated_markers=(
                        "Definition generic_path_binding_sha256",
                        "unfold contextual_refinement, extracted_generic",
                    ),
                    dependency_kernel_artifact=_GENERIC_KERNEL,
                ),
                TheoremVariant(
                    theorem_source=_GENERIC_SOURCE,
                    theorem_name=_GENERIC_THEOREM,
                    generated_markers=(
                        "Definition extracted_checked_clight_pair",
                        "Definition operand_projection_kind",
                        "Definition selector_projection_kind",
                        "Definition resource_preconditions : list string",
                        "selected_generic_resource_precondition_holds",
                        "generated_success_only_mixed_binary_postlude_valid",
                        "generated_success_only_mixed_binary_postlude",
                        "extracted_action_execution_agreement",
                        "Theorem extracted_conditional_contextual_refinement",
                    ),
                    dependency_kernel_artifact=_GENERIC_KERNEL,
                ),
            ),
        )
    if template_id == "truthiness.exact-value.v1":
        return TemplateSoundness(
            schema_version=TEMPLATE_SOUNDNESS_SCHEMA_VERSION,
            template_id=template_id,
            claim_kind=claim_kind,
            soundness_kind=SoundnessKind.STRUCTURAL_PARAMETERIZED,
            theorem_source=_GENERIC_SOURCE,
            theorem_name=_GENERIC_THEOREM,
            certificate_kind="ProofObligations+GenericPathIR",
            generated_markers=(
                "Definition extracted_semantics : "
                "CPythonSpecialization.Semantics",
                "Theorem extracted_guard_sufficient",
                "Theorem extracted_conditional_contextual_refinement",
            ),
            dependency_kernel_artifact=_GENERIC_KERNEL,
            theorem_variants=(
                TheoremVariant(
                    theorem_source="sequential/cpython_to_bool/ToBool.v",
                    theorem_name=(
                        "CPythonToBool.dispatch_with_stack_matches_generic"
                    ),
                    generated_markers=(
                        "apply dispatch_with_stack_matches_generic",
                    ),
                    dependency_kernel_artifact=(
                        "sequential/cpython_to_bool/ToBool.vo"
                    ),
                ),
                TheoremVariant(
                    theorem_source=_GENERIC_SOURCE,
                    theorem_name=_GENERIC_THEOREM,
                    generated_markers=(
                        "Definition generic_path_binding_sha256",
                        "unfold extracted_dispatch, dispatch_with_stack, "
                        "extracted_generic",
                    ),
                    dependency_kernel_artifact=_GENERIC_KERNEL,
                ),
                TheoremVariant(
                    theorem_source=_GENERIC_SOURCE,
                    theorem_name=_GENERIC_THEOREM,
                    generated_markers=(
                        '"legacy-bytecodes-only"',
                        "Definition extracted_checked_clight_pair",
                        "Definition extracted_clight_function_identity",
                        "Definition compcert_common_proof_sha256",
                        "Definition source_normalization_profile",
                        "Definition canonical_postlude_profile",
                        "Definition guarded_route_profile",
                        "Definition guarded_unary_observation_ir_semantic_sha256",
                        "Definition guarded_unary_observation_ir_binding_sha256",
                        "Definition exact_truth_clight_ge",
                        "Definition extracted_fast_wrapper_globalenv_binding",
                        "Definition extracted_generic_wrapper_globalenv_binding",
                        "Definition COutcome : Type := CObservation -> Prop",
                        "Definition MacroObservation : Type :=",
                        "unary_truth_postlude observed_outcome",
                        "Theorem extracted_observable_postlude_stack_shape",
                        "opaque_generic_outside_guard : Outcome",
                        "Definition selected_macro",
                        "identical_action_observation_bind_congruence",
                        "Theorem extracted_guard_selected_generic_route",
                        "Theorem extracted_conditional_contextual_refinement",
                    ),
                    dependency_kernel_artifact=_GENERIC_KERNEL,
                ),
                TheoremVariant(
                    theorem_source=_GENERIC_SOURCE,
                    theorem_name=_GENERIC_THEOREM,
                    generated_markers=(
                        '"generated-target-receipt"',
                        "Definition extracted_checked_clight_pair",
                        "Definition extracted_clight_function_identity",
                        "Definition compcert_common_proof_sha256",
                        "Definition source_normalization_profile",
                        "Definition canonical_postlude_profile",
                        "Definition guarded_route_profile",
                        "Definition guarded_unary_observation_ir_semantic_sha256",
                        "Definition guarded_unary_observation_ir_binding_sha256",
                        "Definition generated_unary_postlude_semantic_sha256",
                        "Definition generated_unary_postlude_source_witness_sha256",
                        "Definition generated_unary_cleanup_normalization_kind",
                        "Definition generated_unary_cleanup_normalization_sha256",
                        "Definition generated_unary_stack_commit_normalization_kind",
                        "Definition generated_unary_fast_stack_memory_realization",
                        "Definition generated_unary_generic_stack_memory_realization",
                        "Definition generated_unary_stack_commit_normalization_sha256",
                        "Definition generated_unary_stackref_observation_source_sha256",
                        "Definition generated_unary_observed_stack_cell_c_type",
                        "Definition generated_unary_observed_stack_cell_width_bits",
                        "Definition generated_unary_stackref_to_cell_projection",
                        "Definition generated_unary_stack_memory_observation",
                        "Definition generated_unary_canonical_bool_stackref_source_sha256s",
                        "Definition generated_unary_canonical_bool_stackref_observation",
                        "Definition generated_unary_frame_source_profile_sha256",
                        "Definition generated_unary_frame_clight_lowering_kind",
                        "Definition generated_unary_frame_clight_contract_scope",
                        "Definition generated_unary_cleanup_frame_context_relation",
                        "Definition generated_unary_cleanup_frame_context_obligations",
                        "Definition generated_unary_cleanup_frame_adequacy_status",
                        "Definition generated_unary_stack_commit_clight_ast_sha256",
                        "Definition generated_unary_stack_commit_certificate_sha256",
                        "Definition guard_selected_generic_error_mode",
                        "Definition extracted_fast_stack_commit_body_binding",
                        "Definition extracted_generic_stack_commit_body_binding",
                        "Definition extracted_cleanup_frame_context_body_binding",
                        "Definition extracted_cleanup_frame_context_execution_agreement",
                        "Definition extracted_compiled_frame_publication_adequacy",
                        "Definition extracted_cleanup_frame_root_extension_normalization",
                        "Definition extracted_cleanup_frame_popped_prefix_normalization",
                        "Definition extracted_stack_commit_execution_agreement",
                        "Definition extracted_generated_unary_postlude_receipt",
                        "Theorem extracted_generated_unary_postlude_valid_checked",
                        "Definition exact_truth_clight_ge",
                        "Definition extracted_fast_wrapper_globalenv_binding",
                        "Definition extracted_generic_wrapper_globalenv_binding",
                        "Definition COutcome : Type := CObservation -> Prop",
                        "Definition MacroObservation : Type :=",
                        "generated_unary_postlude",
                        "unary_truth_postlude observed_outcome",
                        "Theorem extracted_observable_postlude_stack_shape",
                        "opaque_generic_outside_guard : Outcome",
                        "Definition selected_macro",
                        "identical_action_observation_bind_congruence",
                        "Theorem extracted_guard_selected_generic_route",
                        "Theorem extracted_conditional_contextual_refinement",
                    ),
                    dependency_kernel_artifact=_GENERIC_KERNEL,
                ),
                TheoremVariant(
                    theorem_source=_GENERIC_SOURCE,
                    theorem_name=_GENERIC_THEOREM,
                    generated_markers=(
                        '"generated-target-receipt"',
                        "Definition extracted_checked_clight_pair",
                        "Definition extracted_clight_function_identity",
                        "Definition compcert_common_proof_sha256",
                        "Definition guarded_unary_observation_ir_semantic_sha256",
                        "Definition generated_unary_cleanup_selected_route_kind",
                        "Definition generated_unary_cleanup_selected_route_clight_profile_id",
                        "Definition generated_unary_cleanup_selected_route_guard_residualization",
                        "Definition generated_unary_cleanup_selected_route_unselected_effect",
                        "Definition extracted_cleanup_selected_destructor_bodies_distinct",
                        "Definition extracted_cleanup_selected_destructor_projection",
                        "Definition extracted_guard_selected_cleanup_bodies_distinct",
                        "Definition extracted_guard_selected_cleanup_projection",
                        "Definition extracted_guard_selected_cleanup_same_state_execution_agreement",
                        "Definition extracted_guard_selected_cleanup_globalenv",
                        "Definition extracted_fast_guard_selected_cleanup_function",
                        "Definition extracted_generic_guard_selected_cleanup_function",
                        "Definition PostludeObservation : Type :=",
                        "Definition CleanupObservation : Type := CObservation",
                        "unary_truth_postlude observed_outcome",
                        "Definition execute_cleanup_after",
                        "observed_memory action_observation",
                        "Definition observable_postlude_with_callback",
                        "Definition selected_macro",
                        "action_postlude_cleanup_observation_bind_congruence",
                        "Theorem extracted_guard_selected_generic_route",
                        "Theorem extracted_conditional_contextual_refinement",
                    ),
                    dependency_kernel_artifact=_GENERIC_KERNEL,
                ),
                TheoremVariant(
                    theorem_source=_GENERIC_SOURCE,
                    theorem_name=_GENERIC_THEOREM,
                    generated_markers=(
                        '"generated-target-receipt"',
                        "Definition extracted_checked_clight_pair",
                        "Definition extracted_clight_function_identity",
                        "Definition compcert_common_proof_sha256",
                        "Definition source_normalization_profile",
                        "Definition natural_measure_source_profile_sha256",
                        "Definition guarded_unary_observation_ir_semantic_sha256",
                        "Definition guarded_unary_observation_ir_binding_sha256",
                        "Definition generated_unary_postlude_semantic_sha256",
                        "Definition generated_unary_postlude_source_witness_sha256",
                        "Definition generated_unary_cleanup_normalization_kind",
                        "Definition generated_unary_cleanup_normalization_sha256",
                        "Definition generated_unary_stack_commit_normalization_kind",
                        "Definition generated_unary_fast_stack_memory_realization",
                        "Definition generated_unary_generic_stack_memory_realization",
                        "Definition generated_unary_stack_commit_normalization_sha256",
                        "Definition generated_unary_stackref_observation_source_sha256",
                        "Definition generated_unary_observed_stack_cell_c_type",
                        "Definition generated_unary_observed_stack_cell_width_bits",
                        "Definition generated_unary_stackref_to_cell_projection",
                        "Definition generated_unary_stack_memory_observation",
                        "Definition generated_unary_canonical_bool_stackref_source_sha256s",
                        "Definition generated_unary_canonical_bool_stackref_observation",
                        "Definition generated_unary_frame_source_profile_sha256",
                        "Definition generated_unary_frame_clight_lowering_kind",
                        "Definition generated_unary_frame_clight_contract_scope",
                        "Definition generated_unary_cleanup_frame_context_relation",
                        "Definition generated_unary_cleanup_frame_context_obligations",
                        "Definition generated_unary_cleanup_frame_adequacy_status",
                        "Definition generated_unary_stack_commit_clight_ast_sha256",
                        "Definition generated_unary_stack_commit_certificate_sha256",
                        "Definition guard_selected_generic_error_mode",
                        "Definition extracted_fast_stack_commit_body_binding",
                        "Definition extracted_generic_stack_commit_body_binding",
                        "Definition extracted_cleanup_frame_context_body_binding",
                        "Definition extracted_cleanup_frame_context_execution_agreement",
                        "Definition extracted_compiled_frame_publication_adequacy",
                        "Definition extracted_cleanup_frame_root_extension_normalization",
                        "Definition extracted_cleanup_frame_popped_prefix_normalization",
                        "Definition extracted_stack_commit_execution_agreement",
                        "Definition extracted_generated_unary_postlude_receipt",
                        "Theorem extracted_generated_unary_postlude_valid_checked",
                        "Definition exact_truth_clight_ge",
                        "Definition extracted_fast_wrapper_globalenv_binding",
                        "Definition extracted_generic_wrapper_globalenv_binding",
                        "Definition observed_natural_measure",
                        "fast_natural_measure_postlude",
                        "generic_natural_measure_postlude",
                        "Theorem extracted_observable_postlude_stack_shape",
                        "opaque_generic_outside_guard : Outcome",
                        "Definition selected_macro",
                        "action_postlude_observation_bind_congruence",
                        "generated_unary_postlude_agreement",
                        "natural_measure_postlude_agreement",
                        "Theorem extracted_guard_selected_generic_route",
                        "Theorem extracted_conditional_contextual_refinement",
                    ),
                    dependency_kernel_artifact=_GENERIC_KERNEL,
                ),
                TheoremVariant(
                    theorem_source=_GENERIC_SOURCE,
                    theorem_name=_GENERIC_THEOREM,
                    generated_markers=(
                        '"generated-target-receipt"',
                        "Definition extracted_checked_clight_pair",
                        "Definition extracted_clight_function_identity",
                        "Definition compcert_common_proof_sha256",
                        "Definition source_normalization_profile",
                        "Definition singleton_measure_source_profile_sha256",
                        "Definition guarded_unary_observation_ir_semantic_sha256",
                        "Definition guarded_unary_observation_ir_binding_sha256",
                        "Definition generated_unary_postlude_semantic_sha256",
                        "Definition generated_unary_postlude_source_witness_sha256",
                        "Definition generated_unary_cleanup_normalization_kind",
                        "Definition generated_unary_cleanup_normalization_sha256",
                        "Definition generated_unary_stack_commit_normalization_kind",
                        "Definition generated_unary_fast_stack_memory_realization",
                        "Definition generated_unary_generic_stack_memory_realization",
                        "Definition generated_unary_stack_commit_normalization_sha256",
                        "Definition generated_unary_stackref_observation_source_sha256",
                        "Definition generated_unary_observed_stack_cell_c_type",
                        "Definition generated_unary_observed_stack_cell_width_bits",
                        "Definition generated_unary_stackref_to_cell_projection",
                        "Definition generated_unary_stack_memory_observation",
                        "Definition generated_unary_canonical_bool_stackref_source_sha256s",
                        "Definition generated_unary_canonical_bool_stackref_observation",
                        "Definition generated_unary_frame_source_profile_sha256",
                        "Definition generated_unary_frame_clight_lowering_kind",
                        "Definition generated_unary_frame_clight_contract_scope",
                        "Definition generated_unary_cleanup_frame_context_relation",
                        "Definition generated_unary_cleanup_frame_context_obligations",
                        "Definition generated_unary_cleanup_frame_adequacy_status",
                        "Definition generated_unary_stack_commit_clight_ast_sha256",
                        "Definition generated_unary_stack_commit_certificate_sha256",
                        "Definition guard_selected_generic_error_mode",
                        "Definition extracted_fast_stack_commit_body_binding",
                        "Definition extracted_generic_stack_commit_body_binding",
                        "Definition extracted_cleanup_frame_context_body_binding",
                        "Definition extracted_cleanup_frame_context_execution_agreement",
                        "Definition extracted_compiled_frame_publication_adequacy",
                        "Definition extracted_cleanup_frame_root_extension_normalization",
                        "Definition extracted_cleanup_frame_popped_prefix_normalization",
                        "Definition extracted_stack_commit_execution_agreement",
                        "Definition extracted_generated_unary_postlude_receipt",
                        "Theorem extracted_generated_unary_postlude_valid_checked",
                        "Definition exact_truth_clight_ge",
                        "Definition extracted_fast_wrapper_globalenv_binding",
                        "Definition extracted_generic_wrapper_globalenv_binding",
                        "Definition observed_singleton_measure_code",
                        "fast_singleton_measure_postlude",
                        "generic_singleton_measure_postlude",
                        "Theorem extracted_observable_postlude_stack_shape",
                        "opaque_generic_outside_guard : Outcome",
                        "Definition selected_macro",
                        "action_postlude_observation_bind_congruence",
                        "generated_unary_postlude_agreement",
                        "singleton_measure_postlude_agreement",
                        "Theorem extracted_guard_selected_generic_route",
                        "Theorem extracted_conditional_contextual_refinement",
                    ),
                    dependency_kernel_artifact=_GENERIC_KERNEL,
                ),
                TheoremVariant(
                    theorem_source=_GENERIC_SOURCE,
                    theorem_name=_GENERIC_THEOREM,
                    generated_markers=(
                        '"generated-target-receipt"',
                        "Definition extracted_checked_clight_pair",
                        "Definition extracted_clight_function_identity",
                        "Definition compcert_common_proof_sha256",
                        "Definition singleton_measure_source_profile_sha256",
                        "Definition guarded_unary_observation_ir_semantic_sha256",
                        "Definition generated_unary_cleanup_selected_route_kind",
                        "Definition generated_unary_cleanup_selected_route_clight_profile_id",
                        "Definition generated_unary_cleanup_selected_route_guard_residualization",
                        "Definition generated_unary_cleanup_selected_route_unselected_effect",
                        "Definition extracted_cleanup_selected_destructor_bodies_distinct",
                        "Definition extracted_cleanup_selected_destructor_projection",
                        "Definition extracted_guard_selected_cleanup_bodies_distinct",
                        "Definition extracted_guard_selected_cleanup_projection",
                        "Definition extracted_guard_selected_cleanup_same_state_execution_agreement",
                        "Definition extracted_guard_selected_cleanup_globalenv",
                        "Definition extracted_fast_guard_selected_cleanup_function",
                        "Definition extracted_generic_guard_selected_cleanup_function",
                        "Definition observed_singleton_measure_code",
                        "fast_singleton_measure_postlude",
                        "generic_singleton_measure_postlude",
                        "Definition PostludeObservation : Type :=",
                        "Definition CleanupObservation : Type := CObservation",
                        "Definition execute_cleanup_after",
                        "observed_memory action_observation",
                        "Definition observable_postlude_with_callback",
                        "Definition selected_macro",
                        "generated_unary_postlude_agreement",
                        "singleton_measure_postlude_agreement",
                        "action_postlude_cleanup_observation_bind_congruence",
                        "Theorem extracted_guard_selected_generic_route",
                        "Theorem extracted_conditional_contextual_refinement",
                    ),
                    dependency_kernel_artifact=_GENERIC_KERNEL,
                ),
            ),
        )
    if template_id == "subscript.direct.v1":
        return TemplateSoundness(
            schema_version=TEMPLATE_SOUNDNESS_SCHEMA_VERSION,
            template_id=template_id,
            claim_kind=claim_kind,
            soundness_kind=SoundnessKind.STRUCTURAL_PARAMETERIZED,
            theorem_source=_GENERIC_SOURCE,
            theorem_name=_GENERIC_THEOREM,
            certificate_kind="ProofObligations+GenericPathIR",
            generated_markers=(
                "Definition extracted_semantics : CPythonSpecialization.Semantics",
                "Theorem extracted_guard_sufficient",
                "Theorem extracted_conditional_contextual_refinement",
            ),
            dependency_kernel_artifact=_GENERIC_KERNEL,
            theorem_variants=(
                TheoremVariant(
                    theorem_source="sequential/cpython_subscr/Subscript.v",
                    theorem_name="CPythonSubscript.dispatch_matches_generic",
                    generated_markers=(
                        "exact (dispatch_matches_generic extracted_kind s)",
                    ),
                    dependency_kernel_artifact=(
                        "sequential/cpython_subscr/Subscript.vo"
                    ),
                ),
                TheoremVariant(
                    theorem_source=_GENERIC_SOURCE,
                    theorem_name=_GENERIC_THEOREM,
                    generated_markers=(
                        "Definition generic_path_binding_sha256",
                        "unfold contextual_refinement, extracted_generic",
                    ),
                    dependency_kernel_artifact=_GENERIC_KERNEL,
                ),
                TheoremVariant(
                    theorem_source=_GENERIC_SOURCE,
                    theorem_name=_GENERIC_THEOREM,
                    generated_markers=(
                        "Definition selected_opaque_c_leaf",
                        "Definition source_normalization_profile",
                        "Definition canonical_postlude_profile",
                        "Definition extracted_checked_clight_pair",
                        "Definition extracted_clight_relational_witness",
                        "Definition extracted_generated_postlude_receipt",
                        "generated_retained_binary_postlude_valid",
                        "Theorem extracted_generated_postlude_valid_checked",
                        "Definition extracted_observable_postlude",
                        "opaque_generic_outside_guard : Outcome",
                        "Definition selected_macro",
                        "extracted_action_execution_agreement",
                        "Theorem extracted_guarded_refinement",
                    ),
                    dependency_kernel_artifact=_GENERIC_KERNEL,
                ),
                TheoremVariant(
                    theorem_source=_GENERIC_SOURCE,
                    theorem_name=_GENERIC_THEOREM,
                    generated_markers=(
                        "Definition selected_source_observation",
                        "Definition source_normalization_profile",
                        "Definition canonical_postlude_profile",
                        "Definition extracted_checked_clight_pair",
                        "Definition extracted_clight_relational_witness",
                        "Definition extracted_generated_postlude_receipt",
                        "generated_store_subscr_postlude_valid",
                        "Theorem extracted_generated_postlude_valid_checked",
                        "Definition extracted_observable_postlude",
                        "opaque_generic_outside_guard : Outcome",
                        "Definition selected_macro",
                        "extracted_action_execution_agreement",
                        "Theorem extracted_guarded_refinement",
                    ),
                    dependency_kernel_artifact=_GENERIC_KERNEL,
                ),
                TheoremVariant(
                    theorem_source=_GENERIC_SOURCE,
                    theorem_name=_GENERIC_THEOREM,
                    generated_markers=(
                        "Definition fast_cell_reader",
                        "Definition generic_cell_reader",
                        "Definition index_projection_kind",
                        "Definition cell_projection_kind",
                        "Definition ownership_projection_kind",
                        "Definition source_normalization_profile",
                        "Definition canonical_postlude_profile",
                        "Definition extracted_checked_clight_pair",
                        "Definition extracted_clight_relational_witness",
                        "Definition extracted_generated_postlude_receipt",
                        "generated_success_only_retained_binary_postlude_valid",
                        "generated_success_only_retained_binary_postlude",
                        "Theorem extracted_generated_postlude_valid_checked",
                        "Theorem extracted_observable_postlude_stack_shape",
                        "opaque_generic_outside_guard : Outcome",
                        "Definition selected_macro",
                        "extracted_action_execution_agreement",
                        "Theorem extracted_guarded_refinement",
                    ),
                    dependency_kernel_artifact=_GENERIC_KERNEL,
                ),
            ),
        )
    if template_id == "subscript.python-getitem-frame.v1":
        return TemplateSoundness(
            schema_version=TEMPLATE_SOUNDNESS_SCHEMA_VERSION,
            template_id=template_id,
            claim_kind=claim_kind,
            soundness_kind=SoundnessKind.STRUCTURAL_PARAMETERIZED,
            theorem_source=_GENERIC_SOURCE,
            theorem_name=_GENERIC_THEOREM,
            certificate_kind="ProofObligations+GenericPathIR",
            generated_markers=(
                "Definition extracted_state (input : InstalledInput)",
                "Definition extracted_semantics : CPythonSpecialization.Semantics",
                "Theorem extracted_guard_sufficient",
            ),
            dependency_kernel_artifact=_GENERIC_KERNEL,
            theorem_variants=(
                TheoremVariant(
                    theorem_source=(
                        "sequential/cpython_subscr/SubscriptGetitem.v"
                    ),
                    theorem_name=(
                        "CPythonSubscriptGetitem."
                        "dispatch_getitem_matches_generic"
                    ),
                    generated_markers=(
                        "apply dispatch_getitem_matches_generic",
                        "apply source_runtime_cache_sound",
                    ),
                    dependency_kernel_artifact=(
                        "sequential/cpython_subscr/SubscriptGetitem.vo"
                    ),
                ),
                TheoremVariant(
                    theorem_source=_GENERIC_SOURCE,
                    theorem_name=_GENERIC_THEOREM,
                    generated_markers=(
                        "Definition generic_path_binding_sha256",
                        "unfold contextual_refinement, extracted_generic",
                    ),
                    dependency_kernel_artifact=_GENERIC_KERNEL,
                ),
            ),
        )
    if template_id == "load-super-attr.compiler-certified-context.v1":
        return TemplateSoundness(
            schema_version=TEMPLATE_SOUNDNESS_SCHEMA_VERSION,
            template_id=template_id,
            claim_kind=claim_kind,
            soundness_kind=SoundnessKind.STRUCTURAL_PARAMETERIZED,
            theorem_source=_GENERIC_SOURCE,
            theorem_name=_GENERIC_THEOREM,
            certificate_kind="ProofObligations+GenericPathIR",
            generated_markers=(
                "Definition extracted_kind : SuperAttrKind",
                "dispatch extracted_kind (extracted_state input)",
            ),
            dependency_kernel_artifact=_GENERIC_KERNEL,
            theorem_variants=(
                TheoremVariant(
                    theorem_source=(
                        "sequential/cpython_load_super_attr/LoadSuperAttr.v"
                    ),
                    theorem_name=(
                        "CPythonLoadSuperAttr.dispatch_matches_generic"
                    ),
                    generated_markers=(
                        "apply dispatch_matches_generic",
                        "apply source_installation_sound",
                    ),
                    dependency_kernel_artifact=(
                        "sequential/cpython_load_super_attr/LoadSuperAttr.vo"
                    ),
                ),
                TheoremVariant(
                    theorem_source=_GENERIC_SOURCE,
                    theorem_name=_GENERIC_THEOREM,
                    generated_markers=(
                        "Definition generic_path_binding_sha256",
                        "unfold extracted_dispatch, CPythonLoadSuperAttr.dispatch",
                    ),
                    dependency_kernel_artifact=_GENERIC_KERNEL,
                ),
            ),
        )
    if template_id == "iterator.get-iter-ordered-marker.v1":
        return TemplateSoundness(
            schema_version=TEMPLATE_SOUNDNESS_SCHEMA_VERSION,
            template_id=template_id,
            claim_kind=claim_kind,
            soundness_kind=SoundnessKind.STRUCTURAL_PARAMETERIZED,
            theorem_source=_GENERIC_SOURCE,
            theorem_name=_GENERIC_THEOREM,
            certificate_kind="ProofObligations+GenericPathIR",
            generated_markers=(
                "Definition extracted_proof_obligations",
                "extracted_conditional_contextual_refinement",
            ),
            dependency_kernel_artifact=_GENERIC_KERNEL,
            theorem_variants=(
                TheoremVariant(
                    theorem_source="sequential/cpython_get_iter/GetIter.v",
                    theorem_name=(
                        "CPythonGetIter.dispatch_get_iter_matches_generic"
                    ),
                    generated_markers=(
                        "Definition extracted_kind : GetIterKind",
                        "dispatch_get_iter extracted_kind "
                        "(extracted_state input)",
                        "apply dispatch_get_iter_matches_generic",
                        "apply source_installation_sound",
                    ),
                    dependency_kernel_artifact=(
                        "sequential/cpython_get_iter/GetIter.vo"
                    ),
                ),
                TheoremVariant(
                    theorem_source=_GENERIC_SOURCE,
                    theorem_name=_GENERIC_THEOREM,
                    generated_markers=(
                        "Definition extracted_kind : GetIterKind",
                        "dispatch_get_iter extracted_kind "
                        "(extracted_state input)",
                        "Definition generic_path_binding_sha256",
                        "unfold extracted_dispatch, dispatch_get_iter, "
                        "extracted_generic",
                    ),
                    dependency_kernel_artifact=_GENERIC_KERNEL,
                ),
                TheoremVariant(
                    theorem_source=(
                        "tools/cpython_specialize/compcert/"
                        "CompCertIdenticalActionObservation.v"
                    ),
                    theorem_name=(
                        "statement_execution_agreement_transitive"
                    ),
                    generated_markers=(
                        "Definition compcert_evidence_id",
                        "Definition extracted_distinct_source_bodies",
                        "extracted_guard_selected_iterator_"
                        "execution_agreement",
                        "Clight.function_entry2 iterator_clight_ge",
                    ),
                    dependency_kernel_artifact=(
                        "tools/cpython_specialize/compcert/"
                        "CompCertIdenticalActionObservation.vo"
                    ),
                ),
            ),
        )
    if template_id == "load-global.ordered-cache-lookup.v1":
        return TemplateSoundness(
            schema_version=TEMPLATE_SOUNDNESS_SCHEMA_VERSION,
            template_id=template_id,
            claim_kind=claim_kind,
            soundness_kind=SoundnessKind.STRUCTURAL_PARAMETERIZED,
            theorem_source=_GENERIC_SOURCE,
            theorem_name=_GENERIC_THEOREM,
            certificate_kind="ProofObligations+GenericPathIR",
            generated_markers=(
                "Definition extracted_dispatch",
                "Theorem extracted_conditional_contextual_refinement",
            ),
            dependency_kernel_artifact=_GENERIC_KERNEL,
            theorem_variants=(
                TheoremVariant(
                    theorem_source="sequential/cpython_load_global/LoadGlobal.v",
                    theorem_name=(
                        "CPythonLoadGlobal.dispatch_load_global_matches_generic"
                    ),
                    generated_markers=(
                        "apply dispatch_load_global_matches_generic",
                        "apply source_installation_sound",
                    ),
                    dependency_kernel_artifact=(
                        "sequential/cpython_load_global/LoadGlobal.vo"
                    ),
                ),
                TheoremVariant(
                    theorem_source=_GENERIC_SOURCE,
                    theorem_name=_GENERIC_THEOREM,
                    generated_markers=(
                        "Definition generic_path_binding_sha256",
                        "unfold extracted_dispatch, dispatch_load_global, "
                        "extracted_generic",
                    ),
                    dependency_kernel_artifact=_GENERIC_KERNEL,
                ),
                TheoremVariant(
                    theorem_source=_GENERIC_SOURCE,
                    theorem_name=_GENERIC_THEOREM,
                    generated_markers=(
                        "Definition selected_source_profile",
                        "Definition selected_namespace",
                        "Definition source_normalization_profile",
                        "Definition extracted_checked_clight_pair",
                        "Definition extracted_clight_relational_witness",
                        "Definition extracted_observable_postlude",
                        "Definition retained_context_frontiers",
                        "opaque_generic_outside_guard : Outcome",
                        "Definition selected_macro",
                        "Theorem "
                        "extracted_selected_action_execution_agreement",
                        "Theorem extracted_guarded_refinement",
                        "Theorem "
                        "extracted_conditional_contextual_refinement",
                    ),
                    dependency_kernel_artifact=_GENERIC_KERNEL,
                ),
            ),
        )
    if template_id == "mutation.store-subscr-direct.v1":
        return TemplateSoundness(
            schema_version=TEMPLATE_SOUNDNESS_SCHEMA_VERSION,
            template_id=template_id,
            claim_kind=claim_kind,
            soundness_kind=SoundnessKind.STRUCTURAL_PARAMETERIZED,
            theorem_source=_GENERIC_SOURCE,
            theorem_name=_GENERIC_THEOREM,
            certificate_kind="ProofObligations+GenericPathIR",
            generated_markers=(
                "Definition extracted_proof_obligations",
                "extracted_conditional_contextual_refinement",
            ),
            dependency_kernel_artifact=_GENERIC_KERNEL,
            theorem_variants=(
                TheoremVariant(
                    theorem_source=(
                        "sequential/cpython_store_subscr/StoreSubscr.v"
                    ),
                    theorem_name=(
                        "CPythonStoreSubscr.dispatch_store_subscr_matches_generic"
                    ),
                    generated_markers=(
                        "apply dispatch_store_subscr_matches_generic",
                        "apply source_installation_sound",
                    ),
                    dependency_kernel_artifact=(
                        "sequential/cpython_store_subscr/StoreSubscr.vo"
                    ),
                ),
                TheoremVariant(
                    theorem_source=_GENERIC_SOURCE,
                    theorem_name=_GENERIC_THEOREM,
                    generated_markers=(
                        "Definition generic_path_binding_sha256",
                        "unfold extracted_dispatch, dispatch_store_subscr, "
                        "extracted_generic",
                    ),
                    dependency_kernel_artifact=_GENERIC_KERNEL,
                ),
                TheoremVariant(
                    theorem_source=_GENERIC_SOURCE,
                    theorem_name=_GENERIC_THEOREM,
                    generated_markers=(
                        "Definition extracted_checked_clight_pair",
                        "GeneratedStoreSubscrPostludeReceipt",
                        "CPythonSpecialization."
                        "conditional_contextual_refinement",
                    ),
                    dependency_kernel_artifact=_GENERIC_KERNEL,
                ),
            ),
        )
    if template_id == "membership.exact-container-direct.v1":
        return TemplateSoundness(
            schema_version=TEMPLATE_SOUNDNESS_SCHEMA_VERSION,
            template_id=template_id,
            claim_kind=claim_kind,
            soundness_kind=SoundnessKind.STRUCTURAL_PARAMETERIZED,
            theorem_source=_GENERIC_SOURCE,
            theorem_name=_GENERIC_THEOREM,
            certificate_kind="ProofObligations+GenericPathIR",
            generated_markers=(
                "Definition extracted_proof_obligations",
                "extracted_conditional_contextual_refinement",
            ),
            dependency_kernel_artifact=_GENERIC_KERNEL,
            theorem_variants=(
                TheoremVariant(
                    theorem_source="sequential/cpython_contains_op/ContainsOp.v",
                    theorem_name=(
                        "CPythonContainsOp.dispatch_contains_matches_generic"
                    ),
                    generated_markers=(
                        "apply dispatch_contains_matches_generic",
                    ),
                    dependency_kernel_artifact=(
                        "sequential/cpython_contains_op/ContainsOp.vo"
                    ),
                ),
                TheoremVariant(
                    theorem_source=_GENERIC_SOURCE,
                    theorem_name=_GENERIC_THEOREM,
                    generated_markers=(
                        "Definition generic_path_binding_sha256",
                        "unfold extracted_dispatch, dispatch_contains, "
                        "extracted_generic",
                    ),
                    dependency_kernel_artifact=_GENERIC_KERNEL,
                ),
                TheoremVariant(
                    theorem_source=_GENERIC_SOURCE,
                    theorem_name=_GENERIC_THEOREM,
                    generated_markers=(
                        "Definition extracted_checked_clight_pair",
                        "generated_retained_membership_postlude",
                        "CPythonSpecialization."
                        "conditional_contextual_refinement",
                    ),
                    dependency_kernel_artifact=_GENERIC_KERNEL,
                ),
                TheoremVariant(
                    theorem_source=_GENERIC_SOURCE,
                    theorem_name=_GENERIC_THEOREM,
                    generated_markers=(
                        "Definition extracted_checked_clight_pair",
                        "generated_consuming_membership_postlude",
                        "CPythonSpecialization."
                        "conditional_contextual_refinement",
                    ),
                    dependency_kernel_artifact=_GENERIC_KERNEL,
                ),
            ),
        )
    if template_id == "iterator.for-iter-tagged-dispatch.v1":
        return TemplateSoundness(
            schema_version=TEMPLATE_SOUNDNESS_SCHEMA_VERSION,
            template_id=template_id,
            claim_kind=claim_kind,
            soundness_kind=SoundnessKind.STRUCTURAL_PARAMETERIZED,
            theorem_source=_GENERIC_SOURCE,
            theorem_name=_GENERIC_THEOREM,
            certificate_kind="ProofObligations+GenericPathIR",
            generated_markers=(
                "Definition extracted_proof_obligations",
                "extracted_conditional_contextual_refinement",
            ),
            dependency_kernel_artifact=_GENERIC_KERNEL,
            theorem_variants=(
                TheoremVariant(
                    theorem_source="sequential/cpython_for_iter/ForIter.v",
                    theorem_name=(
                        "CPythonForIter.dispatch_for_iter_matches_generic"
                    ),
                    generated_markers=(
                        "apply dispatch_for_iter_matches_generic",
                        "apply source_installation_sound",
                    ),
                    dependency_kernel_artifact=(
                        "sequential/cpython_for_iter/ForIter.vo"
                    ),
                ),
                TheoremVariant(
                    theorem_source=_GENERIC_SOURCE,
                    theorem_name=_GENERIC_THEOREM,
                    generated_markers=(
                        "Definition generic_path_binding_sha256",
                        "unfold extracted_dispatch, dispatch_for_iter, "
                        "extracted_generic",
                    ),
                    dependency_kernel_artifact=_GENERIC_KERNEL,
                ),
                TheoremVariant(
                    theorem_source=(
                        "tools/cpython_specialize/compcert/"
                        "CompCertIdenticalActionObservation.v"
                    ),
                    theorem_name=(
                        "statement_execution_agreement_transitive"
                    ),
                    generated_markers=(
                        "Definition compcert_evidence_id",
                        "Definition extracted_distinct_source_bodies",
                        "extracted_guard_selected_iterator_"
                        "execution_agreement",
                        "Clight.function_entry2 iterator_clight_ge",
                    ),
                    dependency_kernel_artifact=(
                        "tools/cpython_specialize/compcert/"
                        "CompCertIdenticalActionObservation.vo"
                    ),
                ),
            ),
        )
    if template_id == "send.ordered-dispatch.v1":
        return TemplateSoundness(
            schema_version=TEMPLATE_SOUNDNESS_SCHEMA_VERSION,
            template_id=template_id,
            claim_kind=claim_kind,
            soundness_kind=SoundnessKind.STRUCTURAL_PARAMETERIZED,
            theorem_source=_GENERIC_SOURCE,
            theorem_name=_GENERIC_THEOREM,
            certificate_kind="ProofObligations+GenericPathIR",
            generated_markers=(
                "Definition extracted_proof_obligations",
                "Theorem extracted_conditional_contextual_refinement",
            ),
            dependency_kernel_artifact=_GENERIC_KERNEL,
            theorem_variants=(
                TheoremVariant(
                    theorem_source="sequential/cpython_send/Send.v",
                    theorem_name="CPythonSend.dispatch_send_matches_generic",
                    generated_markers=(
                        "apply dispatch_send_matches_generic",
                        "apply source_installation_sound",
                    ),
                    dependency_kernel_artifact="sequential/cpython_send/Send.vo",
                ),
                TheoremVariant(
                    theorem_source=_GENERIC_SOURCE,
                    theorem_name=_GENERIC_THEOREM,
                    generated_markers=(
                        "Definition generic_path_binding_sha256",
                        "unfold extracted_dispatch, dispatch_send, "
                        "extracted_generic",
                    ),
                    dependency_kernel_artifact=_GENERIC_KERNEL,
                ),
                TheoremVariant(
                    theorem_source=(
                        "tools/cpython_specialize/compcert/"
                        "CompCertIdenticalActionObservation.v"
                    ),
                    theorem_name="guarded_recursion_entry_normalization",
                    generated_markers=(
                        "Definition compcert_evidence_id",
                        "Definition extracted_distinct_source_bodies",
                        "Definition extracted_guarded_recursion_normalization",
                        "extracted_guard_selected_frame_transfer_"
                        "execution_agreement",
                        "Clight.function_entry2 frame_transfer_clight_ge",
                        "apply (CPythonEffectBridges."
                        "assemble_selected_stage_obligations",
                    ),
                    dependency_kernel_artifact=(
                        "tools/cpython_specialize/compcert/"
                        "CompCertIdenticalActionObservation.vo"
                    ),
                ),
            ),
        )
    if template_id == "binary.unicode-add-exact.v1":
        return TemplateSoundness(
            schema_version=TEMPLATE_SOUNDNESS_SCHEMA_VERSION,
            template_id=template_id,
            claim_kind=claim_kind,
            soundness_kind=SoundnessKind.STRUCTURAL_PARAMETERIZED,
            theorem_source=_GENERIC_SOURCE,
            theorem_name=_GENERIC_THEOREM,
            certificate_kind="ProofObligations+GenericPathIR",
            generated_markers=(
                "Theorem extracted_conditional_contextual_refinement",
            ),
            dependency_kernel_artifact=_GENERIC_KERNEL,
            theorem_variants=(
                TheoremVariant(
                    theorem_source=(
                        "sequential/cpython_unicode_add/UnicodeAdd.v"
                    ),
                    theorem_name=(
                        "CPythonUnicodeAdd."
                        "dispatch_unicode_add_matches_generic"
                    ),
                    generated_markers=(
                        "apply dispatch_unicode_add_matches_generic",
                        "exact (installed_precondition extracted_kind input)",
                    ),
                    dependency_kernel_artifact=(
                        "sequential/cpython_unicode_add/UnicodeAdd.vo"
                    ),
                ),
                TheoremVariant(
                    theorem_source=_GENERIC_SOURCE,
                    theorem_name=_GENERIC_THEOREM,
                    generated_markers=(
                        "Definition generic_path_binding_sha256",
                        "unfold extracted_dispatch, dispatch_unicode_add, "
                        "extracted_generic",
                    ),
                    dependency_kernel_artifact=_GENERIC_KERNEL,
                ),
                TheoremVariant(
                    theorem_source=_GENERIC_SOURCE,
                    theorem_name=_GENERIC_THEOREM,
                    generated_markers=(
                        "Definition extracted_checked_clight_pair",
                        "Definition extracted_clight_function_identity",
                        "Definition compcert_common_proof_sha256",
                        "Definition source_normalization_profile",
                        "Definition canonical_postlude_profile",
                        "Definition generated_postlude_semantic_sha256",
                        "Definition generated_postlude_source_witness_sha256",
                        "Definition guarded_route_profile",
                        "Definition installed_selector_cases",
                        "Definition exact_unicode_clight_ge",
                        "Definition extracted_fast_wrapper_globalenv_binding",
                        "Definition extracted_generic_wrapper_globalenv_binding",
                        "Definition COutcome : Type := CObservation -> Prop",
                        "Definition extracted_generated_postlude_receipt",
                        "generated_retained_binary_postlude_valid",
                        "Theorem extracted_generated_postlude_valid_checked",
                        "Definition MacroObservation : Type :=",
                        "Definition extracted_observable_postlude",
                        "generated_retained_binary_postlude",
                        "generated_retained_binary_postlude_stack_shape",
                        "Theorem extracted_observable_postlude_stack_shape",
                        "opaque_generic_outside_guard : Outcome",
                        "Definition selected_macro",
                        "identical_action_observation_bind_congruence",
                        "Theorem extracted_guard_selected_generic_route",
                        "Theorem extracted_conditional_contextual_refinement",
                    ),
                    dependency_kernel_artifact=_GENERIC_KERNEL,
                ),
                TheoremVariant(
                    theorem_source=_GENERIC_SOURCE,
                    theorem_name=_GENERIC_THEOREM,
                    generated_markers=(
                        "Definition extracted_checked_clight_pair",
                        "Definition extracted_clight_function_identity",
                        "Definition compcert_common_proof_sha256",
                        "Definition source_normalization_profile",
                        "Definition canonical_postlude_profile",
                        "Definition generated_postlude_semantic_sha256",
                        "Definition generated_postlude_source_witness_sha256",
                        "Definition guarded_route_profile",
                        "Definition installed_selector_cases",
                        "Definition exact_unicode_clight_ge",
                        "Definition extracted_fast_wrapper_globalenv_binding",
                        "Definition extracted_generic_wrapper_globalenv_binding",
                        "Definition COutcome : Type := CObservation -> Prop",
                        "Definition extracted_generated_postlude_receipt",
                        "generated_consuming_binary_postlude_valid",
                        "Theorem extracted_generated_postlude_valid_checked",
                        "Definition MacroObservation : Type :=",
                        "Definition extracted_observable_postlude",
                        "generated_consuming_binary_postlude",
                        "generated_consuming_binary_postlude_stack_shape",
                        "Theorem extracted_observable_postlude_stack_shape",
                        "opaque_generic_outside_guard : Outcome",
                        "Definition selected_macro",
                        "identical_action_observation_bind_congruence",
                        "Theorem extracted_guard_selected_generic_route",
                        "Theorem extracted_conditional_contextual_refinement",
                    ),
                    dependency_kernel_artifact=_GENERIC_KERNEL,
                ),
                TheoremVariant(
                    theorem_source=(
                        "tools/cpython_specialize/compcert/"
                        "CompCertUnicodeInplaceObservation.v"
                    ),
                    theorem_name=(
                        "boolean_temp_early_return_execution_agreement"
                    ),
                    generated_markers=(
                        "Module BinaryOpInplaceAddUnicodeExtracted",
                        "Definition observable_semantic_sha256",
                        "Definition resource_observation_policy",
                        "Definition error_observation_policy",
                        "Definition resource_outcome_scope",
                        "Definition temporary_environment_observation_policy",
                        "Definition copy_cell_observation_policy",
                        "Definition copy_four_observation_policy",
                        "Definition copy_four_pointer_profile",
                        "Definition copy_four_object_observation_policy",
                        "Definition copy_four_object_profile",
                        "Definition unicode_data_layout_semantic_sha256",
                        "Definition unicode_source_data_layout_semantic_sha256",
                        "Definition unicode_host_abi_receipt_id",
                        "Definition unicode_host_abi_profile",
                        "Definition copy_loop_observation_policy",
                        "Definition copy_loop_profile",
                        "Definition copy_same_kind_observation_policy",
                        "Definition copy_same_kind_profile",
                        "Definition compiled_projection_profile",
                        "Definition length_projection_semantic_sha256",
                        "Definition segment_projection_semantic_sha256",
                        "Definition copy_kernel_semantic_sha256",
                        "Definition discharged_source_frontier",
                        "Definition extracted_fast_clight_function",
                        "Definition extracted_generic_clight_function",
                        "Definition extracted_canonical_clight_function",
                        "Definition extracted_clight_bodies_distinct",
                        "Definition extracted_fast_canonical_relational_witness",
                        "Definition extracted_generic_canonical_identity",
                        "Definition extracted_fast_layout_clight_function",
                        "Definition extracted_generic_layout_clight_function",
                        "Definition extracted_layout_clight_relational_witness",
                        "Definition extracted_copy_kernel_clight_relational_witness",
                        "Definition extracted_copy_cell_clight_relational_witness",
                        "Definition extracted_copy_cell_clight_execution_witness",
                        "Definition extracted_copy_four_clight_relational_witness",
                        "Definition extracted_copy_four_clight_execution_witness",
                        "Definition extracted_copy_four_object_clight_relational_witness",
                        "Definition extracted_copy_four_object_execution_precondition",
                        "Definition extracted_copy_four_object_clight_execution_witness",
                        "Definition extracted_copy_loop_object_clight_relational_witness",
                        "Definition extracted_copy_loop_object_execution_precondition",
                        "Definition extracted_copy_loop_object_clight_execution_witness",
                        "Definition extracted_copy_same_kind_object_clight_relational_witness",
                        "Definition extracted_copy_same_kind_object_execution_precondition",
                        "Definition extracted_copy_same_kind_object_clight_execution_witness",
                        "Definition extracted_resize_allocator_classifier_clight_function",
                        "Definition extracted_resize_allocator_classifier_body_witness",
                        "Definition extracted_resize_allocator_callback_globalenv_binding",
                        "Definition extracted_resize_allocator_classifier_globalenv_binding",
                        "Definition extracted_resize_allocator_memory_error_execution_witness",
                        "Definition extracted_resize_allocator_success_execution_witness",
                        "Definition extracted_memcpy_globalenv_binding",
                        "Definition extracted_unicode_abi_sizes_witness",
                        "Definition extracted_unicode_abi_offsets_witness",
                        "Definition extracted_unicode_state_bit_layout_witness",
                        "Definition extracted_clight_unicode_abi_adequacy_witness",
                        "Definition resize_allocator_semantic_sha256",
                        "Definition resize_allocator_resource_outcome_status",
                        "Definition resize_allocator_raw_observation_status",
                        "Definition resize_allocator_relational_external_call_policy",
                        "Definition resize_allocator_relational_external_call_scope",
                        "Definition resize_allocator_raw_realloc_wrapper",
                        "Definition resize_allocator_raw_callback",
                        "Definition resize_allocator_platform_realloc_leaf",
                        "Theorem configured_host_unicode_abi_receipt_valid",
                        "Theorem extracted_unicode_abi_adequacy_valid",
                        "observed_layout_trace : Events.trace",
                        "observed_copy_trace : Events.trace",
                        "observed_copy_cell_trace : Events.trace",
                        "observed_copy_four_trace : Events.trace",
                        "observed_copy_four_object_trace : Events.trace",
                        "observed_copy_loop_trace : Events.trace",
                        "observed_copy_same_kind_trace : Events.trace",
                        "Definition ResourceOutcome : Type :=",
                        "Definition resource_outcome_code",
                        "Lemma resource_outcome_code_is_boolean",
                        "Definition resource_temps",
                        "Definition allocator_classifier_execution",
                        "(resize_allocator_callback_values s) "
                        "(initial_memory s)\n"
                        "          classifier_trace callback_result "
                        "classifier_final_memory /\\\n"
                        "        ClightBigstep.exec_stmt",
                        "Theorem allocator_classifier_execution_from_memory_error_callback",
                        "Theorem allocator_classifier_execution_from_success_callback",
                        "Memory.Mem.valid_pointer classifier_final_memory",
                        "exists resource_outcome action_final_temps "
                        "layout_final_temps\n"
                        "          copy_final_temps\n"
                        "          copy_cell_final_temps "
                        "copy_four_final_temps\n"
                        "          copy_four_object_final_temps "
                        "copy_loop_final_temps\n"
                        "          copy_same_kind_final_temps,\n"
                        "          allocator_classifier_execution s "
                        "resource_outcome /\\\n"
                        "          ClightBigstep.exec_stmt",
                        "Definition exact_unicode_inplace_clight_ge",
                        "Definition extracted_fast_wrapper_globalenv_binding",
                        "Definition extracted_generic_wrapper_globalenv_binding",
                        "opaque_generic_outside_guard : Outcome",
                        "append_strategy_bound :",
                        "append_strategy_boolean :",
                        "Theorem extracted_guard_selected_generic_route",
                        "Theorem extracted_copy_cell_execution_is_concrete",
                        "Theorem extracted_copy_four_execution_is_concrete",
                        "copy_four_object_execution_ready :",
                        "Theorem extracted_copy_four_object_execution_is_concrete",
                        "copy_loop_execution_ready :",
                        "Theorem extracted_copy_loop_object_execution_is_concrete",
                        "copy_same_kind_execution_ready :",
                        "Theorem extracted_copy_same_kind_object_execution_is_concrete",
                        "Theorem extracted_guarded_refinement",
                        "Theorem extracted_conditional_contextual_refinement",
                    ),
                    dependency_kernel_artifact=(
                        "tools/cpython_specialize/compcert/"
                        "CompCertUnicodeInplaceObservation.vo"
                    ),
                ),
            ),
        )
    if template_id in {
        "control-flow.backward-transfer.v1",
        "control-flow.resume-maintenance.v1",
    }:
        return TemplateSoundness(
            schema_version=TEMPLATE_SOUNDNESS_SCHEMA_VERSION,
            template_id=template_id,
            claim_kind=claim_kind,
            soundness_kind=SoundnessKind.STRUCTURAL_PARAMETERIZED,
            theorem_source=_GENERIC_SOURCE,
            theorem_name=_GENERIC_THEOREM,
            certificate_kind="ProofObligations+GenericPathIR",
            generated_markers=(
                "CPythonSpecialization.ProofObligations",
            ),
            dependency_kernel_artifact=_GENERIC_KERNEL,
            theorem_variants=(
                TheoremVariant(
                    theorem_source=(
                        "sequential/cpython_control_flow/ControlFlow.v"
                    ),
                    theorem_name=(
                        "CPythonControlFlow.dispatch_control_matches_generic"
                    ),
                    generated_markers=(
                        "dispatch_control ",
                        "(extracted_jit input) (extracted_state input)",
                        "apply dispatch_control_matches_generic",
                        "apply source_installation_sound",
                    ),
                    dependency_kernel_artifact=(
                        "sequential/cpython_control_flow/ControlFlow.vo"
                    ),
                ),
                TheoremVariant(
                    theorem_source=_GENERIC_SOURCE,
                    theorem_name=_GENERIC_THEOREM,
                    generated_markers=(
                        "dispatch_control ",
                        "(extracted_jit input) (extracted_state input)",
                        "Definition generic_path_binding_sha256",
                        "unfold extracted_dispatch, dispatch_control, "
                        "extracted_generic",
                    ),
                    dependency_kernel_artifact=_GENERIC_KERNEL,
                ),
                TheoremVariant(
                    theorem_source=(
                        "tools/cpython_specialize/compcert/"
                        "CompCertIdenticalActionObservation.v"
                    ),
                    theorem_name=(
                        "checked_identical_action_pair_observation_agreement"
                    ),
                    generated_markers=(
                        "Definition generic_path_binding_sha256",
                        "Definition extracted_checked_clight_pair",
                        "Definition extracted_clight_relational_witness :=",
                        "Definition extracted_action_globalenv",
                        "fn_body (ciap_fast_function",
                        "fn_body (ciap_generic_function",
                        "observed_trace : Events.trace",
                        "observed_memory : Memory.Mem.mem",
                        "opaque_generic_outside_guard : Outcome",
                        "exact (extracted_clight_relational_witness",
                        "CPythonSpecialization.conditional_contextual_refinement",
                    ),
                    dependency_kernel_artifact=(
                        "tools/cpython_specialize/compcert/"
                        "CompCertIdenticalActionObservation.vo"
                    ),
                ),
            ),
        )
    if template_id == "call.non-python-general-vectorcall.v1":
        return TemplateSoundness(
            schema_version=TEMPLATE_SOUNDNESS_SCHEMA_VERSION,
            template_id=template_id,
            claim_kind=claim_kind,
            soundness_kind=SoundnessKind.STRUCTURAL_PARAMETERIZED,
            theorem_source=_GENERIC_SOURCE,
            theorem_name=_GENERIC_THEOREM,
            certificate_kind="ProofObligations+GenericPathIR",
            generated_markers=(
                "Definition extracted_semantics",
            ),
            dependency_kernel_artifact=_GENERIC_KERNEL,
            theorem_variants=(
                TheoremVariant(
                    "sequential/cpython_call/CallNonPyGeneral.v",
                    (
                        "CPythonCallNonPyGeneral."
                        "dispatch_call_non_py_general_matches_generic"
                    ),
                    ("apply dispatch_call_non_py_general_matches_generic",
                     "apply source_non_py_runtime_sound"),
                    "sequential/cpython_call/CallNonPyGeneral.vo",
                ),
                TheoremVariant(
                    _GENERIC_SOURCE,
                    _GENERIC_THEOREM,
                    ("Definition generic_path_binding_sha256",
                     "unfold extracted_dispatch, dispatch_call_non_py_general"),
                    _GENERIC_KERNEL,
                ),
                TheoremVariant(
                    (
                        "tools/cpython_specialize/compcert/"
                        "CompCertIdenticalActionObservation.v"
                    ),
                    "constant_false_branch_execution_agreement",
                    (
                        "ClightBigstep.exec_stmt",
                        (
                            "extracted_guard_selected_non_python_call_"
                            "projection"
                        ),
                        (
                            "CPythonSpecialization."
                            "conditional_contextual_refinement"
                        ),
                    ),
                    (
                        "tools/cpython_specialize/compcert/"
                        "CompCertIdenticalActionObservation.vo"
                    ),
                ),
            ),
        )
    if template_id == "call.exact-cfunction-fastcall.v1":
        return TemplateSoundness(
            schema_version=TEMPLATE_SOUNDNESS_SCHEMA_VERSION,
            template_id=template_id,
            claim_kind=claim_kind,
            soundness_kind=SoundnessKind.STRUCTURAL_PARAMETERIZED,
            theorem_source=_GENERIC_SOURCE,
            theorem_name=_GENERIC_THEOREM,
            certificate_kind="ProofObligations+GenericPathIR",
            generated_markers=("dispatch_builtin extracted_kind",),
            dependency_kernel_artifact=_GENERIC_KERNEL,
            theorem_variants=(
                TheoremVariant(
                    "sequential/cpython_call/CallBuiltinFast.v",
                    "CPythonCallBuiltinFast.dispatch_builtin_matches_generic",
                    ("apply dispatch_builtin_matches_generic",
                     "apply source_builtin_observable_boundary"),
                    "sequential/cpython_call/CallBuiltinFast.vo",
                ),
                TheoremVariant(
                    _GENERIC_SOURCE,
                    _GENERIC_THEOREM,
                    ("Definition generic_path_binding_sha256",
                     "unfold extracted_dispatch, dispatch_builtin, "
                     "extracted_generic"),
                    _GENERIC_KERNEL,
                ),
            ),
        )
    if template_id == "call.exact-method-descriptor.v1":
        return TemplateSoundness(
            schema_version=TEMPLATE_SOUNDNESS_SCHEMA_VERSION,
            template_id=template_id,
            claim_kind=claim_kind,
            soundness_kind=SoundnessKind.STRUCTURAL_PARAMETERIZED,
            theorem_source=_GENERIC_SOURCE,
            theorem_name=_GENERIC_THEOREM,
            certificate_kind="ProofObligations+GenericPathIR",
            generated_markers=("dispatch_method_descriptor extracted_kind",),
            dependency_kernel_artifact=_GENERIC_KERNEL,
            theorem_variants=(
                TheoremVariant(
                    "sequential/cpython_call/CallMethodDescriptor.v",
                    (
                        "CPythonCallMethodDescriptor."
                        "dispatch_method_descriptor_matches_generic"
                    ),
                    ("apply dispatch_method_descriptor_matches_generic",
                     "apply source_method_descriptor_observable_boundary"),
                    "sequential/cpython_call/CallMethodDescriptor.vo",
                ),
                TheoremVariant(
                    _GENERIC_SOURCE,
                    _GENERIC_THEOREM,
                    ("Definition generic_path_binding_sha256",
                     "unfold extracted_dispatch, dispatch_method_descriptor"),
                    _GENERIC_KERNEL,
                ),
            ),
        )
    if template_id == "call.exact-builtin-class-one-arg.v1":
        return TemplateSoundness(
            schema_version=TEMPLATE_SOUNDNESS_SCHEMA_VERSION,
            template_id=template_id,
            claim_kind=claim_kind,
            soundness_kind=SoundnessKind.STRUCTURAL_PARAMETERIZED,
            theorem_source=_GENERIC_SOURCE,
            theorem_name=_GENERIC_THEOREM,
            certificate_kind="ProofObligations+GenericPathIR",
            generated_markers=("Definition extracted_semantics",),
            dependency_kernel_artifact=_GENERIC_KERNEL,
            theorem_variants=(
                TheoremVariant(
                    "sequential/cpython_call/CallOneArg.v",
                    "CPythonCallOneArg.dispatch_one_arg_matches_generic",
                    ("apply dispatch_one_arg_matches_generic",
                     "apply source_one_arg_runtime_sound"),
                    "sequential/cpython_call/CallOneArg.vo",
                ),
                TheoremVariant(
                    _GENERIC_SOURCE,
                    _GENERIC_THEOREM,
                    ("Definition generic_path_binding_sha256",
                     "unfold extracted_dispatch, dispatch_one_arg, "
                     "extracted_generic"),
                    _GENERIC_KERNEL,
                ),
                TheoremVariant(
                    "sequential/cpython_call/CallOneArg.v",
                    (
                        "CPythonCallOneArg."
                        "one_arg_refinement_with_clight_receipt"
                    ),
                    (
                        "Definition compcert_one_arg_evidence_id",
                        "Definition extracted_one_arg_source_statement",
                        "Theorem extracted_source_checked_refinement",
                        "eapply one_arg_refinement_with_clight_receipt",
                        "destruct (extracted_source_checked_refinement",
                        "apply source_one_arg_observable_boundary_sound",
                    ),
                    "sequential/cpython_call/CallOneArg.vo",
                ),
            ),
        )
    if template_id == "call.fixed-purpose-native-one-arg.v1":
        return TemplateSoundness(
            schema_version=TEMPLATE_SOUNDNESS_SCHEMA_VERSION,
            template_id=template_id,
            claim_kind=claim_kind,
            soundness_kind=SoundnessKind.STRUCTURAL_PARAMETERIZED,
            theorem_source=_GENERIC_SOURCE,
            theorem_name=_GENERIC_THEOREM,
            certificate_kind="ProofObligations+GenericPathIR",
            generated_markers=("Definition extracted_dispatch",),
            dependency_kernel_artifact=_GENERIC_KERNEL,
            theorem_variants=(
                TheoremVariant(
                    "sequential/cpython_call/CallFixedPurpose.v",
                    "CPythonCallFixedPurpose.dispatch_fixed_matches_generic",
                    ("apply dispatch_fixed_matches_generic",
                     "apply source_fixed_runtime_sound"),
                    "sequential/cpython_call/CallFixedPurpose.vo",
                ),
                TheoremVariant(
                    _GENERIC_SOURCE,
                    _GENERIC_THEOREM,
                    ("Definition generic_path_binding_sha256",
                     "unfold extracted_dispatch, dispatch_fixed, "
                     "extracted_generic"),
                    _GENERIC_KERNEL,
                ),
                TheoremVariant(
                    "sequential/cpython_call/CallFixedPurpose.v",
                    (
                        "CPythonCallFixedPurpose."
                        "fixed_len_refinement_with_clight_receipt"
                    ),
                    (
                        "dispatch_fixed_len (extracted_state input)",
                        "Definition extracted_len_source_statement",
                        "Theorem extracted_source_checked_refinement",
                        "eapply fixed_len_refinement_with_clight_receipt",
                        "destruct (extracted_source_checked_refinement",
                        "apply source_fixed_len_observable_boundary_sound",
                        "Definition extracted_len_source_agreement",
                    ),
                    "sequential/cpython_call/CallFixedPurpose.vo",
                ),
            ),
        )
    if template_id == "call.fixed-purpose-observable-completion.v1":
        return TemplateSoundness(
            schema_version=TEMPLATE_SOUNDNESS_SCHEMA_VERSION,
            template_id=template_id,
            claim_kind=claim_kind,
            soundness_kind=SoundnessKind.STRUCTURAL_PARAMETERIZED,
            theorem_source=_GENERIC_SOURCE,
            theorem_name=_GENERIC_THEOREM,
            certificate_kind="ProofObligations+GenericPathIR",
            generated_markers=("Definition extracted_semantics",),
            dependency_kernel_artifact=_GENERIC_KERNEL,
            theorem_variants=(
                TheoremVariant(
                    "sequential/cpython_call/CallPurpose.v",
                    "CPythonCallPurpose.dispatch_purpose_matches_generic",
                    ("apply dispatch_purpose_matches_generic",
                     "apply source_contract_explicit"),
                    "sequential/cpython_call/CallPurpose.vo",
                ),
                TheoremVariant(
                    _GENERIC_SOURCE,
                    _GENERIC_THEOREM,
                    ("Definition generic_path_binding_sha256",
                     "unfold extracted_dispatch, dispatch_purpose, "
                     "extracted_generic"),
                    _GENERIC_KERNEL,
                ),
                TheoremVariant(
                    (
                        "tools/cpython_specialize/compcert/"
                        "CompCertIdenticalActionObservation.v"
                    ),
                    "constant_false_branch_execution_agreement",
                    (
                        "ClightBigstep.exec_stmt",
                        (
                            "extracted_guard_selected_non_python_call_"
                            "projection"
                        ),
                        (
                            "CPythonSpecialization."
                            "conditional_contextual_refinement"
                        ),
                    ),
                    (
                        "tools/cpython_specialize/compcert/"
                        "CompCertIdenticalActionObservation.vo"
                    ),
                ),
            ),
        )
    if template_id == "call.cached-init-frame-entry.v1":
        return TemplateSoundness(
            schema_version=TEMPLATE_SOUNDNESS_SCHEMA_VERSION,
            template_id=template_id,
            claim_kind=claim_kind,
            soundness_kind=SoundnessKind.STRUCTURAL_PARAMETERIZED,
            theorem_source=_GENERIC_SOURCE,
            theorem_name=_GENERIC_THEOREM,
            certificate_kind="ProofObligations+GenericPathIR",
            generated_markers=("dispatch_alloc_init",),
            dependency_kernel_artifact=_GENERIC_KERNEL,
            theorem_variants=(
                TheoremVariant(
                    "sequential/cpython_call/CallAllocInit.v",
                    "CPythonCallAllocInit.dispatch_alloc_init_matches_generic",
                    ("apply dispatch_alloc_init",
                     "apply installed_init_cache_contract"),
                    "sequential/cpython_call/CallAllocInit.vo",
                ),
                TheoremVariant(
                    _GENERIC_SOURCE,
                    _GENERIC_THEOREM,
                    ("Definition generic_path_binding_sha256",
                     "unfold extracted_dispatch, dispatch_alloc_init"),
                    _GENERIC_KERNEL,
                ),
            ),
        )
    if template_id in {
        "call.keyword-python-frame-entry.v1",
        "call.keyword-non-python-vectorcall.v1",
    }:
        python_path = template_id == "call.keyword-python-frame-entry.v1"
        dispatch = (
            "dispatch_call_kw_py" if python_path else "dispatch_call_kw_non_py"
        )
        theorem = (
            "CPythonCallKw.dispatch_call_kw_py_matches_generic"
            if python_path
            else "CPythonCallKw.dispatch_call_kw_non_py_matches_generic"
        )
        contract = (
            "apply py_installed_cache_sound"
            if python_path
            else "apply non_py_installed_vectorcall_contract"
        )
        legacy_variants = (
            TheoremVariant(
                "sequential/cpython_call/CallKw.v",
                theorem,
                (f"apply {dispatch}_matches_generic", contract),
                "sequential/cpython_call/CallKw.vo",
            ),
        )
        if python_path:
            legacy_variants += (
                TheoremVariant(
                    "sequential/cpython_call/CallKw.v",
                    (
                        "CPythonCallKw."
                        "dispatch_call_kw_bound_method_guarded_matches_generic"
                    ),
                    (
                        "apply "
                        "dispatch_call_kw_bound_method_guarded_matches_generic",
                        "apply bound_py_installed_cache_sound",
                    ),
                    "sequential/cpython_call/CallKw.vo",
                ),
            )
        compcert_variants = (
            ()
            if python_path
            else (
                TheoremVariant(
                    (
                        "tools/cpython_specialize/compcert/"
                        "CompCertIdenticalActionObservation.v"
                    ),
                    "constant_false_branch_execution_agreement",
                    (
                        "ClightBigstep.exec_stmt",
                        (
                            "extracted_guard_selected_non_python_call_"
                            "projection"
                        ),
                        (
                            "CPythonSpecialization."
                            "conditional_contextual_refinement"
                        ),
                    ),
                    (
                        "tools/cpython_specialize/compcert/"
                        "CompCertIdenticalActionObservation.vo"
                    ),
                ),
            )
        )
        return TemplateSoundness(
            schema_version=TEMPLATE_SOUNDNESS_SCHEMA_VERSION,
            template_id=template_id,
            claim_kind=claim_kind,
            soundness_kind=SoundnessKind.STRUCTURAL_PARAMETERIZED,
            theorem_source=_GENERIC_SOURCE,
            theorem_name=_GENERIC_THEOREM,
            certificate_kind="ProofObligations+GenericPathIR",
            generated_markers=("Definition extracted_semantics",),
            dependency_kernel_artifact=_GENERIC_KERNEL,
            theorem_variants=legacy_variants + compcert_variants + (
                TheoremVariant(
                    _GENERIC_SOURCE,
                    _GENERIC_THEOREM,
                    ("Definition generic_path_binding_sha256",
                     "unfold extracted_dispatch,",
                     "extracted_generic"),
                    _GENERIC_KERNEL,
                ),
            ),
        )
    if template_id == "call.extended-non-python-direct.v1":
        return TemplateSoundness(
            schema_version=TEMPLATE_SOUNDNESS_SCHEMA_VERSION,
            template_id=template_id,
            claim_kind=claim_kind,
            soundness_kind=SoundnessKind.STRUCTURAL_PARAMETERIZED,
            theorem_source=_GENERIC_SOURCE,
            theorem_name=_GENERIC_THEOREM,
            certificate_kind="ProofObligations+GenericPathIR",
            generated_markers=("Definition extracted_semantics",),
            dependency_kernel_artifact=_GENERIC_KERNEL,
            theorem_variants=(
                TheoremVariant(
                    "sequential/cpython_call/CallEx.v",
                    "CPythonCallEx.dispatch_call_ex_non_py_matches_generic",
                    ("apply dispatch_call_ex_non_py_matches_generic",
                     "apply non_py_installed_external_contract"),
                    "sequential/cpython_call/CallEx.vo",
                ),
                TheoremVariant(
                    _GENERIC_SOURCE,
                    _GENERIC_THEOREM,
                    ("Definition generic_path_binding_sha256",
                     "unfold extracted_dispatch, dispatch_call_ex_non_py, "
                     "extracted_generic"),
                    _GENERIC_KERNEL,
                ),
                TheoremVariant(
                    (
                        "tools/cpython_specialize/compcert/"
                        "CompCertIdenticalActionObservation.v"
                    ),
                    "constant_false_branch_execution_agreement",
                    (
                        "ClightBigstep.exec_stmt",
                        (
                            "extracted_guard_selected_non_python_call_"
                            "projection"
                        ),
                        (
                            "CPythonSpecialization."
                            "conditional_contextual_refinement"
                        ),
                    ),
                    (
                        "tools/cpython_specialize/compcert/"
                        "CompCertIdenticalActionObservation.vo"
                    ),
                ),
            ),
        )
    if template_id == "binary.descriptor-table-dispatch.v1":
        return TemplateSoundness(
            schema_version=TEMPLATE_SOUNDNESS_SCHEMA_VERSION,
            template_id=template_id,
            claim_kind=claim_kind,
            soundness_kind=SoundnessKind.STRUCTURAL_PARAMETERIZED,
            theorem_source=_GENERIC_SOURCE,
            theorem_name=_GENERIC_THEOREM,
            certificate_kind="ProofObligations+GenericPathIR",
            generated_markers=(
                "Definition extracted_dispatch (input : Input) : "
                "outcome_relation",
                "all_descriptor_rows_projected_observation_agreement",
            ),
            dependency_kernel_artifact=_GENERIC_KERNEL,
            theorem_variants=(
                TheoremVariant(
                    theorem_source=(
                        "sequential/cpython_binary_extend/BinaryOpExtend.v"
                    ),
                    theorem_name=(
                        "CPythonBinaryOpExtend."
                        "relational_dispatch_matches_generic"
                    ),
                    generated_markers=(
                        "all_descriptor_rows_projected_observation_agreement",
                        "apply source_refinement",
                        "apply extracted_action_agreement",
                    ),
                    dependency_kernel_artifact=(
                        "sequential/cpython_binary_extend/BinaryOpExtend.vo"
                    ),
                ),
                TheoremVariant(
                    theorem_source=_GENERIC_SOURCE,
                    theorem_name=_GENERIC_THEOREM,
                    generated_markers=(
                        "Definition generic_path_binding_sha256",
                        "unfold extracted_dispatch, dispatch_extend, "
                        "extracted_generic",
                    ),
                    dependency_kernel_artifact=_GENERIC_KERNEL,
                ),
            ),
        )
    unpack_variants = {
        "sequence.unpack-exact-tuple.v1": (
            "sequential/cpython_unpack_tuple/UnpackSequenceTuple.v",
            "CPythonUnpackTuple.dispatch_unpack_tuple_matches_generic",
            "apply dispatch_unpack_tuple_matches_generic",
            "sequential/cpython_unpack_tuple/UnpackSequenceTuple.vo",
        ),
        "sequence.unpack-exact-list.v1": (
            "sequential/cpython_unpack_tuple/UnpackSequenceTuple.v",
            "CPythonUnpackTuple.dispatch_unpack_list_matches_generic",
            "apply dispatch_unpack_list_matches_generic",
            "sequential/cpython_unpack_tuple/UnpackSequenceTuple.vo",
        ),
        "sequence.unpack-exact-two-tuple.v1": (
            "sequential/cpython_unpack_tuple/UnpackSequenceTuple.v",
            "CPythonUnpackTuple.dispatch_unpack_two_tuple_matches_generic",
            "apply dispatch_unpack_two_tuple_matches_generic",
            "sequential/cpython_unpack_tuple/UnpackSequenceTuple.vo",
        ),
    }
    if template_id in unpack_variants:
        source, theorem, legacy_marker, kernel = unpack_variants[template_id]
        return TemplateSoundness(
            schema_version=TEMPLATE_SOUNDNESS_SCHEMA_VERSION,
            template_id=template_id,
            claim_kind=claim_kind,
            soundness_kind=SoundnessKind.STRUCTURAL_PARAMETERIZED,
            theorem_source=_GENERIC_SOURCE,
            theorem_name=_GENERIC_THEOREM,
            certificate_kind="ProofObligations+GenericPathIR",
            generated_markers=(
                "Definition extracted_generic",
                "Definition extracted_semantics",
                "Theorem extracted_conditional_contextual_refinement",
            ),
            dependency_kernel_artifact=_GENERIC_KERNEL,
            theorem_variants=(
                TheoremVariant(
                    theorem_source=source,
                    theorem_name=theorem,
                    generated_markers=(legacy_marker,),
                    dependency_kernel_artifact=kernel,
                ),
                TheoremVariant(
                    theorem_source=_GENERIC_SOURCE,
                    theorem_name=_GENERIC_THEOREM,
                    generated_markers=(
                        "Definition generic_path_binding_sha256",
                        "unfold contextual_refinement, extracted_generic",
                    ),
                    dependency_kernel_artifact=_GENERIC_KERNEL,
                ),
                TheoremVariant(
                    theorem_source=_GENERIC_SOURCE,
                    theorem_name=_GENERIC_THEOREM,
                    generated_markers=(
                        "Definition compcert_evidence_id",
                        "Definition output_order_projection_kind",
                        "selected_sequence_runtime_profile_holds",
                        "extracted_action_execution_agreement",
                        "Theorem extracted_conditional_contextual_refinement",
                    ),
                    dependency_kernel_artifact=_GENERIC_KERNEL,
                ),
            ),
        )
    if template_id == "truthiness.type-version-always-true.v1":
        return TemplateSoundness(
            schema_version=TEMPLATE_SOUNDNESS_SCHEMA_VERSION,
            template_id=template_id,
            claim_kind=claim_kind,
            soundness_kind=SoundnessKind.STRUCTURAL_PARAMETERIZED,
            theorem_source=_GENERIC_SOURCE,
            theorem_name=_GENERIC_THEOREM,
            certificate_kind="ProofObligations+GenericPathIR",
            generated_markers=(
                "Definition extracted_semantics : CPythonSpecialization.Semantics",
                "Theorem extracted_guard_sufficient",
            ),
            dependency_kernel_artifact=_GENERIC_KERNEL,
            theorem_variants=(
                TheoremVariant(
                    theorem_source="sequential/cpython_to_bool/ToBool.v",
                    theorem_name=(
                        "CPythonToBool.dispatch_always_true_matches_generic"
                    ),
                    generated_markers=(
                        "Definition extracted_cache (input : InstalledInput)",
                        "apply dispatch_always_true_matches_generic",
                        "apply extracted_cache_sound",
                    ),
                    dependency_kernel_artifact="sequential/cpython_to_bool/ToBool.vo",
                ),
                TheoremVariant(
                    theorem_source=_GENERIC_SOURCE,
                    theorem_name=_GENERIC_THEOREM,
                    generated_markers=(
                        "Definition extracted_cache (input : InstalledInput)",
                        "Definition generic_path_binding_sha256",
                        "CPythonSpecialization.dispatch extracted_semantics input",
                        "unfold contextual_refinement, extracted_generic",
                    ),
                    dependency_kernel_artifact=_GENERIC_KERNEL,
                ),
                TheoremVariant(
                    theorem_source=_GENERIC_SOURCE,
                    theorem_name=_GENERIC_THEOREM,
                    generated_markers=(
                        "Definition guarded_unary_observation_ir_semantic_sha256",
                        "Definition selected_route_context_contract_ids",
                        "Definition extracted_clight_relational_witness",
                        "extracted_checked_clight_pair",
                    ),
                    dependency_kernel_artifact=_GENERIC_KERNEL,
                ),
            ),
        )
    single_family_dispatch = {
        "load-attr.method-descriptor-cache.v1": (
            "sequential/cpython_load_attr/LoadAttrMethod.v",
            "CPythonLoadAttrMethod.dispatch_matches_generic",
            "LoadAttrMethodConstructionExtracted.InstalledInput",
            ("dispatch (extracted_cache input) (extracted_state input)",
             "apply dispatch_matches_generic", "apply installed_cache_sound"),
            "sequential/cpython_load_attr/LoadAttrMethod.vo",
        ),
        "load-attr.class-descriptor-cache.v1": (
            "sequential/cpython_load_attr/LoadAttrClass.v",
            "CPythonLoadAttrClass.dispatch_matches_generic",
            "LoadAttrClassConstructionExtracted.InstalledInput",
            ("dispatch (extracted_cache input) (extracted_state input)",
             "apply dispatch_matches_generic", "apply installed_cache_sound"),
            "sequential/cpython_load_attr/LoadAttrClass.vo",
        ),
        "load-attr.callable-frame-entry.v1": (
            "sequential/cpython_load_attr_callable/LoadAttrCallable.v",
            "CPythonLoadAttrCallable.dispatch_matches_generic",
            "LoadAttrCallableConstructionExtracted.CallableConstruction",
            ("change (dispatch extracted_kind", "apply dispatch_matches_generic",
             "apply source_installed_cache_sound"),
            "sequential/cpython_load_attr_callable/LoadAttrCallable.vo",
        ),
        "call.exact-builtin-class-one-arg.v1": (
            "sequential/cpython_call/CallOneArg.v",
            "CPythonCallOneArg.dispatch_one_arg_matches_generic",
            "CallOneArgBuiltinClassConstructionExtracted.OneArgInstalledInput",
            ("dispatch_one_arg extracted_kind (extracted_state input)",
             "apply dispatch_one_arg_matches_generic",
             "apply source_one_arg_runtime_sound"),
            "sequential/cpython_call/CallOneArg.vo",
        ),
        "call.exact-cfunction-fastcall.v1": (
            "sequential/cpython_call/CallBuiltinFast.v",
            "CPythonCallBuiltinFast.dispatch_builtin_matches_generic",
            "CallBuiltinFastConstructionExtracted.BuiltinInstalledInput",
            ("dispatch_builtin extracted_kind (extracted_state input)",
             "apply dispatch_builtin_matches_generic",
             "apply source_builtin_observable_boundary"),
            "sequential/cpython_call/CallBuiltinFast.vo",
        ),
        "call.exact-method-descriptor.v1": (
            "sequential/cpython_call/CallMethodDescriptor.v",
            "CPythonCallMethodDescriptor.dispatch_method_descriptor_matches_generic",
            "CallMethodDescriptorConstructionExtracted.MethodDescriptorInstalledInput",
            ("dispatch_method_descriptor extracted_kind",
             "apply dispatch_method_descriptor_matches_generic",
             "apply source_method_descriptor_observable_boundary"),
            "sequential/cpython_call/CallMethodDescriptor.vo",
        ),
        "call.fixed-purpose-native-one-arg.v1": (
            "sequential/cpython_call/CallFixedPurpose.v",
            "CPythonCallFixedPurpose.dispatch_fixed_matches_generic",
            "CallFixedPurposeOneArgConstructionExtracted.FixedPurposeInstalledInput",
            ("dispatch_fixed extracted_kind (extracted_state input)",
             "apply dispatch_fixed_matches_generic",
             "apply source_fixed_runtime_sound"),
            "sequential/cpython_call/CallFixedPurpose.vo",
        ),
        "call.fixed-purpose-observable-completion.v1": (
            "sequential/cpython_call/CallPurpose.v",
            "CPythonCallPurpose.dispatch_purpose_matches_generic",
            "CallPurposeConstructionExtracted.InstalledInput",
            ("dispatch_purpose ", "apply dispatch_purpose_matches_generic",
             "apply source_contract_explicit"),
            "sequential/cpython_call/CallPurpose.vo",
        ),
        "call.non-python-general-vectorcall.v1": (
            "sequential/cpython_call/CallNonPyGeneral.v",
            "CPythonCallNonPyGeneral.dispatch_call_non_py_general_matches_generic",
            "CallNonPythonGeneralConstructionExtracted.NonPyInstalledInput",
            ("dispatch_call_non_py_general (extracted_state input)",
             "apply dispatch_call_non_py_general_matches_generic",
             "apply source_non_py_runtime_sound"),
            "sequential/cpython_call/CallNonPyGeneral.vo",
        ),
        "call.extended-non-python-direct.v1": (
            "sequential/cpython_call/CallEx.v",
            "CPythonCallEx.dispatch_call_ex_non_py_matches_generic",
            "CallExConstructionExtracted.NonPyInstalledInput",
            ("dispatch_call_ex_non_py (extracted_state input)",
             "apply dispatch_call_ex_non_py_matches_generic",
             "apply non_py_installed_external_contract"),
            "sequential/cpython_call/CallEx.vo",
        ),
        "call.extended-python-frame-entry.v1": (
            "sequential/cpython_call/CallEx.v",
            "CPythonCallEx.dispatch_call_ex_py_guarded_matches_generic",
            "CallExConstructionExtracted.PyInstalledInput",
            ("dispatch_call_ex_py_guarded (extracted_state input)",
             "apply dispatch_call_ex_py_guarded_matches_generic",
             "apply py_installed_frame_contract"),
            "sequential/cpython_call/CallEx.vo",
        ),
        "call.keyword-non-python-vectorcall.v1": (
            "sequential/cpython_call/CallKw.v",
            "CPythonCallKw.dispatch_call_kw_non_py_matches_generic",
            "CallKwNonPythonConstructionExtracted.NonPyInstalledInput",
            ("dispatch_call_kw_non_py (extracted_state input)",
             "apply dispatch_call_kw_non_py_matches_generic",
             "apply non_py_installed_vectorcall_contract"),
            "sequential/cpython_call/CallKw.vo",
        ),
    }
    if template_id in single_family_dispatch:
        source, theorem, certificate, markers, kernel = (
            single_family_dispatch[template_id]
        )
        theorem_variants = ()
        if template_id.startswith("load-attr.") or template_id == (
            "call.extended-python-frame-entry.v1"
        ):
            source_markers = (
                (
                    "Definition generic_path_binding_sha256",
                    "unfold extracted_dispatch, dispatch_call_ex_py_guarded",
                    "extracted_generic",
                )
                if template_id == "call.extended-python-frame-entry.v1"
                else (
                    "Definition generic_path_binding_sha256",
                    "CPythonSpecialization.dispatch extracted_semantics input",
                    "exact extracted_conditional_contextual_refinement",
                )
            )
            compcert_variants = (
                (
                    TheoremVariant(
                        theorem_source=_GENERIC_SOURCE,
                        theorem_name=_GENERIC_THEOREM,
                        generated_markers=(
                            "Definition selected_source_profile",
                            "Definition retained_context_frontiers",
                            "Definition owner_transition",
                            "Definition extracted_checked_clight_pair",
                            "Definition extracted_clight_relational_witness",
                            "Definition extracted_observable_postlude",
                            "opaque_generic_outside_guard : Outcome",
                            "extracted_action_execution_agreement",
                            "Theorem extracted_guarded_refinement",
                        ),
                        dependency_kernel_artifact=_GENERIC_KERNEL,
                    ),
                )
                if template_id in {
                    "load-attr.method-descriptor-cache.v1",
                    "load-attr.class-descriptor-cache.v1",
                }
                else ()
            )
            theorem_variants = (
                TheoremVariant(
                    theorem_source=source,
                    theorem_name=theorem,
                    generated_markers=markers,
                    dependency_kernel_artifact=kernel,
                ),
                TheoremVariant(
                    theorem_source=_GENERIC_SOURCE,
                    theorem_name=_GENERIC_THEOREM,
                    generated_markers=source_markers,
                    dependency_kernel_artifact=_GENERIC_KERNEL,
                ),
                *compcert_variants,
            )
        base_markers = (
            ("Definition extracted_semantics",)
            if theorem_variants
            else markers
        )
        return TemplateSoundness(
            schema_version=TEMPLATE_SOUNDNESS_SCHEMA_VERSION,
            template_id=template_id,
            claim_kind=claim_kind,
            soundness_kind=SoundnessKind.STRUCTURAL_PARAMETERIZED,
            theorem_source=source,
            theorem_name=theorem,
            certificate_kind=certificate,
            generated_markers=base_markers,
            dependency_kernel_artifact=kernel,
            theorem_variants=theorem_variants,
        )
    variant_dispatches: dict[str, tuple[str, tuple[TheoremVariant, ...]]] = {
        "call.cached-init-frame-entry.v1": (
            "CallAllocInitConstructionExtracted.InstalledInput",
            (
                TheoremVariant(
                    "sequential/cpython_call/CallAllocInit.v",
                    "CPythonCallAllocInit.dispatch_alloc_init_matches_generic",
                    ("dispatch_alloc_init (extracted_state input)",
                     "apply dispatch_alloc_init_matches_generic",
                     "apply installed_init_cache_contract"),
                    "sequential/cpython_call/CallAllocInit.vo",
                ),
                TheoremVariant(
                    "sequential/cpython_call/CallAllocInit.v",
                    (
                        "CPythonCallAllocInit."
                        "dispatch_alloc_init_consuming_matches_generic"
                    ),
                    ("dispatch_alloc_init_consuming (extracted_state input)",
                     "apply dispatch_alloc_init_consuming_matches_generic",
                     "apply installed_init_cache_contract"),
                    "sequential/cpython_call/CallAllocInit.vo",
                ),
            ),
        ),
        "call.python-function-frame-entry.v1": (
            "CallPythonFrameConstructionExtracted.InstalledInput",
            tuple(
                TheoremVariant(
                    theorem_source="sequential/cpython_call/CallPyExactArgs.v",
                    theorem_name=f"CPythonCallPyExactArgs.{theorem}",
                    generated_markers=(
                        f"{dispatch} (extracted_state input)",
                        f"apply {theorem}",
                        "apply source_runtime_call_sound",
                    ),
                    dependency_kernel_artifact=(
                        "sequential/cpython_call/CallPyExactArgs.vo"
                    ),
                )
                for dispatch, theorem in (
                    (
                        "dispatch_call_py_exact_args",
                        "dispatch_call_py_exact_args_matches_generic",
                    ),
                    (
                        "dispatch_call_bound_method_exact_args",
                        "dispatch_call_bound_method_exact_args_matches_generic",
                    ),
                    (
                        "dispatch_call_py_general",
                        "dispatch_call_py_general_matches_generic",
                    ),
                    (
                        "dispatch_call_bound_method_general",
                        "dispatch_call_bound_method_general_matches_generic",
                    ),
                )
            ) + (
                TheoremVariant(
                    theorem_source=_GENERIC_SOURCE,
                    theorem_name=_GENERIC_THEOREM,
                    generated_markers=(
                        "Definition generic_path_binding_sha256",
                        "unfold extracted_dispatch, dispatch_",
                        "extracted_generic,\n      extracted_guard",
                    ),
                    dependency_kernel_artifact=_GENERIC_KERNEL,
                ),
                TheoremVariant(
                    theorem_source=_GENERIC_SOURCE,
                    theorem_name=_GENERIC_THEOREM,
                    generated_markers=(
                        "Definition cache_lifecycle_receipt",
                        "Definition frame_transfer_projection",
                        "Lemma extracted_live_default_vectorcall_selected",
                        "pose proof (cache_lifecycle_receipt",
                        "exact (frame_transfer_projection",
                        "opaque_generic_outside_guard",
                        "Definition extracted_proof_obligations",
                        "exact (CPythonSpecialization."
                        "conditional_contextual_refinement",
                        "Theorem relation_rule_local_ctx_refines",
                        "guarantee (",
                    ),
                    dependency_kernel_artifact=_GENERIC_KERNEL,
                ),
                TheoremVariant(
                    theorem_source=(
                        "tools/cpython_specialize/compcert/"
                        "CompCertVersionedCacheObservation.v"
                    ),
                    theorem_name=(
                        "version_guard_implies_selected_fields_preserved"
                    ),
                    generated_markers=(
                        "Definition compcert_evidence_id",
                        "Definition call_version_cache_ir_semantic_sha256",
                        "Definition extracted_call_version_cache_lifecycle",
                        "Definition "
                        "extracted_call_version_cache_clight_projection",
                        "extracted_guard_selected_call_version_cache_"
                        "execution_agreement",
                        "Theorem "
                        "source_compcert_runtime_version_cache_sound",
                        "eapply (extracted_call_version_cache_lifecycle",
                        "apply source_compcert_runtime_call_sound",
                        "apply source_runtime_frame_sound",
                    ),
                    dependency_kernel_artifact=(
                        "tools/cpython_specialize/compcert/"
                        "CompCertVersionedCacheObservation.vo"
                    ),
                ),
            ),
        ),
        "call.keyword-python-frame-entry.v1": (
            "source-certified CALL_KW Python-frame installed input",
            (
                TheoremVariant(
                    "sequential/cpython_call/CallKw.v",
                    "CPythonCallKw.dispatch_call_kw_py_matches_generic",
                    ("dispatch_call_kw_py (extracted_state input)",
                     "apply dispatch_call_kw_py_matches_generic",
                     "apply py_installed_cache_sound"),
                    "sequential/cpython_call/CallKw.vo",
                ),
                TheoremVariant(
                    "sequential/cpython_call/CallKw.v",
                    (
                        "CPythonCallKw."
                        "dispatch_call_kw_bound_method_guarded_matches_generic"
                    ),
                    ("dispatch_call_kw_bound_method_guarded "
                     "(extracted_state input)",
                     "apply dispatch_call_kw_bound_method_guarded_matches_generic",
                     "apply bound_py_installed_cache_sound"),
                    "sequential/cpython_call/CallKw.vo",
                ),
            ),
        ),
        "load-attr.versioned-direct-cache.v1": (
            "source-certified family cache input",
            (
                TheoremVariant(
                    "sequential/cpython_load_attr/LoadAttrInstanceValue.v",
                    "CPythonLoadAttr.dispatch_matches_generic",
                    ("Definition extracted_dispatch (cache : Cache)",
                     "change (dispatch cache s", "apply dispatch_matches_generic"),
                    "sequential/cpython_load_attr/LoadAttrInstanceValue.vo",
                ),
                TheoremVariant(
                    "sequential/cpython_load_attr/LoadAttrSlot.v",
                    "CPythonLoadAttrSlot.dispatch_matches_generic",
                    ("Definition extracted_dispatch (input : InstalledInput)",
                     "dispatch (extracted_cache input)",
                     "apply installed_cache_sound"),
                    "sequential/cpython_load_attr/LoadAttrSlot.vo",
                ),
                TheoremVariant(
                    "sequential/cpython_load_attr/LoadAttrWithHint.v",
                    "CPythonLoadAttrWithHint.dispatch_matches_generic",
                    ("Definition extracted_dispatch (input : HintInstalledInput)",
                     "dispatch (extracted_cache input)",
                     "apply hint_installed_cache_sound"),
                    "sequential/cpython_load_attr/LoadAttrWithHint.vo",
                ),
                TheoremVariant(
                    "sequential/cpython_load_attr/LoadAttrModule.v",
                    "CPythonLoadAttrModule.dispatch_matches_generic",
                    ("Definition extracted_dispatch (input : ModuleInstalledInput)",
                     "dispatch (extracted_cache input)",
                     "apply module_installed_cache_sound"),
                    "sequential/cpython_load_attr/LoadAttrModule.vo",
                ),
                TheoremVariant(
                    _GENERIC_SOURCE,
                    _GENERIC_THEOREM,
                    (
                        "Definition generic_path_binding_sha256",
                        "CPythonSpecialization.dispatch extracted_semantics input",
                        "exact extracted_conditional_contextual_refinement",
                    ),
                    _GENERIC_KERNEL,
                ),
                TheoremVariant(
                    _GENERIC_SOURCE,
                    _GENERIC_THEOREM,
                    (
                        "Definition selected_source_profile",
                        "Definition source_normalization_profile",
                        "Definition extracted_checked_clight_pair",
                        "Definition extracted_clight_relational_witness",
                        "Definition extracted_observable_postlude",
                        "Definition retained_context_frontiers",
                        "Definition owner_transition",
                        "opaque_generic_outside_guard : Outcome",
                        "Definition selected_macro",
                        "extracted_action_execution_agreement",
                        "Theorem extracted_guarded_refinement",
                    ),
                    _GENERIC_KERNEL,
                ),
            ),
        ),
        "store-attr.versioned-mutation.v1": (
            "StoreAttrConstructionExtracted family installed input",
            (
                TheoremVariant(
                    "sequential/cpython_store_attr/StoreAttr.v",
                    "CPythonStoreAttr.dispatch_instance_value_matches_generic",
                    ("dispatch_instance_value (extracted_cache input)",
                     "apply dispatch_instance_value_matches_generic",
                     "apply instance_value_installed_cache_sound"),
                    "sequential/cpython_store_attr/StoreAttr.vo",
                ),
                TheoremVariant(
                    "sequential/cpython_store_attr/StoreAttr.v",
                    "CPythonStoreAttr.dispatch_matches_generic",
                    ("Definition extracted_dispatch (input : InstalledInput)",
                     "dispatch (extracted_cache input)",
                     "apply installed_cache_sound"),
                    "sequential/cpython_store_attr/StoreAttr.vo",
                ),
                TheoremVariant(
                    "sequential/cpython_store_attr/StoreAttr.v",
                    "CPythonStoreAttr.dispatch_with_hint_matches_generic",
                    ("dispatch_with_hint (extracted_cache input)",
                     "apply dispatch_with_hint_matches_generic",
                     "apply with_hint_installed_cache_sound"),
                    "sequential/cpython_store_attr/StoreAttr.vo",
                ),
                TheoremVariant(
                    _GENERIC_SOURCE,
                    _GENERIC_THEOREM,
                    ("Definition generic_path_binding_sha256",
                     "unfold extracted_dispatch, dispatch_instance_value, "
                     "extracted_generic"),
                    _GENERIC_KERNEL,
                ),
                TheoremVariant(
                    _GENERIC_SOURCE,
                    _GENERIC_THEOREM,
                    ("Definition generic_path_binding_sha256",
                     "Definition extracted_dispatch\n      "
                     "(input : InstalledInput)",
                     "exact (extracted_conditional_contextual_refinement "
                     "input)"),
                    _GENERIC_KERNEL,
                ),
                TheoremVariant(
                    _GENERIC_SOURCE,
                    _GENERIC_THEOREM,
                    ("Definition generic_path_binding_sha256",
                     "unfold extracted_dispatch, dispatch_with_hint, "
                     "extracted_generic"),
                    _GENERIC_KERNEL,
                ),
                TheoremVariant(
                    _GENERIC_SOURCE,
                    _GENERIC_THEOREM,
                    (
                        "Definition selected_source_profile",
                        "Definition source_normalization_profile",
                        "Definition extracted_checked_clight_pair",
                        "Definition extracted_clight_relational_witness",
                        "Definition extracted_observable_postlude",
                        "Definition retained_context_frontiers",
                        "Definition mutation_normalization",
                        "Definition event_observation",
                        "opaque_generic_outside_guard : Outcome",
                        "Theorem extracted_selected_action_execution_agreement",
                        "Theorem extracted_guarded_refinement",
                    ),
                    _GENERIC_KERNEL,
                ),
            ),
        ),
    }
    if template_id in variant_dispatches:
        certificate, variants = variant_dispatches[template_id]
        primary = variants[0]
        return TemplateSoundness(
            schema_version=TEMPLATE_SOUNDNESS_SCHEMA_VERSION,
            template_id=template_id,
            claim_kind=claim_kind,
            soundness_kind=SoundnessKind.STRUCTURAL_PARAMETERIZED,
            theorem_source=primary.theorem_source,
            theorem_name=primary.theorem_name,
            certificate_kind=certificate,
            generated_markers=("Definition extracted_dispatch",),
            dependency_kernel_artifact=primary.dependency_kernel_artifact,
            theorem_variants=variants,
        )
    return TemplateSoundness(
        schema_version=TEMPLATE_SOUNDNESS_SCHEMA_VERSION,
        template_id=template_id,
        claim_kind=claim_kind,
        soundness_kind=SoundnessKind.GENERIC_OBLIGATION_LIFTING,
        theorem_source=_GENERIC_SOURCE,
        theorem_name=_GENERIC_THEOREM,
        certificate_kind="CPythonSpecialization.ProofObligations",
        generated_markers=(
            "CPythonSpecialization.ProofObligations",
            "CPythonSpecialization.conditional_contextual_refinement",
        ),
        dependency_kernel_artifact=_GENERIC_KERNEL,
    )


def template_soundness_inventory() -> tuple[TemplateSoundness, ...]:
    return tuple(
        _entry_for(template.template_id, template.claim_kind)
        for template in registered_extraction_adapters()
    )


def _report_entry(
    entry: TemplateSoundness, project_root: Path
) -> dict[str, object]:
    try:
        validate_template_soundness_entry(entry.template_id, project_root)
    except TemplateSoundnessError as error:
        validation_status = "invalid"
        validation_error: str | None = str(error)
    else:
        validation_status = "valid"
        validation_error = None
    return {
        "schema_version": entry.schema_version,
        "template_id": entry.template_id,
        "claim_kind": entry.claim_kind.value,
        "soundness_kind": entry.soundness_kind.value,
        "theorem_source": entry.theorem_source,
        "theorem_source_sha256": entry.source_sha256(project_root),
        "theorem_name": entry.theorem_name,
        "certificate_kind": entry.certificate_kind,
        "generated_markers": list(entry.generated_markers),
        "dependency_kernel_artifact": entry.dependency_kernel_artifact,
        "theorem_variants": [
            {
                "theorem_source": variant.theorem_source,
                "theorem_source_sha256": variant.source_sha256(project_root),
                "theorem_name": variant.theorem_name,
                "generated_markers": list(variant.generated_markers),
                "dependency_kernel_artifact": (
                    variant.dependency_kernel_artifact
                ),
            }
            for variant in entry.theorem_variants
        ],
        "validation_status": validation_status,
        "validation_error": validation_error,
    }


def template_soundness_report(project_root: Path) -> dict[str, object]:
    """Build the canonical reusable-theorem inventory for a proof run."""

    project_root = project_root.resolve()
    _validate_inventory_shape()
    payload: dict[str, object] = {
        "schema_version": TEMPLATE_SOUNDNESS_SCHEMA_VERSION,
        "entries": [
            _report_entry(entry, project_root)
            for entry in template_soundness_inventory()
        ],
    }
    return {
        **payload,
        "report_id": sha256_text(canonical_json(payload)),
    }


def validate_template_soundness_report(
    report: Mapping[str, object], project_root: Path
) -> None:
    """Fail closed if a recorded theorem inventory differs from the TCB."""

    expected = template_soundness_report(project_root)
    if dict(report) != expected:
        raise TemplateSoundnessError(
            "template soundness report differs from the registered theorems"
        )


def soundness_for(template_id: str) -> TemplateSoundness:
    matches = tuple(
        entry
        for entry in template_soundness_inventory()
        if entry.template_id == template_id
    )
    if len(matches) != 1:
        raise TemplateSoundnessError(
            f"template soundness theorem is not uniquely registered: {template_id}"
        )
    return matches[0]


def _theorem_declared(source: str, qualified_name: str) -> bool:
    theorem = qualified_name.rpartition(".")[-1]
    return re.search(
        rf"\b(?:Theorem|Lemma)\s+{re.escape(theorem)}\s*:", source
    ) is not None


def _validate_inventory_shape() -> None:
    templates = registered_extraction_adapters()
    entries = template_soundness_inventory()
    template_ids = tuple(template.template_id for template in templates)
    entry_ids = tuple(entry.template_id for entry in entries)
    if len(template_ids) != len(set(template_ids)):
        raise TemplateSoundnessError("template registry contains duplicate ids")
    if len(entry_ids) != len(set(entry_ids)):
        raise TemplateSoundnessError("soundness inventory contains duplicate ids")
    if set(entry_ids) != set(template_ids):
        missing = sorted(set(template_ids) - set(entry_ids))
        extra = sorted(set(entry_ids) - set(template_ids))
        raise TemplateSoundnessError(
            f"soundness inventory mismatch; missing={missing}, extra={extra}"
        )
    for template, entry in zip(templates, entries, strict=True):
        if entry.schema_version != TEMPLATE_SOUNDNESS_SCHEMA_VERSION:
            raise TemplateSoundnessError(
                f"{entry.template_id}: unsupported soundness schema"
            )
        if entry.claim_kind is not template.claim_kind:
            raise TemplateSoundnessError(
                f"{entry.template_id}: claim kind differs from template"
            )


def validate_template_soundness_entry(
    template_id: str, project_root: Path
) -> TemplateSoundness:
    """Validate only the theorem consumed by one selected template."""

    _validate_inventory_shape()
    entry = soundness_for(template_id)
    project_root = project_root.resolve()
    if entry.schema_version != TEMPLATE_SOUNDNESS_SCHEMA_VERSION:
        raise TemplateSoundnessError(
            f"{entry.template_id}: unsupported soundness schema"
        )
    template = next(
        template
        for template in registered_extraction_adapters()
        if template.template_id == template_id
    )
    if entry.claim_kind is not template.claim_kind:
        raise TemplateSoundnessError(
            f"{entry.template_id}: claim kind differs from template"
        )
    if entry.theorem_source is None:
        if entry.theorem_name is not None or entry.dependency_kernel_artifact is not None:
            raise TemplateSoundnessError(
                f"{entry.template_id}: partial theorem dependency"
            )
        return entry
    if entry.theorem_name is None or entry.dependency_kernel_artifact is None:
        raise TemplateSoundnessError(
            f"{entry.template_id}: theorem source lacks theorem/kernel identity"
        )
    path = project_root / entry.theorem_source
    if not path.is_file():
        raise TemplateSoundnessError(
            f"{entry.template_id}: theorem source is missing: {entry.theorem_source}"
        )
    source = path.read_text()
    if not _theorem_declared(source, entry.theorem_name):
        raise TemplateSoundnessError(
            f"{entry.template_id}: theorem is not declared: {entry.theorem_name}"
        )
    digest = entry.source_sha256(project_root)
    if digest is None or not re.fullmatch(r"[0-9a-f]{64}", digest):
        raise TemplateSoundnessError(
            f"{entry.template_id}: theorem source hash is invalid"
        )
    for variant in entry.theorem_variants:
        variant_path = project_root / variant.theorem_source
        if not variant_path.is_file():
            raise TemplateSoundnessError(
                f"{entry.template_id}: variant theorem source is missing: "
                f"{variant.theorem_source}"
            )
        variant_source = variant_path.read_text()
        if not _theorem_declared(variant_source, variant.theorem_name):
            raise TemplateSoundnessError(
                f"{entry.template_id}: variant theorem is not declared: "
                f"{variant.theorem_name}"
            )
        variant_digest = variant.source_sha256(project_root)
        if variant_digest is None or not re.fullmatch(
            r"[0-9a-f]{64}", variant_digest
        ):
            raise TemplateSoundnessError(
                f"{entry.template_id}: variant theorem source hash is invalid"
            )
    return entry


def validate_template_soundness_inventory(project_root: Path) -> None:
    _validate_inventory_shape()
    for entry in template_soundness_inventory():
        validate_template_soundness_entry(entry.template_id, project_root)


def validate_generated_template_instantiation(
    template_id: str,
    generated_source: str,
    *,
    project_root: Path,
) -> TemplateSoundness:
    entry = validate_template_soundness_entry(template_id, project_root)
    variant = selected_theorem_variant(entry, generated_source)
    if variant is not None:
        required_markers = entry.generated_markers + variant.generated_markers
    else:
        required_markers = entry.generated_markers
    missing = tuple(
        marker for marker in required_markers if marker not in generated_source
    )
    if missing:
        raise TemplateSoundnessError(
            f"{template_id}: generated proof omits soundness dependency: "
            + ", ".join(missing)
        )
    return entry


def selected_theorem_variant(
    entry: TemplateSoundness, generated_source: str
) -> TheoremVariant | None:
    """Return the unique reusable theorem selected by generated Rocq text."""

    if not entry.theorem_variants:
        return None
    matches = tuple(
        variant
        for variant in entry.theorem_variants
        if all(marker in generated_source for marker in variant.generated_markers)
    )
    if len(matches) != 1:
        diagnosis = (
            "generated proof omits soundness dependency; "
            if not matches
            else "generated proof is ambiguous; "
        )
        missing_diagnosis = ""
        if not matches:
            missing_by_variant = tuple(
                tuple(
                    marker
                    for marker in variant.generated_markers
                    if marker not in generated_source
                )
                for variant in entry.theorem_variants
            )
            missing_diagnosis = "; missing-by-variant=" + repr(
                missing_by_variant
            )
        raise TemplateSoundnessError(
            f"{entry.template_id}: {diagnosis}selects {len(matches)} "
            "soundness theorem variants" + missing_diagnosis
        )
    return matches[0]
