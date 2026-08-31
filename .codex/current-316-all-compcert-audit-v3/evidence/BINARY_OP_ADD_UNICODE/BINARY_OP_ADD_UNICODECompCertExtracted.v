(** The specialization installation path was checked against Python/specialize.c:2368 (_Py_Specialize_BinaryOp). *)
From CRIS.cpython_common Require Import Specialization.
(** Generated from [BINARY_OP_ADD_UNICODE] in CPython
    3.16.0a0 (87b120fdb58afd8f7cb79daa87122334e295b70c).  Only the
    exact-string guard-selected generic route is materialized.  The action
    theorem compares Clight observations and assigns no handwritten string
    meaning to [PyUnicode_Concat]. *)
From Stdlib Require Import Bool List String ZArith.
From compcert Require Import Clight ClightBigstep Events Memory Maps Values.
From CRIS.cpython_common Require Import Specialization.
From CRISCompCert Require Import CompCertIdenticalActionObservation.
From ClightGenerated Require Import UnicodeAddIdenticalActionClightCertificate.

Import ListNotations.
Open Scope string_scope.

(** Kernel-visible lower obligations selected from EffectIR. *)
Definition proof_binding_required_guard_obligations :
    list (CPythonEffectBridges.LowerObligationKind
      CPythonEffectBridges.GuardStage) :=
  CPythonEffectBridges.GuardEntailsActionDomain :: CPythonEffectBridges.GuardEntailsActionDomain :: nil.
Definition proof_binding_required_fast_obligations :
    list (CPythonEffectBridges.LowerObligationKind
      CPythonEffectBridges.FastStage) :=
  CPythonEffectBridges.ExceptionObservationPreservation :: nil.
Definition proof_binding_required_deopt_obligations :
    list (CPythonEffectBridges.LowerObligationKind
      CPythonEffectBridges.DeoptStage) :=
  nil.
Module BinaryOpAddUnicodeExtracted.

  Definition proof_binding_source_rule_sha256 : string :=
    "fabac235cb566a4c03a5ef9f906e7e58db97318fb81c4bbb5356834f278b3482".
  Definition proof_binding_fast_action_kind : string :=
    "uop".
  Definition proof_binding_fast_action_uop : string :=
    "_BINARY_OP_ADD_UNICODE".
  Definition proof_binding_fast_action_helper : string :=
    "".
  Definition proof_binding_fast_action_operation : string :=
    "unicode-add-value-observation".
  Definition proof_binding_fast_action_body_sha256 : string :=
    "a1aa024ca2e4d4d0a154f8cc10c5616ecd4bc70f08e601cb20184474f7995822".
  Definition proof_binding_action_precondition_facts_sha256 : string :=
    "8f99ffc0ba8a7d32a905c84c408b074a0e9ffb7efc7ba9d12a12c47c08027d32".
  Definition proof_binding_guard_facts_sha256 : string :=
    "dc40f7daca67d86580a76ff12937827d3bf2b30dac7305df6397e3f6b4165dcd".
  Definition proof_binding_macro_parts_sha256 : string :=
    "f4109a533562333b75544629df84242cb308ecc999e4c71b6cb632b8e9747a41".
  Definition proof_binding_state_counter_access_facts_sha256 : string :=
    "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945".
  Definition proof_binding_predicate_semantic_ids : list string :=
    ["cpython.predicate.exact-string.v1"; "cpython.predicate.exact-string.v1"; "cpython.predicate.exact-string.v1"; "cpython.predicate.exact-string.v1"; "cpython.predicate.exact-string.v1"].
  Definition proof_binding_predicate_semantic_sha256s : list string :=
    ["f57dc9793f9576da55212536f2012e34168fa4138a7cf83de9e8af16724ac121"; "f57dc9793f9576da55212536f2012e34168fa4138a7cf83de9e8af16724ac121"; "f57dc9793f9576da55212536f2012e34168fa4138a7cf83de9e8af16724ac121"; "f57dc9793f9576da55212536f2012e34168fa4138a7cf83de9e8af16724ac121"; "f57dc9793f9576da55212536f2012e34168fa4138a7cf83de9e8af16724ac121"].
  Definition proof_binding_predicate_semantic_contexts : list string :=
    ["guard"; "guard"; "fast-action-assert"; "fast-action-assert"; "installation"].
  Definition proof_binding_predicate_semantics_sha256 : string :=
    "e7f0d72867129d96560a31cd2c7d57d8d581181bd655d8c66e12dbd3d385c2b0".
  Definition proof_binding_fact_provenance_sha256 : string :=
    "99d86f11c9e0701235574f502f2738f84651337f1cbaef5c365bb0d8934bd7f1".

  Definition source_version : string :=
    "3.16.0a0".
  Definition source_commit : string := "87b120fdb58afd8f7cb79daa87122334e295b70c".
  Definition source_file : string := "Python/bytecodes.c".
  Definition source_line : nat := 963.
  Definition opcode_name : string := "BINARY_OP_ADD_UNICODE".
  Definition opcode_number : nat := 131.
  Definition family_name : string := "BINARY_OP".
  Definition deopt_target : string := "BINARY_OP".
  Definition semantic_operation_source_label : string :=
    "unicode-add-value-observation".
  Definition opaque_c_leaf : string :=
    "PyUnicode_Concat".
  Definition generic_path_semantic_sha256 : string :=
    "855edf0df0374f38cf34f1c6ce407b8fafc4da068fb3b907eeb52b8ee462eb8e".
  Definition generic_path_binding_sha256 : string :=
    "78c0fc22c3f90d1ef9e98818194f0c6dab3de6f30e1f3925a53cc517e71bdeed".
  Definition compcert_evidence_id : string :=
    "8b4a2f7ae10ae4dc6cc5f811e2852871be58cf40ea735c4b41c38d98b13fd7b4".
  Definition compcert_common_proof_sha256 : string :=
    "9f1b09a74ad1f164d09f28d790e293344e0a320d859d839555c296d9278c19f6".
  Definition observation_model_id : string :=
    "cpython.exact-unicode-add-guarded-identical-clight-action.v1".
  Definition source_normalization_profile : string :=
    "cpython.exact-unicode-add.same-opaque-concat-leaf.v1".
  Definition canonical_postlude_profile : string :=
    "cpython.retained-binary.consume2-result-or-no-pop-null-error.v1".
  Definition fast_macro_body_sha256 : string :=
    "a1aa024ca2e4d4d0a154f8cc10c5616ecd4bc70f08e601cb20184474f7995822".
  Definition macro_effect_semantic_sha256 : string :=
    "b40840ea80cc158828f2891aad3bedfced914004c33dd388a958e59a3b963c98".
  Definition macro_effect_source_witness_sha256 : string :=
    "08c734e7b107b109002358f096457d96ccc891232777bdb6c1d20cc72d588cd2".
  Definition generated_postlude_semantic_sha256 : string :=
    "64d9cdf51e618666da3e693529b12b79edb0e8545d4e418f7d60f61471492e88".
  Definition generated_postlude_source_witness_sha256 : string :=
    "4073de44733cc000f99efe6103633dc4e60e286e0832722384026bdbeb4ca216".
  Definition generated_fast_target_sha256 : string :=
    "6c97202957330aabee3ce2232400e49956bd7f760d838582139f554ad28db88f".
  Definition generated_fast_action_sha256 : string :=
    "dd9a3cf6ae3584a835adca278afc37400d1a2a58540683855f59c7d3e6ab8eb1".
  Definition generated_fast_error_label_sha256 : string :=
    "469b05e9e7ea53005c616c9f3f82bb6d839f511b118881de9489a643ec4d9a99".
  Definition generated_generic_target_sha256 : string :=
    "2ff460ac801236f817ae7384d577eadb7121e4f8a3fe66aabe9b951301e14e93".
  Definition generated_generic_action_sha256 : string :=
    "46a1c21449ed560721a005466f70968d1e54697d9a9b3a49008de466d3caad26".
  Definition generated_generic_error_label_sha256 : string :=
    "469b05e9e7ea53005c616c9f3f82bb6d839f511b118881de9489a643ec4d9a99".
  Definition guarded_route_profile : string :=
    "cpython.exact-unicode-add.two-guards+two-selectors+sequence-slot.v1".
  Definition installer_branch_sha256 : string :=
    "d8f1e3551687061a0a6b41a8d05eaf8b4511d021657e7cde8822b9e619e49e4e".
  Definition installed_selector_cases : list string :=
    ["NB_ADD"; "NB_INPLACE_ADD"].

  Definition extracted_checked_clight_pair :
      checked_identical_action_pair :=
    UnicodeAddIdenticalActionClightCertificate.extracted_checked_identical_action_pair.
  Definition extracted_clight_function_identity :=
    UnicodeAddIdenticalActionClightCertificate.extracted_fast_generic_clight_identity.
  Definition exact_unicode_clight_ge : genv :=
    UnicodeAddIdenticalActionClightCertificate.extracted_action_globalenv.
  Definition extracted_fast_wrapper_globalenv_binding :=
    UnicodeAddIdenticalActionClightCertificate.extracted_fast_globalenv_binding.
  Definition extracted_generic_wrapper_globalenv_binding :=
    UnicodeAddIdenticalActionClightCertificate.extracted_generic_globalenv_binding.
  Definition extracted_clight_relational_witness :=
    UnicodeAddIdenticalActionClightCertificate.extracted_action_execution_agreement.

  Section RelationalSpecialization.
    Record CObservation : Type := {
      observed_trace : Events.trace;
      observed_temps : temp_env;
      observed_memory : Memory.Mem.mem;
      observed_outcome : ClightBigstep.outcome;
    }.

    Definition COutcome : Type := CObservation -> Prop.
    Definition extracted_generated_postlude_receipt :
        generated_binary_postlude_receipt :=
      {| gbpr_fast_cleanup := GeneratedPostActionConsumesTwo;
         gbpr_generic_cleanup := GeneratedPostActionConsumesTwo;
         gbpr_fast_error := GeneratedInterpreterErrorUnwind;
         gbpr_generic_error := GeneratedInterpreterErrorUnwind;
         gbpr_fast_cleanup_call_count := 2%nat;
         gbpr_generic_cleanup_call_count :=
           2%nat;
         gbpr_fast_result_store_offset :=
           (-2)%Z;
         gbpr_generic_result_store_offset :=
           (-2)%Z;
         gbpr_fast_success_stack_delta :=
           (-1)%Z;
         gbpr_generic_success_stack_delta :=
           (-1)%Z |}.

    Definition extracted_generated_postlude_valid : bool :=
      generated_retained_binary_postlude_valid
        extracted_generated_postlude_receipt.

    Theorem extracted_generated_postlude_valid_checked :
      extracted_generated_postlude_valid = true.
    Proof. vm_compute. reflexivity. Qed.

    Definition MacroObservation : Type :=
      retained_binary_macro_observation.
    Definition Outcome : Type := MacroObservation -> Prop.

    Definition extracted_observable_postlude :
        CObservation -> MacroObservation -> Prop :=
      generated_retained_binary_postlude
        extracted_generated_postlude_receipt observed_outcome.

    Theorem extracted_observable_postlude_stack_shape :
      forall action_observation observation,
        extracted_observable_postlude action_observation observation ->
        match observation with
        | DirectFloatBinarySuccess _ =>
            retained_binary_observed_input_consumption observation = 2%nat /\
            retained_binary_observed_output_count observation = 1%nat
        | DirectFloatBinaryNullError =>
            retained_binary_observed_input_consumption observation = 0%nat /\
            retained_binary_observed_output_count observation = 0%nat
        end.
    Proof.
      intros action_observation observation Hpostlude.
      exact (generated_retained_binary_postlude_stack_shape
        extracted_generated_postlude_receipt
        CObservation observed_outcome action_observation observation
        Hpostlude).
    Qed.

    Definition contextual_refinement (left right : Outcome) : Prop :=
      forall observation, left observation <-> right observation.

    Record State : Type := {
      runtime_guard : bool;
      initial_env : env;
      initial_temps : temp_env;
      initial_memory : Memory.Mem.mem;
      (** Generic behavior outside the installed exact-string route is
          deliberately opaque and is never parsed by this proof. *)
      opaque_generic_outside_guard : Outcome;
    }.

    Definition extracted_guard (s : State) : bool := runtime_guard s.
    Definition extracted_fast_path_precondition (_ : State) : Prop := True.

    Definition execute_function
        (function : Clight.function) (s : State) : COutcome :=
      fun observation =>
        identical_action_execution Clight.function_entry2 exact_unicode_clight_ge
          (fn_body function)
          (initial_env s) (initial_temps s) (initial_memory s)
          (observed_trace observation)
          (observed_temps observation)
          (observed_memory observation)
          (observed_outcome observation).

    Definition selected_macro (action : COutcome) : Outcome :=
      identical_action_observation_bind action extracted_observable_postlude.

    Definition extracted_specialized (s : State) : Outcome :=
      selected_macro
        (execute_function
          (ciap_fast_function extracted_checked_clight_pair) s).

    Definition extracted_selected_generic (s : State) : Outcome :=
      selected_macro
        (execute_function
          (ciap_generic_function extracted_checked_clight_pair) s).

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
        exact (UnicodeAddIdenticalActionClightCertificate.extracted_action_execution_agreement
          (initial_env s) (initial_temps s) (initial_memory s)
          (observed_trace action_observation)
          (observed_temps action_observation)
          (observed_memory action_observation)
          (observed_outcome action_observation)).
      }
      assert (Hselected :
        contextual_refinement
          (extracted_specialized s) (extracted_selected_generic s)).
      {
        intro observation.
        unfold extracted_specialized, extracted_selected_generic,
          selected_macro.
        apply (identical_action_observation_bind_congruence
          CObservation MacroObservation
          (execute_function
            (ciap_fast_function extracted_checked_clight_pair) s)
          (execute_function
            (ciap_generic_function extracted_checked_clight_pair) s)
          extracted_observable_postlude).
        exact Haction.
      }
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
End BinaryOpAddUnicodeExtracted.

Print Assumptions
  BinaryOpAddUnicodeExtracted.extracted_guard_sufficient.
Print Assumptions
  BinaryOpAddUnicodeExtracted.extracted_guarded_refinement.
Print Assumptions
  BinaryOpAddUnicodeExtracted.extracted_deopt_preservation.
Print Assumptions
  BinaryOpAddUnicodeExtracted.extracted_conditional_contextual_refinement.

(** Capability-parameterized intermediate proof bridges. *)
(** capability-bridge-plan-sha256: 0f92d3ea8d65836203078b197f803b5b29324c025275e6e9e6c1e6c7a8532d5f *)
Definition proof_binding_capability_bridge_plan_sha256 : string :=
  "0f92d3ea8d65836203078b197f803b5b29324c025275e6e9e6c1e6c7a8532d5f".
Definition proof_binding_capability_bridge_sha256s : list string :=
  ["d3400c0b600e32a49ba52ae8a2ba1fa83e674759f41625b7b14d69984ff4e718"; "6fa2174319086ad1bb14458cb44b3e6ff0725dea91895b688a6fba0feffccab0"; "6777d16afcfcc4cc7911cf7cb8007d07e53348de83052e746aea4803f302c79a"; "99180d3e9ccc714ab79081d8dc19144613b1b4a29b203e8cc103062d9ff48ef9"].
(** capability-bridge: guard-sufficiency <- guard-entails-action-domain,guard-entails-action-domain; schema=proof-bridge.capability-conjunction.v1; sha256=d3400c0b600e32a49ba52ae8a2ba1fa83e674759f41625b7b14d69984ff4e718 *)
(** capability-bridge: fast-generic-agreement <- exception-observation-preservation; schema=proof-bridge.capability-conjunction.v1; sha256=6fa2174319086ad1bb14458cb44b3e6ff0725dea91895b688a6fba0feffccab0 *)
(** capability-bridge: effect-free-deopt <- direct; schema=proof-bridge.capability-conjunction.v1; sha256=6777d16afcfcc4cc7911cf7cb8007d07e53348de83052e746aea4803f302c79a *)
(** capability-bridge: conditional-dispatch-refinement <- effect-free-deopt,fast-generic-agreement,guard-sufficiency; schema=proof-bridge.conditional-dispatch.v1; sha256=99180d3e9ccc714ab79081d8dc19144613b1b4a29b203e8cc103062d9ff48ef9 *)
Definition extracted_capability_bridge_composition :=
  @CPythonEffectBridges.typed_conditional_contextual_refinement.

(** Goal-directed proof binding.  The hash is computed after erasing opcode, family, uop, helper, and provenance names. *)
(** Automatically synthesized stateful extraction adapter. *)
(** automatic-adapter-schema: effect-ir.semantic-atoms.v1 *)
(** automatic-adapter-sha256: a95b86e06cdffc89e26e62508c39f3ac23b008ce8ac8368e5a952b14d0960aba *)
(** adapter-effect-ir-sha256: 184342254bd52386a76cd776328f1faac84e63e552e1a2889507607b12482795 *)
(** semantic-binding-ir-sha256: bde5447698e09c94508a40ec8937386fa8350e8db4ef20e0488b4e3808064c25 *)
(** typed-layout-ir-sha256: f0d1adc93a9625c409a22a6a8e5bc25436a7c21e2c664ca44543aaf5c5fd84a4 *)
(** semantic-contract-id: structural-blueprint.c088a712714c2c5886af.v1 *)
(** semantic-contract-sha256: c088a712714c2c5886af1e348b81c4a5063b52ff6bd0c13502a15da11d6facce *)
(** proof-schema: proof-schema.conditional-dispatch.v1 *)
(** proof-goal-sha256: 21d8602abb624b9d97b2a1594066971e30eed8b5d04f45e6f461ed522a600d0e *)
Definition extracted_goal_directed_composition :=
  CPythonSpecialization.conditional_contextual_refinement.
