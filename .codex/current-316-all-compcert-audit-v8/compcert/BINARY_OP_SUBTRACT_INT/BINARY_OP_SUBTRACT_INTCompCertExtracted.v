(** The specialization installation path was checked against Python/specialize.c:2400 (_Py_Specialize_BinaryOp). *)
From CRIS.cpython_common Require Import Specialization.
(** Generated from [BINARY_OP_SUBTRACT_INT] in CPython
    3.16.0a0 (87b120fdb58afd8f7cb79daa87122334e295b70c).  The fast helper's
    C result is observed as either a represented value or a non-raising
    fallback to the guard-selected generic path. *)
From Stdlib Require Import Bool List String ZArith.
From compcert Require Import AST Ctypes Clight Clightdefs ClightBigstep
  Memory Values.
From CRIS.cpython_common Require Import Specialization.
From CRISCompCert Require Import CompCertBinaryObservation.
From ClightGenerated Require Import PyCompactLong_SubtractClightCertificate.

Import ListNotations.
Open Scope string_scope.
Open Scope Z_scope.

(** Kernel-visible lower obligations selected from EffectIR. *)
Definition proof_binding_required_guard_obligations :
    list (CPythonEffectBridges.LowerObligationKind
      CPythonEffectBridges.GuardStage) :=
  CPythonEffectBridges.GuardEntailsActionDomain :: CPythonEffectBridges.GuardEntailsActionDomain :: CPythonEffectBridges.GuardEntailsActionDomain :: nil.
Definition proof_binding_required_fast_obligations :
    list (CPythonEffectBridges.LowerObligationKind
      CPythonEffectBridges.FastStage) :=
  nil.
Definition proof_binding_required_deopt_obligations :
    list (CPythonEffectBridges.LowerObligationKind
      CPythonEffectBridges.DeoptStage) :=
  nil.
Module BinaryOpSubtractIntExtracted.

  Definition proof_binding_source_rule_sha256 : string :=
    "0af38561fd6c7f81e51b1dbf971dc7b93e93c109bce26c46b1c0fe84067ac34d".
  Definition proof_binding_fast_action_kind : string :=
    "uop".
  Definition proof_binding_fast_action_uop : string :=
    "_BINARY_OP_SUBTRACT_INT".
  Definition proof_binding_fast_action_helper : string :=
    "_PyCompactLong_Subtract".
  Definition proof_binding_fast_action_operation : string :=
    "subtract".
  Definition proof_binding_fast_action_body_sha256 : string :=
    "bd091c43c65b15c771a68262a23ce8f611bc801aff5688f46b7d32ac29d7e4d7".
  Definition proof_binding_action_precondition_facts_sha256 : string :=
    "d6177353b46a0fdc75b6770428436fe8dac691257fd2e4aa05cd8036a1675f4d".
  Definition proof_binding_guard_facts_sha256 : string :=
    "f8cbe244d618edc64138752e8eb16dc6e9e48f45962daca64e766ec521d02bf7".
  Definition proof_binding_macro_parts_sha256 : string :=
    "40cafb930b8a850e594c8db320dbd671c5804e6ca5b0cfb6d17734ac76d00f43".
  Definition proof_binding_state_counter_access_facts_sha256 : string :=
    "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945".
  Definition proof_binding_predicate_semantic_ids : list string :=
    ["cpython.predicate.exact-compact-int.v1"; "cpython.predicate.exact-compact-int.v1"; "cpython.predicate.exact-int.v1"; "cpython.predicate.exact-int.v1"; "cpython.predicate.compact-int-pair.v1"; "cpython.predicate.exact-compact-int.v1"; "cpython.predicate.exact-compact-int.v1"].
  Definition proof_binding_predicate_semantic_sha256s : list string :=
    ["860f3e1e647dc49f192dd37fb3e2ac68b57e46a7c89deebd0b2aad0c758bfb3e"; "860f3e1e647dc49f192dd37fb3e2ac68b57e46a7c89deebd0b2aad0c758bfb3e"; "e56b799ac325e5adbb8da65286e6bcda7187966980a72bfb0d63681adf339b81"; "e56b799ac325e5adbb8da65286e6bcda7187966980a72bfb0d63681adf339b81"; "9b5ec249923dff998de0ef8b0104bc9657e45debdf861d7d425bf731da20ab68"; "860f3e1e647dc49f192dd37fb3e2ac68b57e46a7c89deebd0b2aad0c758bfb3e"; "860f3e1e647dc49f192dd37fb3e2ac68b57e46a7c89deebd0b2aad0c758bfb3e"].
  Definition proof_binding_predicate_semantic_contexts : list string :=
    ["guard"; "guard"; "fast-action-assert"; "fast-action-assert"; "fast-action-assert"; "installation"; "installation"].
  Definition proof_binding_predicate_semantics_sha256 : string :=
    "7c5ee0ac62904eafe45cc4c636de03b9b2e6d551c8bc71c5903339bde7ab88b0".
  Definition proof_binding_fact_provenance_sha256 : string :=
    "bea8ff3e2ed2ff88a564d57a8acb722633bfde8799613569c1cd5ed83c995c81".

  Definition source_version : string :=
    "3.16.0a0".
  Definition source_commit : string := "87b120fdb58afd8f7cb79daa87122334e295b70c".
  Definition source_file : string := "Python/bytecodes.c".
  Definition source_line : nat := 709.
  Definition opcode_name : string := "BINARY_OP_SUBTRACT_INT".
  Definition opcode_number : nat := 143.
  Definition family_name : string := "BINARY_OP".
  Definition deopt_target : string := "BINARY_OP".
  Definition generic_path_semantic_sha256 : string :=
    "3ad588dad51f7f1666bb818c5ac46c8bbf1b7d67105f8e6ec43c476c921585d0".
  Definition generic_path_binding_sha256 : string :=
    "914dfe3c95f4606ea8c22dc9cd0594f7dc3d3db74e070310318c791a82087334".
  Definition compcert_evidence_id : string :=
    "7bbe9268ee71268a38562d1bc6afd05d2f598e8431ef93a42b61ede6dfafb635".
  Definition compcert_common_proof_sha256 : string :=
    "8b900fd525b4c812f2532db98ac9923efdb79f7775cbd599baea5bc618447e30".
  Definition observation_model_id : string :=
    "cpython-compact-resource-abstracted-guarded-c-refinement.v19".
  Definition resource_observation_policy : string :=
    "python-value-exception-control-with-external-allocation-may-nondeterminism.v1".
  Definition fast_macro_body_sha256 : string :=
    "bd091c43c65b15c771a68262a23ce8f611bc801aff5688f46b7d32ac29d7e4d7".
  Definition macro_effect_semantic_sha256 : string :=
    "b40840ea80cc158828f2891aad3bedfced914004c33dd388a958e59a3b963c98".
  Definition macro_effect_source_witness_sha256 : string :=
    "3ee02369f77d4e9af47afb5c584a3287948d5dc4bc1a4205751946cdcd3922f4".
  Definition fast_result_exit_classification : string :=
    "non_raising_fallback".
  Definition boxer_coupling_source_profile_id : string :=
    "cpython.compact-boxers.source-normalized-control-runtime-frontier.v7".
  Definition boxer_coupling_source_semantic_sha256 : string :=
    "0fbc3e887d3161dfc9275a518e62abf3e3c2cf2be8f3f8bf85b76609d69baccd".
  Definition stackref_observation_source_profile_id : string :=
    "cpython.stackref.configured-gil64-typed-observation-quotient.v1".
  Definition stackref_observation_source_semantic_sha256 : string :=
    "8e06fa4d27373a3fb053d0f11353a20f96f2c9224c39a28945f8ab3162f0f178".
  Definition stackref_observation_configured_build : string :=
    "gil-enabled-nondebug-64bit-pointer".
  Definition stackref_observation_normalized_carrier : string :=
    "CompCert-pointer+separate-boolean-ownership-tag".
  Definition boxer_coupling_required_runtime_properties : list string :=
    ["same-initial-observable-runtime-state"; "functional-freelist-pop-and-object-allocation"; "object-initialization-preserves-long-payload-writes"; "two-digit-long-allocation-returns-pointer-or-null"; "no-memory-sets-observable-error"; "failed-fast-allocation-preserves-generic-visible-state"].
  Definition boxer_allocator_dispatch_kind : string :=
    "mutable-PyMemAllocatorEx-object-callback".
  Definition boxer_allocator_replacement_api : string :=
    "PyMem_SetAllocator(PYMEM_DOMAIN_OBJ)".
  Definition strict_resource_observation_status : string :=
    "requires-explicit-failure-stability-policy-or-C-fix".
  Definition boxer_normalized_internal_functions : list string :=
    ["_CRIS_get_small_int"; "_CRIS_is_small_int"; "_CRIS_is_medium_int"; "_CRIS_write_medium"; "_CRIS_write_large"; "medium_from_stwodigits"; "_CRIS_long_from_medium"; "_CRIS_long_from_large"; "_PyLong_FromSTwoDigits"].
  Definition boxer_runtime_atom_mappings : list (list string) :=
    [["_CRIS_freelist_pop_ints"; "_PyFreeList_Pop(ints)"]; ["_CRIS_object_malloc"; "PyObject_Malloc"]; ["_CRIS_object_init_long"; "_PyObject_Init(PyLong_Type)"]; ["_CRIS_long_alloc_two_digits"; "long_alloc(2)"]; ["_CRIS_no_memory"; "PyErr_NoMemory"]].
  Definition boxer_stackref_projection : string :=
    "source-verified-typed-tag-erasure-to-object-pointer-or-zero".
  Definition boxer_remaining_runtime_atoms : list string :=
    ["_CRIS_freelist_pop_ints/freelist-transition"; "_CRIS_object_malloc/allocation-transition"; "_CRIS_object_init_long/object-header-transition"; "_CRIS_long_alloc_two_digits/allocation-result"; "_CRIS_no_memory/observable-error-transition"].
  Definition boxer_remaining_runtime_proof_obligations : list string :=
    [].
  Definition boxer_strict_runtime_proof_obligations : list string :=
    ["three-run-runtime-observation-coupling"].
  Definition decoder_source_profile_id : string :=
    "cpython.release-input+stwodigits-output.configured-abi-read-only.v4".
  Definition decoder_source_semantic_sha256 : string :=
    "9886454110021291cfa14c06c06015f451672699570734708af8de881c9f45c1".
  Definition decoder_assertion_mode : string :=
    "release-assertion-erasure".
  Definition decoder_object_header_mode : string :=
    "gil-64bit".
  Definition decoder_object_header_size_bytes : nat :=
    16.
  Definition decoder_long_value_offset_bytes : nat :=
    16.
  Definition decoder_digit_shift_bits : nat :=
    30.
  Definition decoder_digit_count_shift_bits : nat :=
    3.
  Definition decoder_max_observed_digits : nat :=
    2.
  Definition decoder_normalization_scope : string :=
    "release-compact-inputs+reachable-compact-binary-results".
  Definition input_decoder_role : string :=
    "release-_PyLong_CompactValue-one-digit".
  Definition output_observer_role : string :=
    "signed-stwodigits-two-digit".

  Definition extracted_checked_clight_pair : checked_compact_binary_pair :=
    PyCompactLong_SubtractClightCertificate.extracted_checked_pair.
  Definition extracted_stackref_observation_normalization :
      compact_stackref_observation_normalization_contract :=
    compact_stackref_observation_normalization.
  Definition extracted_transient_allocation_failure_counterexample :=
    compact_transient_allocation_failure_counterexample.
  Definition extracted_fast_clight_contract :=
    PyCompactLong_SubtractClightCertificate.PyCompactLong_Subtract_clight_shape_observation.
  Definition extracted_generic_clight_contract :=
    PyCompactLong_SubtractClightCertificate.CRISGuarded_long_sub_clight_shape_observation.
  Definition extracted_decoder_clight_shape :=
    PyCompactLong_SubtractClightCertificate.PyLongSTwoDigitsObserver_clight_shape.
  Definition extracted_decoder_clight_memory_purity :=
    PyCompactLong_SubtractClightCertificate.PyLongSTwoDigitsObserver_clight_shape_memory_purity.
  Definition extracted_release_decoder_clight_shape :=
    PyCompactLong_SubtractClightCertificate.PyLongReleaseCompactValue_clight_shape.
  Definition extracted_fast_release_decoder_clight_shape :=
    PyCompactLong_SubtractClightCertificate.extracted_fast_release_decoder_clight_shape.
  Definition extracted_generic_release_decoder_clight_shape :=
    PyCompactLong_SubtractClightCertificate.extracted_generic_release_decoder_clight_shape.
  Definition extracted_guard_scoped_result_fits_two_digits :=
    PyCompactLong_SubtractClightCertificate.extracted_guard_scoped_result_fits_two_digits.
  Definition extracted_fast_decoder_clight_memory_purity :=
    PyCompactLong_SubtractClightCertificate.extracted_fast_decoder_clight_memory_purity.
  Definition extracted_generic_decoder_clight_memory_purity :=
    PyCompactLong_SubtractClightCertificate.extracted_generic_decoder_clight_memory_purity.
  Definition extracted_fast_small_classifier_clight_shape :=
    PyCompactLong_SubtractClightCertificate.extracted_fast_small_classifier_clight_shape.
  Definition extracted_generic_small_classifier_clight_shape :=
    PyCompactLong_SubtractClightCertificate.extracted_generic_small_classifier_clight_shape.
  Definition extracted_fast_small_provider_clight_shape :=
    PyCompactLong_SubtractClightCertificate.extracted_fast_small_provider_clight_shape.
  Definition extracted_generic_small_provider_clight_shape :=
    PyCompactLong_SubtractClightCertificate.extracted_generic_small_provider_clight_shape.
  Definition extracted_fast_medium_classifier_clight_shape :=
    PyCompactLong_SubtractClightCertificate.extracted_fast_medium_classifier_clight_shape.
  Definition extracted_generic_medium_classifier_clight_shape :=
    PyCompactLong_SubtractClightCertificate.extracted_generic_medium_classifier_clight_shape.
  Definition extracted_fast_boxer_clight_shape :=
    PyCompactLong_SubtractClightCertificate.extracted_fast_boxer_clight_shape.
  Definition extracted_generic_medium_clight_shape :=
    PyCompactLong_SubtractClightCertificate.extracted_generic_medium_clight_shape.
  Definition extracted_generic_large_boxer_clight_shape :=
    PyCompactLong_SubtractClightCertificate.extracted_generic_large_boxer_clight_shape.
  Definition extracted_generic_boxer_clight_shape :=
    PyCompactLong_SubtractClightCertificate.extracted_generic_boxer_clight_shape.
  Definition extracted_fast_object_header_abi_size :=
    PyCompactLong_SubtractClightCertificate.extracted_fast_object_header_abi_size.
  Definition extracted_fast_long_object_abi_size :=
    PyCompactLong_SubtractClightCertificate.extracted_fast_long_object_abi_size.
  Definition extracted_fast_long_value_abi_offset :=
    PyCompactLong_SubtractClightCertificate.extracted_fast_long_value_abi_offset.
  Definition extracted_generic_object_header_abi_size :=
    PyCompactLong_SubtractClightCertificate.extracted_generic_object_header_abi_size.
  Definition extracted_generic_long_object_abi_size :=
    PyCompactLong_SubtractClightCertificate.extracted_generic_long_object_abi_size.
  Definition extracted_generic_long_value_abi_offset :=
    PyCompactLong_SubtractClightCertificate.extracted_generic_long_value_abi_offset.
  Definition extracted_fast_boxer_globalenv_binding :=
    PyCompactLong_SubtractClightCertificate.extracted_fast_boxer_globalenv_binding.
  Definition extracted_generic_boxer_globalenv_binding :=
    PyCompactLong_SubtractClightCertificate.extracted_generic_boxer_globalenv_binding.
  Definition extracted_generic_medium_boxer_globalenv_binding :=
    PyCompactLong_SubtractClightCertificate.extracted_generic_medium_boxer_globalenv_binding.
  Definition extracted_generic_large_boxer_globalenv_binding :=
    PyCompactLong_SubtractClightCertificate.extracted_generic_large_boxer_globalenv_binding.
  Definition extracted_fast_medium_classifier_globalenv_binding :=
    PyCompactLong_SubtractClightCertificate.extracted_fast_medium_classifier_globalenv_binding.
  Definition extracted_generic_medium_classifier_globalenv_binding :=
    PyCompactLong_SubtractClightCertificate.extracted_generic_medium_classifier_globalenv_binding.
  Definition extracted_fast_small_provider_globalenv_binding :=
    PyCompactLong_SubtractClightCertificate.extracted_fast_small_provider_globalenv_binding.
  Definition extracted_generic_small_provider_globalenv_binding :=
    PyCompactLong_SubtractClightCertificate.extracted_generic_small_provider_globalenv_binding.
  Definition extracted_fast_medium_writer_globalenv_binding :=
    PyCompactLong_SubtractClightCertificate.extracted_fast_medium_writer_globalenv_binding.
  Definition extracted_generic_medium_writer_globalenv_binding :=
    PyCompactLong_SubtractClightCertificate.extracted_generic_medium_writer_globalenv_binding.
  Definition extracted_generic_large_writer_globalenv_binding :=
    PyCompactLong_SubtractClightCertificate.extracted_generic_large_writer_globalenv_binding.
  Definition extracted_fast_boxer_function : function :=
    PyCompactLong_SubtractClightCertificate.extracted_fast_boxer_function.
  Definition extracted_generic_medium_boxer_function : function :=
    PyCompactLong_SubtractClightCertificate.extracted_generic_medium_boxer_function.
  Definition extracted_generic_large_boxer_function : function :=
    PyCompactLong_SubtractClightCertificate.extracted_generic_large_boxer_function.
  Definition extracted_generic_boxer_function : function :=
    PyCompactLong_SubtractClightCertificate.extracted_generic_boxer_function.
  Definition extracted_fast_medium_classifier_function : function :=
    PyCompactLong_SubtractClightCertificate.extracted_fast_medium_classifier_function.
  Definition extracted_generic_medium_classifier_function : function :=
    PyCompactLong_SubtractClightCertificate.extracted_generic_medium_classifier_function.
  Definition extracted_fast_small_provider_function : function :=
    PyCompactLong_SubtractClightCertificate.extracted_fast_small_provider_function.
  Definition extracted_generic_small_provider_function : function :=
    PyCompactLong_SubtractClightCertificate.extracted_generic_small_provider_function.
  Definition extracted_fast_medium_writer_function : function :=
    PyCompactLong_SubtractClightCertificate.extracted_fast_medium_writer_function.
  Definition extracted_generic_medium_writer_function : function :=
    PyCompactLong_SubtractClightCertificate.extracted_generic_medium_writer_function.
  Definition extracted_generic_large_writer_function : function :=
    PyCompactLong_SubtractClightCertificate.extracted_generic_large_writer_function.
  Definition extracted_fast_medium_writer_internal_memory_contract :=
    PyCompactLong_SubtractClightCertificate.extracted_fast_medium_writer_internal_memory_contract.
  Definition extracted_generic_medium_writer_internal_memory_contract :=
    PyCompactLong_SubtractClightCertificate.extracted_generic_medium_writer_internal_memory_contract.
  Definition extracted_generic_large_writer_internal_memory_contract :=
    PyCompactLong_SubtractClightCertificate.extracted_generic_large_writer_internal_memory_contract.
  Definition extracted_fast_boxer_runtime_descriptor :
      compact_boxer_runtime_descriptor :=
    PyCompactLong_SubtractClightCertificate.extracted_fast_boxer_runtime_descriptor.
  Definition extracted_fast_small_provider_descriptor :
      compact_small_provider_descriptor :=
    PyCompactLong_SubtractClightCertificate.extracted_fast_small_provider_descriptor.
  Definition extracted_fast_boxer_locals : compact_fast_boxer_locals :=
    PyCompactLong_SubtractClightCertificate.extracted_fast_boxer_locals.
  Definition extracted_generic_boxer_runtime_descriptor :
      compact_boxer_runtime_descriptor :=
    PyCompactLong_SubtractClightCertificate.extracted_generic_boxer_runtime_descriptor.
  Definition extracted_generic_small_provider_descriptor :
      compact_small_provider_descriptor :=
    PyCompactLong_SubtractClightCertificate.extracted_generic_small_provider_descriptor.
  Definition extracted_generic_large_writer_descriptor :
      compact_large_writer_descriptor :=
    PyCompactLong_SubtractClightCertificate.extracted_generic_large_writer_descriptor.
  Definition extracted_generic_large_boxer_descriptor :
      compact_large_boxer_descriptor :=
    PyCompactLong_SubtractClightCertificate.extracted_generic_large_boxer_descriptor.
  Definition extracted_generic_medium_locals :
      compact_generic_medium_locals :=
    PyCompactLong_SubtractClightCertificate.extracted_generic_medium_locals.
  Definition extracted_generic_boxer_locals : compact_generic_boxer_locals :=
    PyCompactLong_SubtractClightCertificate.extracted_generic_boxer_locals.
  Definition extracted_fast_runtime_freelist_pop_ints_globalenv_binding :=
    PyCompactLong_SubtractClightCertificate.extracted_fast_runtime_freelist_pop_ints_globalenv_binding.
  Definition extracted_fast_runtime_object_malloc_globalenv_binding :=
    PyCompactLong_SubtractClightCertificate.extracted_fast_runtime_object_malloc_globalenv_binding.
  Definition extracted_fast_runtime_object_init_long_globalenv_binding :=
    PyCompactLong_SubtractClightCertificate.extracted_fast_runtime_object_init_long_globalenv_binding.
  Definition extracted_generic_runtime_freelist_pop_ints_globalenv_binding :=
    PyCompactLong_SubtractClightCertificate.extracted_generic_runtime_freelist_pop_ints_globalenv_binding.
  Definition extracted_generic_runtime_object_malloc_globalenv_binding :=
    PyCompactLong_SubtractClightCertificate.extracted_generic_runtime_object_malloc_globalenv_binding.
  Definition extracted_generic_runtime_object_init_long_globalenv_binding :=
    PyCompactLong_SubtractClightCertificate.extracted_generic_runtime_object_init_long_globalenv_binding.
  Definition extracted_generic_runtime_long_alloc_two_digits_globalenv_binding :=
    PyCompactLong_SubtractClightCertificate.extracted_generic_runtime_long_alloc_two_digits_globalenv_binding.
  Definition extracted_generic_runtime_no_memory_globalenv_binding :=
    PyCompactLong_SubtractClightCertificate.extracted_generic_runtime_no_memory_globalenv_binding.
  Definition extracted_clight_operation_agreement :=
    PyCompactLong_SubtractClightCertificate.PyCompactLong_Subtract_clight_shape_guarded_generic_agreement.

  Definition fast_operation : compact_binary_operation :=
    cbd_operation
      (ccbp_fast_descriptor extracted_checked_clight_pair).
  Definition generic_operation : compact_binary_operation :=
    cbd_operation
      (ccbp_generic_descriptor extracted_checked_clight_pair).

  Theorem extracted_operation_agreement :
    forall left right,
      denote_compact_binary fast_operation left right =
      denote_compact_binary generic_operation left right.
  Proof.
    intros left right.
    unfold fast_operation, generic_operation,
      extracted_checked_clight_pair.
    exact (PyCompactLong_SubtractClightCertificate.PyCompactLong_Subtract_clight_shape_guarded_generic_agreement left right).
  Qed.

  Inductive VisibleObservation : Type :=
  | CompactValue (payload : Z)
  | CompactNullError.

  Definition observed_input_count (_ : VisibleObservation) : nat := 2%nat.
  Definition observed_output_count (observation : VisibleObservation) : nat :=
    match observation with
    | CompactValue _ => 1%nat
    | CompactNullError => 0%nat
    end.

  Definition project_generic_observation
      (observation : compact_binary_observation) : VisibleObservation :=
    match observation with
    | CBOValue payload => CompactValue payload
    | CBOFallback => CompactNullError
    end.

  (** This is the vertical bridge from the source-bound tagged carrier to the
      raw object-pointer-or-NULL values returned by the normalized Clight
      boxers.  Ownership tags may differ, but no Python-visible observation
      in this proof can inspect them. *)
  Theorem extracted_normalized_pointer_is_stackref_observation :
    compact_stackref_observe CompactStackRefNull = Values.Vnullptr /\
    forall pointer ownership_tag,
      compact_stackref_observe
        (CompactStackRefObject pointer ownership_tag) = pointer.
  Proof.
    destruct extracted_stackref_observation_normalization
      as (Hnull & Hborrow & Hmortal & Hsteal).
    split.
    - exact Hnull.
    - intros pointer ownership_tag.
      exact (Hsteal pointer ownership_tag).
  Qed.

  Definition Outcome : Type := VisibleObservation -> Prop.
  Definition contextual_refinement (left right : Outcome) : Prop :=
    forall observation, left observation -> right observation.

  Definition fast_clight_descriptor : compact_binary_descriptor :=
    ccbp_fast_descriptor extracted_checked_clight_pair.
  Definition generic_clight_descriptor : compact_binary_descriptor :=
    ccbp_generic_descriptor extracted_checked_clight_pair.
  Definition fast_clight_function : function :=
    ccbp_fast_function extracted_checked_clight_pair.
  Definition generic_clight_function : function :=
    ccbp_generic_function extracted_checked_clight_pair.

  Definition fast_clight_ge : genv :=
    PyCompactLong_SubtractClightCertificate.extracted_fast_globalenv.
  Definition generic_clight_ge : genv :=
    PyCompactLong_SubtractClightCertificate.extracted_generic_globalenv.
  Definition output_observer_ge : genv :=
    PyCompactLong_SubtractClightCertificate.extracted_output_observer_globalenv.
  Definition output_observer_call_descriptor :
      compact_observer_call_descriptor :=
    PyCompactLong_SubtractClightCertificate.extracted_output_observer_call_descriptor.

  Definition fast_input_c_value_relation : compact_c_value_relation :=
    @compact_decoder_observation_relation Clight.function_entry2 fast_clight_ge
      fast_clight_descriptor.

  Definition generic_input_c_value_relation : compact_c_value_relation :=
    @compact_decoder_observation_relation Clight.function_entry2 generic_clight_ge
      generic_clight_descriptor.

  Definition output_c_value_relation : compact_c_value_relation :=
    compact_c_value_relation_union
      (@compact_small_provider_relation fast_clight_ge
        extracted_fast_small_provider_descriptor)
      (compact_c_value_relation_union
        (@compact_small_provider_relation generic_clight_ge
          extracted_generic_small_provider_descriptor)
        (compact_c_value_relation_union compact_medium_memory_relation
          (compact_c_value_relation_union compact_large_memory_relation
            (@compact_output_observation_relation Clight.function_entry2
              output_observer_ge output_observer_call_descriptor)))).

  Lemma output_c_value_relation_nonnull :
    compact_c_value_relation_nonnull output_c_value_relation.
  Proof.
    unfold output_c_value_relation.
    eapply compact_c_value_relation_union_nonnull.
    - exact (@compact_small_provider_relation_nonnull fast_clight_ge
        extracted_fast_small_provider_descriptor).
    - eapply compact_c_value_relation_union_nonnull.
      + exact (@compact_small_provider_relation_nonnull generic_clight_ge
          extracted_generic_small_provider_descriptor).
      + eapply compact_c_value_relation_union_nonnull.
        * exact compact_medium_memory_relation_nonnull.
        * eapply compact_c_value_relation_union_nonnull.
          -- exact compact_large_memory_relation_nonnull.
          -- exact (@compact_output_observation_relation_nonnull
              Clight.function_entry2 output_observer_ge
              output_observer_call_descriptor).
  Qed.

  (** On the guard-selected route, a state contains three concrete Clight
      executions and their actual C return values.  A return value is bound to
      the corresponding [exec_stmt] outcome and is projected mechanically to
      value-vs-NULL; no helper denotation or caller-selected observation is
      present.  Direct generic shares the fast initial memory, and fallback
      generic starts in the fast final memory.  Common kernel lemmas derive
      both internal boxer body contracts from the canonical Clight bodies,
      the Clight-proved small-table provider, medium and
      two-digit large writers, the internal large boxer, and the Clight
      pointer-cast theorem; no per-helper result meaning is accepted here. A
      resource-abstracted upper semantics uses their C-derived contracts
      directly and therefore does not ask a caller to couple independent
      allocator executions. *)
  Record State : Type := {
    runtime_guard : bool;
    left_payload : Z;
    right_payload : Z;
    clight_initial_memory : Memory.Mem.mem;
    fast_clight_execution :
      forall guard_evidence : runtime_guard = true,
        @compact_binary_named_execution Clight.function_entry2 fast_clight_ge
          fast_clight_function fast_clight_descriptor
          fast_input_c_value_relation
          left_payload right_payload clight_initial_memory;
    direct_generic_clight_execution :
      forall guard_evidence : runtime_guard = true,
        @compact_binary_direct_execution Clight.function_entry2 generic_clight_ge
          generic_clight_function generic_clight_descriptor
          generic_input_c_value_relation
          left_payload right_payload clight_initial_memory;
    fallback_generic_clight_execution :
      forall guard_evidence : runtime_guard = true,
        @compact_binary_direct_execution Clight.function_entry2 generic_clight_ge
          generic_clight_function generic_clight_descriptor
          generic_input_c_value_relation
          left_payload right_payload
          (cbne_final_memory (fast_clight_execution guard_evidence));
    fast_clight_result : Values.val;
    direct_generic_clight_result : Values.val;
    fallback_generic_clight_result : Values.val;
    fast_clight_result_binding :
      forall guard_evidence : runtime_guard = true,
        cbne_outcome (fast_clight_execution guard_evidence) =
          ClightBigstep.Out_return
            (Some (fast_clight_result, tulong));
    direct_generic_clight_result_binding :
      forall guard_evidence : runtime_guard = true,
        cbde_outcome
          (direct_generic_clight_execution guard_evidence) =
          ClightBigstep.Out_return
            (Some (direct_generic_clight_result, tulong));
    fallback_generic_clight_result_binding :
      forall guard_evidence : runtime_guard = true,
        cbde_outcome
          (fallback_generic_clight_execution guard_evidence) =
          ClightBigstep.Out_return
            (Some (fallback_generic_clight_result, tulong));
    opaque_generic_outside_guard : Outcome;
  }.

  Lemma extracted_fast_boxer_locals_well_formed :
      compact_fast_boxer_locals_well_formed extracted_fast_boxer_locals.
  Proof.
    unfold extracted_fast_boxer_locals,
      PyCompactLong_SubtractClightCertificate.extracted_fast_boxer_locals,
      compact_fast_boxer_locals_well_formed.
    cbn. repeat split; discriminate.
  Qed.

  Definition fast_small_provider_internal_output_contract :
      @compact_internal_unary_provider_result_spec Clight.function_entry2
        fast_clight_ge extracted_fast_small_provider_function
        output_c_value_relation.
  Proof.
    intros m machine mathematical trace m' result Hsigned Hcall.
    unfold extracted_fast_small_provider_function,
      PyCompactLong_SubtractClightCertificate.extracted_fast_small_provider_function in Hcall.
    rewrite PyCompactLong_SubtractClightCertificate.extracted_fast_small_provider_clight_shape in Hcall.
    destruct (@compact_small_provider_internal_result_from_clight
      fast_clight_ge extracted_fast_small_provider_descriptor
      m machine mathematical trace m' result Hsigned Hcall)
      as [Hnull | [Hnonnull Hrepresents]].
    - left. exact Hnull.
    - right. split; [exact Hnonnull |].
      unfold output_c_value_relation, compact_c_value_relation_union.
      left. exact Hrepresents.
  Defined.

  Definition fast_small_provider_atom_contract :
      @compact_unary_box_atom_spec Clight.function_entry2 fast_clight_ge
        extracted_fast_boxer_runtime_descriptor
        (cbrd_get_small extracted_fast_boxer_runtime_descriptor)
        (cfbl_payload extracted_fast_boxer_locals)
        (cfbl_t1 extracted_fast_boxer_locals)
        output_c_value_relation :=
    @compact_internal_unary_provider_result_spec_lifts_to_atom
      Clight.function_entry2 fast_clight_ge
      extracted_fast_boxer_runtime_descriptor
      (cbrd_get_small extracted_fast_boxer_runtime_descriptor)
      (cfbl_payload extracted_fast_boxer_locals)
      (cfbl_t1 extracted_fast_boxer_locals)
      extracted_fast_small_provider_function output_c_value_relation
      extracted_fast_small_provider_globalenv_binding
      fast_small_provider_internal_output_contract.

  Definition fast_medium_classifier_internal_contract :
      @compact_internal_medium_classifier_result_spec
        Clight.function_entry2 fast_clight_ge
        extracted_fast_medium_classifier_function.
  Proof.
    change (@compact_internal_medium_classifier_result_spec
      Clight.function_entry2 fast_clight_ge
      PyCompactLong_SubtractClightCertificate.extracted_fast_medium_classifier_function).
    exact (compact_medium_classifier_internal_result_from_clight
      fast_clight_ge
      PyCompactLong_SubtractClightCertificate.extracted_fast_medium_classifier_descriptor).
  Defined.

  Definition fast_medium_classifier_atom_contract :
      @compact_medium_classifier_atom_spec Clight.function_entry2
        fast_clight_ge extracted_fast_boxer_runtime_descriptor
        (cfbl_payload extracted_fast_boxer_locals)
        (cfbl_t3 extracted_fast_boxer_locals) :=
    @compact_internal_medium_classifier_result_spec_lifts_to_atom
      Clight.function_entry2 fast_clight_ge
      extracted_fast_boxer_runtime_descriptor
      (cfbl_payload extracted_fast_boxer_locals)
      (cfbl_t3 extracted_fast_boxer_locals)
      extracted_fast_medium_classifier_function
      extracted_fast_medium_classifier_globalenv_binding
      fast_medium_classifier_internal_contract.

  Definition fast_medium_writer_internal_output_contract :
      @compact_internal_medium_writer_result_spec Clight.function_entry2
        fast_clight_ge extracted_fast_medium_writer_function
        output_c_value_relation.
  Proof.
    intros m pointer machine mathematical trace m' result
      Hsigned Hcompact Hcall.
    unfold output_c_value_relation, compact_c_value_relation_union.
    right. right. left.
    unfold fast_clight_ge, extracted_fast_medium_writer_function in Hcall.
    eapply PyCompactLong_SubtractClightCertificate.extracted_fast_medium_writer_internal_memory_contract;
      eauto.
  Defined.

  Definition fast_medium_writer_atom_contract :
      @compact_guarded_write_medium_atom_spec Clight.function_entry2
        fast_clight_ge extracted_fast_boxer_runtime_descriptor
        (cfbl_value extracted_fast_boxer_locals)
        (cfbl_payload extracted_fast_boxer_locals)
        output_c_value_relation :=
    @compact_internal_medium_writer_result_spec_lifts_to_guarded_atom
      Clight.function_entry2 fast_clight_ge
      extracted_fast_boxer_runtime_descriptor
      (cfbl_value extracted_fast_boxer_locals)
      (cfbl_payload extracted_fast_boxer_locals)
      extracted_fast_medium_writer_function output_c_value_relation
      extracted_fast_medium_writer_globalenv_binding
      fast_medium_writer_internal_output_contract.

  Definition fast_internal_boxer_result_contract (s : State) :
      @compact_internal_boxer_result_spec
        Clight.function_entry2 fast_clight_ge
        extracted_fast_boxer_function output_c_value_relation.
  Proof.
    unfold extracted_fast_boxer_function.
    rewrite PyCompactLong_SubtractClightCertificate.extracted_fast_boxer_clight_shape.
    eapply (@compact_fast_internal_boxer_result_spec_from_clight
      fast_clight_ge extracted_fast_boxer_runtime_descriptor
      extracted_fast_boxer_locals output_c_value_relation).
    - exact extracted_fast_boxer_locals_well_formed.
    - exact output_c_value_relation_nonnull.
    - exact fast_small_provider_atom_contract.
    - exact fast_medium_classifier_atom_contract.
    - exact fast_medium_writer_atom_contract.
    - exact (@compact_pointer_projection_atom_spec_from_clight
        fast_clight_ge extracted_fast_boxer_runtime_descriptor
        output_c_value_relation).
  Defined.

  Lemma extracted_generic_medium_locals_well_formed :
      compact_generic_medium_locals_well_formed
        extracted_generic_medium_locals.
  Proof.
    unfold extracted_generic_medium_locals,
      PyCompactLong_SubtractClightCertificate.extracted_generic_medium_locals,
      compact_generic_medium_locals_well_formed.
    cbn. repeat split; discriminate.
  Qed.

  Lemma extracted_generic_boxer_locals_well_formed :
      compact_generic_boxer_locals_well_formed
        extracted_generic_boxer_locals.
  Proof.
    unfold extracted_generic_boxer_locals,
      PyCompactLong_SubtractClightCertificate.extracted_generic_boxer_locals,
      compact_generic_boxer_locals_well_formed.
    cbn. repeat split; discriminate.
  Qed.

  Definition generic_small_provider_internal_output_contract :
      @compact_internal_unary_provider_result_spec Clight.function_entry2
        generic_clight_ge extracted_generic_small_provider_function
        output_c_value_relation.
  Proof.
    intros m machine mathematical trace m' result Hsigned Hcall.
    unfold extracted_generic_small_provider_function,
      PyCompactLong_SubtractClightCertificate.extracted_generic_small_provider_function in Hcall.
    rewrite PyCompactLong_SubtractClightCertificate.extracted_generic_small_provider_clight_shape in Hcall.
    destruct (@compact_small_provider_internal_result_from_clight
      generic_clight_ge extracted_generic_small_provider_descriptor
      m machine mathematical trace m' result Hsigned Hcall)
      as [Hnull | [Hnonnull Hrepresents]].
    - left. exact Hnull.
    - right. split; [exact Hnonnull |].
      unfold output_c_value_relation, compact_c_value_relation_union.
      right. left. exact Hrepresents.
  Defined.

  Definition generic_small_provider_atom_contract :
      @compact_unary_box_atom_spec Clight.function_entry2 generic_clight_ge
        extracted_generic_boxer_runtime_descriptor
        (cbrd_get_small extracted_generic_boxer_runtime_descriptor)
        (cgbl_payload extracted_generic_boxer_locals)
        (cgbl_t1 extracted_generic_boxer_locals)
        output_c_value_relation :=
    @compact_internal_unary_provider_result_spec_lifts_to_atom
      Clight.function_entry2 generic_clight_ge
      extracted_generic_boxer_runtime_descriptor
      (cbrd_get_small extracted_generic_boxer_runtime_descriptor)
      (cgbl_payload extracted_generic_boxer_locals)
      (cgbl_t1 extracted_generic_boxer_locals)
      extracted_generic_small_provider_function output_c_value_relation
      extracted_generic_small_provider_globalenv_binding
      generic_small_provider_internal_output_contract.

  Definition generic_medium_classifier_internal_contract :
      @compact_internal_medium_classifier_result_spec
        Clight.function_entry2 generic_clight_ge
        extracted_generic_medium_classifier_function.
  Proof.
    change (@compact_internal_medium_classifier_result_spec
      Clight.function_entry2 generic_clight_ge
      PyCompactLong_SubtractClightCertificate.extracted_generic_medium_classifier_function).
    exact (compact_medium_classifier_internal_result_from_clight
      generic_clight_ge
      PyCompactLong_SubtractClightCertificate.extracted_generic_medium_classifier_descriptor).
  Defined.

  Definition generic_medium_classifier_atom_contract :
      @compact_medium_classifier_atom_spec Clight.function_entry2
        generic_clight_ge extracted_generic_boxer_runtime_descriptor
        (cgbl_payload extracted_generic_boxer_locals)
        (cgbl_t4 extracted_generic_boxer_locals) :=
    @compact_internal_medium_classifier_result_spec_lifts_to_atom
      Clight.function_entry2 generic_clight_ge
      extracted_generic_boxer_runtime_descriptor
      (cgbl_payload extracted_generic_boxer_locals)
      (cgbl_t4 extracted_generic_boxer_locals)
      extracted_generic_medium_classifier_function
      extracted_generic_medium_classifier_globalenv_binding
      generic_medium_classifier_internal_contract.

  Definition generic_medium_writer_internal_output_contract :
      @compact_internal_medium_writer_result_spec Clight.function_entry2
        generic_clight_ge extracted_generic_medium_writer_function
        output_c_value_relation.
  Proof.
    intros m pointer machine mathematical trace m' result
      Hsigned Hcompact Hcall.
    unfold output_c_value_relation, compact_c_value_relation_union.
    right. right. left.
    unfold generic_clight_ge, extracted_generic_medium_writer_function in Hcall.
    eapply PyCompactLong_SubtractClightCertificate.extracted_generic_medium_writer_internal_memory_contract;
      eauto.
  Defined.

  Definition generic_medium_writer_atom_contract :
      @compact_guarded_write_medium_atom_spec Clight.function_entry2
        generic_clight_ge extracted_generic_boxer_runtime_descriptor
        (cgml_value extracted_generic_medium_locals)
        (cgml_payload extracted_generic_medium_locals)
        output_c_value_relation :=
    @compact_internal_medium_writer_result_spec_lifts_to_guarded_atom
      Clight.function_entry2 generic_clight_ge
      extracted_generic_boxer_runtime_descriptor
      (cgml_value extracted_generic_medium_locals)
      (cgml_payload extracted_generic_medium_locals)
      extracted_generic_medium_writer_function output_c_value_relation
      extracted_generic_medium_writer_globalenv_binding
      generic_medium_writer_internal_output_contract.

  Definition generic_medium_internal_boxer_result_contract (s : State) :
      @compact_internal_guarded_boxer_result_spec
        Clight.function_entry2 generic_clight_ge
        extracted_generic_medium_boxer_function output_c_value_relation.
  Proof.
    unfold extracted_generic_medium_boxer_function.
    rewrite PyCompactLong_SubtractClightCertificate.extracted_generic_medium_clight_shape.
    eapply (@compact_generic_medium_internal_boxer_result_spec_from_clight
      generic_clight_ge extracted_generic_boxer_runtime_descriptor
      extracted_generic_medium_locals output_c_value_relation).
    - exact extracted_generic_medium_locals_well_formed.
    - exact output_c_value_relation_nonnull.
    - exact generic_medium_writer_atom_contract.
  Defined.

  Definition generic_medium_provider_atom_contract (s : State) :
      @compact_guarded_unary_box_atom_spec Clight.function_entry2 generic_clight_ge
        extracted_generic_boxer_runtime_descriptor
        (cbrd_long_from_medium extracted_generic_boxer_runtime_descriptor)
        (cgbl_payload extracted_generic_boxer_locals)
        (cgbl_t3 extracted_generic_boxer_locals)
        output_c_value_relation :=
    @compact_internal_guarded_boxer_result_spec_lifts_to_unary_atom
      Clight.function_entry2 generic_clight_ge
      extracted_generic_boxer_runtime_descriptor
      (cbrd_long_from_medium extracted_generic_boxer_runtime_descriptor)
      (cgbl_payload extracted_generic_boxer_locals)
      (cgbl_t3 extracted_generic_boxer_locals)
      extracted_generic_medium_boxer_function output_c_value_relation
      extracted_generic_medium_boxer_globalenv_binding
      (generic_medium_internal_boxer_result_contract s).

  Definition generic_large_writer_internal_output_contract :
      @compact_internal_large_writer_result_spec Clight.function_entry2
        generic_clight_ge extracted_generic_large_writer_function
        output_c_value_relation.
  Proof.
    intros m pointer machine mathematical trace m' result
      Hsigned Htwo Hlarge Hcall.
    unfold output_c_value_relation, compact_c_value_relation_union.
    right. right. right. left.
    unfold generic_clight_ge, extracted_generic_large_writer_function in Hcall.
    eapply PyCompactLong_SubtractClightCertificate.extracted_generic_large_writer_internal_memory_contract;
      eauto.
  Defined.

  Definition generic_large_writer_atom_contract :
      @compact_guarded_write_large_atom_spec Clight.function_entry2
        generic_clight_ge extracted_generic_large_boxer_descriptor
        output_c_value_relation :=
    @compact_internal_large_writer_result_spec_lifts_to_guarded_atom
      Clight.function_entry2 generic_clight_ge
      extracted_generic_large_boxer_descriptor
      extracted_generic_large_writer_function output_c_value_relation
      extracted_generic_large_writer_globalenv_binding
      generic_large_writer_internal_output_contract.

  Definition generic_large_internal_boxer_result_contract :
      @compact_internal_large_boxer_result_spec
        Clight.function_entry2 generic_clight_ge
        extracted_generic_large_boxer_function output_c_value_relation.
  Proof.
    unfold extracted_generic_large_boxer_function.
    eapply (@compact_large_boxer_internal_result_from_clight
      Clight.function_entry2 generic_clight_ge
      extracted_generic_large_boxer_descriptor
      output_c_value_relation).
    - exact PyCompactLong_SubtractClightCertificate.extracted_generic_large_boxer_identifiers_well_formed.
    - exact output_c_value_relation_nonnull.
    - exact generic_large_writer_atom_contract.
  Defined.

  Definition generic_large_provider_atom_contract :
      @compact_large_unary_box_atom_spec Clight.function_entry2
        generic_clight_ge extracted_generic_boxer_runtime_descriptor
        (cbrd_long_from_large extracted_generic_boxer_runtime_descriptor)
        (cgbl_payload extracted_generic_boxer_locals)
        (cgbl_t5 extracted_generic_boxer_locals)
        output_c_value_relation :=
    @compact_internal_large_boxer_result_spec_lifts_to_unary_atom
      Clight.function_entry2 generic_clight_ge
      extracted_generic_boxer_runtime_descriptor
      (cbrd_long_from_large extracted_generic_boxer_runtime_descriptor)
      (cgbl_payload extracted_generic_boxer_locals)
      (cgbl_t5 extracted_generic_boxer_locals)
      extracted_generic_large_boxer_function output_c_value_relation
      extracted_generic_large_boxer_globalenv_binding
      generic_large_internal_boxer_result_contract.

  Definition generic_internal_boxer_result_contract (s : State) :
      @compact_internal_boxer_result_spec
        Clight.function_entry2 generic_clight_ge
        extracted_generic_boxer_function output_c_value_relation.
  Proof.
    unfold extracted_generic_boxer_function.
    rewrite PyCompactLong_SubtractClightCertificate.extracted_generic_boxer_clight_shape.
    eapply (@compact_generic_internal_boxer_result_spec_from_clight
      generic_clight_ge extracted_generic_boxer_runtime_descriptor
      extracted_generic_boxer_locals output_c_value_relation).
    - exact extracted_generic_boxer_locals_well_formed.
    - exact generic_small_provider_atom_contract.
    - exact generic_medium_classifier_atom_contract.
    - exact (generic_medium_provider_atom_contract s).
    - exact generic_large_provider_atom_contract.
    - exact (@compact_pointer_projection_atom_spec_from_clight
        generic_clight_ge extracted_generic_boxer_runtime_descriptor
        output_c_value_relation).
  Defined.

  Definition fast_boxer_observation_contract (s : State) :
      @compact_boxer_atom_spec Clight.function_entry2 fast_clight_ge
        fast_clight_descriptor output_c_value_relation :=
    @compact_internal_boxer_result_spec_lifts_to_call
      Clight.function_entry2 fast_clight_ge
      fast_clight_descriptor extracted_fast_boxer_function
      output_c_value_relation extracted_fast_boxer_globalenv_binding
      (fast_internal_boxer_result_contract s).

  Definition generic_boxer_observation_contract (s : State) :
      @compact_direct_boxer_atom_spec Clight.function_entry2 generic_clight_ge
        generic_clight_descriptor output_c_value_relation :=
    @compact_internal_boxer_result_spec_lifts_to_direct_call
      Clight.function_entry2 generic_clight_ge
      generic_clight_descriptor extracted_generic_boxer_function
      output_c_value_relation extracted_generic_boxer_globalenv_binding
      (generic_internal_boxer_result_contract s).

  Definition fast_action_observation (s : State) :
      compact_binary_observation :=
    compact_result_observation (fast_clight_result s)
      (denote_compact_binary fast_operation
        (left_payload s) (right_payload s)).
  Definition fallback_generic_action_observation (s : State) :
      compact_binary_observation :=
    compact_result_observation (fallback_generic_clight_result s)
      (denote_compact_binary generic_operation
        (left_payload s) (right_payload s)).
  Definition generic_action_observation (s : State) :
      compact_binary_observation :=
    compact_result_observation (direct_generic_clight_result s)
      (denote_compact_binary generic_operation
        (left_payload s) (right_payload s)).

  Lemma extracted_fast_clight_observed_contract :
    forall s (Hguard : runtime_guard s = true),
      exists result,
        cbne_outcome (fast_clight_execution s Hguard) =
          ClightBigstep.Out_return (Some (result, tulong)) /\
        compact_binary_return_observes
          output_c_value_relation
          (cbne_final_memory (fast_clight_execution s Hguard)) result
          (denote_compact_binary fast_operation
            (left_payload s) (right_payload s))
          (fast_action_observation s) /\
        compact_binary_contract fast_operation
          (left_payload s) (right_payload s)
          (fast_action_observation s).
  Proof.
    intros s Hguard.
    destruct (@compact_named_execution_builds_observed_contract
      Clight.function_entry2 fast_clight_ge
      fast_clight_function fast_clight_descriptor
      fast_input_c_value_relation output_c_value_relation
      (left_payload s) (right_payload s)
      (clight_initial_memory s) (fast_clight_execution s Hguard)
      (extracted_fast_clight_contract
        Clight.function_entry2 fast_clight_ge)
      (@compact_decoder_observation_relation_establishes_atom_spec
        Clight.function_entry2 fast_clight_ge
        fast_clight_descriptor)
      (fast_boxer_observation_contract s))
      as (result & Houtcome & Hobservation & Hcontract).
    pose proof (fast_clight_result_binding s Hguard) as Hbound.
    rewrite Houtcome in Hbound.
    inversion Hbound; subst result.
    exists (fast_clight_result s). repeat split; assumption.
  Qed.

  Lemma extracted_direct_generic_clight_observed_contract :
    forall s (Hguard : runtime_guard s = true),
      exists result,
        cbde_outcome
          (direct_generic_clight_execution s Hguard) =
          ClightBigstep.Out_return (Some (result, tulong)) /\
        compact_binary_return_observes
          output_c_value_relation
          (cbde_final_memory
            (direct_generic_clight_execution s Hguard)) result
          (denote_compact_binary generic_operation
            (left_payload s) (right_payload s))
          (generic_action_observation s) /\
        compact_binary_contract generic_operation
          (left_payload s) (right_payload s)
          (generic_action_observation s).
  Proof.
    intros s Hguard.
    destruct (@compact_direct_execution_builds_observed_contract
      Clight.function_entry2 generic_clight_ge
      generic_clight_function generic_clight_descriptor
      generic_input_c_value_relation output_c_value_relation
      (left_payload s) (right_payload s)
      (clight_initial_memory s)
      (direct_generic_clight_execution s Hguard)
      (extracted_generic_clight_contract
        Clight.function_entry2 generic_clight_ge)
      (@compact_decoder_observation_relation_establishes_atom_spec
        Clight.function_entry2 generic_clight_ge
        generic_clight_descriptor)
      (generic_boxer_observation_contract s))
      as (result & Houtcome & Hobservation & Hcontract).
    pose proof (direct_generic_clight_result_binding s Hguard) as Hbound.
    rewrite Houtcome in Hbound.
    inversion Hbound; subst result.
    exists (direct_generic_clight_result s). repeat split; assumption.
  Qed.

  Lemma extracted_fallback_generic_clight_observed_contract :
    forall s (Hguard : runtime_guard s = true),
      exists result,
        cbde_outcome
          (fallback_generic_clight_execution s Hguard) =
          ClightBigstep.Out_return (Some (result, tulong)) /\
        compact_binary_return_observes
          output_c_value_relation
          (cbde_final_memory
            (fallback_generic_clight_execution s Hguard)) result
          (denote_compact_binary generic_operation
            (left_payload s) (right_payload s))
          (fallback_generic_action_observation s) /\
        compact_binary_contract generic_operation
          (left_payload s) (right_payload s)
          (fallback_generic_action_observation s).
  Proof.
    intros s Hguard.
    destruct (@compact_direct_execution_builds_observed_contract
      Clight.function_entry2 generic_clight_ge
      generic_clight_function generic_clight_descriptor
      generic_input_c_value_relation output_c_value_relation
      (left_payload s) (right_payload s)
      (cbne_final_memory (fast_clight_execution s Hguard))
      (fallback_generic_clight_execution s Hguard)
      (extracted_generic_clight_contract
        Clight.function_entry2 generic_clight_ge)
      (@compact_decoder_observation_relation_establishes_atom_spec
        Clight.function_entry2 generic_clight_ge
        generic_clight_descriptor)
      (generic_boxer_observation_contract s))
      as (result & Houtcome & Hobservation & Hcontract).
    pose proof (fallback_generic_clight_result_binding s Hguard) as Hbound.
    rewrite Houtcome in Hbound.
    inversion Hbound; subst result.
    exists (fallback_generic_clight_result s). repeat split; assumption.
  Qed.

  Lemma extracted_fast_action_contract :
    forall s (Hguard : runtime_guard s = true),
      compact_binary_contract fast_operation
        (left_payload s) (right_payload s) (fast_action_observation s).
  Proof.
    intros s Hguard.
    destruct (extracted_fast_clight_observed_contract s Hguard)
      as (result & Houtcome & Hobservation & Hcontract).
    exact Hcontract.
  Qed.

  Lemma extracted_generic_action_contract :
    forall s (Hguard : runtime_guard s = true),
      compact_binary_contract generic_operation
        (left_payload s) (right_payload s) (generic_action_observation s).
  Proof.
    intros s Hguard.
    destruct (extracted_direct_generic_clight_observed_contract s Hguard)
      as (result & Houtcome & Hobservation & Hcontract).
    exact Hcontract.
  Qed.

  Lemma extracted_fallback_generic_action_contract :
    forall s (Hguard : runtime_guard s = true),
      compact_binary_contract generic_operation
        (left_payload s) (right_payload s)
        (fallback_generic_action_observation s).
  Proof.
    intros s Hguard.
    destruct (extracted_fallback_generic_clight_observed_contract s Hguard)
      as (result & Houtcome & Hobservation & Hcontract).
    exact Hcontract.
  Qed.

  Definition extracted_guard (s : State) : bool := runtime_guard s.
  Definition extracted_fast_path_precondition (s : State) : Prop :=
    compact_payload (left_payload s) /\
    compact_payload (right_payload s).

  (** The selected generic meaning retains the Python-visible value and
      MemoryError alternatives while abstracting which allocation attempt an
      external resource oracle chooses to fail.  The operation and both
      alternatives are obtained from the checked generic C contract. *)
  Definition extracted_selected_generic (s : State) : Outcome :=
    fun observation =>
      exists generic_observation,
        compact_binary_contract generic_operation
          (left_payload s) (right_payload s) generic_observation /\
        observation = project_generic_observation generic_observation.

  Definition extracted_fallback_generic (s : State) : Outcome :=
    fun observation =>
      observation =
        project_generic_observation
          (fallback_generic_action_observation s).

  Definition extracted_specialized (s : State) : Outcome :=
    fun observation =>
      observation = project_generic_observation
        (compact_binary_dispatch_observation
          (fast_action_observation s)
          (fallback_generic_action_observation s)).

  Definition extracted_generic (s : State) : Outcome :=
    if runtime_guard s
    then extracted_selected_generic s
    else opaque_generic_outside_guard s.

  Definition extracted_deopt (s : State) : State := s.

  Theorem extracted_guard_sufficient :
    forall s,
      extracted_guard s = true ->
      extracted_fast_path_precondition s.
  Proof.
    intros s Hguard.
    unfold extracted_guard in Hguard.
    split.
    - exact (cbne_left_compact (fast_clight_execution s Hguard)).
    - exact (cbne_right_compact (fast_clight_execution s Hguard)).
  Qed.

  Lemma extracted_resource_abstracted_dispatch_contract :
    forall s (Hguard : runtime_guard s = true),
      compact_binary_contract generic_operation
        (left_payload s) (right_payload s)
        (compact_binary_dispatch_observation
        (fast_action_observation s)
        (fallback_generic_action_observation s)).
  Proof.
    intros s Hguard.
    apply (compact_binary_resource_abstracted_dispatch_contract
      fast_operation generic_operation
      (left_payload s) (right_payload s)).
    - exact (extracted_fast_action_contract s Hguard).
    - exact (extracted_fallback_generic_action_contract s Hguard).
    - apply extracted_operation_agreement.
  Qed.

  (** The actual direct generic Clight execution is one member of the selected
      resource-abstracted generic meaning.  This keeps the abstraction tied to
      C evidence rather than introducing a handwritten generic denotation. *)
  Theorem extracted_concrete_generic_refines_selected_spec :
    forall s (Hguard : runtime_guard s = true) observation,
      observation =
        project_generic_observation (generic_action_observation s) ->
      extracted_selected_generic s observation.
  Proof.
    intros s Hguard observation Hobservation.
    exists (generic_action_observation s). split.
    - exact (extracted_generic_action_contract s Hguard).
    - exact Hobservation.
  Qed.

  Theorem extracted_selected_fast_generic_agreement :
    forall s (Hguard : runtime_guard s = true),
      contextual_refinement
        (extracted_specialized s) (extracted_selected_generic s).
  Proof.
    intros s Hguard observation Hobservation.
    unfold extracted_specialized in Hobservation.
    unfold extracted_selected_generic.
    exists (compact_binary_dispatch_observation
      (fast_action_observation s)
      (fallback_generic_action_observation s)).
    split.
    - exact (extracted_resource_abstracted_dispatch_contract s Hguard).
    - exact Hobservation.
  Qed.

  Theorem extracted_guard_selected_generic_route :
    forall s,
      extracted_guard s = true ->
      contextual_refinement
        (extracted_selected_generic s) (extracted_generic s).
  Proof.
    intros s Hguard observation Hobservation.
    unfold extracted_guard in Hguard.
    unfold extracted_generic.
    rewrite Hguard. exact Hobservation.
  Qed.

  Theorem extracted_guarded_refinement :
    forall s,
      extracted_guard s = true ->
      contextual_refinement
        (extracted_specialized s) (extracted_generic s).
  Proof.
    intros s Hguard observation Hobservation.
    unfold extracted_guard in Hguard.
    apply (extracted_guard_selected_generic_route s Hguard observation).
    apply (extracted_selected_fast_generic_agreement s Hguard observation).
    exact Hobservation.
  Qed.

  Theorem extracted_deopt_preservation :
    forall s,
      extracted_guard s = false ->
      contextual_refinement
        (extracted_generic (extracted_deopt s))
        (extracted_generic s).
  Proof.
    intros s _ observation Hobservation.
    unfold extracted_deopt. exact Hobservation.
  Qed.

  Definition extracted_semantics : CPythonSpecialization.Semantics :=
    {| CPythonSpecialization.State := State;
       CPythonSpecialization.Outcome := Outcome;
       CPythonSpecialization.guard := extracted_guard;
       CPythonSpecialization.fast_path_precondition :=
         extracted_fast_path_precondition;
       CPythonSpecialization.specialized := extracted_specialized;
       CPythonSpecialization.generic := extracted_generic;
       CPythonSpecialization.deopt := extracted_deopt;
       CPythonSpecialization.contextual_refinement :=
         contextual_refinement |}.

  Definition extracted_base_proof_obligations :
      CPythonSpecialization.ProofObligations extracted_semantics.
  Proof.
    constructor.
    - exact extracted_guard_sufficient.
    - exact extracted_guarded_refinement.
    - exact extracted_deopt_preservation.
  Defined.

  Definition extracted_proof_obligations :
      CPythonSpecialization.ProofObligations extracted_semantics :=
    CPythonEffectBridges.expose_selected_stage_obligations
      proof_binding_required_guard_obligations
      proof_binding_required_fast_obligations
      proof_binding_required_deopt_obligations
      extracted_base_proof_obligations.

  Definition extracted_dispatch (s : State) : Outcome :=
    CPythonSpecialization.dispatch extracted_semantics s.

  Theorem extracted_conditional_contextual_refinement :
    forall s,
      contextual_refinement
        (extracted_dispatch s) (extracted_generic s).
  Proof.
    intros s.
    exact (CPythonSpecialization.conditional_contextual_refinement
      extracted_semantics extracted_proof_obligations s).
  Qed.
End BinaryOpSubtractIntExtracted.

Print Assumptions BinaryOpSubtractIntExtracted.extracted_conditional_contextual_refinement.

(** Capability-parameterized intermediate proof bridges. *)
(** capability-bridge-plan-sha256: de6c29b1e25bdd9cf35aef19b48fffeaa10a75ca84b4104b2781c47aa7c0762a *)
Definition proof_binding_capability_bridge_plan_sha256 : string :=
  "de6c29b1e25bdd9cf35aef19b48fffeaa10a75ca84b4104b2781c47aa7c0762a".
Definition proof_binding_capability_bridge_sha256s : list string :=
  ["2779787b162af071d6991a4a8a7801e2103a20664c1d2f6ff955c810bfc2b761"; "84b06b1e1bd51fb3921449408f5bb74d5366f0774b2134d69e5a39e650312a40"; "6777d16afcfcc4cc7911cf7cb8007d07e53348de83052e746aea4803f302c79a"; "61ca08eaa028474c004d842d5687497ea1945958c03e06263b552e212fab0e2b"].
(** capability-bridge: guard-sufficiency <- guard-entails-action-domain,guard-entails-action-domain,guard-entails-action-domain; schema=proof-bridge.capability-conjunction.v1; sha256=2779787b162af071d6991a4a8a7801e2103a20664c1d2f6ff955c810bfc2b761 *)
(** capability-bridge: fast-generic-agreement <- direct; schema=proof-bridge.capability-conjunction.v1; sha256=84b06b1e1bd51fb3921449408f5bb74d5366f0774b2134d69e5a39e650312a40 *)
(** capability-bridge: effect-free-deopt <- direct; schema=proof-bridge.capability-conjunction.v1; sha256=6777d16afcfcc4cc7911cf7cb8007d07e53348de83052e746aea4803f302c79a *)
(** capability-bridge: conditional-dispatch-refinement <- effect-free-deopt,fast-generic-agreement,guard-sufficiency; schema=proof-bridge.conditional-dispatch.v1; sha256=61ca08eaa028474c004d842d5687497ea1945958c03e06263b552e212fab0e2b *)
Definition extracted_capability_bridge_composition :=
  @CPythonEffectBridges.typed_conditional_contextual_refinement.

(** Goal-directed proof binding.  The hash is computed after erasing opcode, family, uop, helper, and provenance names. *)
(** Automatically synthesized extraction adapter. *)
(** automatic-adapter-schema: effect-ir.semantic-atoms.v1 *)
(** automatic-adapter-sha256: b9aba5513aa61e17873074e6521ab8a4cba774c450fd77273ed7995f5c725894 *)
(** adapter-effect-ir-sha256: df8c1ffbe578feaa32867879c12af299a02665210b46e24e7bfe487edeaa6043 *)
(** semantic-binding-ir-sha256: 1308516935f3fb420dc686d8ba5cc499b7b00e7066a0823102018da6160b03f7 *)
(** helper-semantic-id: compcert.c-observation.exact-compact-int.subtract.result-or-fallback.v3 *)
(** helper-semantic-sha256: bc697444ebf979f7a4eaca29aedca461876ab200d8bbec43540095118d6151aa *)
(** proof-schema: proof-schema.conditional-dispatch.v1 *)
(** proof-goal-sha256: ab6fd0b6df17094a9a8af7ca447d89d71ab4bfc701c689dae3c4e39f7a228ff5 *)
Definition extracted_goal_directed_composition :=
  CPythonSpecialization.conditional_contextual_refinement.
