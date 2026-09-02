(** The specialization installation path was checked against Python/specialize.c:2942 (_Py_Specialize_GetIter). *)
From CRIS.cpython_common Require Import Specialization.
(** Generated from [GET_ITER_VIRTUAL] in CPython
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
Module GetIterVirtualExtracted.

  Definition proof_binding_source_rule_sha256 : string :=
    "8637eab55fafaf24d4e140be88435f6df471960b8c44a052f12170253c4fb047".
  Definition proof_binding_fast_action_kind : string :=
    "macro".
  Definition proof_binding_fast_action_uop : string :=
    "macro:GET_ITER_VIRTUAL".
  Definition proof_binding_fast_action_helper : string :=
    "".
  Definition proof_binding_fast_action_operation : string :=
    "ordered-get-iter-dispatch".
  Definition proof_binding_fast_action_body_sha256 : string :=
    "0a79b566de5c5aabb0f370745b4748e63d9fe573f85cee660380e6f826810857".
  Definition proof_binding_action_precondition_facts_sha256 : string :=
    "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945".
  Definition proof_binding_guard_facts_sha256 : string :=
    "b9f9055be5cdfb77634a3b0bb9f4eb06aa486625fc8a394a32768a36d5168476".
  Definition proof_binding_macro_parts_sha256 : string :=
    "526105af32a02e3f89da267e895ca639bd41a6a5481827187f39fb037f3be551".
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
    "ef3ae560494a78a7deceb3f48244fb58de39482ce8339c04c6270feab71571fd".

  Definition source_version : string :=
    "3.16.0a0".
  Definition source_commit : string := "87b120fdb58afd8f7cb79daa87122334e295b70c".
  Definition source_file : string := "Python/bytecodes.c".
  Definition source_line : nat := 3776.
  Definition opcode_name : string := "GET_ITER_VIRTUAL".
  Definition opcode_number : nat := 180.
  Definition family_name : string := "GET_ITER".
  Definition deopt_target : string := "GET_ITER".
  Definition generic_path_semantic_sha256 : string :=
    "351a5754a88ab54142682c9a4597a4f1a7f0d1d213ccf48ea028c59cf3fcd1db".
  Definition generic_path_binding_sha256 : string :=
    "d5027a6c3317f45e7d1bcf6668ee36a1fe4d0c168aa9d179f4ddb416ca14f42b".
  Definition compcert_evidence_id : string :=
    "81904c2e57b247778e16d0e6330b2bf0003ac4cffc3fbede26efa81857fe0d30".
  Definition observation_model_id : string :=
    "cpython.get-iter.selected-iterable-marker-kind-error.v2".
  Definition source_normalization_profile : string :=
    "cpython.get-iter.ordered-selected-route+marker-kind.v2".
  Definition source_projection_kind : string :=
    "installer-virtual-true+runtime-virtual-true+unchanged-iterable+tagged-zero-marker+no-error".
  Definition macro_effect_semantic_sha256 : string :=
    "fe98889200e1bdd4127615fc194f9e3f9b6cfc74883ecba91da0e0a79273bbec".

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
End GetIterVirtualExtracted.

Print Assumptions GetIterVirtualExtracted.extracted_guard_sufficient.
Print Assumptions GetIterVirtualExtracted.extracted_refinement.
Print Assumptions GetIterVirtualExtracted.extracted_deopt_preservation.
Print Assumptions
  GetIterVirtualExtracted.extracted_conditional_contextual_refinement.
Print Assumptions GetIterVirtualExtracted.extracted_dispatch_matches_generic.

(** Capability-parameterized intermediate proof bridges. *)
(** capability-bridge-plan-sha256: e73055e4e3d82e829d8897fb0e2630fded9263b33b76fe6f4b9a75b9ee3b9e96 *)
Definition proof_binding_capability_bridge_plan_sha256 : string :=
  "e73055e4e3d82e829d8897fb0e2630fded9263b33b76fe6f4b9a75b9ee3b9e96".
Definition proof_binding_capability_bridge_sha256s : list string :=
  ["e35e405e9797411ee8a2a3f161f0089e64cba32d5494661d76e6c6be1827a35d"; "c5c17da052ead30508cf44126e84525ce70af1870b645a3fe63ecdd779484caa"; "6777d16afcfcc4cc7911cf7cb8007d07e53348de83052e746aea4803f302c79a"; "a879c2d399fca30eb5118d47a305d42062c395fc12467585c9c0bb0523a4cb53"].
(** capability-bridge: guard-sufficiency <- direct; schema=proof-bridge.capability-conjunction.v1; sha256=e35e405e9797411ee8a2a3f161f0089e64cba32d5494661d76e6c6be1827a35d *)
(** capability-bridge: fast-generic-agreement <- selector-order-agreement; schema=proof-bridge.capability-conjunction.v1; sha256=c5c17da052ead30508cf44126e84525ce70af1870b645a3fe63ecdd779484caa *)
(** capability-bridge: effect-free-deopt <- direct; schema=proof-bridge.capability-conjunction.v1; sha256=6777d16afcfcc4cc7911cf7cb8007d07e53348de83052e746aea4803f302c79a *)
(** capability-bridge: conditional-dispatch-refinement <- effect-free-deopt,fast-generic-agreement,guard-sufficiency; schema=proof-bridge.conditional-dispatch.v1; sha256=a879c2d399fca30eb5118d47a305d42062c395fc12467585c9c0bb0523a4cb53 *)
Definition extracted_capability_bridge_composition :=
  @CPythonEffectBridges.typed_conditional_contextual_refinement.

(** Goal-directed proof binding.  The hash is computed after erasing opcode, family, uop, helper, and provenance names. *)
(** Automatically synthesized stateful extraction adapter. *)
(** automatic-adapter-schema: effect-ir.semantic-atoms.v1 *)
(** automatic-adapter-sha256: 58a4a3f6e6572f0844d159318e81d6f3d182b6b0f22ff666a11fd00b7ecabddd *)
(** adapter-effect-ir-sha256: 76d55e19fe820709e657090010049daf2264164248ad3fc6dd0bb66e973a1829 *)
(** semantic-binding-ir-sha256: bfa4502d29e1bb4cb286c3a9cb42de0774f3f4476beec7be4c88829aa7b7e272 *)
(** typed-layout-ir-sha256: e1266dd415232cce0dd01538cf7941fa18ca9164b51e02decaa9809ac9f9bc8f *)
(** semantic-contract-id: structural-blueprint.00b7e470d937a44379a6.v1 *)
(** semantic-contract-sha256: 00b7e470d937a44379a6ac1894064950f5a8801787caa8d9921a3979140f2a63 *)
(** proof-schema: proof-schema.conditional-dispatch.v1 *)
(** proof-goal-sha256: ea42235e93290789071fbf31e2ecb8d736e73b407dc1e45a3b302682ef76075a *)
Definition extracted_goal_directed_composition :=
  CPythonSpecialization.conditional_contextual_refinement.
