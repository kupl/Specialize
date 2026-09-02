(** The specialization installation path was checked against Python/specialize.c:2728 (_Py_Specialize_ForIter). *)
From CRIS.cpython_common Require Import Specialization.
(** Generated from [FOR_ITER_TUPLE] in CPython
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
  CPythonEffectBridges.SelectorOrderAgreement :: nil.
Definition proof_binding_required_deopt_obligations :
    list (CPythonEffectBridges.LowerObligationKind
      CPythonEffectBridges.DeoptStage) :=
  nil.
Module ForIterTupleExtracted.

  Definition proof_binding_source_rule_sha256 : string :=
    "3f93f927e467c6fd0609aba215dd176a796dd7eff3c5dba5cceacd870068a4a1".
  Definition proof_binding_fast_action_kind : string :=
    "macro".
  Definition proof_binding_fast_action_uop : string :=
    "macro:FOR_ITER_TUPLE".
  Definition proof_binding_fast_action_helper : string :=
    "".
  Definition proof_binding_fast_action_operation : string :=
    "tagged-marker-iteration-dispatch".
  Definition proof_binding_fast_action_body_sha256 : string :=
    "19ea6f7a33edaf9bb118d4d6f3006a36611627f5e03bd5b11e2f0306987b5849".
  Definition proof_binding_action_precondition_facts_sha256 : string :=
    "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945".
  Definition proof_binding_guard_facts_sha256 : string :=
    "8111f8bd0e9031dd2f71ffd1c42fab192dbf0077143333cf401ec26eb095d001".
  Definition proof_binding_macro_parts_sha256 : string :=
    "01c4e46e3f098344a9eee12a8e1ee5ac3ab8779de23fa2590fe90dc84ef1ddcf".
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
    "07895e714aeceed5363ebb94ae4ccb61b618a923eac50ef523f118cb00c5b146".

  Definition source_version : string :=
    "3.16.0a0".
  Definition source_commit : string := "87b120fdb58afd8f7cb79daa87122334e295b70c".
  Definition source_file : string := "Python/bytecodes.c".
  Definition source_line : nat := 4053.
  Definition opcode_name : string := "FOR_ITER_TUPLE".
  Definition opcode_number : nat := 177.
  Definition family_name : string := "FOR_ITER".
  Definition deopt_target : string := "FOR_ITER".
  Definition generic_path_semantic_sha256 : string :=
    "67e2f2c384564cd583de1dac8191b3136f0bb14ba0d54069185e1e642434d9d6".
  Definition generic_path_binding_sha256 : string :=
    "ab8ceb2e85fb3369da86d461f71a301e6699061d1626bad11d33ac282dc94d85".
  Definition compcert_evidence_id : string :=
    "fb7008689c3e783bd5621f4d92937ca1a1ec61ce6d6e00209c5b4d9655142b99".
  Definition observation_model_id : string :=
    "cpython.for-iter.tuple-selected-item-index-control-error.v1".
  Definition source_normalization_profile : string :=
    "cpython.for-iter.exact-tuple-slot+selected-yield-or-exhaustion.v1".
  Definition source_projection_kind : string :=
    "runtime-exact-tuple+installer-tagged-marker+tuple-slot+yield-or-exhaustion".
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
End ForIterTupleExtracted.

Print Assumptions ForIterTupleExtracted.extracted_guard_sufficient.
Print Assumptions ForIterTupleExtracted.extracted_refinement.
Print Assumptions ForIterTupleExtracted.extracted_deopt_preservation.
Print Assumptions
  ForIterTupleExtracted.extracted_conditional_contextual_refinement.
Print Assumptions ForIterTupleExtracted.extracted_dispatch_matches_generic.

(** Capability-parameterized intermediate proof bridges. *)
(** capability-bridge-plan-sha256: a51130409eec309872f50ca9254568accc1cedc87ca1b2d683d9cafcbc3c7072 *)
Definition proof_binding_capability_bridge_plan_sha256 : string :=
  "a51130409eec309872f50ca9254568accc1cedc87ca1b2d683d9cafcbc3c7072".
Definition proof_binding_capability_bridge_sha256s : list string :=
  ["e35e405e9797411ee8a2a3f161f0089e64cba32d5494661d76e6c6be1827a35d"; "3b8b8b47ba14837be69fbf08c225445162f1057b6563bc3c89e3a420080fdb88"; "6777d16afcfcc4cc7911cf7cb8007d07e53348de83052e746aea4803f302c79a"; "740129a0f68554388bbace4fec87aeb436e27b469f3cf9291012d5d3ffe56548"].
(** capability-bridge: guard-sufficiency <- direct; schema=proof-bridge.capability-conjunction.v1; sha256=e35e405e9797411ee8a2a3f161f0089e64cba32d5494661d76e6c6be1827a35d *)
(** capability-bridge: fast-generic-agreement <- selector-order-agreement; schema=proof-bridge.capability-conjunction.v1; sha256=3b8b8b47ba14837be69fbf08c225445162f1057b6563bc3c89e3a420080fdb88 *)
(** capability-bridge: effect-free-deopt <- direct; schema=proof-bridge.capability-conjunction.v1; sha256=6777d16afcfcc4cc7911cf7cb8007d07e53348de83052e746aea4803f302c79a *)
(** capability-bridge: conditional-dispatch-refinement <- effect-free-deopt,fast-generic-agreement,guard-sufficiency; schema=proof-bridge.conditional-dispatch.v1; sha256=740129a0f68554388bbace4fec87aeb436e27b469f3cf9291012d5d3ffe56548 *)
Definition extracted_capability_bridge_composition :=
  @CPythonEffectBridges.typed_conditional_contextual_refinement.

(** Goal-directed proof binding.  The hash is computed after erasing opcode, family, uop, helper, and provenance names. *)
(** Automatically synthesized stateful extraction adapter. *)
(** automatic-adapter-schema: effect-ir.semantic-atoms.v1 *)
(** automatic-adapter-sha256: 396538eca1c73df96b397a1b62ae9252e6acf8accd8f0ea56d48f7697fe726d3 *)
(** adapter-effect-ir-sha256: a483a31ce1ca947fa786a9868a70e2c0fca81af9933c83b8af8a371931e70ee5 *)
(** semantic-binding-ir-sha256: 4ee56a97c8e84f5e327253615621f70885fa33713c818907deac373f246c8558 *)
(** typed-layout-ir-sha256: 76952ffe942d5262f781a551f33a65002d288c8096d2536632bb0385ac2db658 *)
(** semantic-contract-id: structural-blueprint.7c25c6a583471f24db69.v1 *)
(** semantic-contract-sha256: 7c25c6a583471f24db6956d2dec5908713a7bc05fd8559f3e996c0c723a6424a *)
(** proof-schema: proof-schema.conditional-dispatch.v1 *)
(** proof-goal-sha256: 4157f8e0a9bdef499571b82a0b070d9c9fdbb8dd5bee76abcd49709961c035c7 *)
Definition extracted_goal_directed_composition :=
  CPythonSpecialization.conditional_contextual_refinement.
