(** The specialization installation path was checked against Python/specialize.c:1449 (specialize_load_global_lock_held). *)
From CRIS.cpython_common Require Import Specialization.
(** Generated from [LOAD_GLOBAL_BUILTIN] in CPython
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
  nil.
Definition proof_binding_required_fast_obligations :
    list (CPythonEffectBridges.LowerObligationKind
      CPythonEffectBridges.FastStage) :=
  CPythonEffectBridges.CacheStabilityOrInvalidation :: CPythonEffectBridges.InstallerEstablishesCacheInvariant :: CPythonEffectBridges.SelectorOrderAgreement :: nil.
Definition proof_binding_required_deopt_obligations :
    list (CPythonEffectBridges.LowerObligationKind
      CPythonEffectBridges.DeoptStage) :=
  nil.
Module LoadGlobalBuiltinCompCertExtracted.

  Definition proof_binding_source_rule_sha256 : string :=
    "4b02b68239afd80e5d43c268b944ef2cc0ad2ff1f5fe203057e7017cb2e5e488".
  Definition proof_binding_fast_action_kind : string :=
    "macro".
  Definition proof_binding_fast_action_uop : string :=
    "macro:LOAD_GLOBAL_BUILTIN".
  Definition proof_binding_fast_action_helper : string :=
    "".
  Definition proof_binding_fast_action_operation : string :=
    "".
  Definition proof_binding_fast_action_body_sha256 : string :=
    "577b5844baab6d3d950151accfb57146b1733ed651727404f5015a02ee03ae17".
  Definition proof_binding_action_precondition_facts_sha256 : string :=
    "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945".
  Definition proof_binding_guard_facts_sha256 : string :=
    "dab167f7873232411512ce71b2864127ebce1be6945b520b549d2bf573931bc9".
  Definition proof_binding_macro_parts_sha256 : string :=
    "176de3418bb7b6390d52c062c6d20d2ef5ff5819ed65c0b8deeab26683095a4d".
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
    "8b33a19e5bd918bdc3968a031e57d6f9fe17f88e552307c55de89e183c8d0c09".

  Definition source_version : string :=
    "3.16.0a0".
  Definition source_commit : string := "87b120fdb58afd8f7cb79daa87122334e295b70c".
  Definition source_file : string := "Python/bytecodes.c".
  Definition source_line : nat := 2361.
  Definition opcode_name : string := "LOAD_GLOBAL_BUILTIN".
  Definition opcode_number : nat := 196.
  Definition family_name : string := "LOAD_GLOBAL".
  Definition deopt_target : string := "LOAD_GLOBAL".
  Definition generic_path_semantic_sha256 : string :=
    "f8dc3db4a247d23cde4576000a8e90f3bed85e1a0480c6228ba575d83ec62897".
  Definition generic_path_binding_sha256 : string :=
    "e3235126e9f5230fae67ba134ac3f4e961c4e58e03b381db25089de71d252b20".
  Definition compcert_evidence_id : string :=
    "2d1cce7e55bd17a2863a39efd203b6789b83dd36d6ccbbb948f251b21f083f86".
  Definition selected_source_profile : string :=
    "exact-globals-miss-builtins-hit".
  Definition selected_namespace : string :=
    "builtins".
  Definition source_normalization_profile : string :=
    "cpython.load-global.guard-selected-cell+newref+conditional-null.v1".
  Definition observation_model_id : string :=
    "cpython-guard-selected-load-global-cell-newref-null-stack.v1".
  Definition guard_scope : string :=
    "exact-globals-absence+exact-builtins+stable-versions+nonnull-installed-cell".
  Definition lookup_normalization : string :=
    "generic-globals-miss-builtins-lookup-to-installed-selected-cell".
  Definition result_observation : string :=
    "same-logical-new-reference+success".
  Definition stack_observation : string :=
    "zero-input+one-result+conditional-null-tail".
  Definition retained_context_frontiers : list string :=
    ["a nonzero watched dictionary keys version changes whenever name-to-index routing or globals absence changes"; "the cached index selected at installation continues to denote the bytecode name while the corresponding keys version matches"].
  Definition macro_effect_semantic_sha256 : string :=
    "5442a4b9a2fb44d7ac3d8388a71b2a812c10c281de82839e1f854b6f7988bb77".
  Definition macro_effect_source_witness_sha256 : string :=
    "275b3172226ea83e264c599e192541b4c6200f6fd00767d320bb32bbb377fdab".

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
End LoadGlobalBuiltinCompCertExtracted.

Print Assumptions
  LoadGlobalBuiltinCompCertExtracted.extracted_conditional_contextual_refinement.

(** Capability-parameterized intermediate proof bridges. *)
(** capability-bridge-plan-sha256: c3ac3d060c0efb76eb9c94e1026cdcfa47a68d157e2d54485824fbd5aecc2b39 *)
Definition proof_binding_capability_bridge_plan_sha256 : string :=
  "c3ac3d060c0efb76eb9c94e1026cdcfa47a68d157e2d54485824fbd5aecc2b39".
Definition proof_binding_capability_bridge_sha256s : list string :=
  ["e35e405e9797411ee8a2a3f161f0089e64cba32d5494661d76e6c6be1827a35d"; "2b94da0046dbe7e0c2d139095b16bf87dd8368ecd2bb8dc57f6ca2bcc921d7e5"; "6777d16afcfcc4cc7911cf7cb8007d07e53348de83052e746aea4803f302c79a"; "4c5891fb09007e70efceeec2e603791bca5ea9435814f477b150f6647cbd51ef"].
(** capability-bridge: guard-sufficiency <- direct; schema=proof-bridge.capability-conjunction.v1; sha256=e35e405e9797411ee8a2a3f161f0089e64cba32d5494661d76e6c6be1827a35d *)
(** capability-bridge: fast-generic-agreement <- cache-stability-or-invalidation,installer-establishes-cache-invariant,selector-order-agreement; schema=proof-bridge.capability-conjunction.v1; sha256=2b94da0046dbe7e0c2d139095b16bf87dd8368ecd2bb8dc57f6ca2bcc921d7e5 *)
(** capability-bridge: effect-free-deopt <- direct; schema=proof-bridge.capability-conjunction.v1; sha256=6777d16afcfcc4cc7911cf7cb8007d07e53348de83052e746aea4803f302c79a *)
(** capability-bridge: conditional-dispatch-refinement <- effect-free-deopt,fast-generic-agreement,guard-sufficiency; schema=proof-bridge.conditional-dispatch.v1; sha256=4c5891fb09007e70efceeec2e603791bca5ea9435814f477b150f6647cbd51ef *)
Definition extracted_capability_bridge_composition :=
  @CPythonEffectBridges.typed_conditional_contextual_refinement.

(** Goal-directed proof binding.  The hash is computed after erasing opcode, family, uop, helper, and provenance names. *)
(** Automatically synthesized stateful extraction adapter. *)
(** automatic-adapter-schema: effect-ir.semantic-atoms.v1 *)
(** automatic-adapter-sha256: 5a9bf163931358be1315a6c80430d9877c2a37c97bdadfae22ecbedc2724c470 *)
(** adapter-effect-ir-sha256: b168ea1ca075e4321f5a716aa607cdb6c51d03f7997fc591b270223a82007427 *)
(** semantic-binding-ir-sha256: 21a7acb6524dbee20435a81f6dd7797be8c31bc085229a29be9e57c1b663caa3 *)
(** typed-layout-ir-sha256: a9e9a9a5a3c48113408d5c29d81c36763771973b48cd369c90297b23073ec5f1 *)
(** semantic-contract-id: structural-blueprint.a7c7a4b71bf1352b5a8a.v1 *)
(** semantic-contract-sha256: a7c7a4b71bf1352b5a8a18707b208943237bd4bfc80535044b15be0374621d09 *)
(** proof-schema: proof-schema.conditional-dispatch.v1 *)
(** proof-goal-sha256: a292d28abc131fe12aa0b689149fe3e900094ab1e49bd28d868c05b8dc560254 *)
Definition extracted_goal_directed_composition :=
  CPythonSpecialization.conditional_contextual_refinement.
