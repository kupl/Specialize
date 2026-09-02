(** The specialization installation path was checked against Python/specialize.c:2893 (_Py_Specialize_ToBool). *)
From CRIS.cpython_common Require Import Specialization.
(** Generated from [TO_BOOL_ALWAYS_TRUE] in CPython
    3.16.0a0 (87b120fdb58afd8f7cb79daa87122334e295b70c).  Only the
    to-bool-always-true-construction guard-selected generic route is materialized.  The
    action theorem compares Clight observations and derives the Boolean observation from typed source structure without a handwritten helper meaning. *)
From Stdlib Require Import Bool List String ZArith.
From compcert Require Import Clight ClightBigstep Events Integers Memory Maps Values.
From CRIS.cpython_common Require Import Specialization.
From CRISCompCert Require Import CompCertIdenticalActionObservation.
From ClightGenerated Require Import GuardedUnaryObservationClightCertificate GuardedUnaryStackCommitClightCertificate StackRefCleanupHelperClightCertificate FrameStackPointerHelperClightCertificate GeneratedUnaryFramePublicationClightCertificate.

Import ListNotations.
Open Scope string_scope.

(** Kernel-visible lower obligations selected from EffectIR. *)
Definition proof_binding_required_guard_obligations :
    list (CPythonEffectBridges.LowerObligationKind
      CPythonEffectBridges.GuardStage) :=
  nil.
Definition proof_binding_required_fast_obligations :
    list (CPythonEffectBridges.LowerObligationKind
      CPythonEffectBridges.FastStage) :=
  CPythonEffectBridges.CacheStabilityOrInvalidation :: CPythonEffectBridges.InstallerEstablishesCacheInvariant :: nil.
Definition proof_binding_required_deopt_obligations :
    list (CPythonEffectBridges.LowerObligationKind
      CPythonEffectBridges.DeoptStage) :=
  nil.
Module ToBoolAlwaysTrueExtracted.

  Definition proof_binding_source_rule_sha256 : string :=
    "5eed8303844fea0f38df1728781c14c567dd133e3a92eac76194524abcca55a6".
  Definition proof_binding_fast_action_kind : string :=
    "macro".
  Definition proof_binding_fast_action_uop : string :=
    "macro:TO_BOOL_ALWAYS_TRUE".
  Definition proof_binding_fast_action_helper : string :=
    "".
  Definition proof_binding_fast_action_operation : string :=
    "".
  Definition proof_binding_fast_action_body_sha256 : string :=
    "767e2120c66854e139f7388bb9c97f5ef3362c64e362a891fcd48047a14c3590".
  Definition proof_binding_action_precondition_facts_sha256 : string :=
    "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945".
  Definition proof_binding_guard_facts_sha256 : string :=
    "597e6e7e87d758d1d6228f6a01fb18e705a597a13c1327d74aa893a48202ee1a".
  Definition proof_binding_macro_parts_sha256 : string :=
    "f333d84f8f9954066f76096ff78c02e989cac4bc162a258dcbf37084e682a30b".
  Definition proof_binding_state_counter_access_facts_sha256 : string :=
    "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945".
  Definition proof_binding_predicate_semantic_ids : list string :=
    [].
  Definition proof_binding_predicate_semantic_sha256s : list string :=
    [].
  Definition proof_binding_predicate_semantic_contexts : list string :=
    [].
  Definition proof_binding_predicate_semantics_sha256 : string :=
    "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945".
  Definition proof_binding_fact_provenance_sha256 : string :=
    "a26a59a682097647ae0d593eb56d01b99739757bd2ee438ba7362befd80da8e3".

  Definition source_version : string :=
    "3.16.0a0".
  Definition source_commit : string := "87b120fdb58afd8f7cb79daa87122334e295b70c".
  Definition source_file : string := "Python/bytecodes.c".
  Definition source_line : nat := 598.
  Definition opcode_name : string := "TO_BOOL_ALWAYS_TRUE".
  Definition opcode_number : nat := 210.
  Definition family_name : string := "TO_BOOL".
  Definition deopt_target : string := "TO_BOOL".
  Definition semantic_operation_source_label : string :=
    "truth-test".
  Definition checked_c_semantic_boundary : string :=
    "constant-bool".
  Definition generic_path_semantic_sha256 : string :=
    "ea5fe9cf3a165071d4931affdddfc8504bafd27e12afb5328dff81612a807837".
  Definition generic_path_binding_sha256 : string :=
    "e43c639822257f52c47ef59dec93f7b2593b809223d2a6d903461c830d0bd106".
  Definition guarded_unary_observation_ir_grammar_id : string :=
    "guarded-unary-observation.boolean-term.v5".
  Definition guarded_unary_observation_ir_semantic_sha256 : string :=
    "12ea48397ec9cee5f75ef66e1f744392e1e052b6c9196578d5501d92c8346e7e".
  Definition guarded_unary_observation_ir_binding_sha256 : string :=
    "daa066330049e7e7018f60c3dc0d647b3923c114118b52171725644666f19845".
  Definition guarded_unary_observation_term_sha256 : string :=
    "5bf6c51237cbef68a4b92103d8f83027f284898e65b78e33a0c98e5b69f2e600".
  Definition compcert_evidence_id : string :=
    "473b1042bd037d250d889c9d32f2b7948dc99ab6fa70e9aa3e880421b119a5e1".
  Definition compcert_common_proof_sha256 : string :=
    "a55520367aa501b8e08e6bb1511ccaed1d43bf5e2d27f74621cf1097b0395737".
  Definition observation_model_id : string :=
    "cpython.guard-selected-unary-boolean-clight-observation.v17".
  Definition source_normalization_profile : string :=
    "cpython.guard-selected-unary-observation-ir-to-clight.v18".
  Definition canonical_postlude_profile : string :=
    "cpython.unary-truth.observable-consume1-canonical-bool.v1".
  Definition fast_macro_body_sha256 : string :=
    "767e2120c66854e139f7388bb9c97f5ef3362c64e362a891fcd48047a14c3590".
  Definition macro_effect_semantic_sha256 : string :=
    "e47f1d40022854f47e2a1e08994e76fc391a9537c2839bdb435eb05368c2cacb".
  Definition macro_effect_source_witness_sha256 : string :=
    "0f96268169111ff0d3e0c38d1f80e20296c2817292b3ea891838d192340e1301".
  Definition guarded_route_profile : string :=
    "cpython.guard+installer+context-frontier+selected-source-bindings.v2".
  Definition installer_source_sha256 : string :=
    "08d1dd881472185c858d951e82fbe6802d5a7419851b7109db8e7a3204e4ec62".
  Definition generated_unary_postlude_semantic_sha256 : string :=
    "88aaa6d49390a68312de8cf3addfe35cdd96f93d72209f33de914200013b9692".
  Definition generated_unary_postlude_source_witness_sha256 : string :=
    "2da8564d7716af420dc476ef8c7b59f5abdb4193b5d3c92e307fbfc8f689b3a0".
  Definition generated_unary_fast_target_sha256 : string :=
    "c1e2f111a88a2f416b34df1725626a00062cd1dc9c1e43d92099214b0654f637".
  Definition generated_unary_fast_action_sha256 : string :=
    "edb9b37d978513ee693b3f8254db3dcbb727909517a95ccd9c3ec49308a20a71".
  Definition generated_unary_generic_target_sha256 : string :=
    "adfa38a707ae12889ade1f26a3fc386026e045e46f3cef29c772f1bae9cee065".
  Definition generated_unary_generic_action_sha256 : string :=
    "322cc1f19480047fbbe7cc06a243cf7e8ef76050f3a8e0493fc7b18039f9a67b".
  Definition generated_unary_generic_error_label_sha256 : string :=
    "469b05e9e7ea53005c616c9f3f82bb6d839f511b118881de9489a643ec4d9a99".

  Definition generated_unary_postlude_binding_mode : string :=
    "generated-target-receipt".


  Definition generated_unary_cleanup_profile_id : string :=
    "cpython.generated-unary-stackref-cleanup-normalization.v8".
  Definition generated_unary_cleanup_normalization_kind : string :=
    "nonnull-xclose-to-close-event".
  Definition generated_unary_cleanup_normalization_sha256 : string :=
    "27f18011f9c6a08c7eef17740d56efd2d66e96e813dc1c0fbdae534f8b56b4dc".
  Definition generated_unary_cleanup_external_atom : option string :=
    Some "_CRISStackRefClose".
  Definition generated_unary_cleanup_event_count : nat :=
    1.
  Definition generated_unary_cleanup_action_linkage_kind : string :=
    "concrete-internal-stackref-close".
  Definition generated_unary_concrete_cleanup_source_sha256 :
      option string :=
    Some "d46839a8e33ef849018c55936d57a2d1b3bf1a7d204abafe2f33f417c5e2db55".
  Definition generated_unary_cleanup_source_sha256s : list string :=
    ["457fda48d2fed3fd81ae58d03fc4daab400d2892c5bd9f9f3eb4de51dd92a411"; "6888fbfdeea5066ab7cf8d02e28233daa296cf029f9a07275a8a8381851adecc"; "8947db2301dedb6883abacf48d00a505bce12de2fd0c34c918d360e31ce2dc37"; "654c220a5d629ada9b85134091cfe7d862e2565b29cb67957387b20479d90de3"; "a4b2ec828274c10e3ae8fafcba1914e7a9b99f719483b9d9dbd3de803b944284"; "bff1c769356a8b5a5ecd50858a33cce3b1f4cf2bf4ba8c4dabdac3cf22dc56b9"; "66f46b28ddba38ad94c65179a354ab01646956cf7f2257c16e675e3739c613b8"; "2c6c1f1e91498a927a23f09376094fb74a7c38677d20f47e31de3d000ace7b1f"; "ccde7e6603c811025d7a6aaf7ec5e443c4a3e9f21b3566895cd1a2fb9bee44e1"; "bd9705eb11792f99019760a9b9030a69b9a216b8d56a627ed6345475f8c335f4"; "135bd4d4ff28f3b99180593b4c8dffe18a4e02a5e56d12498e4d02f4caee056c"; "03ea5677354c79ad96f3becf74f0b4308c46643fbc15e9ee979d4bd609c6379b"; "86841d964e11f5fa757396adbe56ffc610bc1f044ef58a4c224f336125cdcc14"; "f161a764cff5813c49cd6cfa6e170b33152932b01816cbe5de3bc10f63eacd6c"].
  Definition generated_unary_stackref_cleanup_clight_profile_id :
      option string :=
    Some "cpython.stackref-close-generated-call-clight.v4".
  Definition generated_unary_stackref_cleanup_clight_semantic_sha256 :
      option string :=
    Some "03b4abc9386c35e31198274b20ecb9782b2a4b20f7df0f2c8c73543c650b5881".
  Definition generated_unary_stackref_cleanup_clight_ast_sha256 :
      option string :=
    Some "43fb9ba3326ba9fc0c2dac2f36999b0c69f4cce2ab914cbb820b072aa5f228d0".
  Definition generated_unary_stackref_cleanup_certificate_sha256 :
      option string :=
    Some "ceb9f74bdf3894c6ec24f1e7a644521ac3a3a406b844e98479ecf8e45495f393".
  Definition generated_unary_stackref_cleanup_source_projection_kind :
      option string :=
    Some "byte-exact-function-body-spans+typed-signatures+byte-exact-generated-call-statements+alpha-normalized-local-call-binders+configured-preprocessing".
  Definition generated_unary_stackref_cleanup_call_source_sha256s :
      list string :=
    ["f7ab6656be98d97638547c02de496c845e54ea0e8d0c2652d29b34f532ec8bb4"; "6192561fbb0f082d682dc40cb84f591ffb37354dc2d69cc187d7f2723f3fe28b"].
  Definition generated_unary_stackref_cleanup_postlude_semantic_sha256 :
      option string :=
    Some "88aaa6d49390a68312de8cf3addfe35cdd96f93d72209f33de914200013b9692".
  Definition generated_unary_stackref_cleanup_postlude_source_sha256 :
      option string :=
    Some "2da8564d7716af420dc476ef8c7b59f5abdb4193b5d3c92e307fbfc8f689b3a0".
  Definition generated_unary_cleanup_frontier_profile_id : option string :=
    None.
  Definition generated_unary_cleanup_frontier_status : string :=
    "not-applicable".
  Definition generated_unary_cleanup_relational_shared_leaf_symbols :
      list string :=
    [].
  Definition generated_unary_cleanup_selected_route_kind : option string :=
    None.
  Definition generated_unary_cleanup_selected_route_guard_residualization :
      option string :=
    None.
  Definition generated_unary_cleanup_selected_route_unselected_effect :
      option string :=
    None.
  Definition generated_unary_cleanup_selected_route_clight_profile_id :
      option string :=
    None.
  Definition generated_unary_cleanup_selected_route_clight_semantic_sha256 :
      option string :=
    None.
  Definition generated_unary_cleanup_selected_route_source_projection_kind :
      option string :=
    None.
  Definition generated_unary_cleanup_selected_route_effect_symbols :
      list string :=
    [].
  Definition generated_unary_cleanup_selected_route_source_sha256s :
      list string :=
    [].
  Definition generated_unary_cleanup_selected_route_generated_call_sha256s :
      list string :=
    [].
  Definition generated_unary_cleanup_selected_route_postlude_sha256 :
      option string :=
    None.
  Definition generated_unary_cleanup_selected_route_clight_ast_sha256 :
      option string :=
    None.
  Definition generated_unary_cleanup_selected_route_certificate_sha256 :
      option string :=
    None.
  Definition generated_unary_cleanup_frontier_semantic_sha256 :
      option string :=
    None.
  Definition generated_unary_cleanup_frontier_source_effect_sha256 :
      option string :=
    None.
  Definition generated_unary_cleanup_guard_entailed_atomic_contracts :
      list string :=
    [].
  Definition generated_unary_cleanup_frontier_obligations : list string :=
    [].
  Definition generated_unary_cleanup_mutable_callback_profile_ids :
      list string :=
    [].
  Definition generated_unary_cleanup_mutable_callback_semantic_sha256s :
      list string :=
    [].
  Definition generated_unary_cleanup_mutable_callback_frontier_atoms :
      list string :=
    [].
  Definition generated_unary_cleanup_mutable_callback_statuses :
      list string :=
    [].
  Definition generated_unary_cleanup_mutable_callback_obligations :
      list string :=
    [].
  Definition generated_unary_cleanup_mutable_callback_record_layouts :
      list string :=
    [].
  Definition generated_unary_cleanup_relational_shared_leaf_frontier_atoms :
      list string :=
    [].
  Definition generated_unary_cleanup_relational_shared_leaf_obligations :
      list string :=
    [].
  Definition generated_unary_cleanup_macro_expansion_profile_id :
      option string :=
    None.
  Definition generated_unary_cleanup_macro_expansion_semantic_sha256 :
      option string :=
    None.
  Definition generated_unary_cleanup_macro_preprocessed_sha256 :
      option string :=
    None.
  Definition generated_unary_cleanup_macro_expansion_atoms : list string :=
    [].
  Definition generated_unary_cleanup_macro_configured_function_regions :
      list string :=
    [].
  Definition generated_unary_cleanup_source_function_profile_id :
      option string :=
    None.
  Definition generated_unary_cleanup_source_function_semantic_sha256 :
      option string :=
    None.
  Definition generated_unary_cleanup_source_function_units : list string :=
    [].
  Definition generated_unary_cleanup_source_function_pre_regions :
      list string :=
    [].
  Definition generated_unary_cleanup_source_function_post_regions :
      list string :=
    [].
  Definition generated_unary_cleanup_source_function_configured_out_regions :
      list string :=
    [].
  Definition generated_unary_cleanup_type_feature_profile_id :
      option string :=
    None.
  Definition generated_unary_cleanup_type_feature_semantic_sha256 :
      option string :=
    None.
  Definition generated_unary_cleanup_exact_type_symbol : option string :=
    None.
  Definition generated_unary_cleanup_type_flags_field : option string :=
    None.
  Definition generated_unary_cleanup_type_feature_expression :
      option string :=
    None.
  Definition generated_unary_cleanup_type_feature_slot_field :
      option string :=
    None.
  Definition generated_unary_cleanup_type_feature_clight_ast_sha256 :
      option string :=
    None.
  Definition generated_unary_cleanup_type_feature_certificate_sha256 :
      option string :=
    None.


  Definition generated_unary_stack_commit_profile_id : string :=
    "cpython.generated-unary-observed-stackref-memory-normalization.v5".
  Definition generated_unary_stack_commit_normalization_kind : string :=
    "same-slot-result-vs-pop-push".
  Definition generated_unary_fast_stack_memory_realization : string :=
    "overwrite-current-memory".
  Definition generated_unary_generic_stack_memory_realization : string :=
    "pop-push-memory".
  Definition generated_unary_stack_commit_normalization_sha256 : string :=
    "8bdaa90e326a088dd19e57166ddfb97ce13cad17406a3f3b9d6ab889155ebe5f".
  Definition generated_unary_stackref_observation_source_profile_id : string :=
    "cpython.stackref.configured-gil64-typed-observation-quotient.v1".
  Definition generated_unary_stackref_observation_source_sha256 : string :=
    "8e06fa4d27373a3fb053d0f11353a20f96f2c9224c39a28945f8ab3162f0f178".
  Definition generated_unary_stackref_configured_build : string :=
    "gil-enabled-nondebug-64bit-pointer".
  Definition generated_unary_observed_stack_cell_c_type : string :=
    "void *".
  Definition generated_unary_observed_stack_cell_width_bits : nat :=
    64.
  Definition generated_unary_stackref_to_cell_projection : string :=
    "PyStackRef_AsPyObjectBorrow:erase-ownership-tag".
  Definition generated_unary_stack_memory_observation : string :=
    "top-object-pointer+restored-stack-pointer".
  Definition generated_unary_canonical_bool_stackref_source_sha256s :
      list string :=
    ["97fd38d733a01955b5e51143341c2e692689d20243f8feb5772a7d3122a1d4b4"; "a62036b5558ace73d18d6580cc668dc035dec2d530c4eb5b36a51d7b8b78f282"].
  Definition generated_unary_canonical_bool_stackref_observation : string :=
    "tagged-immortal-true-or-false-object-pointer".
  Definition generated_unary_frame_source_profile_id : string :=
    "cpython.frame-stack-pointer-cleanup-publication.v2".
  Definition generated_unary_frame_source_profile_sha256 : string :=
    "d5e80bd6c0f631cb7ea4903c6b1a66b7c4a7949ad4afd92fb0c867b1c7d144f5".
  Definition generated_unary_frame_source_variant : string :=
    "direct-get-set+debug-validity-bit".
  Definition generated_unary_frame_clight_lowering_kind : string :=
    "addressed-stackpointer-cell+configured-helper-effect".
  Definition generated_unary_frame_clight_contract_scope : string :=
    "published-pointer+normalized-live-prefix".
  Definition generated_unary_frame_helper_clight_profile_id : string :=
    "cpython.frame-stack-pointer-source-helper-clight.v2".
  Definition generated_unary_frame_helper_clight_semantic_sha256 : string :=
    "9d5fa07a0b0b86e13e8b4421269d68a70ab38bd0f6f499ad6cc814aafa4bb1f7".
  Definition generated_unary_frame_helper_source_slice_sha256 : string :=
    "e943d67fb086db3acf2c95d96223c387629d059609b2582547efaa702ecfb1ee".
  Definition generated_unary_frame_helper_clight_ast_sha256 : string :=
    "bdd3d730d21598591fd8f53136129c93451dc1dbb209ecc0f15fd6f342893ace".
  Definition generated_unary_frame_helper_certificate_sha256 : string :=
    "2d3cf087e3c956f5244342b56923a74fc1eee97f6337d7e087d84373a0f3813a".
  Definition generated_unary_source_frame_publication_profile_id : string :=
    "cpython.generated-unary-source-frame-publication-clight.v4".
  Definition generated_unary_source_frame_publication_semantic_sha256 : string :=
    "2a5323511f3383b9e4d0758d2efc6b00bea5402aa5e3c402f0d4a2b580bca6c3".
  Definition generated_unary_source_frame_publication_slice_sha256 : string :=
    "94b5ea6ca0903ea7a8dcc948d6089988ac518e5143a09e0330a5dd1fb8856bd1".
  Definition generated_unary_source_frame_publication_clight_ast_sha256 : string :=
    "9d4843cd29e86d248e32b4214ef0a53629122d824191a1b2e8860a7f4fc83ffa".
  Definition generated_unary_source_frame_publication_certificate_sha256 : string :=
    "16988955efbae96a7e164d766cdca3613a6b420f75efe6fb6eb55c0122dc7791".
  Definition generated_unary_source_frame_validity_body_binding_theorems :
      list string :=
    ["extracted_source_stackpointervalidate_body_binding"].
  Definition generated_unary_source_frame_validity_globalenv_binding_theorems :
      list string :=
    ["extracted_source_stackpointervalidate_globalenv_binding"].
  Definition generated_unary_fast_cleanup_frame_sync_kind : string :=
    "publish-validate-close-invalidate".
  Definition generated_unary_generic_cleanup_frame_sync_kind : string :=
    "publish-validate-close-invalidate".
  Definition generated_unary_cleanup_frame_context_relation : string :=
    "canonical-result-root-extension".
  Definition generated_unary_cleanup_frame_context_obligations : list string :=
    [].
  Definition generated_unary_cleanup_frame_adequacy_status : string :=
    "compiled-clight-observation-kernel-checked".
  Definition generated_unary_frame_cleanup_frontier_status : string :=
    "not-applicable".
  Definition generated_unary_frame_cleanup_frontier_semantic_sha256 :
      option string :=
    None.
  Definition generated_unary_stack_commit_external_atom : string :=
    "_CRISStackCommitBool".
  Definition generated_unary_stack_commit_event_count : nat :=
    1.
  Definition guard_selected_generic_error_mode : string :=
    "unreachable-under-guarded-observation-precondition".
  Definition guard_selected_generic_error_unreachability_basis : string :=
    "selected-direct-constant-has-no-error".
  Definition generated_unary_stack_commit_slice_sha256 : string :=
    "0b502531b481a8234e01153d50bb4b747724c263cc4e7c314db9c12bbc978842".
  Definition generated_unary_stack_commit_clight_ast_sha256 : string :=
    "ac345f580aa888e417f6c6100ac6ef580d076519a620e3d7e038944a410ad02e".
  Definition generated_unary_stack_commit_certificate_sha256 : string :=
    "a872ed9a3968c7f2c4be04f237a01aa9e216d27c04b552549a86f44194847143".



  Definition selected_route_context_contract_ids : list string :=
    ["matching valid type-version tags preserve absence of nb_bool, mp_length, and sq_length"].
  Definition selected_route_context_contract_sha256s : list string :=
    ["ef86adbfbecf7a76113f93a1abc6a63588117211f71113036a2c4e9a06b4676c"].


  Definition extracted_checked_clight_pair :
      checked_identical_action_pair :=
    GuardedUnaryObservationClightCertificate.extracted_checked_identical_action_pair.
  Definition extracted_clight_function_identity :=
    GuardedUnaryObservationClightCertificate.extracted_fast_generic_clight_identity.
  Definition exact_truth_clight_ge : genv :=
    GuardedUnaryObservationClightCertificate.extracted_action_globalenv.
  Definition extracted_fast_wrapper_globalenv_binding :=
    GuardedUnaryObservationClightCertificate.extracted_fast_globalenv_binding.
  Definition extracted_generic_wrapper_globalenv_binding :=
    GuardedUnaryObservationClightCertificate.extracted_generic_globalenv_binding.
  Definition extracted_clight_relational_witness :=
    GuardedUnaryObservationClightCertificate.extracted_action_execution_agreement.

  Definition extracted_stackref_fast_close_function_identity :=
    StackRefCleanupHelperClightCertificate.extracted_fast_close_function_identity.
  Definition extracted_stackref_fast_close_execution_agreement :=
    StackRefCleanupHelperClightCertificate.extracted_fast_close_execution_agreement.
  Definition extracted_fast_stackref_cleanup_call_body_binding :=
    StackRefCleanupHelperClightCertificate.extracted_fast_source_cleanup_call_body_binding.
  Definition extracted_generic_stackref_cleanup_call_body_binding :=
    StackRefCleanupHelperClightCertificate.extracted_generic_source_cleanup_call_body_binding.
  Definition extracted_canonical_stackref_cleanup_call_body_binding :=
    StackRefCleanupHelperClightCertificate.extracted_canonical_cleanup_call_body_binding.
  Definition extracted_generated_stackref_cleanup_call_execution_agreement :=
    StackRefCleanupHelperClightCertificate.extracted_generated_cleanup_call_execution_agreement.
  Definition extracted_fast_canonical_stackref_cleanup_execution_agreement :=
    StackRefCleanupHelperClightCertificate.extracted_fast_canonical_cleanup_execution_agreement.

  Definition extracted_frame_set_stackpointer_source_body_binding :=
    FrameStackPointerHelperClightCertificate.extracted_frame_set_stackpointer_body_binding.
  Definition extracted_frame_set_stackpointer_source_contract :=
    FrameStackPointerHelperClightCertificate.extracted_frame_set_stackpointer_contract.
  Definition extracted_frame_set_stackpointer_source_call_contract :=
    FrameStackPointerHelperClightCertificate.extracted_frame_setstackpointer_source_call_contract.
  Definition extracted_fast_stack_commit_body_binding :=
    GuardedUnaryStackCommitClightCertificate.extracted_fast_stack_commit_body_binding.
  Definition extracted_generic_stack_commit_body_binding :=
    GuardedUnaryStackCommitClightCertificate.extracted_generic_stack_commit_body_binding.
  Definition extracted_cleanup_frame_context_body_binding :=
    GuardedUnaryStackCommitClightCertificate.extracted_cleanup_frame_context_body_binding.
  Definition extracted_cleanup_frame_context_execution_agreement :=
    GuardedUnaryStackCommitClightCertificate.extracted_cleanup_frame_context_execution_agreement.
  Definition extracted_compiled_frame_publication_adequacy :=
    GuardedUnaryStackCommitClightCertificate.extracted_compiled_frame_publication_adequacy.
  Definition extracted_fast_source_frame_prefix_body_binding :=
    GeneratedUnaryFramePublicationClightCertificate.extracted_fast_source_frame_prefix_body_binding.
  Definition extracted_generic_source_frame_prefix_body_binding :=
    GeneratedUnaryFramePublicationClightCertificate.extracted_generic_source_frame_prefix_body_binding.
  Definition extracted_source_setter_body_binding :=
    GeneratedUnaryFramePublicationClightCertificate.extracted_source_setter_body_binding.
  Definition extracted_source_setter_globalenv_binding :=
    GeneratedUnaryFramePublicationClightCertificate.extracted_source_setter_globalenv_binding.
  Definition extracted_source_stackpointervalidate_body_binding :=
    GeneratedUnaryFramePublicationClightCertificate.extracted_source_stackpointervalidate_body_binding.
  Definition extracted_source_stackpointervalidate_globalenv_binding :=
    GeneratedUnaryFramePublicationClightCertificate.extracted_source_stackpointervalidate_globalenv_binding.
  Definition extracted_source_frame_publication_adequacy :=
    GeneratedUnaryFramePublicationClightCertificate.extracted_source_frame_publication_adequacy.
  Definition extracted_fast_abstract_cleanup_frame_publication_kind :=
    GuardedUnaryStackCommitClightCertificate.extracted_fast_cleanup_frame_publication_kind.
  Definition extracted_generic_abstract_cleanup_frame_publication_kind :=
    GuardedUnaryStackCommitClightCertificate.extracted_generic_cleanup_frame_publication_kind.
  Definition extracted_fast_cleanup_frame_publication_kind :=
    GeneratedUnaryFramePublicationClightCertificate.extracted_fast_source_frame_publication_kind.
  Definition extracted_generic_cleanup_frame_publication_kind :=
    GeneratedUnaryFramePublicationClightCertificate.extracted_generic_source_frame_publication_kind.
  Definition extracted_fast_source_abstract_publication_kind_agreement :=
    GeneratedUnaryFramePublicationClightCertificate.extracted_fast_source_abstract_publication_kind_agreement.
  Definition extracted_generic_source_abstract_publication_kind_agreement :=
    GeneratedUnaryFramePublicationClightCertificate.extracted_generic_source_abstract_publication_kind_agreement.
  Definition extracted_fast_cleanup_callback_publication_binding :=
    GeneratedUnaryFramePublicationClightCertificate.extracted_fast_source_callback_publication_binding.
  Definition extracted_generic_cleanup_callback_publication_binding :=
    GeneratedUnaryFramePublicationClightCertificate.extracted_generic_source_callback_publication_binding.
  Definition extracted_cleanup_frame_root_extension_normalization :=
    generated_unary_cleanup_frame_root_extension_normalization.
  Definition extracted_cleanup_frame_popped_prefix_normalization :=
    generated_unary_cleanup_frame_popped_prefix_normalization.
  Definition extracted_stack_commit_execution_agreement :=
    GuardedUnaryStackCommitClightCertificate.extracted_stack_commit_execution_agreement.




  Section RelationalSpecialization.
    Record CObservation : Type := {
      observed_trace : Events.trace;
      observed_temps : temp_env;
      observed_memory : Memory.Mem.mem;
      observed_outcome : ClightBigstep.outcome;
    }.

    Definition extracted_generated_unary_postlude_receipt :
        generated_unary_postlude_receipt :=
      {| gupr_fast_result := GeneratedUnaryStoresCurrentSlot;
         gupr_generic_result := GeneratedUnaryPopPushResult;
         gupr_fast_cleanup := GeneratedUnaryPostActionCleanupCall;
         gupr_generic_cleanup := GeneratedUnaryActionCleanupCall;
         gupr_fast_error := GeneratedUnaryNoActionError;
         gupr_generic_error := GeneratedUnaryInterpreterErrorUnwind;
         gupr_fast_cleanup_call_count :=
           1%nat;
         gupr_generic_cleanup_call_count :=
           1%nat;
         gupr_fast_result_store_offset :=
           Some ((-1)%Z);
         gupr_generic_result_store_offset :=
           Some ((0)%Z);
         gupr_fast_success_stack_delta :=
           (0)%Z;
         gupr_generic_success_stack_delta :=
           (0)%Z;
         gupr_fast_guard_deopt_before_action :=
           true |}.

    Definition extracted_generated_unary_postlude_valid : bool :=
      generated_unary_truth_postlude_valid
        extracted_generated_unary_postlude_receipt.

    Theorem extracted_generated_unary_postlude_valid_checked :
      extracted_generated_unary_postlude_valid = true.
    Proof. vm_compute. reflexivity. Qed.


    Definition COutcome : Type := CObservation -> Prop.

    Definition TruthObservation : Type :=
      unary_truth_macro_observation.
    Definition MacroObservation : Type :=
      (TruthObservation * option bool)%type.
    Definition Outcome : Type := MacroObservation -> Prop.



    Definition extracted_fast_observable_postlude :
        CObservation -> TruthObservation -> Prop :=
      generated_unary_postlude
        extracted_generated_unary_postlude_receipt
        (unary_truth_postlude observed_outcome).

    Definition extracted_generic_observable_postlude :
        CObservation -> TruthObservation -> Prop :=
      generated_unary_postlude
        extracted_generated_unary_postlude_receipt
        (unary_truth_postlude observed_outcome).



    Theorem extracted_observable_postlude_stack_shape :
      forall action_observation (observation : MacroObservation),
        extracted_fast_observable_postlude
          action_observation (fst observation) ->
        unary_truth_observed_input_consumption
          (fst observation) = 1%nat /\
        unary_truth_observed_output_count
          (fst observation) = 1%nat.
    Proof.
      intros action_observation observation Hpostlude.
      split; reflexivity.
    Qed.


    Definition contextual_refinement (left right : Outcome) : Prop :=
      forall observation, left observation <-> right observation.

    Definition execute_from
        (function : Clight.function)
        (initial_environment : env)
        (initial_temporary_environment : temp_env)
        (initial_mem : Memory.Mem.mem) : COutcome :=
      fun observation =>
        identical_action_execution Clight.function_entry2
          exact_truth_clight_ge
          (fn_body function)
          initial_environment initial_temporary_environment initial_mem
          (observed_trace observation)
          (observed_temps observation)
          (observed_memory observation)
          (observed_outcome observation).

    Record State : Type := {
      runtime_guard : bool;
      initial_env : env;
      initial_temps : temp_env;
      initial_memory : Memory.Mem.mem;



      (** The action agreement is C-derived.  This remaining proposition is
          only the stateful premise that justifies selecting the bound generic
          branch (for ALWAYS_TRUE, type-version invalidation). *)
      selected_route_context : Prop;
      selected_route_context_holds : selected_route_context;


      (** Generic behavior outside the installed guarded route is
          deliberately opaque and is never parsed by this proof. *)
      opaque_generic_outside_guard : Outcome;
    }.



    Definition extracted_fast_cleanup_callback_observation (_ : State) :
        option bool := None.

    Definition extracted_generic_cleanup_callback_observation (_ : State) :
        option bool := None.

    Theorem extracted_cleanup_callback_observation_agreement :
      forall s,
        extracted_fast_cleanup_callback_observation s =
        extracted_generic_cleanup_callback_observation s.
    Proof. intros s. reflexivity. Qed.


    Definition extracted_guard (s : State) : bool := runtime_guard s.

    Definition execute_function
        (function : Clight.function) (s : State) : COutcome :=
      execute_from function
        (initial_env s) (initial_temps s) (initial_memory s).




    Definition extracted_fast_path_precondition (s : State) : Prop :=
      selected_route_context s.



    Definition selected_macro
        (action : COutcome)
        (postlude : CObservation -> TruthObservation -> Prop)
        (callback_observation : option bool) : Outcome :=
      fun observation =>
        identical_action_observation_bind
          action postlude (fst observation) /\
        snd observation = callback_observation.

    Definition extracted_specialized (s : State) : Outcome :=
      selected_macro
        (execute_function
          (ciap_fast_function extracted_checked_clight_pair) s)
        extracted_fast_observable_postlude
        (extracted_fast_cleanup_callback_observation s).

    Definition extracted_selected_generic (s : State) : Outcome :=
      selected_macro
        (execute_function
          (ciap_generic_function extracted_checked_clight_pair) s)
        extracted_generic_observable_postlude
        (extracted_generic_cleanup_callback_observation s).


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
      intros s _.
      exact (selected_route_context_holds s). Qed.

    Theorem extracted_guard_selected_generic_route :
      forall s,
        extracted_guard s = true ->
        contextual_refinement
          (extracted_selected_generic s) (extracted_generic s).
    Proof.
      intros s Hguard.
      unfold extracted_guard in Hguard.
      unfold extracted_generic. rewrite Hguard.
      unfold contextual_refinement. tauto.
    Qed.

    Theorem extracted_guarded_refinement :
      forall s,
        extracted_guard s = true ->
        contextual_refinement
          (extracted_specialized s) (extracted_generic s).
    Proof.
      intros s Hguard.
      assert (Haction :
        forall action_observation,
          execute_function
            (ciap_fast_function extracted_checked_clight_pair) s
            action_observation <->
          execute_function
            (ciap_generic_function extracted_checked_clight_pair) s
            action_observation).
      {
        intro action_observation.
        unfold execute_function.
        exact (GuardedUnaryObservationClightCertificate.extracted_action_execution_agreement
          (initial_env s) (initial_temps s) (initial_memory s)
          (observed_trace action_observation)
          (observed_temps action_observation)
          (observed_memory action_observation)
          (observed_outcome action_observation)).
      }

      assert (Hselected :
        contextual_refinement
          (extracted_specialized s) (extracted_selected_generic s)).
      {{
        intro observation.
        assert (Hmacro :
          identical_action_observation_bind
            (execute_function
              (ciap_fast_function extracted_checked_clight_pair) s)
            extracted_fast_observable_postlude (fst observation) <->
          identical_action_observation_bind
            (execute_function
              (ciap_generic_function extracted_checked_clight_pair) s)
            extracted_generic_observable_postlude (fst observation)).
        {{

        apply (identical_action_observation_bind_congruence
          CObservation TruthObservation
          (execute_function
            (ciap_fast_function extracted_checked_clight_pair) s)
          (execute_function
            (ciap_generic_function extracted_checked_clight_pair) s)
          extracted_fast_observable_postlude).
        exact Haction.
        }}
        unfold extracted_specialized, extracted_selected_generic,
          selected_macro.
        split; intros (Htruth & Hcallback); split.
        - apply (proj1 Hmacro). exact Htruth.
        - rewrite <- (extracted_cleanup_callback_observation_agreement s).
          exact Hcallback.
        - apply (proj2 Hmacro). exact Htruth.
        - rewrite (extracted_cleanup_callback_observation_agreement s).
          exact Hcallback.
      }}

      intro observation.
      exact (iff_trans
        (Hselected observation)
        (extracted_guard_selected_generic_route s Hguard observation)).
    Qed.

    Theorem extracted_deopt_preservation :
      forall s,
        extracted_guard s = false ->
        contextual_refinement
          (extracted_generic (extracted_deopt s))
          (extracted_generic s).
    Proof. intros s _. unfold extracted_deopt, contextual_refinement; tauto. Qed.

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
  End RelationalSpecialization.
End ToBoolAlwaysTrueExtracted.

Print Assumptions ToBoolAlwaysTrueExtracted.extracted_guard_sufficient.
Print Assumptions ToBoolAlwaysTrueExtracted.extracted_guarded_refinement.
Print Assumptions ToBoolAlwaysTrueExtracted.extracted_deopt_preservation.
Print Assumptions
  ToBoolAlwaysTrueExtracted.extracted_conditional_contextual_refinement.
Print Assumptions ToBoolAlwaysTrueExtracted.extracted_generated_unary_postlude_valid_checked.
Print Assumptions ToBoolAlwaysTrueExtracted.extracted_stackref_fast_close_execution_agreement.
Print Assumptions ToBoolAlwaysTrueExtracted.extracted_generated_stackref_cleanup_call_execution_agreement.
Print Assumptions ToBoolAlwaysTrueExtracted.extracted_fast_canonical_stackref_cleanup_execution_agreement.
Print Assumptions ToBoolAlwaysTrueExtracted.extracted_stack_commit_execution_agreement.
Print Assumptions ToBoolAlwaysTrueExtracted.extracted_frame_set_stackpointer_source_contract.
Print Assumptions ToBoolAlwaysTrueExtracted.extracted_source_frame_publication_adequacy.




(** Capability-parameterized intermediate proof bridges. *)
(** capability-bridge-plan-sha256: 0d54458a62d3cd740f518493b16cca4ecdd0e8c0f005a93b026ebceb8b0a5b1b *)
Definition proof_binding_capability_bridge_plan_sha256 : string :=
  "0d54458a62d3cd740f518493b16cca4ecdd0e8c0f005a93b026ebceb8b0a5b1b".
Definition proof_binding_capability_bridge_sha256s : list string :=
  ["e35e405e9797411ee8a2a3f161f0089e64cba32d5494661d76e6c6be1827a35d"; "07b03d66ee76b5245c06874ffd42ff7b93dbf318d382a035ce890838aa51e691"; "6777d16afcfcc4cc7911cf7cb8007d07e53348de83052e746aea4803f302c79a"; "8b69a89fab7044da26096f5f5512bec7f41c944f17dd0e88336097d8c2222663"].
(** capability-bridge: guard-sufficiency <- direct; schema=proof-bridge.capability-conjunction.v1; sha256=e35e405e9797411ee8a2a3f161f0089e64cba32d5494661d76e6c6be1827a35d *)
(** capability-bridge: fast-generic-agreement <- cache-stability-or-invalidation,installer-establishes-cache-invariant; schema=proof-bridge.capability-conjunction.v1; sha256=07b03d66ee76b5245c06874ffd42ff7b93dbf318d382a035ce890838aa51e691 *)
(** capability-bridge: effect-free-deopt <- direct; schema=proof-bridge.capability-conjunction.v1; sha256=6777d16afcfcc4cc7911cf7cb8007d07e53348de83052e746aea4803f302c79a *)
(** capability-bridge: conditional-dispatch-refinement <- effect-free-deopt,fast-generic-agreement,guard-sufficiency; schema=proof-bridge.conditional-dispatch.v1; sha256=8b69a89fab7044da26096f5f5512bec7f41c944f17dd0e88336097d8c2222663 *)
Definition extracted_capability_bridge_composition :=
  @CPythonEffectBridges.typed_conditional_contextual_refinement.

(** Goal-directed proof binding.  The hash is computed after erasing opcode, family, uop, helper, and provenance names. *)
(** Automatically synthesized stateful extraction adapter. *)
(** automatic-adapter-schema: effect-ir.semantic-atoms.v1 *)
(** automatic-adapter-sha256: 22bb6601f30573148115d33f77f23c1e41dda77f3604e041fcb275185dcb3df6 *)
(** adapter-effect-ir-sha256: 9f621900be0388e49e3322b748148454e5857d9f54697b8cbaf00637e9506b28 *)
(** semantic-binding-ir-sha256: 9a8fdde9baff5942b8b9cb042dbdf5868e17f26e9d258a5d969cb475e10bb57d *)
(** typed-layout-ir-sha256: 83c41d3c611bf23f916494501a53432e717158b798946b41fe87b9e3facd7e77 *)
(** semantic-contract-id: structural-blueprint.0150ea7407503903fa76.v1 *)
(** semantic-contract-sha256: 0150ea7407503903fa7690713f43a551a2d7f87d25dd74c3bfefc6e2af4a11fe *)
(** proof-schema: proof-schema.conditional-dispatch.v1 *)
(** proof-goal-sha256: ff9d56b8e66b85a4c82f39fc4a4361c47f83d25a376ab39a9b099568fa79cd2d *)
Definition extracted_goal_directed_composition :=
  CPythonSpecialization.conditional_contextual_refinement.
