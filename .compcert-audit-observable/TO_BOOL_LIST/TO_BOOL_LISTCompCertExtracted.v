(** The specialization installation path was checked against Python/specialize.c:2893 (_Py_Specialize_ToBool). *)
From CRIS.cpython_common Require Import Specialization.
(** Generated from [TO_BOOL_LIST] in CPython
    3.16.0a0 (87b120fdb58afd8f7cb79daa87122334e295b70c).  Only the
    exact-list guard-selected generic route is materialized.  The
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
  CPythonEffectBridges.GuardEntailsActionDomain :: CPythonEffectBridges.InstallerGuardCompatibility :: nil.
Definition proof_binding_required_fast_obligations :
    list (CPythonEffectBridges.LowerObligationKind
      CPythonEffectBridges.FastStage) :=
  CPythonEffectBridges.ActionContractCompatibility :: CPythonEffectBridges.StackTransitionSafety :: nil.
Definition proof_binding_required_deopt_obligations :
    list (CPythonEffectBridges.LowerObligationKind
      CPythonEffectBridges.DeoptStage) :=
  nil.
Module ToBoolListExtracted.

  Definition proof_binding_source_rule_sha256 : string :=
    "8094c3ef85e6c031c0183af18c3d4fd7c2b1370e5e4ac0b0b4e5f2a66fb0380a".
  Definition proof_binding_fast_action_kind : string :=
    "uop".
  Definition proof_binding_fast_action_uop : string :=
    "_TO_BOOL_LIST".
  Definition proof_binding_fast_action_helper : string :=
    "PyList_GET_SIZE".
  Definition proof_binding_fast_action_operation : string :=
    "".
  Definition proof_binding_fast_action_body_sha256 : string :=
    "474f01758cfec262f55e613ecd3ef63ea2b5c0576fa68c0d0c48594b4b87ecdc".
  Definition proof_binding_action_precondition_facts_sha256 : string :=
    "f9196eaf0810f63741c15014343324ce95b71eaec18dc530d290976051c199aa".
  Definition proof_binding_guard_facts_sha256 : string :=
    "db02e0b36ada491bd9e1c458c9c0c4cf0ec837980b70f7bdf9c150c0461c735f".
  Definition proof_binding_macro_parts_sha256 : string :=
    "c10faa1cdfa18d865c6db943fccd0e238bfa9283fe6a7df9d31ef7280bb125d6".
  Definition proof_binding_state_counter_access_facts_sha256 : string :=
    "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945".
  Definition proof_binding_predicate_semantic_ids : list string :=
    ["cpython.predicate.exact-list.v1"; "cpython.predicate.exact-list.v1"; "cpython.predicate.exact-list.v1"].
  Definition proof_binding_predicate_semantic_sha256s : list string :=
    ["02db6b0f0c14237fc5715c0c5d1e94b8c913940d7cf0dd1b6b0b75055bd989ca"; "02db6b0f0c14237fc5715c0c5d1e94b8c913940d7cf0dd1b6b0b75055bd989ca"; "02db6b0f0c14237fc5715c0c5d1e94b8c913940d7cf0dd1b6b0b75055bd989ca"].
  Definition proof_binding_predicate_semantic_contexts : list string :=
    ["guard"; "fast-action-assert"; "installation"].
  Definition proof_binding_predicate_semantics_sha256 : string :=
    "1bbcd2814fe7b693c4fd65c8d8ca80cc54345b8b2682186b769d677f8a39f6df".
  Definition proof_binding_fact_provenance_sha256 : string :=
    "34956e14290bc104acaacbdfe65742f6bce7b4f40410419c09c3d30c4158cb01".

  Definition source_version : string :=
    "3.16.0a0".
  Definition source_commit : string := "87b120fdb58afd8f7cb79daa87122334e295b70c".
  Definition source_file : string := "Python/bytecodes.c".
  Definition source_line : nat := 546.
  Definition opcode_name : string := "TO_BOOL_LIST".
  Definition opcode_number : nat := 213.
  Definition family_name : string := "TO_BOOL".
  Definition deopt_target : string := "TO_BOOL".
  Definition semantic_operation_source_label : string :=
    "truth-test".
  Definition checked_c_semantic_boundary : string :=
    "natural-measure-bool".
  Definition generic_path_semantic_sha256 : string :=
    "657068849c9b94945e908f63ac4a094345d9cd902e789e6657ca841d732355e1".
  Definition generic_path_binding_sha256 : string :=
    "4d07b3adb43c4a616b86fe92d9244f56cd747cbe3e33ae0716231a3a597b9ff4".
  Definition guarded_unary_observation_ir_grammar_id : string :=
    "guarded-unary-observation.boolean-term.v5".
  Definition guarded_unary_observation_ir_semantic_sha256 : string :=
    "d736e05a5d357eb7a08d2559b6192dc66c06931f59cd3d07d3315378f7328c11".
  Definition guarded_unary_observation_ir_binding_sha256 : string :=
    "c47e7e8928864d652b8a6757168638bfb60a23255469e6fda9670a7c1bfa93ba".
  Definition guarded_unary_observation_term_sha256 : string :=
    "defef1446fdbf50ef8f0f3a61871a3c9c36047f23aafd7502bd0567e1e764a55".
  Definition compcert_evidence_id : string :=
    "3316474990fbcc7b9dbc85b7e9a1f3c9a09e07ea2b11ed96a1ac44f41dc4edf8".
  Definition compcert_common_proof_sha256 : string :=
    "9f1b09a74ad1f164d09f28d790e293344e0a320d859d839555c296d9278c19f6".
  Definition observation_model_id : string :=
    "cpython.guard-selected-unary-boolean-clight-observation.v17".
  Definition source_normalization_profile : string :=
    "cpython.guard-selected-unary-observation-ir-to-clight.v18".
  Definition canonical_postlude_profile : string :=
    "cpython.unary-truth.observable-consume1-canonical-bool.v1".
  Definition fast_macro_body_sha256 : string :=
    "474f01758cfec262f55e613ecd3ef63ea2b5c0576fa68c0d0c48594b4b87ecdc".
  Definition macro_effect_semantic_sha256 : string :=
    "847be7075552d904d598d76a08a18a6c109677f2118e3a48e22cff3ade6d7bb3".
  Definition macro_effect_source_witness_sha256 : string :=
    "664f73efb3986b2141a7c1106a8451844bb49bf417c91e03e3244a08ec3c0e00".
  Definition guarded_route_profile : string :=
    "cpython.guard+installer+context-frontier+selected-source-bindings.v2".
  Definition installer_source_sha256 : string :=
    "08d1dd881472185c858d951e82fbe6802d5a7419851b7109db8e7a3204e4ec62".
  Definition generated_unary_postlude_semantic_sha256 : string :=
    "0b063ca7a3589264a9ecf9168855efcb108b49b3b08d8926464e562b91121f04".
  Definition generated_unary_postlude_source_witness_sha256 : string :=
    "00e1ce3d7410fc48b4813c7ff9aae5a58f1698eb64fdba98ae7a51330ff9b6f0".
  Definition generated_unary_fast_target_sha256 : string :=
    "1de12c0afe1b38a4ff4ac686ba81a566609a75bc6536a1a7950c5af43f45b875".
  Definition generated_unary_fast_action_sha256 : string :=
    "55c22858dfb851124e6a042e2d87a80c8d3a0fc0a6a141050475af58319505eb".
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
    "1ae19ac2c3282c1b6b46fd2182890c0e6c7424dcae602702629b6f3469f104d5".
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
    Some "9dcab9116d433da432d5d759e292f494fab9420dc11df9aec6a6e49f26d9a8d8".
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
    Some "0b063ca7a3589264a9ecf9168855efcb108b49b3b08d8926464e562b91121f04".
  Definition generated_unary_stackref_cleanup_postlude_source_sha256 :
      option string :=
    Some "00e1ce3d7410fc48b4813c7ff9aae5a58f1698eb64fdba98ae7a51330ff9b6f0".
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
    "02ab0889b4057e19da487905bec12dbc4f3c211d351c93fc3e6734eaab52e62d".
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
    "5e563792949ea80c49233a24e5c4cc73eafde9b07695762f2fcf55b780f891bd".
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
    "nonnegative-measure-precondition-excludes-error".
  Definition generated_unary_stack_commit_slice_sha256 : string :=
    "0b502531b481a8234e01153d50bb4b747724c263cc4e7c314db9c12bbc978842".
  Definition generated_unary_stack_commit_clight_ast_sha256 : string :=
    "ac345f580aa888e417f6c6100ac6ef580d076519a620e3d7e038944a410ad02e".
  Definition generated_unary_stack_commit_certificate_sha256 : string :=
    "a872ed9a3968c7f2c4be04f237a01aa9e216d27c04b552549a86f44194847143".


  Definition natural_measure_source_profile_sha256 : string :=
    "9aa3a36f9d8d3facebf27568a5a0d1fcb1972cdd3c8e5094ca2855ce57509380".
  Definition natural_measure_logical_representation : string :=
    "c-cell=Z.of_nat(logical-measure)".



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



    Definition observed_natural_measure
        (action_observation : CObservation) : option Z :=
      match observed_outcome action_observation with
      | ClightBigstep.Out_return
          (Some (Values.Vlong measure, _return_type)) =>
          Some (Integers.Int64.signed measure)
      | _ => None
      end.

    Definition extracted_fast_observable_postlude :
        CObservation -> TruthObservation -> Prop :=
      generated_unary_postlude
        extracted_generated_unary_postlude_receipt
        (fast_natural_measure_postlude observed_natural_measure).

    Definition extracted_generic_observable_postlude :
        CObservation -> TruthObservation -> Prop :=
      generated_unary_postlude
        extracted_generated_unary_postlude_receipt
        (generic_natural_measure_postlude observed_natural_measure).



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


      natural_measure_state_relation :
        forall action_observation,
          execute_from
            (ciap_fast_function extracted_checked_clight_pair)
            initial_env initial_temps initial_memory
            action_observation ->
          natural_measure_representation observed_natural_measure
            action_observation;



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
      forall action_observation,
        execute_function
          (ciap_fast_function extracted_checked_clight_pair) s
          action_observation ->
        natural_measure_representation observed_natural_measure
          action_observation.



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
      intros s _ action_observation Hexecution.
      apply (natural_measure_state_relation s action_observation).
      unfold execute_function in Hexecution.
      exact Hexecution. Qed.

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

        apply action_postlude_observation_bind_congruence.
        - exact Haction.
        - apply generated_unary_postlude_agreement.
          apply natural_measure_postlude_agreement.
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
End ToBoolListExtracted.

Print Assumptions ToBoolListExtracted.extracted_guard_sufficient.
Print Assumptions ToBoolListExtracted.extracted_guarded_refinement.
Print Assumptions ToBoolListExtracted.extracted_deopt_preservation.
Print Assumptions
  ToBoolListExtracted.extracted_conditional_contextual_refinement.
Print Assumptions ToBoolListExtracted.extracted_generated_unary_postlude_valid_checked.
Print Assumptions ToBoolListExtracted.extracted_stackref_fast_close_execution_agreement.
Print Assumptions ToBoolListExtracted.extracted_generated_stackref_cleanup_call_execution_agreement.
Print Assumptions ToBoolListExtracted.extracted_fast_canonical_stackref_cleanup_execution_agreement.
Print Assumptions ToBoolListExtracted.extracted_stack_commit_execution_agreement.
Print Assumptions ToBoolListExtracted.extracted_frame_set_stackpointer_source_contract.
Print Assumptions ToBoolListExtracted.extracted_source_frame_publication_adequacy.




(** Capability-parameterized intermediate proof bridges. *)
(** capability-bridge-plan-sha256: b50b5b1b1c7785b93df78d2b033d4d72bce04a1a98fe24e23e74d70cf0b05bf2 *)
Definition proof_binding_capability_bridge_plan_sha256 : string :=
  "b50b5b1b1c7785b93df78d2b033d4d72bce04a1a98fe24e23e74d70cf0b05bf2".
Definition proof_binding_capability_bridge_sha256s : list string :=
  ["2cf78da6438f9be6aa5a21eec71ed3f644af37771f216f1399e859bbcecdbc2c"; "c713c947e3c5ce466adfc616b52839d5fa775fe35d7719ec83a99625d26571ec"; "3723fda63ea7317b32cec54a082d5cabef88c11af03438abb79c58a43bb22e81"; "4cfa425d87fcefbe6c5619c1ea80f682135ffebfd0dd864983a490e41f9de313"].
(** capability-bridge: guard-sufficiency <- guard-entails-action-domain,installer-guard-compatibility; schema=proof-bridge.capability-conjunction.v1; sha256=2cf78da6438f9be6aa5a21eec71ed3f644af37771f216f1399e859bbcecdbc2c *)
(** capability-bridge: fast-generic-agreement <- action-contract-compatibility,stack-transition-safety; schema=proof-bridge.capability-conjunction.v1; sha256=c713c947e3c5ce466adfc616b52839d5fa775fe35d7719ec83a99625d26571ec *)
(** capability-bridge: effect-free-deopt <- direct; schema=proof-bridge.capability-conjunction.v1; sha256=3723fda63ea7317b32cec54a082d5cabef88c11af03438abb79c58a43bb22e81 *)
(** capability-bridge: conditional-dispatch-refinement <- effect-free-deopt,fast-generic-agreement,guard-sufficiency; schema=proof-bridge.conditional-dispatch.v1; sha256=4cfa425d87fcefbe6c5619c1ea80f682135ffebfd0dd864983a490e41f9de313 *)
Definition extracted_capability_bridge_composition :=
  @CPythonEffectBridges.typed_conditional_contextual_refinement.

(** Goal-directed proof binding.  The hash is computed after erasing opcode, family, uop, helper, and provenance names. *)
(** Automatically synthesized atomic extraction adapter. *)
(** automatic-adapter-schema: effect-ir.semantic-atoms.v1 *)
(** automatic-adapter-sha256: b5b821310585c86bc250fb0dab692fe39e028408040155f0eb5d27df80ab9092 *)
(** adapter-effect-ir-sha256: e76269961f963dead327f03c1cf27e8cf9858e68025845472f2fc4b14b37d77b *)
(** semantic-binding-ir-sha256: cef17f64b8246ddcce60a90dca55792718bd021bf46b74bea5ff6663f53a6e04 *)
(** semantic-contract-id: direct.atomic.f68f91ff41a0d312dbd6.v1 *)
(** semantic-contract-sha256: f68f91ff41a0d312dbd6c98b04beff2f1789b7418328a9730bf741f1c30e3e07 *)
(** proof-schema: proof-schema.conditional-dispatch.v1 *)
(** proof-goal-sha256: 12a266e80f49965bc3a4d28e6b350506336e468bc20fd4332cfc9da2fc4e5e40 *)
Definition extracted_goal_directed_composition :=
  CPythonSpecialization.conditional_contextual_refinement.
