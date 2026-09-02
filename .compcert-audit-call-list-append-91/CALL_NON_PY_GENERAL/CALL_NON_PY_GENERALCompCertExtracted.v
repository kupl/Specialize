(** The specialization installation path was checked against Python/specialize.c:1705 (specialize_class_call), Python/specialize.c:1751 (specialize_method_descriptor), Python/specialize.c:1869 (specialize_c_call), Python/specialize.c:1908 (_Py_Specialize_Call). *)
From CRIS.cpython_common Require Import Specialization.
(** Generated from [CALL_NON_PY_GENERAL] in CPython
    3.16.0a0 (87b120fdb58afd8f7cb79daa87122334e295b70c).  Only the
    ordinary non-Python route selected by installer facts and runtime guards is compiled.  Python-inline, bound-method and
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
Module CallNonPyGeneralExtracted.

  Definition proof_binding_source_rule_sha256 : string :=
    "ceabb1165bc989f44e8f91c01c270fe239d6a762984523bbff3d56d8763a09a9".
  Definition proof_binding_fast_action_kind : string :=
    "uop".
  Definition proof_binding_fast_action_uop : string :=
    "_CALL_NON_PY_GENERAL".
  Definition proof_binding_fast_action_helper : string :=
    "".
  Definition proof_binding_fast_action_operation : string :=
    "".
  Definition proof_binding_fast_action_body_sha256 : string :=
    "c856882c3fa4b74f5526ff6ff755ecd6576ac2e4bfac269f827ba56b3bf3af46".
  Definition proof_binding_action_precondition_facts_sha256 : string :=
    "001cb013265a8ebecc0d937f72f5931b144a641b75ec45c4a1a7bb72b413d1ee".
  Definition proof_binding_guard_facts_sha256 : string :=
    "e46c2833fd880a0c7f60321dd171a5be4b45ec38adadc883cc201d9bf001dd24".
  Definition proof_binding_macro_parts_sha256 : string :=
    "356cd121bc7040e9d7f739cc36240a218357ed1834629d3d2a2b1cdadc1fc1fd".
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
    "ec9ea38838025083172ac2862bebb57f23fc6b78e4b6ee1ec78fa0754bb1b4eb".

  Definition source_version : string :=
    "3.16.0a0".
  Definition source_commit : string := "87b120fdb58afd8f7cb79daa87122334e295b70c".
  Definition source_file : string := "Python/bytecodes.c".
  Definition source_line : nat := 4561.
  Definition opcode_name : string := "CALL_NON_PY_GENERAL".
  Definition opcode_number : nat := 163.
  Definition family_name : string := "CALL".
  Definition deopt_target : string := "CALL".
  Definition generic_path_semantic_sha256 : string :=
    "a41d5bd716b20e9dd8379a6e6e14ef83a645f80d93b7a4306379f96083dd34c7".
  Definition generic_path_binding_sha256 : string :=
    "5f8a42d257ad05551f1543cabd1c65c57ce22f57fd4a1ca56c85aa16e5d3d026".
  Definition compcert_evidence_id : string :=
    "73676e2f2f2b6f45af12b7adba43c7c527e20aa3e672d884cbe204b27e5a5780".
  Definition observation_model_id : string :=
    "cpython.call.guard-selected-non-python-vectorcall-observation.v1".
  Definition source_normalization_profile : string :=
    "cpython.call.non-python-selected-vectorcall-core+argument-shift+common-periodic-suffix.v1".
  Definition source_projection_kind : string :=
    "source-normalized-identical+same-argument-shift+direct-provider-error-check+result+exception+trace+memory+temporary-environment+statement-outcome".
  Definition macro_effect_semantic_sha256 : string :=
    "7beda75681d710d9033016e9371e85bb354292d6553903fc12cda5dfe6ac31ee".
  Definition required_vectorcall_contract : string :=
    "compcert-guard-selected-non-python-call:73676e2f2f2b6f45af12b7adba43c7c527e20aa3e672d884cbe204b27e5a5780".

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
End CallNonPyGeneralExtracted.

Print Assumptions CallNonPyGeneralExtracted.extracted_guard_sufficient.
Print Assumptions CallNonPyGeneralExtracted.extracted_refinement.
Print Assumptions CallNonPyGeneralExtracted.extracted_deopt_preservation.
Print Assumptions
  CallNonPyGeneralExtracted.extracted_conditional_contextual_refinement.
Print Assumptions CallNonPyGeneralExtracted.extracted_dispatch_matches_generic.

(** Capability-parameterized intermediate proof bridges. *)
(** capability-bridge-plan-sha256: df9138ae7c3940a9eb5e1e919dcac7cba018479d96082f8552d90dda0fd3dd8e *)
Definition proof_binding_capability_bridge_plan_sha256 : string :=
  "df9138ae7c3940a9eb5e1e919dcac7cba018479d96082f8552d90dda0fd3dd8e".
Definition proof_binding_capability_bridge_sha256s : list string :=
  ["e000a801377ec2d26c5012a444af73a33c86f1f31d3305614f87ca9c698ac418"; "61266bbea92ec0ec01226e8a0b260cf291576c331a3d6d528a4d8b23f4af48c7"; "6777d16afcfcc4cc7911cf7cb8007d07e53348de83052e746aea4803f302c79a"; "b51cc477ed109fa3e7bc8f1531bf696b595130bb8a71af2094a70bb820ad797e"].
(** capability-bridge: guard-sufficiency <- contract-establishes-action-domain; schema=proof-bridge.capability-conjunction.v1; sha256=e000a801377ec2d26c5012a444af73a33c86f1f31d3305614f87ca9c698ac418 *)
(** capability-bridge: fast-generic-agreement <- exception-observation-preservation,selector-order-agreement; schema=proof-bridge.capability-conjunction.v1; sha256=61266bbea92ec0ec01226e8a0b260cf291576c331a3d6d528a4d8b23f4af48c7 *)
(** capability-bridge: effect-free-deopt <- direct; schema=proof-bridge.capability-conjunction.v1; sha256=6777d16afcfcc4cc7911cf7cb8007d07e53348de83052e746aea4803f302c79a *)
(** capability-bridge: conditional-dispatch-refinement <- effect-free-deopt,fast-generic-agreement,guard-sufficiency; schema=proof-bridge.conditional-dispatch.v1; sha256=b51cc477ed109fa3e7bc8f1531bf696b595130bb8a71af2094a70bb820ad797e *)
Definition extracted_capability_bridge_composition :=
  @CPythonEffectBridges.typed_conditional_contextual_refinement.

(** Goal-directed proof binding.  The hash is computed after erasing opcode, family, uop, helper, and provenance names. *)
(** Automatically synthesized stateful extraction adapter. *)
(** automatic-adapter-schema: effect-ir.semantic-atoms.v1 *)
(** automatic-adapter-sha256: f7fc5831ec3de081146436209fa25ce58d3d43b389fa749f2ff2ac3b691eae18 *)
(** adapter-effect-ir-sha256: 2dc5506b22054e8591b8fad8e1b8d42a4a3c7a8b9a26fdeaf6f0239bd93c9235 *)
(** semantic-binding-ir-sha256: bc0c3fd4129bebd6f5d9c2c8c7580178a089e5eb2899daa7654c5cabe9222e59 *)
(** typed-layout-ir-sha256: 18cebb79e1032b13ba4806d1049eabffc41348376dc539c1404602a34c2a1d91 *)
(** semantic-contract-id: structural-blueprint.806c0a757c724ddb396b.v1 *)
(** semantic-contract-sha256: 806c0a757c724ddb396b0fde16e7507c3677e961bdb4500dfa6bed98f561f56b *)
(** proof-schema: proof-schema.conditional-dispatch.v1 *)
(** proof-goal-sha256: b06c9f29149a6b66e937520035e52f4123a60ee6abcc40752f9394d1e75b1eea *)
Definition extracted_goal_directed_composition :=
  CPythonSpecialization.conditional_contextual_refinement.
