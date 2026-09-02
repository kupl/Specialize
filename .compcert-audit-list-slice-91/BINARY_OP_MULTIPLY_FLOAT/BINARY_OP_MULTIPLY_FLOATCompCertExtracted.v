(** The specialization installation path was checked against Python/specialize.c:2390 (_Py_Specialize_BinaryOp). *)
From CRIS.cpython_common Require Import Specialization.
(** Generated from [BINARY_OP_MULTIPLY_FLOAT] in CPython
    3.16.0a0 (87b120fdb58afd8f7cb79daa87122334e295b70c).  The guarded action
    theorem compares direct Clight execution observations and assigns no
    handwritten Python meaning to [PyFloat_FromDouble]. *)
From Stdlib Require Import Bool List String ZArith.
From compcert Require Import Clight ClightBigstep Events Memory Maps Values.
From CRIS.cpython_common Require Import Specialization.
From CRISCompCert Require Import CompCertIdenticalActionObservation.
From ClightGenerated Require Import FloatMultiplyBinaryClightCertificate.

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
Module BinaryOpMultiplyFloatExtracted.

  Definition proof_binding_source_rule_sha256 : string :=
    "681c0828a131f8843b7394627f6ff59c78d4b7f7fcab4ef7b3d1a919851b8bdb".
  Definition proof_binding_fast_action_kind : string :=
    "uop".
  Definition proof_binding_fast_action_uop : string :=
    "_BINARY_OP_MULTIPLY_FLOAT".
  Definition proof_binding_fast_action_helper : string :=
    "".
  Definition proof_binding_fast_action_operation : string :=
    "multiply".
  Definition proof_binding_fast_action_body_sha256 : string :=
    "1cceea3091e7f33a6b3434ab24bc6c55bfb2a539f6d7aa2c863f3130a7dba9f6".
  Definition proof_binding_action_precondition_facts_sha256 : string :=
    "7eba83e11d031aaa07cc275727c17fb8efbd242004f060e1121674a34c4f1265".
  Definition proof_binding_guard_facts_sha256 : string :=
    "3fdd51dd375f3855bd30b6ea9fef708e57b5843965083056ff61414155b75fdb".
  Definition proof_binding_macro_parts_sha256 : string :=
    "30640d5e69f97b7e353b9f7471e699c4ad2123008f06e54fe5c20dd4794ff9d8".
  Definition proof_binding_state_counter_access_facts_sha256 : string :=
    "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945".
  Definition proof_binding_predicate_semantic_ids : list string :=
    ["cpython.predicate.exact-float.v1"; "cpython.predicate.exact-float.v1"; "cpython.predicate.exact-float.v1"; "cpython.predicate.exact-float.v1"; "cpython.predicate.exact-float.v1"].
  Definition proof_binding_predicate_semantic_sha256s : list string :=
    ["959e47580684abef6f06b68fb7598392341405d1935eec5a7e42d262f5e17c91"; "959e47580684abef6f06b68fb7598392341405d1935eec5a7e42d262f5e17c91"; "959e47580684abef6f06b68fb7598392341405d1935eec5a7e42d262f5e17c91"; "959e47580684abef6f06b68fb7598392341405d1935eec5a7e42d262f5e17c91"; "959e47580684abef6f06b68fb7598392341405d1935eec5a7e42d262f5e17c91"].
  Definition proof_binding_predicate_semantic_contexts : list string :=
    ["guard"; "guard"; "fast-action-assert"; "fast-action-assert"; "installation"].
  Definition proof_binding_predicate_semantics_sha256 : string :=
    "dc280bd5717d670f04837cc85c290b6a73f872d0a686377e664441b62f151d94".
  Definition proof_binding_fact_provenance_sha256 : string :=
    "91d30c9ca9fd5603a85c44591bbc3ae38a5db33836fd0189536f9797487edca3".

  Definition source_version : string :=
    "3.16.0a0".
  Definition source_commit : string := "87b120fdb58afd8f7cb79daa87122334e295b70c".
  Definition source_file : string := "Python/bytecodes.c".
  Definition source_line : nat := 839.
  Definition opcode_name : string := "BINARY_OP_MULTIPLY_FLOAT".
  Definition opcode_number : nat := 133.
  Definition family_name : string := "BINARY_OP".
  Definition deopt_target : string := "BINARY_OP".
  Definition semantic_operation_source_label : string :=
    "multiply".
  Definition opaque_c_leaf : string :=
    "PyFloat_FromDouble".
  Definition generic_path_semantic_sha256 : string :=
    "28ba82fafc349f8fa176c392a8f93a7a6439d09161f741d1054120c34052c65b".
  Definition generic_path_binding_sha256 : string :=
    "0f694fcb305c8cdf7de2258403a8fad429dacfcabe59a5a56e8810ff37f4d5af".
  Definition compcert_evidence_id : string :=
    "3b4f1614041c574c1b313715338aaaadcb914c950559a21183418a376f847a4b".
  Definition compcert_common_proof_sha256 : string :=
    "a55520367aa501b8e08e6bb1511ccaed1d43bf5e2d27f74621cf1097b0395737".
  Definition observation_model_id : string :=
    "cpython-exact-float-binary-guarded-identical-clight-action.v1".
  Definition source_normalization_profile : string :=
    "cpython.exact-float-ob-fval+c-double-op+opaque-PyFloat_FromDouble.v1".
  Definition canonical_postlude_profile : string :=
    "cpython.exact-float-binary.consume2-result-or-no-pop-null-error.v1".
  Definition fast_macro_body_sha256 : string :=
    "1cceea3091e7f33a6b3434ab24bc6c55bfb2a539f6d7aa2c863f3130a7dba9f6".
  Definition macro_effect_semantic_sha256 : string :=
    "b40840ea80cc158828f2891aad3bedfced914004c33dd388a958e59a3b963c98".
  Definition macro_effect_source_witness_sha256 : string :=
    "08c734e7b107b109002358f096457d96ccc891232777bdb6c1d20cc72d588cd2".
  Definition generated_postlude_semantic_sha256 : string :=
    "edfef7c4f5827920c445961dc90682534397c498a7cd1389310d1f442b8c5fdd".
  Definition generated_postlude_source_witness_sha256 : string :=
    "592c6dc323a2c0d46cdc03a2fd8b7a0afde97c9cb80cad64d67093f6e9a1c826".
  Definition generated_fast_target_sha256 : string :=
    "719a29b19f4cbf5b2a17074390d678d4d731f5d938dab5ef11a58694a06033c9".
  Definition generated_fast_action_sha256 : string :=
    "95a24596add1be42bac07baed5798db1779168e6d12928af6309123e61aca4d8".
  Definition generated_fast_error_label_sha256 : string :=
    "469b05e9e7ea53005c616c9f3f82bb6d839f511b118881de9489a643ec4d9a99".
  Definition generated_generic_target_sha256 : string :=
    "2ff460ac801236f817ae7384d577eadb7121e4f8a3fe66aabe9b951301e14e93".
  Definition generated_generic_action_sha256 : string :=
    "46a1c21449ed560721a005466f70968d1e54697d9a9b3a49008de466d3caad26".
  Definition generated_generic_error_label_sha256 : string :=
    "469b05e9e7ea53005c616c9f3f82bb6d839f511b118881de9489a643ec4d9a99".
  Definition guarded_route_profile : string :=
    "cpython.exact-float-binary.two-guards+two-selectors+number-slot.v1".
  Definition installer_branch_sha256 : string :=
    "5fdc084146be346463c7d393ec6ec68937438c882433c34815a824b99ce525c4".
  Definition installed_selector_cases : list string :=
    ["NB_MULTIPLY"; "NB_INPLACE_MULTIPLY"].

  Definition extracted_checked_clight_pair :
      checked_identical_action_pair :=
    FloatMultiplyBinaryClightCertificate.extracted_checked_identical_action_pair.
  Definition extracted_clight_function_identity :=
    FloatMultiplyBinaryClightCertificate.extracted_float_fast_generic_clight_identity.
  Definition exact_float_clight_ge : genv :=
    FloatMultiplyBinaryClightCertificate.extracted_float_action_globalenv.
  Definition extracted_fast_wrapper_globalenv_binding :=
    FloatMultiplyBinaryClightCertificate.extracted_float_fast_globalenv_binding.
  Definition extracted_generic_wrapper_globalenv_binding :=
    FloatMultiplyBinaryClightCertificate.extracted_float_generic_globalenv_binding.
  Definition extracted_clight_relational_witness :=
    FloatMultiplyBinaryClightCertificate.extracted_float_action_execution_agreement.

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
      direct_float_binary_macro_observation.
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
            direct_float_binary_observed_input_consumption observation = 2%nat /\
            direct_float_binary_observed_output_count observation = 1%nat
        | DirectFloatBinaryNullError =>
            direct_float_binary_observed_input_consumption observation = 0%nat /\
            direct_float_binary_observed_output_count observation = 0%nat
        end.
    Proof.
      intros action_observation observation Hpostlude.
      exact (generated_retained_binary_postlude_stack_shape
        extracted_generated_postlude_receipt CObservation observed_outcome
        action_observation observation Hpostlude).
    Qed.

    Definition contextual_refinement (left right : Outcome) : Prop :=
      forall observation, left observation <-> right observation.

    Record State : Type := {
      runtime_guard : bool;
      initial_env : env;
      initial_temps : temp_env;
      initial_memory : Memory.Mem.mem;
      (** Only the guard-reachable generic path is materialized. *)
      opaque_generic_outside_guard : Outcome;
    }.

    Definition extracted_guard (s : State) : bool := runtime_guard s.
    Definition extracted_fast_path_precondition (_ : State) : Prop := True.

    Definition execute_function
        (function : Clight.function) (s : State) : COutcome :=
      fun observation =>
        identical_action_execution Clight.function_entry2 exact_float_clight_ge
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
        exact (FloatMultiplyBinaryClightCertificate.extracted_float_action_execution_agreement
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
End BinaryOpMultiplyFloatExtracted.

Print Assumptions
  BinaryOpMultiplyFloatExtracted.extracted_conditional_contextual_refinement.

(** Capability-parameterized intermediate proof bridges. *)
(** capability-bridge-plan-sha256: b2346d2c88dc004b6cc1bcd81eaac0835d5799bbc160b6be4389554b4dc616a1 *)
Definition proof_binding_capability_bridge_plan_sha256 : string :=
  "b2346d2c88dc004b6cc1bcd81eaac0835d5799bbc160b6be4389554b4dc616a1".
Definition proof_binding_capability_bridge_sha256s : list string :=
  ["d3400c0b600e32a49ba52ae8a2ba1fa83e674759f41625b7b14d69984ff4e718"; "464e412aa8c018a1959ba247b5f782f15aa52bad1cca76272253b6b0a9bf5bc1"; "6777d16afcfcc4cc7911cf7cb8007d07e53348de83052e746aea4803f302c79a"; "40f2ae40460aa5ece4262fb224ff4399718521dcdfb69d83eed313b2f9d1a861"].
(** capability-bridge: guard-sufficiency <- guard-entails-action-domain,guard-entails-action-domain; schema=proof-bridge.capability-conjunction.v1; sha256=d3400c0b600e32a49ba52ae8a2ba1fa83e674759f41625b7b14d69984ff4e718 *)
(** capability-bridge: fast-generic-agreement <- exception-observation-preservation; schema=proof-bridge.capability-conjunction.v1; sha256=464e412aa8c018a1959ba247b5f782f15aa52bad1cca76272253b6b0a9bf5bc1 *)
(** capability-bridge: effect-free-deopt <- direct; schema=proof-bridge.capability-conjunction.v1; sha256=6777d16afcfcc4cc7911cf7cb8007d07e53348de83052e746aea4803f302c79a *)
(** capability-bridge: conditional-dispatch-refinement <- effect-free-deopt,fast-generic-agreement,guard-sufficiency; schema=proof-bridge.conditional-dispatch.v1; sha256=40f2ae40460aa5ece4262fb224ff4399718521dcdfb69d83eed313b2f9d1a861 *)
Definition extracted_capability_bridge_composition :=
  @CPythonEffectBridges.typed_conditional_contextual_refinement.

(** Goal-directed proof binding.  The hash is computed after erasing opcode, family, uop, helper, and provenance names. *)
(** Automatically synthesized atomic extraction adapter. *)
(** automatic-adapter-schema: effect-ir.semantic-atoms.v1 *)
(** automatic-adapter-sha256: 67c879da287e5561533994f8720407dd0d80bfce91ecfe585d3be2d81182193a *)
(** adapter-effect-ir-sha256: f52da6f0ce89725a9326b60748da484ded100a31dc67fd488c26b56ec603cc49 *)
(** semantic-binding-ir-sha256: 423b6224d75bf6ce142d1935c7538293fe4463788b6afd7e8fb8253aa7ca8dd0 *)
(** semantic-contract-id: direct.atomic.b6f6330e7feab774ab0e.v1 *)
(** semantic-contract-sha256: b6f6330e7feab774ab0ebaff4ea8a6a8f6a6ba0a85b33f8f6047f973d6b2c150 *)
(** proof-schema: proof-schema.conditional-dispatch.v1 *)
(** proof-goal-sha256: b82bfc60b7d6e9a0d74ad17fb5f5648ce598acf5765410ca211554f20325fbc6 *)
Definition extracted_goal_directed_composition :=
  CPythonSpecialization.conditional_contextual_refinement.
