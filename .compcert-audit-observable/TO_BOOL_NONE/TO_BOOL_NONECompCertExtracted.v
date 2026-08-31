(** The specialization installation path was checked against Python/specialize.c:2893 (_Py_Specialize_ToBool). *)
From CRIS.cpython_common Require Import Specialization.
(** Generated from [TO_BOOL_NONE] in CPython
    3.16.0a0 (87b120fdb58afd8f7cb79daa87122334e295b70c).  Only the
    none-singleton guard-selected generic route is materialized.  The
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
Module ToBoolNoneExtracted.

  Definition proof_binding_source_rule_sha256 : string :=
    "c2439e0e2af97453ab088cede3275176383f02893869d9db744eca7253876afe".
  Definition proof_binding_fast_action_kind : string :=
    "uop".
  Definition proof_binding_fast_action_uop : string :=
    "_TO_BOOL_NONE".
  Definition proof_binding_fast_action_helper : string :=
    "".
  Definition proof_binding_fast_action_operation : string :=
    "".
  Definition proof_binding_fast_action_body_sha256 : string :=
    "42e4792f2b0eb094424bf8f3569f1a61ffe3014d96db1e71a53f4a8ecb7828cb".
  Definition proof_binding_action_precondition_facts_sha256 : string :=
    "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945".
  Definition proof_binding_guard_facts_sha256 : string :=
    "5e40993faf478884a165c517f65833cb146f044b0acc797c3cdcf7c773d2ee01".
  Definition proof_binding_macro_parts_sha256 : string :=
    "979f775a26581afdb0c2aba1c6a6ef817a23c55c6e5726e82b3beba08c7e0140".
  Definition proof_binding_state_counter_access_facts_sha256 : string :=
    "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945".
  Definition proof_binding_predicate_semantic_ids : list string :=
    ["cpython.predicate.none-stackref.v1"; "cpython.predicate.none-object.v1"].
  Definition proof_binding_predicate_semantic_sha256s : list string :=
    ["be10bfaa76392440afa4fc0ec369c0e8629edfee3f644301bce1922e3fea9eda"; "8373060ebab2693ddad696a7ea23e9367e81d0848be5cfc2aebaaf59fdcee7c4"].
  Definition proof_binding_predicate_semantic_contexts : list string :=
    ["guard"; "installation"].
  Definition proof_binding_predicate_semantics_sha256 : string :=
    "b7c8f98ba8f84ea1ddfdaa35b121f8027f93ee783b9fa9c66b086f642e1b8195".
  Definition proof_binding_fact_provenance_sha256 : string :=
    "9343b4cd7bf5e41e3c038201f1968ed1fdd5899753eefbe92406174c00dc976b".

  Definition source_version : string :=
    "3.16.0a0".
  Definition source_commit : string := "87b120fdb58afd8f7cb79daa87122334e295b70c".
  Definition source_file : string := "Python/bytecodes.c".
  Definition source_line : nat := 557.
  Definition opcode_name : string := "TO_BOOL_NONE".
  Definition opcode_number : nat := 214.
  Definition family_name : string := "TO_BOOL".
  Definition deopt_target : string := "TO_BOOL".
  Definition semantic_operation_source_label : string :=
    "truth-test".
  Definition checked_c_semantic_boundary : string :=
    "constant-bool".
  Definition generic_path_semantic_sha256 : string :=
    "5ed72ae4b76b0a009efa25c8ca9c8a3840a05ff39bd5e7bd837e23b847439e3c".
  Definition generic_path_binding_sha256 : string :=
    "74a88840c0ec2d7ac9f5dab66308ad8abd67dac3a359965adc828978a625e660".
  Definition guarded_unary_observation_ir_grammar_id : string :=
    "guarded-unary-observation.boolean-term.v5".
  Definition guarded_unary_observation_ir_semantic_sha256 : string :=
    "430a65c7816b7305fd8b2a07a0d5845a3050e329c6511c0d41ca79145e3ed620".
  Definition guarded_unary_observation_ir_binding_sha256 : string :=
    "931816dd0c97bc3dce843ec82fc06f5922ad5fbc377e6de24d9bcc5789c1d2d0".
  Definition guarded_unary_observation_term_sha256 : string :=
    "88d4f891315349a6bc66653c5037b2f4218762807521e787e4061e524febda25".
  Definition compcert_evidence_id : string :=
    "eede7223cae90ad4114ac8dd2082948a539c68bcef7f7103afd78549506db396".
  Definition compcert_common_proof_sha256 : string :=
    "9f1b09a74ad1f164d09f28d790e293344e0a320d859d839555c296d9278c19f6".
  Definition observation_model_id : string :=
    "cpython.guard-selected-unary-boolean-clight-observation.v17".
  Definition source_normalization_profile : string :=
    "cpython.guard-selected-unary-observation-ir-to-clight.v18".
  Definition canonical_postlude_profile : string :=
    "cpython.unary-truth.observable-consume1-canonical-bool.v1".
  Definition fast_macro_body_sha256 : string :=
    "42e4792f2b0eb094424bf8f3569f1a61ffe3014d96db1e71a53f4a8ecb7828cb".
  Definition macro_effect_semantic_sha256 : string :=
    "847be7075552d904d598d76a08a18a6c109677f2118e3a48e22cff3ade6d7bb3".
  Definition macro_effect_source_witness_sha256 : string :=
    "9b3b8f7d9e39fee3c11135e67976c810316ccc3c7cf429dc673696455b78d50f".
  Definition guarded_route_profile : string :=
    "cpython.guard+installer+context-frontier+selected-source-bindings.v2".
  Definition installer_source_sha256 : string :=
    "08d1dd881472185c858d951e82fbe6802d5a7419851b7109db8e7a3204e4ec62".
  Definition generated_unary_postlude_semantic_sha256 : string :=
    "55d5f6d247fe561ee6962dcc4fab524d52beeb87027cd9a249e48ff377f18c6a".
  Definition generated_unary_postlude_source_witness_sha256 : string :=
    "2ff5b2f6431a56440ab7e35c8a7b39955afb7be91ad4803efd48ea5c6602b417".
  Definition generated_unary_fast_target_sha256 : string :=
    "0c80a47513c229750a99083a5bd005107510e8836f0ae6fbee86786b55574f76".
  Definition generated_unary_fast_action_sha256 : string :=
    "0c80a47513c229750a99083a5bd005107510e8836f0ae6fbee86786b55574f76".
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
    "99ed9546d415a288e1ee32dc5c42558ea1dd01aa8e5df9aae46d764d01bcf1c1".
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
    "same-slot-result-vs-pop-push".
  Definition generated_unary_fast_stack_memory_realization : string :=
    "overwrite-current-memory".
  Definition generated_unary_generic_stack_memory_realization : string :=
    "pop-push-memory".
  Definition generated_unary_stack_commit_normalization_sha256 : string :=
    "40fc175a16a94dc097eda94b996d8b5e1ecd1f5d23b1001e3d338563aea2e966".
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
    "ca5d7ba860075f0363e476d02595feef0a658b7cfd302ea8b7309b542985aef6".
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
    "selected-direct-constant-has-no-error".
  Definition generated_unary_stack_commit_slice_sha256 : string :=
    "15f1ad736d3d57d872f9ba3698817fe851b5ce7f05077223e7f48a188a06f794".
  Definition generated_unary_stack_commit_clight_ast_sha256 : string :=
    "b906242aa3da6aa9e51c4e90c1a1af6d7cf558dd39763fb9fdff8c088449ee9b".
  Definition generated_unary_stack_commit_certificate_sha256 : string :=
    "9c879b1393f3281d34885fc06d5edcbdcbbeb1816bd45a5217351d60dc24103a".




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
      {| gupr_fast_result := GeneratedUnaryStoresCurrentSlot;
         gupr_generic_result := GeneratedUnaryPopPushResult;
         gupr_fast_cleanup := GeneratedUnaryNoCleanupGuardedImmortalSingleton;
         gupr_generic_cleanup := GeneratedUnaryActionCleanupCall;
         gupr_fast_error := GeneratedUnaryNoActionError;
         gupr_generic_error := GeneratedUnaryInterpreterErrorUnwind;
         gupr_fast_cleanup_call_count :=
           0%nat;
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
End ToBoolNoneExtracted.

Print Assumptions ToBoolNoneExtracted.extracted_guard_sufficient.
Print Assumptions ToBoolNoneExtracted.extracted_guarded_refinement.
Print Assumptions ToBoolNoneExtracted.extracted_deopt_preservation.
Print Assumptions
  ToBoolNoneExtracted.extracted_conditional_contextual_refinement.
Print Assumptions ToBoolNoneExtracted.extracted_generated_unary_postlude_valid_checked.
Print Assumptions ToBoolNoneExtracted.extracted_stack_commit_execution_agreement.
Print Assumptions ToBoolNoneExtracted.extracted_frame_set_stackpointer_source_contract.
Print Assumptions ToBoolNoneExtracted.extracted_source_frame_publication_adequacy.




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
(** automatic-adapter-sha256: 4da10a908d58b57e688b5123cab86f739f516a40901fc1ebda2e359281a525d4 *)
(** adapter-effect-ir-sha256: 5546d19411e3b2e6a4bada9429a49a45cd922afb74a688705bb1f83f41880f66 *)
(** semantic-binding-ir-sha256: 1d6db14b6191ee1a46a6d6ac6c70e32f687990353076b8ce888d903f02dee905 *)
(** semantic-contract-id: direct.atomic.dbb26a83dadeb4ca9582.v1 *)
(** semantic-contract-sha256: dbb26a83dadeb4ca9582f15e182b4e7f2c5177fa541949a37576853cb429ce3f *)
(** proof-schema: proof-schema.conditional-dispatch.v1 *)
(** proof-goal-sha256: 871afcd2a2356a5d20298b60f2cc9866f0b0e9e7262618db296929e4a019551e *)
Definition extracted_goal_directed_composition :=
  CPythonSpecialization.conditional_contextual_refinement.
