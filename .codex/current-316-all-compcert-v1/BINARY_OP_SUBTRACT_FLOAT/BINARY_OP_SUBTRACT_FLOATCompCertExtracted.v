(** The specialization installation path was checked against Python/specialize.c:2404 (_Py_Specialize_BinaryOp). *)
From CRIS.cpython_common Require Import Specialization.
(** Generated from [BINARY_OP_SUBTRACT_FLOAT] in CPython
    3.16.0a0 (87b120fdb58afd8f7cb79daa87122334e295b70c).  The guarded action
    theorem compares direct Clight execution observations and assigns no
    handwritten Python meaning to [PyFloat_FromDouble]. *)
From Stdlib Require Import Bool List String ZArith.
From compcert Require Import Clight ClightBigstep Events Memory Maps Values.
From CRIS.cpython_common Require Import Specialization.
From CRISCompCert Require Import CompCertIdenticalActionObservation.
From ClightGenerated Require Import FloatSubtractBinaryClightCertificate.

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
Module BinaryOpSubtractFloatExtracted.

  Definition proof_binding_source_rule_sha256 : string :=
    "febf8af676efd3499e21622ac61119e7e727b8a0ab1388d069aff3c382b1a12e".
  Definition proof_binding_fast_action_kind : string :=
    "uop".
  Definition proof_binding_fast_action_uop : string :=
    "_BINARY_OP_SUBTRACT_FLOAT".
  Definition proof_binding_fast_action_helper : string :=
    "".
  Definition proof_binding_fast_action_operation : string :=
    "subtract".
  Definition proof_binding_fast_action_body_sha256 : string :=
    "bd68bd5681dc0f654952b25a5a57806425cad643a06e668bababe97181195573".
  Definition proof_binding_action_precondition_facts_sha256 : string :=
    "79764afa003cbb9a1a5b89d18f7e1f8669cad70782fae4d307ded2814bc693c2".
  Definition proof_binding_guard_facts_sha256 : string :=
    "3fdd51dd375f3855bd30b6ea9fef708e57b5843965083056ff61414155b75fdb".
  Definition proof_binding_macro_parts_sha256 : string :=
    "28a68099127dcc5decaf5b79b224786aaebeaece95d29de9f21829f943668b21".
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
    "f4f7926bb3ca185378910605e695a2cd82466f385d86e27e36a3462066b1cc45".

  Definition source_version : string :=
    "3.16.0a0".
  Definition source_commit : string := "87b120fdb58afd8f7cb79daa87122334e295b70c".
  Definition source_file : string := "Python/bytecodes.c".
  Definition source_line : nat := 843.
  Definition opcode_name : string := "BINARY_OP_SUBTRACT_FLOAT".
  Definition opcode_number : nat := 142.
  Definition family_name : string := "BINARY_OP".
  Definition deopt_target : string := "BINARY_OP".
  Definition semantic_operation_source_label : string :=
    "subtract".
  Definition opaque_c_leaf : string :=
    "PyFloat_FromDouble".
  Definition generic_path_semantic_sha256 : string :=
    "50d3db8b7062708b7f16a2fe46eecdab9215c7130e9183fdb8845ead84ef9d07".
  Definition generic_path_binding_sha256 : string :=
    "2026a14085623e0eb3d20ae668cb5fda6405c164a6a8addf8ae55051c6c04d2a".
  Definition compcert_evidence_id : string :=
    "f36e8827680d0eb04466ebe2685cdb9326d9fdc3fee4f74f944960abfa8a8113".
  Definition compcert_common_proof_sha256 : string :=
    "9f1b09a74ad1f164d09f28d790e293344e0a320d859d839555c296d9278c19f6".
  Definition observation_model_id : string :=
    "cpython-exact-float-binary-guarded-identical-clight-action.v1".
  Definition source_normalization_profile : string :=
    "cpython.exact-float-ob-fval+c-double-op+opaque-PyFloat_FromDouble.v1".
  Definition canonical_postlude_profile : string :=
    "cpython.exact-float-binary.consume2-result-or-no-pop-null-error.v1".
  Definition fast_macro_body_sha256 : string :=
    "bd68bd5681dc0f654952b25a5a57806425cad643a06e668bababe97181195573".
  Definition macro_effect_semantic_sha256 : string :=
    "b40840ea80cc158828f2891aad3bedfced914004c33dd388a958e59a3b963c98".
  Definition macro_effect_source_witness_sha256 : string :=
    "08c734e7b107b109002358f096457d96ccc891232777bdb6c1d20cc72d588cd2".
  Definition generated_postlude_semantic_sha256 : string :=
    "83d6f3a7e544c7b42d58527caf6553c4ded8d250511e634ef20db9ac1b55bcc7".
  Definition generated_postlude_source_witness_sha256 : string :=
    "e0a004f9bfc72566b2183378c0eb2749a8c3bcdadb14914eef765c6221065fa6".
  Definition generated_fast_target_sha256 : string :=
    "cfe05a712e527b4cfa6df44d52911b4909562dc1cf6107a29b79c25698c3f97b".
  Definition generated_fast_action_sha256 : string :=
    "6107cc7d6b368f612a9a210f2a68bb330a7bdaabd7e75c17b3c3e53c7937c3a5".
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
    "6b794590629c03a03e55fb59123df143469544b9a608c53a9c62ca9d1538805e".
  Definition installed_selector_cases : list string :=
    ["NB_SUBTRACT"; "NB_INPLACE_SUBTRACT"].

  Definition extracted_checked_clight_pair :
      checked_identical_action_pair :=
    FloatSubtractBinaryClightCertificate.extracted_checked_identical_action_pair.
  Definition extracted_clight_function_identity :=
    FloatSubtractBinaryClightCertificate.extracted_float_fast_generic_clight_identity.
  Definition exact_float_clight_ge : genv :=
    FloatSubtractBinaryClightCertificate.extracted_float_action_globalenv.
  Definition extracted_fast_wrapper_globalenv_binding :=
    FloatSubtractBinaryClightCertificate.extracted_float_fast_globalenv_binding.
  Definition extracted_generic_wrapper_globalenv_binding :=
    FloatSubtractBinaryClightCertificate.extracted_float_generic_globalenv_binding.
  Definition extracted_clight_relational_witness :=
    FloatSubtractBinaryClightCertificate.extracted_float_action_execution_agreement.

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
        exact (FloatSubtractBinaryClightCertificate.extracted_float_action_execution_agreement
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
End BinaryOpSubtractFloatExtracted.

Print Assumptions
  BinaryOpSubtractFloatExtracted.extracted_conditional_contextual_refinement.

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
(** automatic-adapter-sha256: 39ec0a6052214a02791232bc582c41dbb9e91dfcf4c1edd15d14e32d07b73228 *)
(** adapter-effect-ir-sha256: 24a1c644aa0894558e4665f2522af8f4086caa91b799ad982747f0f6d9050158 *)
(** semantic-binding-ir-sha256: fb1da4c08a0ad02fba6cb92252ec62ab0408ec0492c3b828d720f43c1273111c *)
(** semantic-contract-id: direct.atomic.f0e38c7f2f69604cb2fa.v1 *)
(** semantic-contract-sha256: f0e38c7f2f69604cb2fa4ce25c6ba9c2404c98291618641c37a355f04e2a9315 *)
(** proof-schema: proof-schema.conditional-dispatch.v1 *)
(** proof-goal-sha256: b82bfc60b7d6e9a0d74ad17fb5f5648ce598acf5765410ca211554f20325fbc6 *)
Definition extracted_goal_directed_composition :=
  CPythonSpecialization.conditional_contextual_refinement.
