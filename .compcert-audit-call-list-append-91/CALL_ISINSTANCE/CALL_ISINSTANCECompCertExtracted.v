(** The specialization installation path was checked against Python/specialize.c:1857 (specialize_c_call). *)
From CRIS.cpython_common Require Import Specialization.
(** Generated from [CALL_ISINSTANCE] in CPython
    3.16.0a0 (87b120fdb58afd8f7cb79daa87122334e295b70c).  Only the
    cached two-argument C-call route selected by its null-marker and callable-identity guards is compiled.  Python-inline, bound-method and
    instrumented routes remain opaque outside that guard.  The selected
    shared selected leaf remains opaque.  The observation retains result/error
    writes, trace, temporary environment, final memory and statement
    outcome. *)
From Stdlib Require Import Bool List String.
From compcert Require Import Clight ClightBigstep Events Memory Maps.
From CRIS.cpython_common Require Import Specialization.
From CRISCompCert Require Import CompCertIdenticalActionObservation.
From ClightGenerated Require Import GuardSelectedNonPythonCallClightCertificate.

Import ListNotations.
Open Scope string_scope.

(** Kernel-visible lower obligations selected from EffectIR. *)
Definition proof_binding_required_guard_obligations :
    list (CPythonEffectBridges.LowerObligationKind
      CPythonEffectBridges.GuardStage) :=
  CPythonEffectBridges.ContractEstablishesActionDomain :: nil.
Definition proof_binding_required_fast_obligations :
    list (CPythonEffectBridges.LowerObligationKind
      CPythonEffectBridges.FastStage) :=
  CPythonEffectBridges.ExceptionObservationPreservation :: CPythonEffectBridges.SelectorOrderAgreement :: nil.
Definition proof_binding_required_deopt_obligations :
    list (CPythonEffectBridges.LowerObligationKind
      CPythonEffectBridges.DeoptStage) :=
  nil.
Module CallIsInstanceExtracted.

  Definition proof_binding_source_rule_sha256 : string :=
    "53110a239814f0a605ff56c5390ad11e374120f2c78eababc7f8d844b9974098".
  Definition proof_binding_fast_action_kind : string :=
    "uop".
  Definition proof_binding_fast_action_uop : string :=
    "_CALL_ISINSTANCE".
  Definition proof_binding_fast_action_helper : string :=
    "".
  Definition proof_binding_fast_action_operation : string :=
    "".
  Definition proof_binding_fast_action_body_sha256 : string :=
    "e47c54199d8068e3f93fe6674b2b0b5e41be3bc50cece277a463450fb639c22f".
  Definition proof_binding_action_precondition_facts_sha256 : string :=
    "809e9e158156ee2331e2946d3be1aa7d7fa022cdafc700e033e0d81ccae648c1".
  Definition proof_binding_guard_facts_sha256 : string :=
    "ee53fd2deeef3c99f23d5d9a43726feaf300b9c7770c6a5452a7a61e3134c0c1".
  Definition proof_binding_macro_parts_sha256 : string :=
    "76f4a7b79a3e05418640d70bf5edef6a74a121ab0fd6b02ab973426d1d491842".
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
    "5da61bb83ff881e2144a7cc8e17050e8ba3aefacc6db76a02730f366ddd3c9f5".

  Definition source_version : string :=
    "3.16.0a0".
  Definition source_commit : string := "87b120fdb58afd8f7cb79daa87122334e295b70c".
  Definition source_file : string := "Python/bytecodes.c".
  Definition source_line : nat := 5040.
  Definition opcode_name : string := "CALL_ISINSTANCE".
  Definition opcode_number : nat := 153.
  Definition family_name : string := "CALL".
  Definition deopt_target : string := "CALL".
  Definition generic_path_semantic_sha256 : string :=
    "87410018cf37fb1478a76323daead5e7d1f0c24042d92d83e45b8b1025f3e730".
  Definition generic_path_binding_sha256 : string :=
    "89342f8fd334dba9e5e80f5cf985c48201beb6e6509c61bed52467a59dddb3b3".
  Definition compcert_evidence_id : string :=
    "f1e36d1e8dda9a8e7ca592f3983abb5d2ca0b340c3a8ba1a11619c85633c19f1".
  Definition observation_model_id : string :=
    "cpython.call.guard-selected-isinstance-shared-leaf-observation.v1".
  Definition source_normalization_profile : string :=
    "cpython.call.isinstance-cache+fastcall+clinic-two-args+shared-PyObject_IsInstance+bool-singleton-projection+guard-selected-generic.v1".
  Definition source_projection_kind : string :=
    "source-derived-shared-PyObject_IsInstance+bool-singleton-projection+fixed-two-argument-projection+generic-only-quiescent-profile+result+exception+trace+memory+temporary-environment+statement-outcome".
  Definition macro_effect_semantic_sha256 : string :=
    "f0085f8e95abb3bebd56cae3b017640e601f75e8617497d5ee27ea190c941cfc".
  Definition required_vectorcall_contract : string :=
    "compcert-guard-selected-non-python-call:f1e36d1e8dda9a8e7ca592f3983abb5d2ca0b340c3a8ba1a11619c85633c19f1".

  Definition non_python_call_clight_ge : genv :=
    GuardSelectedNonPythonCallClightCertificate.extracted_guard_selected_non_python_call_globalenv.
  Definition extracted_fast_function : Clight.function :=
    GuardSelectedNonPythonCallClightCertificate.extracted_fast_guard_selected_non_python_call_function.
  Definition extracted_selected_generic_function : Clight.function :=
    GuardSelectedNonPythonCallClightCertificate.extracted_generic_guard_selected_non_python_call_function.
  Definition extracted_distinct_source_bodies :=
    GuardSelectedNonPythonCallClightCertificate.extracted_guard_selected_non_python_call_bodies_distinct.
  Definition extracted_guard_selected_projection :=
    GuardSelectedNonPythonCallClightCertificate.extracted_guard_selected_non_python_call_projection.
  Definition extracted_guard_selected_relational_receipt :=
    GuardSelectedNonPythonCallClightCertificate.extracted_guard_selected_non_python_call_execution_agreement.
  Definition extracted_fast_globalenv_binding :=
    GuardSelectedNonPythonCallClightCertificate.extracted_fast_guard_selected_non_python_call_globalenv_binding.
  Definition extracted_generic_globalenv_binding :=
    GuardSelectedNonPythonCallClightCertificate.extracted_generic_guard_selected_non_python_call_globalenv_binding.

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
    (** Generic behavior outside the selected route is not parsed. *)
    opaque_generic_outside_guard : Outcome;
  }.

  Definition execute_function
      (function : Clight.function) (s : State) : Outcome :=
    fun observation =>
      ClightBigstep.exec_stmt Clight.function_entry2 non_python_call_clight_ge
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
      exact (GuardSelectedNonPythonCallClightCertificate.extracted_guard_selected_non_python_call_projection
        Clight.function_entry2 non_python_call_clight_ge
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
End CallIsInstanceExtracted.

Print Assumptions CallIsInstanceExtracted.extracted_guard_sufficient.
Print Assumptions CallIsInstanceExtracted.extracted_refinement.
Print Assumptions CallIsInstanceExtracted.extracted_deopt_preservation.
Print Assumptions
  CallIsInstanceExtracted.extracted_conditional_contextual_refinement.
Print Assumptions CallIsInstanceExtracted.extracted_dispatch_matches_generic.

(** Capability-parameterized intermediate proof bridges. *)
(** capability-bridge-plan-sha256: 011e0efa46dc72d2c13dd16370bd62c377aaf6f67eb7174a48529b246f545c03 *)
Definition proof_binding_capability_bridge_plan_sha256 : string :=
  "011e0efa46dc72d2c13dd16370bd62c377aaf6f67eb7174a48529b246f545c03".
Definition proof_binding_capability_bridge_sha256s : list string :=
  ["df2b7a75707a673257e77bb51f23fbe414eddea669408e510569a0f1567b43d8"; "0a359f8a58de1851e145a78bce142504da9aa0aa49044f2b97fd427d09d744f7"; "6777d16afcfcc4cc7911cf7cb8007d07e53348de83052e746aea4803f302c79a"; "5144324a1d6132403a84123b54d5f4cafa8dc23999625baf8a87c77626864e4a"].
(** capability-bridge: guard-sufficiency <- contract-establishes-action-domain; schema=proof-bridge.capability-conjunction.v1; sha256=df2b7a75707a673257e77bb51f23fbe414eddea669408e510569a0f1567b43d8 *)
(** capability-bridge: fast-generic-agreement <- exception-observation-preservation,selector-order-agreement; schema=proof-bridge.capability-conjunction.v1; sha256=0a359f8a58de1851e145a78bce142504da9aa0aa49044f2b97fd427d09d744f7 *)
(** capability-bridge: effect-free-deopt <- direct; schema=proof-bridge.capability-conjunction.v1; sha256=6777d16afcfcc4cc7911cf7cb8007d07e53348de83052e746aea4803f302c79a *)
(** capability-bridge: conditional-dispatch-refinement <- effect-free-deopt,fast-generic-agreement,guard-sufficiency; schema=proof-bridge.conditional-dispatch.v1; sha256=5144324a1d6132403a84123b54d5f4cafa8dc23999625baf8a87c77626864e4a *)
Definition extracted_capability_bridge_composition :=
  @CPythonEffectBridges.typed_conditional_contextual_refinement.

(** Goal-directed proof binding.  The hash is computed after erasing opcode, family, uop, helper, and provenance names. *)
(** Automatically synthesized stateful extraction adapter. *)
(** automatic-adapter-schema: effect-ir.semantic-atoms.v1 *)
(** automatic-adapter-sha256: 605906a6a7d492f05ce24c6c12c94489286f5f4e51788a57f6fe5b8b8e28b652 *)
(** adapter-effect-ir-sha256: 0ba52027bd49cfc491fdd949e421078355e5eba94843acf51d2a1d150ee66211 *)
(** semantic-binding-ir-sha256: bfbb3d026b09f8b802e547a4934c02ecbbf4e7e276f071c648b3a151eae34213 *)
(** typed-layout-ir-sha256: b85f07532dfd91064e6e604e4a3b769600ea1cadc11ec1200a7db8f79dcad444 *)
(** semantic-contract-id: structural-blueprint.bcc361a2618be6ee76b9.v1 *)
(** semantic-contract-sha256: bcc361a2618be6ee76b964388ff49ac55938d12fe832498ffe8240b96792fa1c *)
(** proof-schema: proof-schema.conditional-dispatch.v1 *)
(** proof-goal-sha256: b1e77175438575cf284ac89fed5b2f756d10dd9c5320cd49c67fb87dfa36e2f7 *)
Definition extracted_goal_directed_composition :=
  CPythonSpecialization.conditional_contextual_refinement.
