(** The specialization installation path was checked against Python/specialize.c:1678 (specialize_class_call). *)
From CRIS.cpython_common Require Import Specialization.
(** Generated from [CALL_BUILTIN_CLASS] in CPython
    3.16.0a0 (87b120fdb58afd8f7cb79daa87122334e295b70c).  Only the
    builtin-class route selected by its class/vectorcall guards is compiled.  Python-inline, bound-method and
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
  nil.
Definition proof_binding_required_fast_obligations :
    list (CPythonEffectBridges.LowerObligationKind
      CPythonEffectBridges.FastStage) :=
  CPythonEffectBridges.ExceptionObservationPreservation :: nil.
Definition proof_binding_required_deopt_obligations :
    list (CPythonEffectBridges.LowerObligationKind
      CPythonEffectBridges.DeoptStage) :=
  nil.
Module CallBuiltinClassExtracted.

  Definition proof_binding_source_rule_sha256 : string :=
    "109e1dbaa662c219b8f701e22745e7910a724ba6a473757699c93e270245a6d3".
  Definition proof_binding_fast_action_kind : string :=
    "uop".
  Definition proof_binding_fast_action_uop : string :=
    "_CALL_BUILTIN_CLASS".
  Definition proof_binding_fast_action_helper : string :=
    "".
  Definition proof_binding_fast_action_operation : string :=
    "".
  Definition proof_binding_fast_action_body_sha256 : string :=
    "6a8651a9c381aa0034470bd7629e5c6577f6c0d26b56d3e97d7fd2da15a061f5".
  Definition proof_binding_action_precondition_facts_sha256 : string :=
    "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945".
  Definition proof_binding_guard_facts_sha256 : string :=
    "da8a73deef5b4d8e1f414c6e38fad3921c5a06b4297390876edb8f0728d57d0b".
  Definition proof_binding_macro_parts_sha256 : string :=
    "f89f84b1e618a8289e5bf7f2433bcbdf42761f2946b9e36da8e5a3591d9b5002".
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
    "78cd6120029458c3b20ba9fbda9ef0ba9ffc5caa381240ae9e8f236b8d89ae7c".

  Definition source_version : string :=
    "3.16.0a0".
  Definition source_commit : string := "87b120fdb58afd8f7cb79daa87122334e295b70c".
  Definition source_file : string := "Python/bytecodes.c".
  Definition source_line : nat := 4856.
  Definition opcode_name : string := "CALL_BUILTIN_CLASS".
  Definition opcode_number : nat := 147.
  Definition family_name : string := "CALL".
  Definition deopt_target : string := "CALL".
  Definition generic_path_semantic_sha256 : string :=
    "473cb238c6f2ba45260a0a7ac8b2bd1d0cd6d2c1df4f6bbb70799971e912765f".
  Definition generic_path_binding_sha256 : string :=
    "6216cff8018a46b82286822fe59e0995e7ceb1403ad87afd8f60f4a44144f9d6".
  Definition compcert_evidence_id : string :=
    "0ae57a99ae37719c423df3895a54dcd8d5b1c982940eb8c4268e47cc1739da45".
  Definition observation_model_id : string :=
    "cpython.call.guard-selected-builtin-class-vectorcall-observation.v1".
  Definition source_normalization_profile : string :=
    "cpython.call.builtin-class-selected-tp-vectorcall+generic-vectorcall-dispatch+argument-shift+common-periodic-suffix.v1".
  Definition source_projection_kind : string :=
    "source-derived-tp-vectorcall-to-generic-vectorcall-chain+same-argument-shift+direct-provider-error-check+result+exception+trace+memory+temporary-environment+statement-outcome".
  Definition macro_effect_semantic_sha256 : string :=
    "7beda75681d710d9033016e9371e85bb354292d6553903fc12cda5dfe6ac31ee".
  Definition required_vectorcall_contract : string :=
    "compcert-guard-selected-non-python-call:0ae57a99ae37719c423df3895a54dcd8d5b1c982940eb8c4268e47cc1739da45".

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
End CallBuiltinClassExtracted.

Print Assumptions CallBuiltinClassExtracted.extracted_guard_sufficient.
Print Assumptions CallBuiltinClassExtracted.extracted_refinement.
Print Assumptions CallBuiltinClassExtracted.extracted_deopt_preservation.
Print Assumptions
  CallBuiltinClassExtracted.extracted_conditional_contextual_refinement.
Print Assumptions CallBuiltinClassExtracted.extracted_dispatch_matches_generic.

(** Capability-parameterized intermediate proof bridges. *)
(** capability-bridge-plan-sha256: e1a87df17b55fc0875b4224ce5a963e3ed68faa057f980d8a53db0ebcf8a27a5 *)
Definition proof_binding_capability_bridge_plan_sha256 : string :=
  "e1a87df17b55fc0875b4224ce5a963e3ed68faa057f980d8a53db0ebcf8a27a5".
Definition proof_binding_capability_bridge_sha256s : list string :=
  ["e35e405e9797411ee8a2a3f161f0089e64cba32d5494661d76e6c6be1827a35d"; "197be7590d3c638ed1e6999826cdb8fe28d6302994b0f98c016fbae117bd8259"; "6777d16afcfcc4cc7911cf7cb8007d07e53348de83052e746aea4803f302c79a"; "4badbea6f80d478372f9c09e95d122c286be0955be099165adb8173bec453818"].
(** capability-bridge: guard-sufficiency <- direct; schema=proof-bridge.capability-conjunction.v1; sha256=e35e405e9797411ee8a2a3f161f0089e64cba32d5494661d76e6c6be1827a35d *)
(** capability-bridge: fast-generic-agreement <- exception-observation-preservation; schema=proof-bridge.capability-conjunction.v1; sha256=197be7590d3c638ed1e6999826cdb8fe28d6302994b0f98c016fbae117bd8259 *)
(** capability-bridge: effect-free-deopt <- direct; schema=proof-bridge.capability-conjunction.v1; sha256=6777d16afcfcc4cc7911cf7cb8007d07e53348de83052e746aea4803f302c79a *)
(** capability-bridge: conditional-dispatch-refinement <- effect-free-deopt,fast-generic-agreement,guard-sufficiency; schema=proof-bridge.conditional-dispatch.v1; sha256=4badbea6f80d478372f9c09e95d122c286be0955be099165adb8173bec453818 *)
Definition extracted_capability_bridge_composition :=
  @CPythonEffectBridges.typed_conditional_contextual_refinement.

(** Goal-directed proof binding.  The hash is computed after erasing opcode, family, uop, helper, and provenance names. *)
(** Automatically synthesized stateful extraction adapter. *)
(** automatic-adapter-schema: effect-ir.semantic-atoms.v1 *)
(** automatic-adapter-sha256: 993c6705148fbd64fe5a28c28511ace1b8696a1ffe73bdfa109e845c98460ca2 *)
(** adapter-effect-ir-sha256: 8def6283eb83d03a7ce88fd68a30323d5d6376a02c9a6910c7477f6e468734c0 *)
(** semantic-binding-ir-sha256: ea3febde6d73970ea37d67e02e63ae6be7adaecdf82d82c465bc911e47d0efcf *)
(** typed-layout-ir-sha256: 7ef63d6df4d9c18231505bfb6a3878561ebca66cef9452edff3956ba55236cc9 *)
(** semantic-contract-id: structural-blueprint.283044f873356421bf92.v1 *)
(** semantic-contract-sha256: 283044f873356421bf9264afbd95442dbd5054007dd0d308f169a70d17cda42c *)
(** proof-schema: proof-schema.conditional-dispatch.v1 *)
(** proof-goal-sha256: ebe4c17938c60e2325f3c0836f365d5e049f0a1c22a15b56df07bc7e79c7d413 *)
Definition extracted_goal_directed_composition :=
  CPythonSpecialization.conditional_contextual_refinement.
