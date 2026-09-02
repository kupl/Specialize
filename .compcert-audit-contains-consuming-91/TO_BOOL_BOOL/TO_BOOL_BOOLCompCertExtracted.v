(** The specialization installation path was checked against Python/specialize.c:2893 (_Py_Specialize_ToBool). *)
From CRIS.cpython_common Require Import Specialization.
(** Generated from [TO_BOOL_BOOL] in CPython
    3.16.0a0 (87b120fdb58afd8f7cb79daa87122334e295b70c).  Only the
    exact-bool guard-selected generic route is materialized.  The
    action theorem compares Clight observations and derives the Boolean observation from typed source structure without a handwritten helper meaning. *)
From Stdlib Require Import Bool List String ZArith.
From compcert Require Import Clight ClightBigstep Events Integers Memory Maps Values.
From CRIS.cpython_common Require Import Specialization.
From CRISCompCert Require Import CompCertIdenticalActionObservation.
From ClightGenerated Require Import GuardedUnaryObservationClightCertificate GuardedUnaryStackCommitClightCertificate FrameStackPointerHelperClightCertificate GeneratedUnaryFramePublicationClightCertificate.

Import ListNotations.
Open Scope string_scope.

(** Kernel-visible lower obligations selected from EffectIR. *)
Definition proof_binding_required_guard_obligations :
    list (CPythonEffectBridges.LowerObligationKind
      CPythonEffectBridges.GuardStage) :=
  CPythonEffectBridges.InstallerGuardCompatibility :: nil.
Definition proof_binding_required_fast_obligations :
    list (CPythonEffectBridges.LowerObligationKind
      CPythonEffectBridges.FastStage) :=
  CPythonEffectBridges.ActionContractCompatibility :: CPythonEffectBridges.StackTransitionSafety :: nil.
Definition proof_binding_required_deopt_obligations :
    list (CPythonEffectBridges.LowerObligationKind
      CPythonEffectBridges.DeoptStage) :=
  nil.
Module ToBoolBoolExtracted.

  Definition proof_binding_source_rule_sha256 : string :=
    "241cb81d92aa4040a3dd16f36848295e6b23f554b924d38af20ba470baae7119".
  Definition proof_binding_fast_action_kind : string :=
    "uop".
  Definition proof_binding_fast_action_uop : string :=
    "_TO_BOOL_BOOL".
  Definition proof_binding_fast_action_helper : string :=
    "".
  Definition proof_binding_fast_action_operation : string :=
    "".
  Definition proof_binding_fast_action_body_sha256 : string :=
    "05c8aed1498c74a4125f40c6aebb51365f44c1107c3c43d1434c89872a5cde13".
  Definition proof_binding_action_precondition_facts_sha256 : string :=
    "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945".
  Definition proof_binding_guard_facts_sha256 : string :=
    "ebb4e109daa1b44a562d3fbfdfd6a477afeefaaa7c8b268a5301062384a005c8".
  Definition proof_binding_macro_parts_sha256 : string :=
    "1e120c7d64a2d560a6bd26ad0a13319f2681e7a1d9b9cfd67012536a8230569c".
  Definition proof_binding_state_counter_access_facts_sha256 : string :=
    "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945".
  Definition proof_binding_predicate_semantic_ids : list string :=
    ["cpython.predicate.exact-bool-stackref.v1"; "cpython.predicate.exact-bool-object.v1"].
  Definition proof_binding_predicate_semantic_sha256s : list string :=
    ["da9ec320b5c024363662b086ae7a99bf5731dfc2bde09711c629c64b5f5ec213"; "bb2197ebab687c61aa44528364d79036e1b61018f5ee1fe33d2e81967cfbd387"].
  Definition proof_binding_predicate_semantic_contexts : list string :=
    ["guard"; "installation"].
  Definition proof_binding_predicate_semantics_sha256 : string :=
    "ae0cca2b48a51abfd11b1f86897c0a6e4572dd90f523dcbceeef4ee5212237b8".
  Definition proof_binding_fact_provenance_sha256 : string :=
    "b1ab0e4daaa231751f44a69bff4970cd5e42c4f5f54aacf467f4c95947cf5d57".

  Definition source_version : string :=
    "3.16.0a0".
  Definition source_commit : string := "87b120fdb58afd8f7cb79daa87122334e295b70c".
  Definition source_file : string := "Python/bytecodes.c".
  Definition source_line : nat := 515.
  Definition opcode_name : string := "TO_BOOL_BOOL".
  Definition opcode_number : nat := 211.
  Definition family_name : string := "TO_BOOL".
  Definition deopt_target : string := "TO_BOOL".
  Definition semantic_operation_source_label : string :=
    "truth-test".
  Definition checked_c_semantic_boundary : string :=
    "guard-domain-bool-projection".
  Definition generic_path_semantic_sha256 : string :=
    "6c19cfef3180318a6d57fa478ba629ba8cb1adf131d0b56c30be26887757af3a".
  Definition generic_path_binding_sha256 : string :=
    "f2aa287c7644163c569b5d8576fd0370431fd3586d317f038da2b861203034b2".
  Definition guarded_unary_observation_ir_grammar_id : string :=
    "guarded-unary-observation.boolean-term.v5".
  Definition guarded_unary_observation_ir_semantic_sha256 : string :=
    "bc5ae4f1095c75101dedd0127a247b28c6182672de49cb2e60e3b7bfde7eff6b".
  Definition guarded_unary_observation_ir_binding_sha256 : string :=
    "ee475333d5b90662f28065935e0b37bb43512a23dca3be7fb5f1292f78c2d040".
  Definition guarded_unary_observation_term_sha256 : string :=
    "87ba0657f30b4803ffe62168fb1e751d427c2a56d60fd9404d14cf10ad3988e6".
  Definition compcert_evidence_id : string :=
    "7da9cc20e313ae887e9d3712c1e81c9f5b52d98b9767913dd635506015299b88".
  Definition compcert_common_proof_sha256 : string :=
    "a55520367aa501b8e08e6bb1511ccaed1d43bf5e2d27f74621cf1097b0395737".
  Definition observation_model_id : string :=
    "cpython.guard-selected-unary-boolean-clight-observation.v17".
  Definition source_normalization_profile : string :=
    "cpython.guard-selected-unary-observation-ir-to-clight.v18".
  Definition canonical_postlude_profile : string :=
    "cpython.unary-truth.observable-consume1-canonical-bool.v1".
  Definition fast_macro_body_sha256 : string :=
    "05c8aed1498c74a4125f40c6aebb51365f44c1107c3c43d1434c89872a5cde13".
  Definition macro_effect_semantic_sha256 : string :=
    "847be7075552d904d598d76a08a18a6c109677f2118e3a48e22cff3ade6d7bb3".
  Definition macro_effect_source_witness_sha256 : string :=
    "4816fbf8287a596a03931a7c157850ac299aac402cf074cab4dda768891254cd".
  Definition guarded_route_profile : string :=
    "cpython.guard+installer+context-frontier+selected-source-bindings.v2".
  Definition installer_source_sha256 : string :=
    "08d1dd881472185c858d951e82fbe6802d5a7419851b7109db8e7a3204e4ec62".
  Definition generated_unary_postlude_semantic_sha256 : string :=
    "357e8ae9c8ea01ac9d6691bd4d981a805bbf62970f0891d2ca0176930a80916d".
  Definition generated_unary_postlude_source_witness_sha256 : string :=
    "01ad3c42cb45bc32d2674dae8fdcc388a465e1005cc4c124cb44eeb1ae23197f".
  Definition generated_unary_fast_target_sha256 : string :=
    "62a4e6fac308aef318e2618a0d85427e367a33b5b93293f145c52ab21aa391ed".
  Definition generated_unary_fast_action_sha256 : string :=
    "62a4e6fac308aef318e2618a0d85427e367a33b5b93293f145c52ab21aa391ed".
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
    "guarded-immortal-close-noop".
  Definition generated_unary_cleanup_normalization_sha256 : string :=
    "a7608153ab01b30743c97729235dfe299d9fe229011056cdf3e769139474fd43".
  Definition generated_unary_cleanup_external_atom : option string :=
    None.
  Definition generated_unary_cleanup_event_count : nat :=
    0.
  Definition generated_unary_cleanup_action_linkage_kind : string :=
    "opaque-normalized-external-event".
  Definition generated_unary_concrete_cleanup_source_sha256 :
      option string :=
    None.
  Definition generated_unary_cleanup_source_sha256s : list string :=
    ["457fda48d2fed3fd81ae58d03fc4daab400d2892c5bd9f9f3eb4de51dd92a411"; "6888fbfdeea5066ab7cf8d02e28233daa296cf029f9a07275a8a8381851adecc"; "8947db2301dedb6883abacf48d00a505bce12de2fd0c34c918d360e31ce2dc37"; "654c220a5d629ada9b85134091cfe7d862e2565b29cb67957387b20479d90de3"; "a4b2ec828274c10e3ae8fafcba1914e7a9b99f719483b9d9dbd3de803b944284"; "bff1c769356a8b5a5ecd50858a33cce3b1f4cf2bf4ba8c4dabdac3cf22dc56b9"; "66f46b28ddba38ad94c65179a354ab01646956cf7f2257c16e675e3739c613b8"; "2c6c1f1e91498a927a23f09376094fb74a7c38677d20f47e31de3d000ace7b1f"; "ccde7e6603c811025d7a6aaf7ec5e443c4a3e9f21b3566895cd1a2fb9bee44e1"; "bd9705eb11792f99019760a9b9030a69b9a216b8d56a627ed6345475f8c335f4"; "135bd4d4ff28f3b99180593b4c8dffe18a4e02a5e56d12498e4d02f4caee056c"; "03ea5677354c79ad96f3becf74f0b4308c46643fbc15e9ee979d4bd609c6379b"; "86841d964e11f5fa757396adbe56ffc610bc1f044ef58a4c224f336125cdcc14"; "97fd38d733a01955b5e51143341c2e692689d20243f8feb5772a7d3122a1d4b4"; "a62036b5558ace73d18d6580cc668dc035dec2d530c4eb5b36a51d7b8b78f282"; "50ae69fd4269f57ccf8a9fc37296f89279a6219b9e8c8e9e63cc63eb538df32f"].
  Definition generated_unary_stackref_cleanup_clight_profile_id :
      option string :=
    None.
  Definition generated_unary_stackref_cleanup_clight_semantic_sha256 :
      option string :=
    None.
  Definition generated_unary_stackref_cleanup_clight_ast_sha256 :
      option string :=
    None.
  Definition generated_unary_stackref_cleanup_certificate_sha256 :
      option string :=
    None.
  Definition generated_unary_stackref_cleanup_source_projection_kind :
      option string :=
    None.
  Definition generated_unary_stackref_cleanup_call_source_sha256s :
      list string :=
    [].
  Definition generated_unary_stackref_cleanup_postlude_semantic_sha256 :
      option string :=
    None.
  Definition generated_unary_stackref_cleanup_postlude_source_sha256 :
      option string :=
    None.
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
    "preserved-canonical-input-vs-pop-push".
  Definition generated_unary_fast_stack_memory_realization : string :=
    "preserve-input-memory".
  Definition generated_unary_generic_stack_memory_realization : string :=
    "pop-push-memory".
  Definition generated_unary_stack_commit_normalization_sha256 : string :=
    "de63d258ffccadcc172a272f6957dfd9c75a47044dc9b68da5ca6db84c3a8271".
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
    "aaaa1c2bd4894eeff99aab75868f875dfa58d403f567d9e372c18872b0d8e14f".
  Definition generated_unary_source_frame_publication_slice_sha256 : string :=
    "e21e2e2bae8dd6eacc977a8c039abfcf1652184adf20d2408cb6a9795a3137c5".
  Definition generated_unary_source_frame_publication_clight_ast_sha256 : string :=
    "75b5dd3278caff97fa3ce5054746fb4ee73e12e4a3108cfa8ad4a56e30b24884".
  Definition generated_unary_source_frame_publication_certificate_sha256 : string :=
    "41d945f2a2c010e33a5aeb3f548dd7eb8c929bc567ce51470971f351d2694cca".
  Definition generated_unary_source_frame_validity_body_binding_theorems :
      list string :=
    ["extracted_source_stackpointervalidate_body_binding"].
  Definition generated_unary_source_frame_validity_globalenv_binding_theorems :
      list string :=
    ["extracted_source_stackpointervalidate_globalenv_binding"].
  Definition generated_unary_fast_cleanup_frame_sync_kind : string :=
    "no-cleanup".
  Definition generated_unary_generic_cleanup_frame_sync_kind : string :=
    "publish-validate-close-invalidate".
  Definition generated_unary_cleanup_frame_context_relation : string :=
    "no-observable-cleanup-context".
  Definition generated_unary_cleanup_frame_context_obligations : list string :=
    [].
  Definition generated_unary_cleanup_frame_adequacy_status : string :=
    "vacuous-under-cleanup-normalization".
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
    "selected-exact-bool-projection-has-no-error".
  Definition generated_unary_stack_commit_slice_sha256 : string :=
    "636a736f3f971aac30d710b0190fe2b93cc4aa568d35ed87dce603aa8844e47f".
  Definition generated_unary_stack_commit_clight_ast_sha256 : string :=
    "899bbc717b5e4c4309f9a94a3c2c64f79a3b3f8b55d5bfac5bd70eb143831a50".
  Definition generated_unary_stack_commit_certificate_sha256 : string :=
    "ce63f8f19fa4145a762bde20990881847d1629b924224b30e2388bca32ba8302".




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
      {| gupr_fast_result := GeneratedUnaryPreservesInput;
         gupr_generic_result := GeneratedUnaryPopPushResult;
         gupr_fast_cleanup := GeneratedUnaryNoCleanupInputPreserved;
         gupr_generic_cleanup := GeneratedUnaryActionCleanupCall;
         gupr_fast_error := GeneratedUnaryNoActionError;
         gupr_generic_error := GeneratedUnaryInterpreterErrorUnwind;
         gupr_fast_cleanup_call_count :=
           0%nat;
         gupr_generic_cleanup_call_count :=
           1%nat;
         gupr_fast_result_store_offset :=
           None;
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




    Definition extracted_fast_path_precondition (_ : State) : Prop := True.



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
    Proof. intros s _. exact I. Qed.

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
End ToBoolBoolExtracted.

Print Assumptions ToBoolBoolExtracted.extracted_guard_sufficient.
Print Assumptions ToBoolBoolExtracted.extracted_guarded_refinement.
Print Assumptions ToBoolBoolExtracted.extracted_deopt_preservation.
Print Assumptions
  ToBoolBoolExtracted.extracted_conditional_contextual_refinement.
Print Assumptions ToBoolBoolExtracted.extracted_generated_unary_postlude_valid_checked.
Print Assumptions ToBoolBoolExtracted.extracted_stack_commit_execution_agreement.
Print Assumptions ToBoolBoolExtracted.extracted_frame_set_stackpointer_source_contract.
Print Assumptions ToBoolBoolExtracted.extracted_source_frame_publication_adequacy.




(** Capability-parameterized intermediate proof bridges. *)
(** capability-bridge-plan-sha256: cf78e8a6a7bc0920c6f5cfe3957eba2baae4c459c700bdf0b8ad0889eae2244e *)
Definition proof_binding_capability_bridge_plan_sha256 : string :=
  "cf78e8a6a7bc0920c6f5cfe3957eba2baae4c459c700bdf0b8ad0889eae2244e".
Definition proof_binding_capability_bridge_sha256s : list string :=
  ["7d81a655180669264115e8647ec525517be8f4fc3255bd7595577ebd0d8c8a9d"; "c713c947e3c5ce466adfc616b52839d5fa775fe35d7719ec83a99625d26571ec"; "3723fda63ea7317b32cec54a082d5cabef88c11af03438abb79c58a43bb22e81"; "4cfa425d87fcefbe6c5619c1ea80f682135ffebfd0dd864983a490e41f9de313"].
(** capability-bridge: guard-sufficiency <- installer-guard-compatibility; schema=proof-bridge.capability-conjunction.v1; sha256=7d81a655180669264115e8647ec525517be8f4fc3255bd7595577ebd0d8c8a9d *)
(** capability-bridge: fast-generic-agreement <- action-contract-compatibility,stack-transition-safety; schema=proof-bridge.capability-conjunction.v1; sha256=c713c947e3c5ce466adfc616b52839d5fa775fe35d7719ec83a99625d26571ec *)
(** capability-bridge: effect-free-deopt <- direct; schema=proof-bridge.capability-conjunction.v1; sha256=3723fda63ea7317b32cec54a082d5cabef88c11af03438abb79c58a43bb22e81 *)
(** capability-bridge: conditional-dispatch-refinement <- effect-free-deopt,fast-generic-agreement,guard-sufficiency; schema=proof-bridge.conditional-dispatch.v1; sha256=4cfa425d87fcefbe6c5619c1ea80f682135ffebfd0dd864983a490e41f9de313 *)
Definition extracted_capability_bridge_composition :=
  @CPythonEffectBridges.typed_conditional_contextual_refinement.

(** Goal-directed proof binding.  The hash is computed after erasing opcode, family, uop, helper, and provenance names. *)
(** Automatically synthesized atomic extraction adapter. *)
(** automatic-adapter-schema: effect-ir.semantic-atoms.v1 *)
(** automatic-adapter-sha256: 00c941bd1e4544ccb963dee968d4d6d138bafd81e52c108e8b9e9258c337dffe *)
(** adapter-effect-ir-sha256: 490fca1189b702dc4f2c402af8530d9d59a28f36ab75679d97329876af70738f *)
(** semantic-binding-ir-sha256: ca5c22c5c731b64134f244ea50443813c3a9d4d5240ffe9df3c8ba7790b95426 *)
(** semantic-contract-id: direct.atomic.3659e585b4c88b24a8f9.v1 *)
(** semantic-contract-sha256: 3659e585b4c88b24a8f95e5d0e357e382fbee2d0486a162985b962adeed0a145 *)
(** proof-schema: proof-schema.conditional-dispatch.v1 *)
(** proof-goal-sha256: 871afcd2a2356a5d20298b60f2cc9866f0b0e9e7262618db296929e4a019551e *)
Definition extracted_goal_directed_composition :=
  CPythonSpecialization.conditional_contextual_refinement.
