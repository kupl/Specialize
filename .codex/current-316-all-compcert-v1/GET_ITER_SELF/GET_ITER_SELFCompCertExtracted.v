(** The specialization installation path was checked against Python/specialize.c:2946 (_Py_Specialize_GetIter). *)
From CRIS.cpython_common Require Import Specialization.
(** Generated from [GET_ITER_SELF] in CPython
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
Module GetIterSelfExtracted.

  Definition proof_binding_source_rule_sha256 : string :=
    "ee42abaade29080d6851d7bb205ec6ec5bcead7cc35308dac1c5a35f130d7861".
  Definition proof_binding_fast_action_kind : string :=
    "macro".
  Definition proof_binding_fast_action_uop : string :=
    "macro:GET_ITER_SELF".
  Definition proof_binding_fast_action_helper : string :=
    "".
  Definition proof_binding_fast_action_operation : string :=
    "ordered-get-iter-dispatch".
  Definition proof_binding_fast_action_body_sha256 : string :=
    "1d7bdb136684cac18fd281b1a2328854c8f2cd53098d84996dbdcef35efbfc0f".
  Definition proof_binding_action_precondition_facts_sha256 : string :=
    "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945".
  Definition proof_binding_guard_facts_sha256 : string :=
    "da00e256ba987bea0b539264960fa57819cb2871008098e5c2c90fd12618dada".
  Definition proof_binding_macro_parts_sha256 : string :=
    "4914684b749600e3562d4dff6e3902fbb34925ac15aa976c824a82ab495a1665".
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
    "7bd74c3aeebeb401d80ceaf062df3a9e052a5f7201dcf060c3e6f4d60882a482".

  Definition source_version : string :=
    "3.16.0a0".
  Definition source_commit : string := "87b120fdb58afd8f7cb79daa87122334e295b70c".
  Definition source_file : string := "Python/bytecodes.c".
  Definition source_line : nat := 3760.
  Definition opcode_name : string := "GET_ITER_SELF".
  Definition opcode_number : nat := 179.
  Definition family_name : string := "GET_ITER".
  Definition deopt_target : string := "GET_ITER".
  Definition generic_path_semantic_sha256 : string :=
    "1b4ebb16bb4951182acf28ae17ad05f6e1865ab76225727b4874ab70f7ce644a".
  Definition generic_path_binding_sha256 : string :=
    "887d908ac8e12c0a57220b23de10ffd4d3cbd7783f7d476c33d39e4b5980f5e0".
  Definition compcert_evidence_id : string :=
    "ba192e0ad4feba951a2754e87b91eda2728ef535ecde6a924297c0a3f3f47cf1".
  Definition observation_model_id : string :=
    "cpython.get-iter.selected-iterable-marker-kind-error.v2".
  Definition source_normalization_profile : string :=
    "cpython.get-iter.ordered-selected-route+marker-kind.v2".
  Definition source_projection_kind : string :=
    "installer-virtual-false+runtime-self-true+unchanged-iterable+null-marker+no-error".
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
End GetIterSelfExtracted.

Print Assumptions GetIterSelfExtracted.extracted_guard_sufficient.
Print Assumptions GetIterSelfExtracted.extracted_refinement.
Print Assumptions GetIterSelfExtracted.extracted_deopt_preservation.
Print Assumptions
  GetIterSelfExtracted.extracted_conditional_contextual_refinement.
Print Assumptions GetIterSelfExtracted.extracted_dispatch_matches_generic.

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
(** automatic-adapter-sha256: 12c2d52e0c6b5ffe218f65c9ce0fcf96f28dc2189500eb7d1297b55c01ccf938 *)
(** adapter-effect-ir-sha256: 9794a98c31e0a486b1e384ce69045ee8cc9bd2996ce23de668071fd4e9ffe33c *)
(** semantic-binding-ir-sha256: cd5755a7d4edd0be7c5532cb2508228b0f14ce522546f5ae675e9bc39795b595 *)
(** typed-layout-ir-sha256: 6c98c7be9aac8c8f1e86ab7272d875479b5b2be316379648a0f103b36e8aa0eb *)
(** semantic-contract-id: structural-blueprint.6352be1b45614fc8afe2.v1 *)
(** semantic-contract-sha256: 6352be1b45614fc8afe29f5309837cb5102280d1de5085f54246a08ef434f6dc *)
(** proof-schema: proof-schema.conditional-dispatch.v1 *)
(** proof-goal-sha256: 4157f8e0a9bdef499571b82a0b070d9c9fdbb8dd5bee76abcd49709961c035c7 *)
Definition extracted_goal_directed_composition :=
  CPythonSpecialization.conditional_contextual_refinement.
