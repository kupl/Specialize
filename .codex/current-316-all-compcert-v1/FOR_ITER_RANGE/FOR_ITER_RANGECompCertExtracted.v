(** The specialization installation path was checked against Python/specialize.c:2700 (_Py_Specialize_ForIter). *)
From CRIS.cpython_common Require Import Specialization.
(** Generated from [FOR_ITER_RANGE] in CPython
    3.16.0a0 (87b120fdb58afd8f7cb79daa87122334e295b70c).  Only the generic
    route selected by installer facts and the runtime guard is compiled.
    The observation is Clight trace, temporary environment, memory (including
    the output iterable/marker/error record), and statement outcome. *)
From Stdlib Require Import Bool List String.
From compcert Require Import Clight ClightBigstep Events Memory Maps.
From CRIS.cpython_common Require Import Specialization.
From CRISCompCert Require Import CompCertIdenticalActionObservation.
From ClightGenerated Require Import GuardSelectedIteratorClightCertificate.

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
  CPythonEffectBridges.ExceptionObservationPreservation :: CPythonEffectBridges.SelectorOrderAgreement :: nil.
Definition proof_binding_required_deopt_obligations :
    list (CPythonEffectBridges.LowerObligationKind
      CPythonEffectBridges.DeoptStage) :=
  nil.
Module ForIterRangeExtracted.

  Definition proof_binding_source_rule_sha256 : string :=
    "e31d7db55998291e755dc350e11936593ab26ff8356ebb721a92024e915d8c35".
  Definition proof_binding_fast_action_kind : string :=
    "macro".
  Definition proof_binding_fast_action_uop : string :=
    "macro:FOR_ITER_RANGE".
  Definition proof_binding_fast_action_helper : string :=
    "".
  Definition proof_binding_fast_action_operation : string :=
    "tagged-marker-iteration-dispatch".
  Definition proof_binding_fast_action_body_sha256 : string :=
    "0ece209b7017400c7fe9f5fd57676983b34995a79e44de2d4a3d74db4444c078".
  Definition proof_binding_action_precondition_facts_sha256 : string :=
    "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945".
  Definition proof_binding_guard_facts_sha256 : string :=
    "3f709355600e2410f71ffa739d0808478dc573b0ed78f4b44e39542ae8d1fa40".
  Definition proof_binding_macro_parts_sha256 : string :=
    "1a59811c91cf818be44638175e6b665abafbbb827fd387e058e52739d8d68051".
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
    "9ab227ed7bfbdf82f05078cd354d4eae97e026fc0b24cd7faf913ac80b1a05e9".

  Definition source_version : string :=
    "3.16.0a0".
  Definition source_commit : string := "87b120fdb58afd8f7cb79daa87122334e295b70c".
  Definition source_file : string := "Python/bytecodes.c".
  Definition source_line : nat := 4103.
  Definition opcode_name : string := "FOR_ITER_RANGE".
  Definition opcode_number : nat := 176.
  Definition family_name : string := "FOR_ITER".
  Definition deopt_target : string := "FOR_ITER".
  Definition generic_path_semantic_sha256 : string :=
    "7a2cdc4f8d1a5f66a70e521073f8f4563d845d74a4db59fd51334596840f6e17".
  Definition generic_path_binding_sha256 : string :=
    "f637aab7803bb42acd8327d2270148e41f86e89704cb8e20f2d8765492416fcb".
  Definition compcert_evidence_id : string :=
    "b249dfca82999dca6fc6bb0e3ec904e54c26922831f315c7768cf1cd23261ef7".
  Definition observation_model_id : string :=
    "cpython.for-iter.range-selected-state-box-control-error.v1".
  Definition source_normalization_profile : string :=
    "cpython.for-iter.configured-exact-range+tp-iternext+boxing-null-error.v1".
  Definition source_projection_kind : string :=
    "runtime-exact-range+configured-gil+null-marker+tp-iternext+state-boxing+yield-exhaust-error".
  Definition macro_effect_semantic_sha256 : string :=
    "3bf491a5b62b11e32bdfc683dd61c56ed9a8464627323f92b1de0472f7e74511".

  Definition iterator_clight_ge : genv :=
    GuardSelectedIteratorClightCertificate.extracted_guard_selected_iterator_globalenv.
  Definition extracted_fast_function : Clight.function :=
    GuardSelectedIteratorClightCertificate.extracted_fast_guard_selected_iterator_function.
  Definition extracted_selected_generic_function : Clight.function :=
    GuardSelectedIteratorClightCertificate.extracted_generic_guard_selected_iterator_function.
  Definition extracted_distinct_source_bodies :=
    GuardSelectedIteratorClightCertificate.extracted_guard_selected_iterator_bodies_distinct.
  Definition extracted_guard_selected_projection :=
    GuardSelectedIteratorClightCertificate.extracted_guard_selected_iterator_projection.
  Definition extracted_guard_selected_relational_receipt :=
    GuardSelectedIteratorClightCertificate.extracted_guard_selected_iterator_execution_agreement.
  Definition extracted_fast_globalenv_binding :=
    GuardSelectedIteratorClightCertificate.extracted_fast_guard_selected_iterator_globalenv_binding.
  Definition extracted_generic_globalenv_binding :=
    GuardSelectedIteratorClightCertificate.extracted_generic_guard_selected_iterator_globalenv_binding.

  Record CObservation : Type := {
    observed_trace : Events.trace;
    observed_temps : temp_env;
    observed_memory : Memory.Mem.mem;
    observed_outcome : ClightBigstep.outcome;
  }.

  Definition Outcome : Type := CObservation -> Prop.

  Record State : Type := {
    runtime_guard : bool;
    initial_env : env;
    initial_temps : temp_env;
    initial_memory : Memory.Mem.mem;
    (** Generic behavior outside the selected guard is deliberately opaque. *)
    opaque_generic_outside_guard : Outcome;
  }.

  Definition execute_function
      (function : Clight.function) (s : State) : Outcome :=
    fun observation =>
      ClightBigstep.exec_stmt Clight.function_entry2 iterator_clight_ge
        (initial_env s) (initial_temps s) (initial_memory s)
        (Clight.fn_body function)
        (observed_trace observation)
        (observed_temps observation)
        (observed_memory observation)
        (observed_outcome observation).

  Definition extracted_guard (s : State) : bool := runtime_guard s.
  Definition extracted_fast_path_precondition (_ : State) : Prop := True.
  Definition extracted_specialized (s : State) : Outcome :=
    execute_function extracted_fast_function s.
  Definition extracted_selected_generic (s : State) : Outcome :=
    execute_function extracted_selected_generic_function s.
  Definition extracted_generic (s : State) : Outcome :=
    if runtime_guard s
    then extracted_selected_generic s
    else opaque_generic_outside_guard s.
  Definition extracted_deopt (s : State) : State := s.
  Definition contextual_refinement (left right : Outcome) : Prop :=
    forall observation, left observation <-> right observation.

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
    intros s Hguard observation.
    unfold extracted_guard in Hguard.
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
      exact (GuardSelectedIteratorClightCertificate.extracted_guard_selected_iterator_projection
        Clight.function_entry2 iterator_clight_ge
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
End ForIterRangeExtracted.

Print Assumptions ForIterRangeExtracted.extracted_guard_sufficient.
Print Assumptions ForIterRangeExtracted.extracted_refinement.
Print Assumptions ForIterRangeExtracted.extracted_deopt_preservation.
Print Assumptions
  ForIterRangeExtracted.extracted_conditional_contextual_refinement.
Print Assumptions ForIterRangeExtracted.extracted_dispatch_matches_generic.

(** Capability-parameterized intermediate proof bridges. *)
(** capability-bridge-plan-sha256: 16a32bf393d0ab1ca601e50a13182a29dd90b9659b49993287497e76354992f6 *)
Definition proof_binding_capability_bridge_plan_sha256 : string :=
  "16a32bf393d0ab1ca601e50a13182a29dd90b9659b49993287497e76354992f6".
Definition proof_binding_capability_bridge_sha256s : list string :=
  ["e35e405e9797411ee8a2a3f161f0089e64cba32d5494661d76e6c6be1827a35d"; "ffd3265b1699d51ee985f82d639eff45bf200e4ef6e2afd164a1a481baf33b07"; "6777d16afcfcc4cc7911cf7cb8007d07e53348de83052e746aea4803f302c79a"; "740129a0f68554388bbace4fec87aeb436e27b469f3cf9291012d5d3ffe56548"].
(** capability-bridge: guard-sufficiency <- direct; schema=proof-bridge.capability-conjunction.v1; sha256=e35e405e9797411ee8a2a3f161f0089e64cba32d5494661d76e6c6be1827a35d *)
(** capability-bridge: fast-generic-agreement <- exception-observation-preservation,selector-order-agreement; schema=proof-bridge.capability-conjunction.v1; sha256=ffd3265b1699d51ee985f82d639eff45bf200e4ef6e2afd164a1a481baf33b07 *)
(** capability-bridge: effect-free-deopt <- direct; schema=proof-bridge.capability-conjunction.v1; sha256=6777d16afcfcc4cc7911cf7cb8007d07e53348de83052e746aea4803f302c79a *)
(** capability-bridge: conditional-dispatch-refinement <- effect-free-deopt,fast-generic-agreement,guard-sufficiency; schema=proof-bridge.conditional-dispatch.v1; sha256=740129a0f68554388bbace4fec87aeb436e27b469f3cf9291012d5d3ffe56548 *)
Definition extracted_capability_bridge_composition :=
  @CPythonEffectBridges.typed_conditional_contextual_refinement.

(** Goal-directed proof binding.  The hash is computed after erasing opcode, family, uop, helper, and provenance names. *)
(** Automatically synthesized stateful extraction adapter. *)
(** automatic-adapter-schema: effect-ir.semantic-atoms.v1 *)
(** automatic-adapter-sha256: 51bd3a182711b71c334329b0be940b88521199ddc0db190d139097cd0234c62d *)
(** adapter-effect-ir-sha256: e9d5b1ab61fc46474962e9ed8a346391030f6e53edefee48e56889c5fc71b430 *)
(** semantic-binding-ir-sha256: abbe721fbc0d67efa2eddcb65c5c6baa6c48e26d269412bcaff38d62b85e6955 *)
(** typed-layout-ir-sha256: 2788fa50a9de314a7fccc5edbfe144b4ed4f0957229659b2530b3ce62a5b2afe *)
(** semantic-contract-id: structural-blueprint.17c11cbad30e42185063.v1 *)
(** semantic-contract-sha256: 17c11cbad30e42185063939d53e46afe184ea9d85a02b1d16ac2ef12e55a2cb1 *)
(** proof-schema: proof-schema.conditional-dispatch.v1 *)
(** proof-goal-sha256: c8457e9eea2f53d66a6198e9be3b798cc43b3dbc57b444c822584af9d9ec829b *)
Definition extracted_goal_directed_composition :=
  CPythonSpecialization.conditional_contextual_refinement.
