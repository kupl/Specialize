(** The specialization installation path was checked against Python/specialize.c:1735 (specialize_method_descriptor). *)
From CRIS.cpython_common Require Import Specialization.
(** Generated from [CALL_LIST_APPEND] in CPython
    3.16.0a0 (87b120fdb58afd8f7cb79daa87122334e295b70c).  Only the
    cached exact-list method-descriptor route selected by its callable, non-null receiver, exact-list and lock guards is compiled.  Python-inline, bound-method and
    instrumented routes remain opaque outside that guard.  The selected
    shared selected leaf remains opaque.  The observation retains result/error
    writes, trace, temporary environment, projected list-heap memory and statement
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
  CPythonEffectBridges.ExceptionObservationPreservation :: nil.
Definition proof_binding_required_deopt_obligations :
    list (CPythonEffectBridges.LowerObligationKind
      CPythonEffectBridges.DeoptStage) :=
  nil.
Module CallListAppendExtracted.

  Definition proof_binding_source_rule_sha256 : string :=
    "ffbea99bb3b863608722c6a72bbf16b836bc5debda647ae523e506cd265be9f1".
  Definition proof_binding_fast_action_kind : string :=
    "uop".
  Definition proof_binding_fast_action_uop : string :=
    "_CALL_LIST_APPEND".
  Definition proof_binding_fast_action_helper : string :=
    "".
  Definition proof_binding_fast_action_operation : string :=
    "".
  Definition proof_binding_fast_action_body_sha256 : string :=
    "f1f6c1595c221a9532d2304836e4ab23c005ef110691106050b7e179bf68c718".
  Definition proof_binding_action_precondition_facts_sha256 : string :=
    "8454be167543499adf9e9e3a3079acf7a9c54acfda0228be6714c82e4da85d72".
  Definition proof_binding_guard_facts_sha256 : string :=
    "a2cce52b7ff7a61095cb41b6f9398b8806ae223ddefa57db03363e7326b3a1da".
  Definition proof_binding_macro_parts_sha256 : string :=
    "1cc31d68635247ab85e5d0bcac05dfe38039565ea2d532ac2ef63451f0d4866e".
  Definition proof_binding_state_counter_access_facts_sha256 : string :=
    "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945".
  Definition proof_binding_predicate_semantic_ids : list string :=
    ["cpython.predicate.exact-list.v1"; "cpython.predicate.exact-list.v1"].
  Definition proof_binding_predicate_semantic_sha256s : list string :=
    ["02db6b0f0c14237fc5715c0c5d1e94b8c913940d7cf0dd1b6b0b75055bd989ca"; "02db6b0f0c14237fc5715c0c5d1e94b8c913940d7cf0dd1b6b0b75055bd989ca"].
  Definition proof_binding_predicate_semantic_contexts : list string :=
    ["guard"; "installation"].
  Definition proof_binding_predicate_semantics_sha256 : string :=
    "96f1450382b7424e9c57bc20327e38f397cdfa5767430e4202555e186415eb6b".
  Definition proof_binding_fact_provenance_sha256 : string :=
    "929976b5494ca48504a78edcc6e17680373a07420af6297aeef40bb790ac70c4".

  Definition source_version : string :=
    "3.16.0a0".
  Definition source_commit : string := "87b120fdb58afd8f7cb79daa87122334e295b70c".
  Definition source_file : string := "Python/bytecodes.c".
  Definition source_line : nat := 5047.
  Definition opcode_name : string := "CALL_LIST_APPEND".
  Definition opcode_number : nat := 158.
  Definition family_name : string := "CALL".
  Definition deopt_target : string := "CALL".
  Definition generic_path_semantic_sha256 : string :=
    "8b4a71834b12cf4bba94ea5034224b1cb64ca03de7a8f442adda766773ce3a44".
  Definition generic_path_binding_sha256 : string :=
    "7b71b1e0b831a7cb139a2a6889ca2f1c3bd0e21d5567ed8fe147e658f21c2d0c".
  Definition compcert_evidence_id : string :=
    "024eb83f720dace535e60368d129c1cbe53633d1f89bcdd8f4272a15be5a34fb".
  Definition observation_model_id : string :=
    "cpython.call.guard-selected-list-append-heap-observation.v1".
  Definition source_normalization_profile : string :=
    "cpython.call.list-append-cache+method-descriptor-o+clinic-wrapper+shared-_PyList_AppendTakeRef+none-or-exception-projection+guard-selected-generic.v1".
  Definition source_projection_kind : string :=
    "source-derived-shared-_PyList_AppendTakeRef+none-or-exception+list-heap-projection+fixed-self-and-one-argument-projection+generic-only-quiescent-profile+result+exception+trace+list-heap-projected-memory+temporary-environment+statement-outcome".
  Definition macro_effect_semantic_sha256 : string :=
    "2f0735cf1ba59e6190a0788a5acb18a546219f8eca4b0f20d787ab051584d6a8".
  Definition required_vectorcall_contract : string :=
    "compcert-guard-selected-non-python-call:024eb83f720dace535e60368d129c1cbe53633d1f89bcdd8f4272a15be5a34fb".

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
End CallListAppendExtracted.

Print Assumptions CallListAppendExtracted.extracted_guard_sufficient.
Print Assumptions CallListAppendExtracted.extracted_refinement.
Print Assumptions CallListAppendExtracted.extracted_deopt_preservation.
Print Assumptions
  CallListAppendExtracted.extracted_conditional_contextual_refinement.
Print Assumptions CallListAppendExtracted.extracted_dispatch_matches_generic.

(** Capability-parameterized intermediate proof bridges. *)
(** capability-bridge-plan-sha256: 0905e2a084715b685bd19da7a79ec4af27f41423e17d7b80ffde22caef2d55e0 *)
Definition proof_binding_capability_bridge_plan_sha256 : string :=
  "0905e2a084715b685bd19da7a79ec4af27f41423e17d7b80ffde22caef2d55e0".
Definition proof_binding_capability_bridge_sha256s : list string :=
  ["df2b7a75707a673257e77bb51f23fbe414eddea669408e510569a0f1567b43d8"; "1b4c282d842f5f44e2c09d6d6b4137aa318c906b86121ff9eb22454c7cc0986c"; "6777d16afcfcc4cc7911cf7cb8007d07e53348de83052e746aea4803f302c79a"; "5144324a1d6132403a84123b54d5f4cafa8dc23999625baf8a87c77626864e4a"].
(** capability-bridge: guard-sufficiency <- contract-establishes-action-domain; schema=proof-bridge.capability-conjunction.v1; sha256=df2b7a75707a673257e77bb51f23fbe414eddea669408e510569a0f1567b43d8 *)
(** capability-bridge: fast-generic-agreement <- exception-observation-preservation; schema=proof-bridge.capability-conjunction.v1; sha256=1b4c282d842f5f44e2c09d6d6b4137aa318c906b86121ff9eb22454c7cc0986c *)
(** capability-bridge: effect-free-deopt <- direct; schema=proof-bridge.capability-conjunction.v1; sha256=6777d16afcfcc4cc7911cf7cb8007d07e53348de83052e746aea4803f302c79a *)
(** capability-bridge: conditional-dispatch-refinement <- effect-free-deopt,fast-generic-agreement,guard-sufficiency; schema=proof-bridge.conditional-dispatch.v1; sha256=5144324a1d6132403a84123b54d5f4cafa8dc23999625baf8a87c77626864e4a *)
Definition extracted_capability_bridge_composition :=
  @CPythonEffectBridges.typed_conditional_contextual_refinement.

(** Goal-directed proof binding.  The hash is computed after erasing opcode, family, uop, helper, and provenance names. *)
(** Automatically synthesized stateful extraction adapter. *)
(** automatic-adapter-schema: effect-ir.semantic-atoms.v1 *)
(** automatic-adapter-sha256: 148f6618a540ef62bbef57257a9e05916309ca81651e7f50b883a65c4ea5d98b *)
(** adapter-effect-ir-sha256: 6aa7b357a33edf8944557ae150093ae90fe17c25702c412c9c9519ce21bc2a1a *)
(** semantic-binding-ir-sha256: f76282a05f2b3f23b6c3618a3e3946d82ae935102f4d1e17c8b9adce33aa9a57 *)
(** typed-layout-ir-sha256: dc1cbb79a44fc82a0aa0f64b6064a8a5cfb2993064fd2d1abd604ef98e788ba4 *)
(** semantic-contract-id: structural-blueprint.4053fbf8be5dd55bbf83.v1 *)
(** semantic-contract-sha256: 4053fbf8be5dd55bbf83560de68a79f8246132825b6c1f8d6895ba85eba90b5c *)
(** proof-schema: proof-schema.conditional-dispatch.v1 *)
(** proof-goal-sha256: a286c77e32883a106d90c184c1442fbea68aacc9e00e865a3efd62b29805ccde *)
Definition extracted_goal_directed_composition :=
  CPythonSpecialization.conditional_contextual_refinement.
