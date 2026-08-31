(** The specialization installation path was checked against Python/specialize.c:2755 (_Py_Specialize_Send). *)
From CRIS.cpython_common Require Import Specialization.
(** Generated from [SEND_GEN] in CPython
    3.16.0a0 (87b120fdb58afd8f7cb79daa87122334e295b70c).  The generic C
    source is restricted to the generator branch selected by installer and
    runtime guards.  The Clight observation retains stack values, exception
    linkage, return offset, recursion accounting, trace, memory and outcome. *)
From Stdlib Require Import Bool List String ZArith Lia.
From compcert Require Import Clight ClightBigstep Events Memory Maps.
From CRIS.cpython_common Require Import Specialization.
From CRISCompCert Require Import CompCertIdenticalActionObservation.
From ClightGenerated Require Import GuardSelectedFrameTransferClightCertificate.

Import ListNotations.
Open Scope string_scope.
Open Scope Z_scope.

(** Kernel-visible lower obligations selected from EffectIR. *)
Definition proof_binding_required_guard_obligations :
    list (CPythonEffectBridges.LowerObligationKind
      CPythonEffectBridges.GuardStage) :=
  nil.
Definition proof_binding_required_fast_obligations :
    list (CPythonEffectBridges.LowerObligationKind
      CPythonEffectBridges.FastStage) :=
  CPythonEffectBridges.CounterTransitionSafety :: CPythonEffectBridges.FrameEntrySafety :: CPythonEffectBridges.SelectorOrderAgreement :: nil.
Definition proof_binding_required_deopt_obligations :
    list (CPythonEffectBridges.LowerObligationKind
      CPythonEffectBridges.DeoptStage) :=
  nil.
Module SendGenExtracted.

  Definition proof_binding_source_rule_sha256 : string :=
    "62780bc40d4fdbef5896b8dcfa7150508f476f5d4d37c6df53389cd43be32519".
  Definition proof_binding_fast_action_kind : string :=
    "macro".
  Definition proof_binding_fast_action_uop : string :=
    "macro:SEND_GEN".
  Definition proof_binding_fast_action_helper : string :=
    "".
  Definition proof_binding_fast_action_operation : string :=
    "ordered-send-dispatch".
  Definition proof_binding_fast_action_body_sha256 : string :=
    "447c234904d21ea492ddf6feecfd742f4be0ed227dabdfd23b9a8d1b583462c9".
  Definition proof_binding_action_precondition_facts_sha256 : string :=
    "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945".
  Definition proof_binding_guard_facts_sha256 : string :=
    "00e22a0a92684f9e2d9d784d9ef8462a4e99da6b5b4b5eb586738ae10f556d38".
  Definition proof_binding_macro_parts_sha256 : string :=
    "7610454bcc9a46ae4d8d2478b859dcfb42ea190ea9b8ba5b3bc01f2a3ad885ef".
  Definition proof_binding_state_counter_access_facts_sha256 : string :=
    "5ca4eff69fc87e635bd98011235e9371c89b21576b51059c518ff90503ac0270".
  Definition proof_binding_predicate_semantic_ids : list string :=
    [].
  Definition proof_binding_predicate_semantic_sha256s : list string :=
    [].
  Definition proof_binding_predicate_semantic_contexts : list string :=
    [].
  Definition proof_binding_predicate_semantics_sha256 : string :=
    "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945".

  Definition source_version : string :=
    "3.16.0a0".
  Definition source_commit : string := "87b120fdb58afd8f7cb79daa87122334e295b70c".
  Definition source_file : string := "Python/bytecodes.c".
  Definition source_line : nat := 1735.
  Definition opcode_name : string := "SEND_GEN".
  Definition opcode_number : nat := 203.
  Definition family_name : string := "SEND".
  Definition deopt_target : string := "SEND".
  Definition generic_path_semantic_sha256 : string :=
    "eefe11abfc4ff60eaf8152237a2c9ad10a4b78e5b663d61bdced27882b09f8ec".
  Definition generic_path_binding_sha256 : string :=
    "16333bd6d218b2ec51bc9c5b369e59faad991a0382dc306022f39ba9f9a4b04e".
  Definition compcert_evidence_id : string :=
    "04c70654872812dbbadbbe1e9f64004d47d1da071b6fe19c1b80f4cd5086aa60".
  Definition observation_model_id : string :=
    "cpython.send.generator-selected-frame-continuation-observation.v1".
  Definition source_normalization_profile : string :=
    "cpython.send.typed-selected-generator-branch+content-rooted-observable-frame-effects+recursion-guarded-continuation.v4".
  Definition source_projection_kind : string :=
    "runtime-no-pep523+recursion-budget+exact-generator-or-coroutine+execution-claim+retained-receiver-null-marker+value-frame-push+typed-selected-generic-frame-effects+exception-link+return-offset+recursion-decrement+yield-return-error-continuation".
  Definition macro_effect_semantic_sha256 : string :=
    "e1d79ee239c22beefb2139cf9dcb302abb47b1e2407b2cab15d6658fe25e3726".

  Definition frame_transfer_clight_ge : genv :=
    GuardSelectedFrameTransferClightCertificate.extracted_guard_selected_frame_transfer_globalenv.
  Definition extracted_fast_function : Clight.function :=
    GuardSelectedFrameTransferClightCertificate.extracted_fast_guard_selected_frame_transfer_function.
  Definition extracted_selected_generic_function : Clight.function :=
    GuardSelectedFrameTransferClightCertificate.extracted_generic_guard_selected_frame_transfer_function.
  Definition extracted_distinct_source_bodies :=
    GuardSelectedFrameTransferClightCertificate.extracted_guard_selected_frame_transfer_bodies_distinct.
  Definition extracted_guard_selected_projection :=
    GuardSelectedFrameTransferClightCertificate.extracted_guard_selected_frame_transfer_projection.
  Definition extracted_guarded_recursion_normalization :=
    GuardSelectedFrameTransferClightCertificate.extracted_guard_selected_frame_recursion_normalization.
  Definition extracted_guard_selected_relational_receipt :=
    GuardSelectedFrameTransferClightCertificate.extracted_guard_selected_frame_transfer_execution_agreement.
  Definition extracted_fast_globalenv_binding :=
    GuardSelectedFrameTransferClightCertificate.extracted_fast_guard_selected_frame_transfer_globalenv_binding.
  Definition extracted_generic_globalenv_binding :=
    GuardSelectedFrameTransferClightCertificate.extracted_generic_guard_selected_frame_transfer_globalenv_binding.

  Record CObservation : Type := {
    observed_trace : Events.trace;
    observed_temps : temp_env;
    observed_memory : Memory.Mem.mem;
    observed_outcome : ClightBigstep.outcome;
  }.

  Definition Outcome : Type := CObservation -> Prop.

  Record State : Type := {
    runtime_selector_guard : bool;
    recursion_remaining : Z;
    initial_env : env;
    initial_temps : temp_env;
    initial_memory : Memory.Mem.mem;
    (** Generic behavior outside the selected guards stays opaque. *)
    opaque_generic_outside_guard : Outcome;
  }.

  Definition execute_function
      (function : Clight.function) (s : State) : Outcome :=
    fun observation =>
      ClightBigstep.exec_stmt Clight.function_entry2 frame_transfer_clight_ge
        (initial_env s) (initial_temps s) (initial_memory s)
        (Clight.fn_body function)
        (observed_trace observation)
        (observed_temps observation)
        (observed_memory observation)
        (observed_outcome observation).

  Definition extracted_guard (s : State) : bool :=
    runtime_selector_guard s && Z.ltb 1 (recursion_remaining s).
  Definition extracted_fast_path_precondition (s : State) : Prop :=
    runtime_selector_guard s = true /\ 1 < recursion_remaining s.
  Definition extracted_specialized (s : State) : Outcome :=
    execute_function extracted_fast_function s.
  Definition extracted_selected_generic (s : State) : Outcome :=
    execute_function extracted_selected_generic_function s.
  Definition extracted_generic (s : State) : Outcome :=
    if extracted_guard s
    then extracted_selected_generic s
    else opaque_generic_outside_guard s.
  Definition extracted_deopt (s : State) : State := s.
  Definition contextual_refinement (left right : Outcome) : Prop :=
    forall observation, left observation <-> right observation.

  Theorem extracted_guard_sufficient :
    forall s,
      extracted_guard s = true ->
      extracted_fast_path_precondition s.
  Proof.
    intros s Hguard.
    unfold extracted_guard in Hguard.
    apply Bool.andb_true_iff in Hguard as [Hselector Hremaining].
    split; [exact Hselector|].
    apply Z.ltb_lt. exact Hremaining.
  Qed.

  Theorem extracted_source_recursion_step :
    forall s slow_check_result,
      extracted_guard s = true ->
      direct_guarded_recursion_entry (recursion_remaining s) =
      checked_guarded_recursion_entry
        (recursion_remaining s) slow_check_result.
  Proof.
    intros s slow_check_result Hguard.
    apply extracted_guard_sufficient in Hguard as [_ Hremaining].
    exact (extracted_guarded_recursion_normalization
      (recursion_remaining s) slow_check_result Hremaining).
  Qed.

  Theorem extracted_guard_selected_generic_route :
    forall s,
      extracted_guard s = true ->
      contextual_refinement
        (extracted_selected_generic s) (extracted_generic s).
  Proof.
    intros s Hguard observation.
    unfold extracted_generic. rewrite Hguard. reflexivity.
  Qed.

  Theorem extracted_refinement :
    forall s,
      extracted_guard s = true ->
      contextual_refinement
        (extracted_specialized s) (extracted_generic s).
  Proof.
    intros s Hguard observation.
    eapply iff_trans.
    - unfold extracted_specialized, extracted_selected_generic,
        execute_function.
      exact (GuardSelectedFrameTransferClightCertificate.extracted_guard_selected_frame_transfer_projection
        Clight.function_entry2 frame_transfer_clight_ge
        (initial_env s) (initial_temps s) (initial_memory s)
        (observed_trace observation)
        (observed_temps observation)
        (observed_memory observation)
        (observed_outcome observation)).
    - exact (extracted_guard_selected_generic_route
        s Hguard observation).
  Qed.

  Theorem extracted_deopt_preservation :
    forall s,
      extracted_guard s = false ->
      contextual_refinement
        (extracted_generic (extracted_deopt s))
        (extracted_generic s).
  Proof. intros s _ observation; reflexivity. Qed.

  Definition extracted_semantics : CPythonSpecialization.Semantics :=
    {| CPythonSpecialization.State := State;
       CPythonSpecialization.Outcome := Outcome;
       CPythonSpecialization.guard := extracted_guard;
       CPythonSpecialization.fast_path_precondition :=
         extracted_fast_path_precondition;
       CPythonSpecialization.specialized := extracted_specialized;
       CPythonSpecialization.generic := extracted_generic;
       CPythonSpecialization.deopt := extracted_deopt;
       CPythonSpecialization.contextual_refinement := contextual_refinement |}.

  Definition extracted_proof_obligations :
      CPythonSpecialization.ProofObligations extracted_semantics.
  Proof.
    apply (CPythonEffectBridges.assemble_selected_stage_obligations
      proof_binding_required_guard_obligations
      proof_binding_required_fast_obligations
      proof_binding_required_deopt_obligations).
    - exact extracted_guard_sufficient.
    - exact extracted_refinement.
    - exact extracted_deopt_preservation.
  Defined.

  Theorem extracted_conditional_contextual_refinement :
    forall s,
      contextual_refinement
        (CPythonSpecialization.dispatch extracted_semantics s)
        (extracted_generic s).
  Proof.
    apply CPythonSpecialization.conditional_contextual_refinement.
    exact extracted_proof_obligations.
  Qed.

  Theorem extracted_dispatch_matches_generic :
    forall s,
      contextual_refinement
        (CPythonSpecialization.dispatch extracted_semantics s)
        (extracted_generic s).
  Proof. exact extracted_conditional_contextual_refinement. Qed.
End SendGenExtracted.

Print Assumptions SendGenExtracted.extracted_guard_sufficient.
Print Assumptions SendGenExtracted.extracted_source_recursion_step.
Print Assumptions SendGenExtracted.extracted_refinement.
Print Assumptions SendGenExtracted.extracted_deopt_preservation.
Print Assumptions
  SendGenExtracted.extracted_conditional_contextual_refinement.
Print Assumptions SendGenExtracted.extracted_dispatch_matches_generic.

(** Capability-parameterized intermediate proof bridges. *)
(** capability-bridge-plan-sha256: a9724fcd449c21c654183bc06efedb508678779101c285d7c5141f96cba1136f *)
Definition proof_binding_capability_bridge_plan_sha256 : string :=
  "a9724fcd449c21c654183bc06efedb508678779101c285d7c5141f96cba1136f".
Definition proof_binding_capability_bridge_sha256s : list string :=
  ["e35e405e9797411ee8a2a3f161f0089e64cba32d5494661d76e6c6be1827a35d"; "f61d5e2a0f9ebeaf6ed10ac4bf618c207c12830713fd9167163eebb571af4c60"; "6777d16afcfcc4cc7911cf7cb8007d07e53348de83052e746aea4803f302c79a"; "baf743d2c6637eef154574783a086667b37ab00a2fcc9b9c6d1d7e47eb1e0b90"].
(** capability-bridge: guard-sufficiency <- direct; schema=proof-bridge.capability-conjunction.v1; sha256=e35e405e9797411ee8a2a3f161f0089e64cba32d5494661d76e6c6be1827a35d *)
(** capability-bridge: fast-generic-agreement <- counter-transition-safety,frame-entry-safety,selector-order-agreement; schema=proof-bridge.capability-conjunction.v1; sha256=f61d5e2a0f9ebeaf6ed10ac4bf618c207c12830713fd9167163eebb571af4c60 *)
(** capability-bridge: effect-free-deopt <- direct; schema=proof-bridge.capability-conjunction.v1; sha256=6777d16afcfcc4cc7911cf7cb8007d07e53348de83052e746aea4803f302c79a *)
(** capability-bridge: conditional-dispatch-refinement <- effect-free-deopt,fast-generic-agreement,guard-sufficiency; schema=proof-bridge.conditional-dispatch.v1; sha256=baf743d2c6637eef154574783a086667b37ab00a2fcc9b9c6d1d7e47eb1e0b90 *)
Definition extracted_capability_bridge_composition :=
  @CPythonEffectBridges.typed_conditional_contextual_refinement.

(** Goal-directed proof binding.  The hash is computed after erasing opcode, family, uop, helper, and provenance names. *)
(** Automatically synthesized stateful extraction adapter. *)
(** automatic-adapter-schema: effect-ir.semantic-atoms.v1 *)
(** automatic-adapter-sha256: 4b04768586ea88056d5671331a48f56e44dcbb5b1e9d606c8bb3f66307203848 *)
(** adapter-effect-ir-sha256: a90ea76dde8dc648f1d9e31a350d6385a0c1f71629c7090d88871d4311aebac2 *)
(** semantic-binding-ir-sha256: 8f4f28edbc19748aeed3430348a5fe1f3503c4f5cd312fbe74e65803003cd656 *)
(** typed-layout-ir-sha256: 0f1eb1c874388cacbd9ed593dabfdc3bb30ebe5067ccf1dc3cc6ed3f175a2773 *)
(** semantic-contract-id: structural-blueprint.8b262b5c9f4c297f446d.v1 *)
(** semantic-contract-sha256: 8b262b5c9f4c297f446de54cc12332327f63b8003509c1f1c92b35a09c5e67fe *)
(** proof-schema: proof-schema.conditional-dispatch.v1 *)
(** proof-goal-sha256: fbf1c8dd0bb4d3572993cd0f3abc55a95dc61daf3d72b0b5c2b77bf3d7679d9c *)
Definition extracted_goal_directed_composition :=
  CPythonSpecialization.conditional_contextual_refinement.
