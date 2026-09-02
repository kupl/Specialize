(** The specialization installation path was checked against Python/specialize.c:2893 (_Py_Specialize_ToBool). *)
From CRIS.cpython_common Require Import Specialization.
(** Generated from [TO_BOOL_INT] in CPython
    3.16.0a0 (87b120fdb58afd8f7cb79daa87122334e295b70c).  Only the
    exact-compact-int guard-selected generic route is materialized.  The
    action theorem compares Clight observations and derives the Boolean observation from typed source structure without a handwritten helper meaning. *)
From Stdlib Require Import Bool List String ZArith.
From compcert Require Import Clight ClightBigstep Events Integers Memory Maps Values.
From CRIS.cpython_common Require Import Specialization.
From CRISCompCert Require Import CompCertIdenticalActionObservation.
From ClightGenerated Require Import GuardedUnaryObservationClightCertificate GuardedUnaryStackCommitClightCertificate FrameStackPointerHelperClightCertificate GeneratedUnaryFramePublicationClightCertificate GuardSelectedTypeFeatureClightCertificate GuardSelectedCleanupClightCertificate.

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
Module ToBoolIntExtracted.

  Definition proof_binding_source_rule_sha256 : string :=
    "e62fb9c866b7cf1c33d494e38f009060118e0162a8205ba7c972be4dd6146e3e".
  Definition proof_binding_fast_action_kind : string :=
    "uop".
  Definition proof_binding_fast_action_uop : string :=
    "_TO_BOOL_INT".
  Definition proof_binding_fast_action_helper : string :=
    "".
  Definition proof_binding_fast_action_operation : string :=
    "".
  Definition proof_binding_fast_action_body_sha256 : string :=
    "56141daca1c386068d7977f325dc107c93ff4f4a13ce83a022a4d2603827df07".
  Definition proof_binding_action_precondition_facts_sha256 : string :=
    "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945".
  Definition proof_binding_guard_facts_sha256 : string :=
    "c9edc890be14af1e45d459d9c4cd20ff62f744665400aa0fa3a18807666068cc".
  Definition proof_binding_macro_parts_sha256 : string :=
    "06d938103eee2e4367cbc476cfe7db999981bc64d327f112e204acd6e2c0e307".
  Definition proof_binding_state_counter_access_facts_sha256 : string :=
    "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945".
  Definition proof_binding_predicate_semantic_ids : list string :=
    ["cpython.predicate.exact-compact-int.v1"; "cpython.predicate.exact-int.v1"].
  Definition proof_binding_predicate_semantic_sha256s : list string :=
    ["860f3e1e647dc49f192dd37fb3e2ac68b57e46a7c89deebd0b2aad0c758bfb3e"; "e56b799ac325e5adbb8da65286e6bcda7187966980a72bfb0d63681adf339b81"].
  Definition proof_binding_predicate_semantic_contexts : list string :=
    ["guard"; "installation"].
  Definition proof_binding_predicate_semantics_sha256 : string :=
    "d3861453e47af2b50c7b6639a58577b2db915142cdc9ad4a4eaaa3a5f370449e".
  Definition proof_binding_fact_provenance_sha256 : string :=
    "1b2c2a6b2c11553c7ef5d7c86cd7e6dee5ed29c3642f8ff7df6687f221579e6d".

  Definition source_version : string :=
    "3.16.0a0".
  Definition source_commit : string := "87b120fdb58afd8f7cb79daa87122334e295b70c".
  Definition source_file : string := "Python/bytecodes.c".
  Definition source_line : nat := 528.
  Definition opcode_name : string := "TO_BOOL_INT".
  Definition opcode_number : nat := 212.
  Definition family_name : string := "TO_BOOL".
  Definition deopt_target : string := "TO_BOOL".
  Definition semantic_operation_source_label : string :=
    "truth-test".
  Definition checked_c_semantic_boundary : string :=
    "opaque-predicate-bool".
  Definition generic_path_semantic_sha256 : string :=
    "5e521921e55e4c5f0cf198e6edd0e3241c2a998a1ed4026fff2db11a76f905c8".
  Definition generic_path_binding_sha256 : string :=
    "969f76153ea3016811ab59b0e309c73ab75cf3a6a6ea96b6e5939f071347157e".
  Definition guarded_unary_observation_ir_grammar_id : string :=
    "guarded-unary-observation.boolean-term.v5".
  Definition guarded_unary_observation_ir_semantic_sha256 : string :=
    "15b01749e7ec0a34fd38d1b463d21cef7f041d10d5821904b7c3be07cd127725".
  Definition guarded_unary_observation_ir_binding_sha256 : string :=
    "2fc5e2d3fb10c4bc11ddefe6bf84ccad3a3930e508a137846b38ed4aa8147740".
  Definition guarded_unary_observation_term_sha256 : string :=
    "6b8ff42f269d49ba5f82acda1335c5eccdab2a8d10bbbad22bbc3834dad21188".
  Definition compcert_evidence_id : string :=
    "f24b50fa34244971603f1e0dc07baa6d20d5fbb08e3184b7be697dd755acad78".
  Definition compcert_common_proof_sha256 : string :=
    "7b4e1d9886ed3e16c11da2ea97df930f24edacd6f42d7d295c8078f67f5f7f4d".
  Definition observation_model_id : string :=
    "cpython.guard-selected-unary-boolean-clight-observation.v17".
  Definition source_normalization_profile : string :=
    "cpython.guard-selected-unary-observation-ir-to-clight.v18".
  Definition canonical_postlude_profile : string :=
    "cpython.unary-truth.observable-consume1-canonical-bool.v1".
  Definition fast_macro_body_sha256 : string :=
    "56141daca1c386068d7977f325dc107c93ff4f4a13ce83a022a4d2603827df07".
  Definition macro_effect_semantic_sha256 : string :=
    "847be7075552d904d598d76a08a18a6c109677f2118e3a48e22cff3ade6d7bb3".
  Definition macro_effect_source_witness_sha256 : string :=
    "e5e0960b6ca78966faab437b8b0ad00e5182d8f1c225f9cefb479f4ca99e542a".
  Definition guarded_route_profile : string :=
    "cpython.guard+installer+context-frontier+selected-source-bindings.v2".
  Definition installer_source_sha256 : string :=
    "08d1dd881472185c858d951e82fbe6802d5a7419851b7109db8e7a3204e4ec62".
  Definition generated_unary_postlude_semantic_sha256 : string :=
    "47f41cf3a1d90e30f609e7425258c9f07fc8fff235d6f28fbf8b633cb8b7ff6a".
  Definition generated_unary_postlude_source_witness_sha256 : string :=
    "a65ba44d74facfab98e99ae6bef0c600fbc83659da467e6ef8229763824d9c3b".
  Definition generated_unary_fast_target_sha256 : string :=
    "e501c919da9b9369c981add7ee9f4ddcbd83e87e0e55b6848071f9d55683812a".
  Definition generated_unary_fast_action_sha256 : string :=
    "ccd239d5d290c4f0a51a386ff467cdcf828257eabafbfd96cba6563b2a6cc714".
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
    "3b6d2399b77f161ad7e95feaf42fdd5d40ff89825561a11700686c057c8f62d3".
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
    ["457fda48d2fed3fd81ae58d03fc4daab400d2892c5bd9f9f3eb4de51dd92a411"; "6888fbfdeea5066ab7cf8d02e28233daa296cf029f9a07275a8a8381851adecc"; "8947db2301dedb6883abacf48d00a505bce12de2fd0c34c918d360e31ce2dc37"; "654c220a5d629ada9b85134091cfe7d862e2565b29cb67957387b20479d90de3"; "a4b2ec828274c10e3ae8fafcba1914e7a9b99f719483b9d9dbd3de803b944284"; "bff1c769356a8b5a5ecd50858a33cce3b1f4cf2bf4ba8c4dabdac3cf22dc56b9"; "66f46b28ddba38ad94c65179a354ab01646956cf7f2257c16e675e3739c613b8"; "2c6c1f1e91498a927a23f09376094fb74a7c38677d20f47e31de3d000ace7b1f"; "ccde7e6603c811025d7a6aaf7ec5e443c4a3e9f21b3566895cd1a2fb9bee44e1"; "bd9705eb11792f99019760a9b9030a69b9a216b8d56a627ed6345475f8c335f4"; "135bd4d4ff28f3b99180593b4c8dffe18a4e02a5e56d12498e4d02f4caee056c"; "03ea5677354c79ad96f3becf74f0b4308c46643fbc15e9ee979d4bd609c6379b"; "86841d964e11f5fa757396adbe56ffc610bc1f044ef58a4c224f336125cdcc14"; "8b4ceff000dffc6608fba2e15bb585b7c86b421a0089118672d1244c56d85a4b"; "97e01d96cd63e619c9ff613f368dbe020910b2c906d47ec9a978ccce2e0357cc"; "f605cd077ec623679de28d7c9392e569f47e04c9dd6522ffc92afe4d9bebdeb4"; "0b97c4b45a8ef89ad9e7cdbf5e4e635985162a0d7eeb8572f6fdbafa049ad945"; "846993e822369f29c212084be1c80ae6465e1e2e3bcbd3f3f881913a1c5f89b6"; "4a52f91080a041480bd7d4be5051a79946fbb49e898e389d97c802262ad3925c"; "dd9887f04b71dd6709ac2a1236bae4b9dbbbb34c7fa9c53908266ee843d8b25c"].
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
    [].
  Definition generated_unary_cleanup_selected_route_kind : option string :=
    Some "exact-compact-int-freelist".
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
    Some "2506ef7bb4904bf4549c25f786b75f6ceae712b88fe28da776514b22dd66892f".
  Definition generated_unary_cleanup_selected_route_source_projection_kind :
      option string :=
    Some "guard-residualized-exact-compact-destructors+configured-freelist-transition+refcount-zero-path+opaque-common-callbacks+byte-exact-generated-calls+distinct-guard-selected-clight-branches".
  Definition generated_unary_cleanup_selected_route_effect_symbols :
      list string :=
    ["_Py_SetImmortal"; "_Py_FREELIST_FREE"; "PyObject_Free"].
  Definition generated_unary_cleanup_selected_route_source_sha256s :
      list string :=
    ["846993e822369f29c212084be1c80ae6465e1e2e3bcbd3f3f881913a1c5f89b6"; "4a52f91080a041480bd7d4be5051a79946fbb49e898e389d97c802262ad3925c"; "0b97c4b45a8ef89ad9e7cdbf5e4e635985162a0d7eeb8572f6fdbafa049ad945"; "dd9887f04b71dd6709ac2a1236bae4b9dbbbb34c7fa9c53908266ee843d8b25c"; "8b4ceff000dffc6608fba2e15bb585b7c86b421a0089118672d1244c56d85a4b"; "86841d964e11f5fa757396adbe56ffc610bc1f044ef58a4c224f336125cdcc14"; "f605cd077ec623679de28d7c9392e569f47e04c9dd6522ffc92afe4d9bebdeb4"; "97e01d96cd63e619c9ff613f368dbe020910b2c906d47ec9a978ccce2e0357cc"].
  Definition generated_unary_cleanup_selected_route_generated_call_sha256s :
      list string :=
    ["b24fa64a9cc670a89323d115c548a747a21bfbd7776957b82bc6699b13bd34e0"; "6192561fbb0f082d682dc40cb84f591ffb37354dc2d69cc187d7f2723f3fe28b"].
  Definition generated_unary_cleanup_selected_route_postlude_sha256 :
      option string :=
    Some "47f41cf3a1d90e30f609e7425258c9f07fc8fff235d6f28fbf8b633cb8b7ff6a".
  Definition generated_unary_cleanup_selected_route_clight_ast_sha256 :
      option string :=
    Some "53b376ae302308635de17bf1f0ad0d44d7a01637fede3fac8c2104321b210c04".
  Definition generated_unary_cleanup_selected_route_certificate_sha256 :
      option string :=
    Some "060f705a6d1ed5f4c58480a58620526db2bebf00987a2149d30de1022dd07072".
  Definition generated_unary_cleanup_frontier_semantic_sha256 :
      option string :=
    Some "d3d6e5d9dabcbf7644634121b939af68eb4e846fb16a33e75306d35989c486b3".
  Definition generated_unary_cleanup_frontier_source_effect_sha256 :
      option string :=
    Some "3ad25755dd52cb0c307f88914e9911fcf7fc9bcc7e50bea76ec32ccfe536298e".
  Definition generated_unary_cleanup_guard_entailed_atomic_contracts :
      list string :=
    ["compact-integer-predicate"].
  Definition generated_unary_cleanup_frontier_obligations : list string :=
    ["cleanup-mutable-callback-noninterference:cdf360e61bd9d2da2835e4adeffe63d8ee331aea6cdf6e9fdb07d4929679545e"].
  Definition generated_unary_cleanup_mutable_callback_profile_ids :
      list string :=
    ["cpython.source-derived-mutable-record-callback-boundary.v1"].
  Definition generated_unary_cleanup_mutable_callback_semantic_sha256s :
      list string :=
    ["f16678561a7cb1397383339ff586e90327eedc98be0dc3a3394e2ea354a6b646"].
  Definition generated_unary_cleanup_mutable_callback_frontier_atoms :
      list string :=
    ["e53d9abdb6734ea1c4e126cec7785184fa6f1ef4f5d0b1123e3bf974c4aae8c5"].
  Definition generated_unary_cleanup_mutable_callback_statuses :
      list string :=
    ["mutable-whole-record-callback-noninterference-required"].
  Definition generated_unary_cleanup_mutable_callback_obligations :
      list string :=
    ["cleanup-mutable-callback-noninterference:cdf360e61bd9d2da2835e4adeffe63d8ee331aea6cdf6e9fdb07d4929679545e"].
  Definition generated_unary_cleanup_mutable_callback_record_layouts :
      list string :=
    ["a27c048ec9c90733fba0e2703b095e0c51f631b03a2c5aa8370c1494a0b9a5c0"].
  Definition generated_unary_cleanup_relational_shared_leaf_frontier_atoms :
      list string :=
    [].
  Definition generated_unary_cleanup_relational_shared_leaf_obligations :
      list string :=
    [].
  Definition generated_unary_cleanup_macro_expansion_profile_id :
      option string :=
    Some "cpython.compcert-configured-cleanup-macro-expansion.v1".
  Definition generated_unary_cleanup_macro_expansion_semantic_sha256 :
      option string :=
    Some "86920a12dd636a29b5c35ba7c24018f8ae6505b2a4403af2eec058bdc9e293f2".
  Definition generated_unary_cleanup_macro_preprocessed_sha256 :
      option string :=
    Some "26e803149b0b8155686a4960b3ce2a54ecfccb2c0dcf7dbea335ce0c9ee69fe2".
  Definition generated_unary_cleanup_macro_expansion_atoms : list string :=
    ["f4d22729e0d43f22e24357ec5227c70cbf8f674bf454cc3c1b095595bbe4d418"].
  Definition generated_unary_cleanup_macro_configured_function_regions :
      list string :=
    ["b4703a2771653e9f21631cfba035a3a165378d0367bdf4aca75f4773dc5c5fbb"; "a90d0c0b3df144751c3901acce68e6e01f955299b79002041a5578045b9f7caf"; "9b684d2c036c9a3d8fccd1b917eb39a5488b111e00e678f2577086f743199ca0"].
  Definition generated_unary_cleanup_source_function_profile_id :
      option string :=
    Some "cpython.compcert-configured-guard-reachable-source-functions.v3".
  Definition generated_unary_cleanup_source_function_semantic_sha256 :
      option string :=
    Some "942076c099bc6d44dcb602bcfac3f907e6c21fc91adea245f5058556a4bbca72".
  Definition generated_unary_cleanup_source_function_units : list string :=
    ["ea6d7b674142eab50c61b0c58a59e39b38a87603f674d706aebe078d663db9d6"; "3fa0bcb690a04848ffdeb20848bae10315879e39d0320e7c91bfccfbd57d7482"; "68f20af8898fbd3f0986138dd18e6f32959627c127b67dab685d05f1ddf4cd9b"; "5679e24bcca32fb3088959d1ec276e7674c6eeea6cc625c9dac6d47b5a91605d"; "cf70673d3763dae1a20ccead3e19807e4c430534452c1fa6da71592cd73b008f"; "58a2caa72f73f996f8dce2f32bb897fd08a1f7bd1b4543b1ffeeb6f40c28fdda"; "b3bcfe490b0ced8db57ff85a1634c4da5959e8c3119dcbd2e0495080df6f92e0"; "b23a8fd352407629f65a0629b910c30a04b8229c50eecaa4de41981b5bf6b1ea"; "e38b5419096b23402977c6cd5f742545786202f0d581509c14de0ee8c0a67849"; "9849665d9ef9e84a8cb076099d517750a5455906bb4d37e2e2dea6a89decb4f2"; "88296c5353abfdbe87e17801371023cf11fc44197255bf1f62012dbb3e967a2b"].
  Definition generated_unary_cleanup_source_function_pre_regions :
      list string :=
    ["ea77ff932e13b33d0ea611cf5c3642f27cfec8ac601d3bc9ad3d0e86a383fe55"; "ea77ff932e13b33d0ea611cf5c3642f27cfec8ac601d3bc9ad3d0e86a383fe55"; "ea77ff932e13b33d0ea611cf5c3642f27cfec8ac601d3bc9ad3d0e86a383fe55"; "dd963b465ffb60c6b9edb2417b8eeeafad7a0d8f00c6a87d71e099c19ea7021e"; "b4703a2771653e9f21631cfba035a3a165378d0367bdf4aca75f4773dc5c5fbb"; "e0a5a159134d7ca7a8f591cea7c3799910cc8da8787ee1cd7ed0e0cd9f635313"; "c975ec3a81b56659cfa071eec8b58fff4d22cc8c1d21c5cb4dd604409ba4db20"; "a21a77d6e06aea36d944a54fad8e4baf98d10f16c65147fc131d29f12440dc01"; "31e633e847218cb3e1ab5d190967b7c5338246f8f3357c0f8e2f01533f84b3b7"; "abd56f66b036d1d766f6de0369c570985500a6c16923e678e972183b4e9f433a"; "3d60404c46237f5c5ba7c69aaa211ad346368cf590741621720cb5266355c74f"; "ad382dc6b02171adb5911fe48a996f13ab8f3c7b55ad42b18957f9413466bc26"; "46c6b4db14ce651de46204b25dfc2cbecabb629f51c7b2565fdc4086452fb578"; "e65ff0b0feffe30853716f7df817cbe5c74413174117885f43b0f8ad2e764b8a"; "29ae419af84c88c68d9ea74f6d1b8da7b2d1c19c38556878bceb93baf1625daf"; "6c15c6c0badf56371fadcf309ae614e831710fd33c0e4272daa39901d1f8af63"; "6d090e4a5a4d0e73bc1691f7cb9f34d2276a2f752525a6a5bd5c98985866b4c5"; "58f2613ef7c667f56138a30d11f13988910f334297ff758486310764f9bd16e6"; "1f48a36d74d0af79080c34bbca7cff343083cd01acffff8fe22867bb8505a72f"].
  Definition generated_unary_cleanup_source_function_post_regions :
      list string :=
    ["ea77ff932e13b33d0ea611cf5c3642f27cfec8ac601d3bc9ad3d0e86a383fe55"; "ea77ff932e13b33d0ea611cf5c3642f27cfec8ac601d3bc9ad3d0e86a383fe55"; "ea77ff932e13b33d0ea611cf5c3642f27cfec8ac601d3bc9ad3d0e86a383fe55"; "a90d0c0b3df144751c3901acce68e6e01f955299b79002041a5578045b9f7caf"; "b4703a2771653e9f21631cfba035a3a165378d0367bdf4aca75f4773dc5c5fbb"; "e0a5a159134d7ca7a8f591cea7c3799910cc8da8787ee1cd7ed0e0cd9f635313"; "c975ec3a81b56659cfa071eec8b58fff4d22cc8c1d21c5cb4dd604409ba4db20"; "a21a77d6e06aea36d944a54fad8e4baf98d10f16c65147fc131d29f12440dc01"; "31e633e847218cb3e1ab5d190967b7c5338246f8f3357c0f8e2f01533f84b3b7"; "abd56f66b036d1d766f6de0369c570985500a6c16923e678e972183b4e9f433a"; "3d60404c46237f5c5ba7c69aaa211ad346368cf590741621720cb5266355c74f"; "ad382dc6b02171adb5911fe48a996f13ab8f3c7b55ad42b18957f9413466bc26"; "46c6b4db14ce651de46204b25dfc2cbecabb629f51c7b2565fdc4086452fb578"; "e65ff0b0feffe30853716f7df817cbe5c74413174117885f43b0f8ad2e764b8a"; "e472913243726ab0e0306e148fa0da95d8226a552e6ed96ff782b991c13d6d4d"; "6c15c6c0badf56371fadcf309ae614e831710fd33c0e4272daa39901d1f8af63"; "6d090e4a5a4d0e73bc1691f7cb9f34d2276a2f752525a6a5bd5c98985866b4c5"; "58f2613ef7c667f56138a30d11f13988910f334297ff758486310764f9bd16e6"; "1f48a36d74d0af79080c34bbca7cff343083cd01acffff8fe22867bb8505a72f"].
  Definition generated_unary_cleanup_source_function_configured_out_regions :
      list string :=
    ["05a0a46abb40f0dd0581b15f2a74f93094f99a4d93f5b16f13f979793768fe80"; "e8ccbb90a825233577a5f41b0f12f78be0ec7e81339940025f99f70768b9c391"; "1f48a36d74d0af79080c34bbca7cff343083cd01acffff8fe22867bb8505a72f"].
  Definition generated_unary_cleanup_type_feature_profile_id :
      option string :=
    Some "cpython.guard-selected-exact-type-feature-short-circuit-clight.v1".
  Definition generated_unary_cleanup_type_feature_semantic_sha256 :
      option string :=
    Some "c7eaa47be6e09a5411c77f9a7501484c11cf4f39984124284c253e9572fcab80".
  Definition generated_unary_cleanup_exact_type_symbol : option string :=
    Some "PyLong_Type".
  Definition generated_unary_cleanup_type_flags_field : option string :=
    Some "tp_flags".
  Definition generated_unary_cleanup_type_feature_expression :
      option string :=
    Some "( 1UL << 14 )".
  Definition generated_unary_cleanup_type_feature_slot_field :
      option string :=
    Some "tp_is_gc".
  Definition generated_unary_cleanup_type_feature_clight_ast_sha256 :
      option string :=
    Some "b9566f6b38e9c770741a0944bc19f1a7f3a07d136c89294462bf663ecdec37f1".
  Definition generated_unary_cleanup_type_feature_certificate_sha256 :
      option string :=
    Some "d407932f95894c3d879c90c3e93e546444a6d4e6862c4189c81fe6616f06e9eb".


  Definition generated_unary_stack_commit_profile_id : string :=
    "cpython.generated-unary-observed-stackref-memory-normalization.v5".
  Definition generated_unary_stack_commit_normalization_kind : string :=
    "same-slot-result-vs-pop-push".
  Definition generated_unary_fast_stack_memory_realization : string :=
    "overwrite-current-memory".
  Definition generated_unary_generic_stack_memory_realization : string :=
    "pop-push-memory".
  Definition generated_unary_stack_commit_normalization_sha256 : string :=
    "27ce38c9bfd0e567efbdaa3a42dab4be43f147d8f14970b617201721bf711ed7".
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
    "5d56336a2ecea4dfd9f781a54516396d3a1b74ca9b9c0c6733206c84987e85c6".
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
    ["cleanup-mutable-callback-noninterference:cdf360e61bd9d2da2835e4adeffe63d8ee331aea6cdf6e9fdb07d4929679545e"; "generic-cleanup-published-prefix-safe"].
  Definition generated_unary_cleanup_frame_adequacy_status : string :=
    "source-effect-frontier-open".
  Definition generated_unary_frame_cleanup_frontier_status : string :=
    "open-source-effect-frontier".
  Definition generated_unary_frame_cleanup_frontier_semantic_sha256 :
      option string :=
    Some "d3d6e5d9dabcbf7644634121b939af68eb4e846fb16a33e75306d35989c486b3".
  Definition generated_unary_stack_commit_external_atom : string :=
    "_CRISStackCommitBool".
  Definition generated_unary_stack_commit_event_count : nat :=
    1.
  Definition guard_selected_generic_error_mode : string :=
    "unreachable-under-guarded-observation-precondition".
  Definition guard_selected_generic_error_unreachability_basis : string :=
    "selected-C-bool-predicate-has-no-error-channel".
  Definition generated_unary_stack_commit_slice_sha256 : string :=
    "8b550a04d95ee25c591be261188ff17d715381f57d0cadccbf27c9d48625d52f".
  Definition generated_unary_stack_commit_clight_ast_sha256 : string :=
    "dc4cb559588b7c2c6a3eac94683ab7b5ffdb4537f55baedc7ecefce2d62804e6".
  Definition generated_unary_stack_commit_certificate_sha256 : string :=
    "03c168520aeb2477fe2557c80315acd38cd0eb72fd11a43bdfc84b498d807eab".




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


  Definition extracted_cleanup_type_feature_slot_unreachable :=
    GuardSelectedTypeFeatureClightCertificate.cris_guard_selected_type_feature_returns_zero_without_rhs.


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
      cleanup_frontier_runtime_precondition s.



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
    Proof. intros s _. exact (cleanup_frontier_runtime_precondition_holds s). Qed.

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
reflexivity.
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
End ToBoolIntExtracted.

Print Assumptions ToBoolIntExtracted.extracted_guard_sufficient.
Print Assumptions ToBoolIntExtracted.extracted_guarded_refinement.
Print Assumptions ToBoolIntExtracted.extracted_deopt_preservation.
Print Assumptions
  ToBoolIntExtracted.extracted_conditional_contextual_refinement.
Print Assumptions ToBoolIntExtracted.extracted_generated_unary_postlude_valid_checked.
Print Assumptions ToBoolIntExtracted.extracted_stack_commit_execution_agreement.
Print Assumptions ToBoolIntExtracted.extracted_frame_set_stackpointer_source_contract.
Print Assumptions ToBoolIntExtracted.extracted_source_frame_publication_adequacy.
Print Assumptions ToBoolIntExtracted.extracted_cleanup_type_feature_slot_unreachable.
Print Assumptions ToBoolIntExtracted.extracted_cleanup_selected_destructor_bodies_distinct.
Print Assumptions ToBoolIntExtracted.extracted_cleanup_selected_destructor_projection.
Print Assumptions ToBoolIntExtracted.extracted_cleanup_selected_destructor_execution_agreement.
Print Assumptions ToBoolIntExtracted.extracted_guard_selected_cleanup_bodies_distinct.
Print Assumptions ToBoolIntExtracted.extracted_guard_selected_cleanup_projection.
Print Assumptions ToBoolIntExtracted.extracted_guard_selected_cleanup_same_state_execution_agreement.
Print Assumptions ToBoolIntExtracted.extracted_cleanup_frame_observer_counterexample.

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
(** automatic-adapter-sha256: 677796dc7a3533889bdb1414cd191a3b22cfcfe0e4608b7ead8c67f498d1be5f *)
(** adapter-effect-ir-sha256: 562bed537e089d33817e50304667880264d5d9795d1ed562d71b6cd6dd218e91 *)
(** semantic-binding-ir-sha256: aa301ea4074710c02e2f5e1b232c837eb7bd963567218e08b89b4042d170a1ee *)
(** semantic-contract-id: direct.atomic.204ab31e96c7413ccae2.v1 *)
(** semantic-contract-sha256: 204ab31e96c7413ccae2ab76d7b8ce8070c8cc24e5a04341b7df400890951d0e *)
(** proof-schema: proof-schema.conditional-dispatch.v1 *)
(** proof-goal-sha256: 871afcd2a2356a5d20298b60f2cc9866f0b0e9e7262618db296929e4a019551e *)
Definition extracted_goal_directed_composition :=
  CPythonSpecialization.conditional_contextual_refinement.
