(** The specialization installation path was checked against Python/specialize.c:2893 (_Py_Specialize_ToBool). *)
From CRIS.cpython_common Require Import Specialization.
(** Generated from [TO_BOOL_STR] in CPython
    3.16.0a0 (87b120fdb58afd8f7cb79daa87122334e295b70c).  Only the
    exact-string guard-selected generic route is materialized.  The
    action theorem compares Clight observations and derives the Boolean observation from typed source structure without a handwritten helper meaning. *)
From Stdlib Require Import Bool List String ZArith.
From compcert Require Import Clight ClightBigstep Events Integers Memory Maps Values.
From CRIS.cpython_common Require Import Specialization.
From CRISCompCert Require Import CompCertIdenticalActionObservation.
From ClightGenerated Require Import GuardedUnaryObservationClightCertificate GuardedUnaryStackCommitClightCertificate FrameStackPointerHelperClightCertificate GeneratedUnaryFramePublicationClightCertificate GuardSelectedCleanupClightCertificate.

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
Module ToBoolStrExtracted.

  Definition proof_binding_source_rule_sha256 : string :=
    "2b2f928bf7e360f582e5fdc237cb1da4d6d5929ad313fdc1b32338d8a9200913".
  Definition proof_binding_fast_action_kind : string :=
    "uop".
  Definition proof_binding_fast_action_uop : string :=
    "_TO_BOOL_STR".
  Definition proof_binding_fast_action_helper : string :=
    "".
  Definition proof_binding_fast_action_operation : string :=
    "".
  Definition proof_binding_fast_action_body_sha256 : string :=
    "9150f0074da1bfbe3d2e1ecb3d1042ac16e6d00cca0a07afdf36794a5f2261d3".
  Definition proof_binding_action_precondition_facts_sha256 : string :=
    "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945".
  Definition proof_binding_guard_facts_sha256 : string :=
    "b539abe1b4e8d635171837fc230d564226fae1b2fbd1fea23734f22d227a24b9".
  Definition proof_binding_macro_parts_sha256 : string :=
    "e188ce337444cfcfc81304afabdf39476c52a32cfb562c8ce974c63ca8fdca12".
  Definition proof_binding_state_counter_access_facts_sha256 : string :=
    "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945".
  Definition proof_binding_predicate_semantic_ids : list string :=
    ["cpython.predicate.exact-string.v1"; "cpython.predicate.exact-string.v1"].
  Definition proof_binding_predicate_semantic_sha256s : list string :=
    ["f57dc9793f9576da55212536f2012e34168fa4138a7cf83de9e8af16724ac121"; "f57dc9793f9576da55212536f2012e34168fa4138a7cf83de9e8af16724ac121"].
  Definition proof_binding_predicate_semantic_contexts : list string :=
    ["guard"; "installation"].
  Definition proof_binding_predicate_semantics_sha256 : string :=
    "9491d178d091d0cfd0f41072617fd81d294616acbadf102fe6ffd099085d625f".
  Definition proof_binding_fact_provenance_sha256 : string :=
    "ae15319fafa723d8d147fb40fa04d30b15055cd5ab830d4412f548ee97d1b674".

  Definition source_version : string :=
    "3.16.0a0".
  Definition source_commit : string := "87b120fdb58afd8f7cb79daa87122334e295b70c".
  Definition source_file : string := "Python/bytecodes.c".
  Definition source_line : nat := 589.
  Definition opcode_name : string := "TO_BOOL_STR".
  Definition opcode_number : nat := 215.
  Definition family_name : string := "TO_BOOL".
  Definition deopt_target : string := "TO_BOOL".
  Definition semantic_operation_source_label : string :=
    "truth-test".
  Definition checked_c_semantic_boundary : string :=
    "singleton-measure-bool".
  Definition generic_path_semantic_sha256 : string :=
    "0a8318775a149a6945c4a53ef1f39962a455ca3b907c76489e5d2571075ce140".
  Definition generic_path_binding_sha256 : string :=
    "b12dee35582ee181d818d281714a7e86aaf8201c1d7300059757ac7d9740c208".
  Definition guarded_unary_observation_ir_grammar_id : string :=
    "guarded-unary-observation.boolean-term.v5".
  Definition guarded_unary_observation_ir_semantic_sha256 : string :=
    "b9a89a35dcbf75650196931d34ea8ea3b43754602e4036f7c7e481b99e7088a4".
  Definition guarded_unary_observation_ir_binding_sha256 : string :=
    "1d02cce79048cb753e112e2bd83a6bb8a0679c6611812509c3d0aa9d8c18e551".
  Definition guarded_unary_observation_term_sha256 : string :=
    "52241ec45692dd016211665af353b2f09b774b9a5cd770f3256de608e10d1444".
  Definition compcert_evidence_id : string :=
    "036ba589d167d9107f82c97b55decd8c8a74c9e522238dff6951091f5bd54fcc".
  Definition compcert_common_proof_sha256 : string :=
    "be7504e19592001c729f78076ad1c0cbd322c29e72a5a24fe0064f5864c6e56f".
  Definition observation_model_id : string :=
    "cpython.guard-selected-unary-boolean-clight-observation.v17".
  Definition source_normalization_profile : string :=
    "cpython.guard-selected-unary-observation-ir-to-clight.v18".
  Definition canonical_postlude_profile : string :=
    "cpython.unary-truth.observable-consume1-canonical-bool.v1".
  Definition fast_macro_body_sha256 : string :=
    "9150f0074da1bfbe3d2e1ecb3d1042ac16e6d00cca0a07afdf36794a5f2261d3".
  Definition macro_effect_semantic_sha256 : string :=
    "847be7075552d904d598d76a08a18a6c109677f2118e3a48e22cff3ade6d7bb3".
  Definition macro_effect_source_witness_sha256 : string :=
    "e5e0960b6ca78966faab437b8b0ad00e5182d8f1c225f9cefb479f4ca99e542a".
  Definition guarded_route_profile : string :=
    "cpython.guard+installer+context-frontier+selected-source-bindings.v2".
  Definition installer_source_sha256 : string :=
    "08d1dd881472185c858d951e82fbe6802d5a7419851b7109db8e7a3204e4ec62".
  Definition generated_unary_postlude_semantic_sha256 : string :=
    "aa5583b0fc8dedab1a87d60882c88a2037942d3f0614189704d758b9134686dd".
  Definition generated_unary_postlude_source_witness_sha256 : string :=
    "612ef2c5a6d63afa64824d306e16e94feb79d45a9d0bfe6e9df4bcedefe35d91".
  Definition generated_unary_fast_target_sha256 : string :=
    "465fad216e6918c415c077c9d1d30459b7d3f357896c993d79c5913c76fbcbbb".
  Definition generated_unary_fast_action_sha256 : string :=
    "91ddc7cea9841870a736b0bdd80f824f7cad4b0237ef7dc5c345337022cd1990".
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
    "exact-specialized-to-close-event".
  Definition generated_unary_cleanup_normalization_sha256 : string :=
    "bd4fdfb06b759f0e571c69f068ed9ca8ef0d59c3b5bc0b7fdb49478196398011".
  Definition generated_unary_cleanup_external_atom : option string :=
    Some "_CRISStackRefClose".
  Definition generated_unary_cleanup_event_count : nat :=
    1.
  Definition generated_unary_cleanup_action_linkage_kind : string :=
    "opaque-normalized-external-event".
  Definition generated_unary_concrete_cleanup_source_sha256 :
      option string :=
    None.
  Definition generated_unary_cleanup_source_sha256s : list string :=
    ["457fda48d2fed3fd81ae58d03fc4daab400d2892c5bd9f9f3eb4de51dd92a411"; "6888fbfdeea5066ab7cf8d02e28233daa296cf029f9a07275a8a8381851adecc"; "8947db2301dedb6883abacf48d00a505bce12de2fd0c34c918d360e31ce2dc37"; "654c220a5d629ada9b85134091cfe7d862e2565b29cb67957387b20479d90de3"; "a4b2ec828274c10e3ae8fafcba1914e7a9b99f719483b9d9dbd3de803b944284"; "bff1c769356a8b5a5ecd50858a33cce3b1f4cf2bf4ba8c4dabdac3cf22dc56b9"; "66f46b28ddba38ad94c65179a354ab01646956cf7f2257c16e675e3739c613b8"; "2c6c1f1e91498a927a23f09376094fb74a7c38677d20f47e31de3d000ace7b1f"; "ccde7e6603c811025d7a6aaf7ec5e443c4a3e9f21b3566895cd1a2fb9bee44e1"; "bd9705eb11792f99019760a9b9030a69b9a216b8d56a627ed6345475f8c335f4"; "135bd4d4ff28f3b99180593b4c8dffe18a4e02a5e56d12498e4d02f4caee056c"; "03ea5677354c79ad96f3becf74f0b4308c46643fbc15e9ee979d4bd609c6379b"; "86841d964e11f5fa757396adbe56ffc610bc1f044ef58a4c224f336125cdcc14"; "8b4ceff000dffc6608fba2e15bb585b7c86b421a0089118672d1244c56d85a4b"; "97e01d96cd63e619c9ff613f368dbe020910b2c906d47ec9a978ccce2e0357cc"; "f605cd077ec623679de28d7c9392e569f47e04c9dd6522ffc92afe4d9bebdeb4"; "0b97c4b45a8ef89ad9e7cdbf5e4e635985162a0d7eeb8572f6fdbafa049ad945"; "2c98aa98337befccf8da13b22c5b2aac4539479185e68ff73a1c2944abf644ce"; "fc50bec6255dbcf940155dcffde3f94e00076757aa096688b3e1c0bfd3a32d89"; "b73a2635f6d72a3e836d895549e612be77a64625749ab42f5a0b8a9939f0b76c"].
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
    Some "cpython.guard-residualized-cleanup-source-effect-frontier.v9".
  Definition generated_unary_cleanup_frontier_status : string :=
    "open-source-effect-frontier".
  Definition generated_unary_cleanup_relational_shared_leaf_symbols :
      list string :=
    ["unicode_dealloc"].
  Definition generated_unary_cleanup_selected_route_kind : option string :=
    Some "exact-shared-leaf".
  Definition generated_unary_cleanup_selected_route_guard_residualization :
      option string :=
    Some "constant-true-selected-generic-branch".
  Definition generated_unary_cleanup_selected_route_unselected_effect :
      option string :=
    Some "_CRISUnselectedGuardSelectedDestructor".
  Definition generated_unary_cleanup_selected_route_clight_profile_id :
      option string :=
    Some "cpython.guard-selected-exact-cleanup-clight.v2".
  Definition generated_unary_cleanup_selected_route_clight_semantic_sha256 :
      option string :=
    Some "aa579ee19f7e36a5e46d26d5e443e5c0c06a5a634011fdf1cbc4a769ef049230".
  Definition generated_unary_cleanup_selected_route_source_projection_kind :
      option string :=
    Some "byte-exact-specialized-wrapper+guard-residualized-generic-tp-dealloc-leaf+refcount-zero-path+opaque-common-callbacks+byte-exact-generated-calls+distinct-guard-selected-clight-branches".
  Definition generated_unary_cleanup_selected_route_effect_symbols :
      list string :=
    ["unicode_dealloc"].
  Definition generated_unary_cleanup_selected_route_source_sha256s :
      list string :=
    ["2c98aa98337befccf8da13b22c5b2aac4539479185e68ff73a1c2944abf644ce"; "fc50bec6255dbcf940155dcffde3f94e00076757aa096688b3e1c0bfd3a32d89"; "0b97c4b45a8ef89ad9e7cdbf5e4e635985162a0d7eeb8572f6fdbafa049ad945"; "b73a2635f6d72a3e836d895549e612be77a64625749ab42f5a0b8a9939f0b76c"; "8b4ceff000dffc6608fba2e15bb585b7c86b421a0089118672d1244c56d85a4b"; "86841d964e11f5fa757396adbe56ffc610bc1f044ef58a4c224f336125cdcc14"; "f605cd077ec623679de28d7c9392e569f47e04c9dd6522ffc92afe4d9bebdeb4"; "97e01d96cd63e619c9ff613f368dbe020910b2c906d47ec9a978ccce2e0357cc"].
  Definition generated_unary_cleanup_selected_route_generated_call_sha256s :
      list string :=
    ["7275d35b6bf283d2f1c272fe0ba42dc0b2a8091177e20ad1cfdbea08fcae92f6"; "6192561fbb0f082d682dc40cb84f591ffb37354dc2d69cc187d7f2723f3fe28b"].
  Definition generated_unary_cleanup_selected_route_postlude_sha256 :
      option string :=
    Some "aa5583b0fc8dedab1a87d60882c88a2037942d3f0614189704d758b9134686dd".
  Definition generated_unary_cleanup_selected_route_clight_ast_sha256 :
      option string :=
    Some "06fc3582546956c198acffc1ead285d53f5fea35f91113be60ff0293f92349e1".
  Definition generated_unary_cleanup_selected_route_certificate_sha256 :
      option string :=
    Some "060f705a6d1ed5f4c58480a58620526db2bebf00987a2149d30de1022dd07072".
  Definition generated_unary_cleanup_frontier_semantic_sha256 :
      option string :=
    Some "e64f71cf97888bbde075499bf3678b082d508565802978bc6428326be1b60c57".
  Definition generated_unary_cleanup_frontier_source_effect_sha256 :
      option string :=
    Some "7a9ef1e91d3a137754d082060ab3e5324ec51a68b5e04d8e50568a687238025b".
  Definition generated_unary_cleanup_guard_entailed_atomic_contracts :
      list string :=
    [].
  Definition generated_unary_cleanup_frontier_obligations : list string :=
    ["cleanup-relational-shared-leaf-frame-noninterference:db2d0ec50f8b6f649b6fbea13df32abdff573e8c9b0bb28351c9cd88f7d58bed"].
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
    ["db2d0ec50f8b6f649b6fbea13df32abdff573e8c9b0bb28351c9cd88f7d58bed"].
  Definition generated_unary_cleanup_relational_shared_leaf_obligations :
      list string :=
    ["cleanup-relational-shared-leaf-frame-noninterference:db2d0ec50f8b6f649b6fbea13df32abdff573e8c9b0bb28351c9cd88f7d58bed"].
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
    "fcaa28884cd210df1adb72cfa9266bfee3bb454ef71daba07031d10145cbcb3a".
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
    "297ca32eb005d6b9c9e055be4cab3147fe57e9fe4fec1f16b28d67488fa3d5e7".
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
    "no-explicit-publish".
  Definition generated_unary_generic_cleanup_frame_sync_kind : string :=
    "publish-validate-close-invalidate".
  Definition generated_unary_cleanup_frame_context_relation : string :=
    "specialized-nonpublishing-vs-generic-published".
  Definition generated_unary_cleanup_frame_context_obligations : list string :=
    ["cleanup-relational-shared-leaf-frame-noninterference:db2d0ec50f8b6f649b6fbea13df32abdff573e8c9b0bb28351c9cd88f7d58bed"; "generic-cleanup-published-prefix-safe"].
  Definition generated_unary_cleanup_frame_adequacy_status : string :=
    "source-effect-frontier-open".
  Definition generated_unary_frame_cleanup_frontier_status : string :=
    "open-source-effect-frontier".
  Definition generated_unary_frame_cleanup_frontier_semantic_sha256 :
      option string :=
    Some "e64f71cf97888bbde075499bf3678b082d508565802978bc6428326be1b60c57".
  Definition generated_unary_stack_commit_external_atom : string :=
    "_CRISStackCommitBool".
  Definition generated_unary_stack_commit_event_count : nat :=
    1.
  Definition guard_selected_generic_error_mode : string :=
    "unreachable-under-guarded-observation-precondition".
  Definition guard_selected_generic_error_unreachability_basis : string :=
    "valid-packed-observation-excludes-negative-measure".
  Definition generated_unary_stack_commit_slice_sha256 : string :=
    "8b550a04d95ee25c591be261188ff17d715381f57d0cadccbf27c9d48625d52f".
  Definition generated_unary_stack_commit_clight_ast_sha256 : string :=
    "dc4cb559588b7c2c6a3eac94683ab7b5ffdb4537f55baedc7ecefce2d62804e6".
  Definition generated_unary_stack_commit_certificate_sha256 : string :=
    "03c168520aeb2477fe2557c80315acd38cd0eb72fd11a43bdfc84b498d807eab".


  Definition singleton_measure_source_profile_sha256 : string :=
    "36db94f8fb11c074fac69923b192c430c15ace288931919ca6a3375b8fb0e17b".
  Definition singleton_measure_observer_encoding : string :=
    "fast-truth+2*generic-truth+4*negative-measure".
  Definition singleton_measure_logical_representation : string :=
    "packed-code-in-{0,3}".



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



  Definition extracted_cleanup_selected_destructor_bodies_distinct :=
    GuardSelectedCleanupClightCertificate.extracted_guard_selected_destructor_bodies_distinct.
  Definition extracted_cleanup_selected_destructor_projection :=
    GuardSelectedCleanupClightCertificate.extracted_guard_selected_destructor_projection.
  Definition extracted_cleanup_selected_destructor_execution_agreement :=
    GuardSelectedCleanupClightCertificate.extracted_guard_selected_destructor_execution_agreement.
  Definition extracted_guard_selected_cleanup_bodies_distinct :=
    GuardSelectedCleanupClightCertificate.extracted_guard_selected_cleanup_bodies_distinct.
  Definition extracted_guard_selected_cleanup_projection :=
    GuardSelectedCleanupClightCertificate.extracted_guard_selected_cleanup_projection.
  Definition extracted_guard_selected_cleanup_same_state_execution_agreement :=
    GuardSelectedCleanupClightCertificate.extracted_guard_selected_cleanup_execution_agreement.
  Definition extracted_guard_selected_cleanup_globalenv :=
    GuardSelectedCleanupClightCertificate.extracted_guard_selected_cleanup_globalenv.
  Definition extracted_fast_guard_selected_cleanup_function :=
    GuardSelectedCleanupClightCertificate.extracted_fast_guard_selected_cleanup_function.
  Definition extracted_generic_guard_selected_cleanup_function :=
    GuardSelectedCleanupClightCertificate.extracted_generic_guard_selected_cleanup_function.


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
    Definition PostludeObservation : Type :=
      (TruthObservation * option bool)%type.
    Definition CleanupObservation : Type := CObservation.
    Definition MacroObservation : Type :=
      (PostludeObservation * CleanupObservation)%type.
    Definition Outcome : Type := MacroObservation -> Prop.



    Definition observed_singleton_measure_code
        (action_observation : CObservation) : option Z :=
      match observed_outcome action_observation with
      | ClightBigstep.Out_return
          (Some (Values.Vint packed_code, _return_type)) =>
          Some (Integers.Int.signed packed_code)
      | _ => None
      end.

    Definition extracted_fast_observable_postlude :
        CObservation -> TruthObservation -> Prop :=
      generated_unary_postlude
        extracted_generated_unary_postlude_receipt
        (fast_singleton_measure_postlude
          observed_singleton_measure_code).

    Definition extracted_generic_observable_postlude :
        CObservation -> TruthObservation -> Prop :=
      generated_unary_postlude
        extracted_generated_unary_postlude_receipt
        (generic_singleton_measure_postlude
          observed_singleton_measure_code).



    Theorem extracted_observable_postlude_stack_shape :
      forall action_observation (observation : MacroObservation),
        extracted_fast_observable_postlude
          action_observation (fst (fst observation)) ->
        unary_truth_observed_input_consumption
          (fst (fst observation)) = 1%nat /\
        unary_truth_observed_output_count
          (fst (fst observation)) = 1%nat.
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

      (** Parameters for the projected cleanup body.  The cleanup theorem is
          universal over these environments; its memory is not independent:
          [execute_cleanup_after] takes the action's final memory below. *)
      cleanup_initial_env : env;
      cleanup_initial_temps : temp_env;


      singleton_measure_state_relation :
        forall action_observation,
          execute_from
            (ciap_fast_function extracted_checked_clight_pair)
            initial_env initial_temps initial_memory
            action_observation ->
          singleton_measure_representation
            observed_singleton_measure_code action_observation;



      (** This is the explicit runtime/model boundary left by the
          guard-residualized cleanup SourceEffect closure.  It is not inferred
          from a helper name.  The content-addressed obligations above state
          exactly which calls still require non-reentrancy evidence. *)

      (** Source evidence reaches a callback/shared-leaf cleanup boundary.
          The proof therefore requires a typed observer and an explicit proof
          that it cannot distinguish frame publication. *)
      cleanup_frame_observer :
        generated_cleanup_callback_observer;
      cleanup_frame_observer_noninterference_holds :
        generated_cleanup_callback_noninterference
          cleanup_frame_observer;


      (** Generic behavior outside the installed guarded route is
          deliberately opaque and is never parsed by this proof. *)
      opaque_generic_outside_guard : Outcome;
    }.


    Definition cleanup_frontier_runtime_precondition (s : State) : Prop :=

      generated_cleanup_callback_noninterference
        (cleanup_frame_observer s).

    Theorem cleanup_frontier_runtime_precondition_holds :
      forall s, cleanup_frontier_runtime_precondition s.
    Proof.
      intros s. unfold cleanup_frontier_runtime_precondition.

      exact (cleanup_frame_observer_noninterference_holds s).
    Qed.


    Definition extracted_cleanup_frame_observer_counterexample :=
      generated_cleanup_frame_observing_callback_counterexample.



    Definition extracted_fast_cleanup_callback_observation (s : State) :
        option bool :=
      Some (cleanup_frame_observer s
        (generated_cleanup_callback_publication_of_frame_kind
          extracted_fast_cleanup_frame_publication_kind)).

    Definition extracted_generic_cleanup_callback_observation (s : State) :
        option bool :=
      Some (cleanup_frame_observer s
        (generated_cleanup_callback_publication_of_frame_kind
          extracted_generic_cleanup_frame_publication_kind)).

    Theorem extracted_cleanup_callback_observation_agreement :
      forall s,
        extracted_fast_cleanup_callback_observation s =
        extracted_generic_cleanup_callback_observation s.
    Proof.
      intros s. unfold extracted_fast_cleanup_callback_observation,
        extracted_generic_cleanup_callback_observation.
      f_equal.
      eapply generated_cleanup_callback_frame_kind_agreement.
      - exact extracted_fast_cleanup_callback_publication_binding.
      - exact extracted_generic_cleanup_callback_publication_binding.
      - exact (cleanup_frame_observer_noninterference_holds s).
    Qed.


    Definition extracted_guard (s : State) : bool := runtime_guard s.

    Definition execute_function
        (function : Clight.function) (s : State) : COutcome :=
      execute_from function
        (initial_env s) (initial_temps s) (initial_memory s).


    Definition execute_cleanup_after
        (function : Clight.function)
        (s : State)
        (action_observation : CObservation) : COutcome :=
      fun cleanup_observation =>
        identical_action_execution Clight.function_entry2
          extracted_guard_selected_cleanup_globalenv
          (fn_body function)
          (cleanup_initial_env s)
          (cleanup_initial_temps s)
          (observed_memory action_observation)
          (observed_trace cleanup_observation)
          (observed_temps cleanup_observation)
          (observed_memory cleanup_observation)
          (observed_outcome cleanup_observation).



    Definition extracted_fast_path_precondition (s : State) : Prop :=
      cleanup_frontier_runtime_precondition s /\
      (forall action_observation,
        execute_function
          (ciap_fast_function extracted_checked_clight_pair) s
          action_observation ->
        singleton_measure_representation
          observed_singleton_measure_code action_observation).



    Definition observable_postlude_with_callback
        (postlude : CObservation -> TruthObservation -> Prop)
        (callback_observation : option bool) :
        CObservation -> PostludeObservation -> Prop :=
      fun action_observation observation =>
        postlude action_observation (fst observation) /\
        snd observation = callback_observation.

    Definition selected_macro
        (action : COutcome)
        (postlude : CObservation -> TruthObservation -> Prop)
        (callback_observation : option bool)
        (cleanup : CObservation -> CleanupObservation -> Prop) : Outcome :=
      action_postlude_cleanup_observation_bind
        action
        (observable_postlude_with_callback
          postlude callback_observation)
        cleanup.

    Definition extracted_specialized (s : State) : Outcome :=
      selected_macro
        (execute_function
          (ciap_fast_function extracted_checked_clight_pair) s)
        extracted_fast_observable_postlude
        (extracted_fast_cleanup_callback_observation s)
        (execute_cleanup_after
          extracted_fast_guard_selected_cleanup_function s).

    Definition extracted_selected_generic (s : State) : Outcome :=
      selected_macro
        (execute_function
          (ciap_generic_function extracted_checked_clight_pair) s)
        extracted_generic_observable_postlude
        (extracted_generic_cleanup_callback_observation s)
        (execute_cleanup_after
          extracted_generic_guard_selected_cleanup_function s).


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
      split.
      - exact (cleanup_frontier_runtime_precondition_holds s).
      - intros action_observation Hexecution.
        apply (singleton_measure_state_relation s action_observation).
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

      assert (Htruth_postlude :
        forall action_observation truth_observation,
          extracted_fast_observable_postlude
            action_observation truth_observation <->
          extracted_generic_observable_postlude
            action_observation truth_observation).
      {{
        intros action_observation truth_observation.

        apply generated_unary_postlude_agreement.
        apply singleton_measure_postlude_agreement.
      }}
      assert (Hpostlude :
        forall action_observation postlude_observation,
          observable_postlude_with_callback
            extracted_fast_observable_postlude
            (extracted_fast_cleanup_callback_observation s)
            action_observation postlude_observation <->
          observable_postlude_with_callback
            extracted_generic_observable_postlude
            (extracted_generic_cleanup_callback_observation s)
            action_observation postlude_observation).
      {{
        intros action_observation postlude_observation.
        unfold observable_postlude_with_callback.
        split; intros (Htruth & Hcallback); split.
        - apply (proj1 (Htruth_postlude action_observation
            (fst postlude_observation))). exact Htruth.
        - rewrite <- (extracted_cleanup_callback_observation_agreement s).
          exact Hcallback.
        - apply (proj2 (Htruth_postlude action_observation
            (fst postlude_observation))). exact Htruth.
        - rewrite (extracted_cleanup_callback_observation_agreement s).
          exact Hcallback.
      }}
      assert (Hcleanup :
        forall action_observation cleanup_observation,
          execute_cleanup_after
            extracted_fast_guard_selected_cleanup_function s
            action_observation cleanup_observation <->
          execute_cleanup_after
            extracted_generic_guard_selected_cleanup_function s
            action_observation cleanup_observation).
      {{
        intros action_observation cleanup_observation.
        unfold execute_cleanup_after.
        exact
          (extracted_guard_selected_cleanup_same_state_execution_agreement
            Clight.function_entry2
            extracted_guard_selected_cleanup_globalenv
            (cleanup_initial_env s)
            (cleanup_initial_temps s)
            (observed_memory action_observation)
            (observed_trace cleanup_observation)
            (observed_temps cleanup_observation)
            (observed_memory cleanup_observation)
            (observed_outcome cleanup_observation)).
      }}
      assert (Hselected :
        contextual_refinement
          (extracted_specialized s) (extracted_selected_generic s)).
      {{
        intro observation.
        unfold extracted_specialized, extracted_selected_generic,
          selected_macro.
        apply action_postlude_cleanup_observation_bind_congruence.
        - exact Haction.
        - exact Hpostlude.
        - exact Hcleanup.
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
End ToBoolStrExtracted.

Print Assumptions ToBoolStrExtracted.extracted_guard_sufficient.
Print Assumptions ToBoolStrExtracted.extracted_guarded_refinement.
Print Assumptions ToBoolStrExtracted.extracted_deopt_preservation.
Print Assumptions
  ToBoolStrExtracted.extracted_conditional_contextual_refinement.
Print Assumptions ToBoolStrExtracted.extracted_generated_unary_postlude_valid_checked.
Print Assumptions ToBoolStrExtracted.extracted_stack_commit_execution_agreement.
Print Assumptions ToBoolStrExtracted.extracted_frame_set_stackpointer_source_contract.
Print Assumptions ToBoolStrExtracted.extracted_source_frame_publication_adequacy.

Print Assumptions ToBoolStrExtracted.extracted_cleanup_selected_destructor_bodies_distinct.
Print Assumptions ToBoolStrExtracted.extracted_cleanup_selected_destructor_projection.
Print Assumptions ToBoolStrExtracted.extracted_cleanup_selected_destructor_execution_agreement.
Print Assumptions ToBoolStrExtracted.extracted_guard_selected_cleanup_bodies_distinct.
Print Assumptions ToBoolStrExtracted.extracted_guard_selected_cleanup_projection.
Print Assumptions ToBoolStrExtracted.extracted_guard_selected_cleanup_same_state_execution_agreement.
Print Assumptions ToBoolStrExtracted.extracted_cleanup_frame_observer_counterexample.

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
(** automatic-adapter-sha256: 0240d57ebf3ab5f537a2d14a3708a441e451deb48d24989986a8c6aba2150166 *)
(** adapter-effect-ir-sha256: de9fac9e2963c5f510cdc67a98f83e1bade5729adc360427ef3376e4af83ca02 *)
(** semantic-binding-ir-sha256: 721dafd5c6ff2f6499857851f1da4b75e6ce3d95ea805e63ad9c79bedbdfae9b *)
(** semantic-contract-id: direct.atomic.a9aef20f6832bc1ac442.v1 *)
(** semantic-contract-sha256: a9aef20f6832bc1ac442678310f09fb0dec49e698985ded1902d7fe4089ee3db *)
(** proof-schema: proof-schema.conditional-dispatch.v1 *)
(** proof-goal-sha256: 871afcd2a2356a5d20298b60f2cc9866f0b0e9e7262618db296929e4a019551e *)
Definition extracted_goal_directed_composition :=
  CPythonSpecialization.conditional_contextual_refinement.
