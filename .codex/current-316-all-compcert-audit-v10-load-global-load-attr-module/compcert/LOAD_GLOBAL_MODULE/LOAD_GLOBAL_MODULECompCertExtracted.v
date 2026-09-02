(** The specialization installation path was checked against Python/specialize.c:1399 (specialize_load_global_lock_held). *)
From CRIS.cpython_common Require Import Specialization.
(** Generated from [LOAD_GLOBAL_MODULE] in CPython
    3.16.0a0 (87b120fdb58afd8f7cb79daa87122334e295b70c).  The generic C
    extraction follows only the exact-dictionary globals-hit or
    globals-miss/builtins-hit route selected by installation and runtime
    guards.  Equality observes Clight trace, temporaries, final memory,
    return outcome, logical new-reference result, and the common
    zero-input/one-result/conditional-null macro suffix.  Generic behavior
    outside the checked guard remains opaque. *)
From Stdlib Require Import Bool List String ZArith.
From compcert Require Import Integers Clight ClightBigstep Events Memory Values Maps.
From CRIS.cpython_common Require Import Specialization.
From CRISCompCert Require Import CompCertIdenticalActionObservation.
From ClightGenerated Require Import GuardSelectedLoadGlobalClightCertificate.

Import ListNotations.
Open Scope string_scope.

(** Kernel-visible lower obligations selected from EffectIR. *)
Definition proof_binding_required_guard_obligations :
    list (CPythonEffectBridges.LowerObligationKind
      CPythonEffectBridges.GuardStage) :=
  CPythonEffectBridges.ContractEstablishesActionDomain :: CPythonEffectBridges.ContractEstablishesActionDomain :: nil.
Definition proof_binding_required_fast_obligations :
    list (CPythonEffectBridges.LowerObligationKind
      CPythonEffectBridges.FastStage) :=
  CPythonEffectBridges.CacheStabilityOrInvalidation :: CPythonEffectBridges.InstallerEstablishesCacheInvariant :: CPythonEffectBridges.SelectorOrderAgreement :: nil.
Definition proof_binding_required_deopt_obligations :
    list (CPythonEffectBridges.LowerObligationKind
      CPythonEffectBridges.DeoptStage) :=
  nil.
Module LoadGlobalModuleCompCertExtracted.

  Definition proof_binding_source_rule_sha256 : string :=
    "980923a978a1cc6394ea311bc65e3792d0b9302da121d679e4923681bd11c639".
  Definition proof_binding_fast_action_kind : string :=
    "uop".
  Definition proof_binding_fast_action_uop : string :=
    "_LOAD_GLOBAL_MODULE".
  Definition proof_binding_fast_action_helper : string :=
    "".
  Definition proof_binding_fast_action_operation : string :=
    "".
  Definition proof_binding_fast_action_body_sha256 : string :=
    "f842d31d3a4818d544702bef82c6a21083998162fa1881b30edcddf3cdda4b5d".
  Definition proof_binding_action_precondition_facts_sha256 : string :=
    "0665b490ba5a676a19a77562882504564669c22e84979073196ceb92c4c2db8b".
  Definition proof_binding_guard_facts_sha256 : string :=
    "52f1920447c34d85dc79cb53c40e569788bd9c0618ad5494667abdfc2f534f5a".
  Definition proof_binding_macro_parts_sha256 : string :=
    "33d27aca8b5a61262c62560f7010a9bbef1509ebd73f22318d12b8c9f7694ee0".
  Definition proof_binding_state_counter_access_facts_sha256 : string :=
    "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945".
  Definition proof_binding_predicate_semantic_ids : list string :=
    ["cpython.predicate.exact-dict.v1"].
  Definition proof_binding_predicate_semantic_sha256s : list string :=
    ["957ed8ccbdd3957c0d20140a5aab9245fdc8465c2f23cadb4c617a9a032faf03"].
  Definition proof_binding_predicate_semantic_contexts : list string :=
    ["guard"].
  Definition proof_binding_predicate_semantics_sha256 : string :=
    "384f80743413f240b9980bffa07c596f907314cf190dec33fb45985eff251894".
  Definition proof_binding_fact_provenance_sha256 : string :=
    "6c0746ab4b11f7729a92cfc6ea3534955a0325d5b48565cc76982ef4c00abe82".

  Definition source_version : string :=
    "3.16.0a0".
  Definition source_commit : string := "87b120fdb58afd8f7cb79daa87122334e295b70c".
  Definition source_file : string := "Python/bytecodes.c".
  Definition source_line : nat := 2355.
  Definition opcode_name : string := "LOAD_GLOBAL_MODULE".
  Definition opcode_number : nat := 197.
  Definition family_name : string := "LOAD_GLOBAL".
  Definition deopt_target : string := "LOAD_GLOBAL".
  Definition generic_path_semantic_sha256 : string :=
    "ae14c182d70787b8f0dcb3560e9a328c3d429d0618a78718f4e3d02212187f09".
  Definition generic_path_binding_sha256 : string :=
    "03ff78c542cada62c8f82bb013b0c3e0ef3f41c11b3af6ed3f93203a52fa12ca".
  Definition compcert_evidence_id : string :=
    "ba4568dc5dc63793b2e31e7c1ea88766dbfe6df85f2005ffe3134a1952ad2a70".
  Definition selected_source_profile : string :=
    "exact-globals-hit".
  Definition selected_namespace : string :=
    "globals".
  Definition source_normalization_profile : string :=
    "cpython.load-global.guard-selected-cell+newref+conditional-null.v1".
  Definition observation_model_id : string :=
    "cpython-guard-selected-load-global-cell-newref-null-stack.v1".
  Definition guard_scope : string :=
    "exact-globals+stable-version+nonnull-installed-cell".
  Definition lookup_normalization : string :=
    "generic-globals-lookup-to-installed-selected-cell".
  Definition result_observation : string :=
    "same-logical-new-reference+success".
  Definition stack_observation : string :=
    "zero-input+one-result+conditional-null-tail".
  Definition retained_context_frontiers : list string :=
    ["a nonzero watched dictionary keys version changes whenever name-to-index routing or globals absence changes"; "the cached index selected at installation continues to denote the bytecode name while the corresponding keys version matches"].
  Definition macro_effect_semantic_sha256 : string :=
    "5442a4b9a2fb44d7ac3d8388a71b2a812c10c281de82839e1f854b6f7988bb77".
  Definition macro_effect_source_witness_sha256 : string :=
    "2069aafe99f54cc1a2215ba9ca1f0bef7780fcda2036b600aac797d87e5f0957".

  Definition extracted_checked_clight_pair :
      checked_identical_action_pair :=
    GuardSelectedLoadGlobalClightCertificate.extracted_checked_identical_action_pair.
  Definition extracted_clight_relational_witness :=
    GuardSelectedLoadGlobalClightCertificate.extracted_action_execution_agreement.
  Definition extracted_action_globalenv : genv :=
    GuardSelectedLoadGlobalClightCertificate.extracted_action_globalenv.
  Definition extracted_fast_globalenv_binding :=
    GuardSelectedLoadGlobalClightCertificate.extracted_fast_globalenv_binding.
  Definition extracted_generic_globalenv_binding :=
    GuardSelectedLoadGlobalClightCertificate.extracted_generic_globalenv_binding.

  Section RelationalSpecialization.
    Record CObservation : Type := {
      observed_trace : Events.trace;
      observed_temps : temp_env;
      observed_memory : Memory.Mem.mem;
      observed_outcome : ClightBigstep.outcome;
    }.
    Definition COutcome : Type := CObservation -> Prop.

    Record MacroObservation : Type := {
      macro_action_observation : CObservation;
      observed_input_consumption : nat;
      observed_primary_output_count : nat;
      observed_conditional_output_count : nat;
      observed_conditional_output_is_null : bool;
    }.
    Definition Outcome : Type := MacroObservation -> Prop.

    Definition extracted_observable_postlude
        (push_null : bool)
        (action_observation : CObservation)
        (observation : MacroObservation) : Prop :=
      macro_action_observation observation = action_observation /\
      observed_input_consumption observation = 0%nat /\
      observed_primary_output_count observation = 1%nat /\
      observed_conditional_output_count observation =
        (if push_null then 1%nat else 0%nat) /\
      observed_conditional_output_is_null observation = push_null.

    Definition contextual_refinement (left right : Outcome) : Prop :=
      forall observation, left observation <-> right observation.

    Definition execute_body_at
        (body : statement)
        (initial_environment : env)
        (initial_temporary_environment : temp_env)
        (initial_memory : Memory.Mem.mem) : COutcome :=
      fun observation =>
        identical_action_execution Clight.function_entry2
          extracted_action_globalenv body initial_environment
          initial_temporary_environment initial_memory
          (observed_trace observation) (observed_temps observation)
          (observed_memory observation) (observed_outcome observation).

    Definition selected_macro
        (push_null : bool) (action : COutcome) : Outcome :=
      fun observation =>
        exists action_observation,
          action action_observation /\
          extracted_observable_postlude
            push_null action_observation observation.

    Record State : Type := {
      runtime_guard : bool;
      push_null_requested : bool;
      initial_env : env;
      initial_temps : temp_env;
      initial_memory : Memory.Mem.mem;
      context_frontier_1 : Prop;
      context_frontier_2 : Prop;
      installed_frontiers :
        runtime_guard = true ->
        context_frontier_1 /\
        context_frontier_2;
      (** Generic behavior outside the checked guard stays opaque. *)
      opaque_generic_outside_guard : Outcome;
    }.

    Definition extracted_guard (s : State) : bool := runtime_guard s.
    Definition extracted_fast_path_precondition (s : State) : Prop :=
      context_frontier_1 s /\
        context_frontier_2 s.

    Definition execute_body (body : statement) (s : State) : COutcome :=
      execute_body_at body
        (initial_env s) (initial_temps s) (initial_memory s).

    Definition extracted_specialized (s : State) : Outcome :=
      selected_macro (push_null_requested s)
        (execute_body
          (fn_body (ciap_fast_function extracted_checked_clight_pair)) s).

    Definition extracted_selected_generic (s : State) : Outcome :=
      selected_macro (push_null_requested s)
        (execute_body
          (fn_body (ciap_generic_function extracted_checked_clight_pair)) s).

    Definition extracted_generic (s : State) : Outcome :=
      if runtime_guard s
      then extracted_selected_generic s
      else opaque_generic_outside_guard s.

    Definition extracted_deopt (s : State) : State := s.

    Theorem extracted_guard_sufficient :
      forall s,
        extracted_guard s = true ->
        extracted_fast_path_precondition s.
    Proof.
      intros s Hguard.
      exact (installed_frontiers s Hguard).
    Qed.

    Theorem extracted_selected_action_execution_agreement :
      forall s action_observation,
        execute_body
          (fn_body (ciap_fast_function
            extracted_checked_clight_pair)) s action_observation <->
        execute_body
          (fn_body (ciap_generic_function
            extracted_checked_clight_pair)) s action_observation.
    Proof.
      intros s action_observation.
      unfold execute_body, execute_body_at.
      exact (GuardSelectedLoadGlobalClightCertificate.extracted_action_execution_agreement
        (initial_env s) (initial_temps s) (initial_memory s)
        (observed_trace action_observation)
        (observed_temps action_observation)
        (observed_memory action_observation)
        (observed_outcome action_observation)).
    Qed.

    Theorem extracted_guarded_refinement :
      forall s,
        extracted_guard s = true ->
        contextual_refinement
          (extracted_specialized s) (extracted_generic s).
    Proof.
      intros s Hguard observation.
      unfold extracted_guard in Hguard.
      unfold extracted_generic. rewrite Hguard.
      unfold extracted_specialized, extracted_selected_generic,
        selected_macro.
      split.
      - intros (action_observation & Hrun & Hpostlude).
        exists action_observation. split.
        + apply (proj1
            (extracted_selected_action_execution_agreement
              s action_observation)).
          exact Hrun.
        + exact Hpostlude.
      - intros (action_observation & Hrun & Hpostlude).
        exists action_observation. split.
        + apply (proj2
            (extracted_selected_action_execution_agreement
              s action_observation)).
          exact Hrun.
        + exact Hpostlude.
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
End LoadGlobalModuleCompCertExtracted.

Print Assumptions
  LoadGlobalModuleCompCertExtracted.extracted_conditional_contextual_refinement.

(** Capability-parameterized intermediate proof bridges. *)
(** capability-bridge-plan-sha256: b55d6ca77103c1b74fde4b6b4d56d5ec68dc332697b7b670bc719c464e4a078b *)
Definition proof_binding_capability_bridge_plan_sha256 : string :=
  "b55d6ca77103c1b74fde4b6b4d56d5ec68dc332697b7b670bc719c464e4a078b".
Definition proof_binding_capability_bridge_sha256s : list string :=
  ["24e43e870d38638f9d633bf649612a3f6ac7800948e33c05ba5e37d6e714d8c2"; "2b94da0046dbe7e0c2d139095b16bf87dd8368ecd2bb8dc57f6ca2bcc921d7e5"; "6777d16afcfcc4cc7911cf7cb8007d07e53348de83052e746aea4803f302c79a"; "4c5891fb09007e70efceeec2e603791bca5ea9435814f477b150f6647cbd51ef"].
(** capability-bridge: guard-sufficiency <- contract-establishes-action-domain,contract-establishes-action-domain; schema=proof-bridge.capability-conjunction.v1; sha256=24e43e870d38638f9d633bf649612a3f6ac7800948e33c05ba5e37d6e714d8c2 *)
(** capability-bridge: fast-generic-agreement <- cache-stability-or-invalidation,installer-establishes-cache-invariant,selector-order-agreement; schema=proof-bridge.capability-conjunction.v1; sha256=2b94da0046dbe7e0c2d139095b16bf87dd8368ecd2bb8dc57f6ca2bcc921d7e5 *)
(** capability-bridge: effect-free-deopt <- direct; schema=proof-bridge.capability-conjunction.v1; sha256=6777d16afcfcc4cc7911cf7cb8007d07e53348de83052e746aea4803f302c79a *)
(** capability-bridge: conditional-dispatch-refinement <- effect-free-deopt,fast-generic-agreement,guard-sufficiency; schema=proof-bridge.conditional-dispatch.v1; sha256=4c5891fb09007e70efceeec2e603791bca5ea9435814f477b150f6647cbd51ef *)
Definition extracted_capability_bridge_composition :=
  @CPythonEffectBridges.typed_conditional_contextual_refinement.

(** Goal-directed proof binding.  The hash is computed after erasing opcode, family, uop, helper, and provenance names. *)
(** Automatically synthesized stateful extraction adapter. *)
(** automatic-adapter-schema: effect-ir.semantic-atoms.v1 *)
(** automatic-adapter-sha256: 6bd654f46f1238c7176b14ffb89172b3581832ec4123d844a8e7e538bb7e3fe6 *)
(** adapter-effect-ir-sha256: 133cf4b4b31bf6c8c3cd66518006267b3f1311fdb38c636ca48d7da547c67a55 *)
(** semantic-binding-ir-sha256: 11d549bfd7b504445e27a981f504a0c23f1d00391dd8894432490151ea046051 *)
(** typed-layout-ir-sha256: 632a9c79793189123502bab3c41c144156471688d8a7f39e14ae114fa3bb7162 *)
(** semantic-contract-id: structural-blueprint.54da5ecc4752986ec2cc.v1 *)
(** semantic-contract-sha256: 54da5ecc4752986ec2ccb554fa56b3787272a2e74bda13382a6d3b5fae182f1f *)
(** proof-schema: proof-schema.conditional-dispatch.v1 *)
(** proof-goal-sha256: e099671a4f9cba93606f85bfa13ea928e359a294743c38521737d0e3da769867 *)
Definition extracted_goal_directed_composition :=
  CPythonSpecialization.conditional_contextual_refinement.
