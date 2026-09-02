(** The specialization installation path was checked against Python/specialize.c:1292 (specialize_attr_loadclassattr). *)
From CRIS.cpython_common Require Import Specialization.
(** Generated from [LOAD_ATTR_NONDESCRIPTOR_WITH_VALUES] in CPython
    3.16.0a0 (87b120fdb58afd8f7cb79daa87122334e295b70c).  The generic C
    extraction follows only the attribute branch reachable under the
    installer/runtime guard.  CompCert compares result identity,
    new-reference and owner-routing events, trace, final memory, return
    outcome, and the source-shaped macro stack transition. *)
From Stdlib Require Import Bool List String ZArith.
From compcert Require Import Integers Clight ClightBigstep Events Memory Values Maps.
From CRIS.cpython_common Require Import Specialization.
From CRISCompCert Require Import CompCertIdenticalActionObservation.
From ClightGenerated Require Import GuardSelectedLoadAttrClightCertificate.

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
  CPythonEffectBridges.CacheStabilityOrInvalidation :: CPythonEffectBridges.InstallerEstablishesCacheInvariant :: nil.
Definition proof_binding_required_deopt_obligations :
    list (CPythonEffectBridges.LowerObligationKind
      CPythonEffectBridges.DeoptStage) :=
  nil.
Module LoadAttrNondescriptorWithValuesExtracted.

  Definition proof_binding_source_rule_sha256 : string :=
    "1253df7feaaf3ec35c983beea0412eadf76dfb9f97454237b4b7abb56acaedff".
  Definition proof_binding_fast_action_kind : string :=
    "uop".
  Definition proof_binding_fast_action_uop : string :=
    "_LOAD_ATTR_NONDESCRIPTOR_WITH_VALUES".
  Definition proof_binding_fast_action_helper : string :=
    "".
  Definition proof_binding_fast_action_operation : string :=
    "".
  Definition proof_binding_fast_action_body_sha256 : string :=
    "fa1daaadec7b0a7dca51ba62e5af3a585626c00abf374c690065547b3f62b465".
  Definition proof_binding_action_precondition_facts_sha256 : string :=
    "247da5e84f02f5c854a54825f90fc373b57d5115f0f8c5893f6ce980a301a6e4".
  Definition proof_binding_guard_facts_sha256 : string :=
    "9df75bfd6ef0aeb2e00177afef2de372ea0673182127543e49af900fd29be5fc".
  Definition proof_binding_macro_parts_sha256 : string :=
    "3923b8a011e419c2601f85c7fed2e8f6480dc9f96fd010c54fad9d43598db905".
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
    "b7519f6a0a2e56dfffa651ec67a28fbff1bef59d154c56c20180088d32cbe73b".

  Definition source_version : string :=
    "3.16.0a0".
  Definition source_commit : string := "87b120fdb58afd8f7cb79daa87122334e295b70c".
  Definition source_file : string := "Python/bytecodes.c".
  Definition source_line : nat := 4279.
  Definition opcode_name : string := "LOAD_ATTR_NONDESCRIPTOR_WITH_VALUES".
  Definition opcode_number : nat := 192.
  Definition family_name : string := "LOAD_ATTR".
  Definition deopt_target : string := "LOAD_ATTR".
  Definition generic_path_semantic_sha256 : string :=
    "65bd8ff89301d91ba4af7b131d8782bcc5dbd9d9f1a51a233ae8b8c2ce192645".
  Definition generic_path_binding_sha256 : string :=
    "2fcfa2f4e79ece83bf6dd31407c83d4b58afc9db1f500b52c51ebf557a6c1c72".
  Definition compcert_evidence_id : string :=
    "22d7eea1b972ea6d3a1374178705ed3a7c969f3db48b1bf39e148cb1ff2d916c".
  Definition selected_source_profile : string :=
    "nondata-descriptor".
  Definition source_normalization_profile : string :=
    "cpython.load-attr.guard-selected-result+ownership+stack.v2".
  Definition observation_model_id : string :=
    "cpython-guard-selected-load-attr-result-ownership-stack.v2".
  Definition retained_context_frontiers : list string :=
    ["descriptor-classification+type-version-invalidation"; "borrowed-descriptor-lifetime-under-mro-invalidation"; "instance-dict-layout+shared-keys-owner-type-invalidation"].
  Definition owner_transition : string :=
    "close-owner-without-self".
  Definition result_normalization : string :=
    "same-selected-descriptor+nonnull+new-reference+owner-consumed".
  Definition stack_observation : string :=
    "one-input-one-result".
  Definition macro_effect_semantic_sha256 : string :=
    "58666e4de348622285e45f053d83fc1bed82c7e0e83374ce4ecbb2d543dd5271".
  Definition macro_effect_source_witness_sha256 : string :=
    "c39b99bc2c6bb521039529349752ccbb8bfad3f47dfc7eef7c7c8f0b14185666".

  Definition extracted_checked_clight_pair :
      checked_identical_action_pair :=
    GuardSelectedLoadAttrClightCertificate.extracted_checked_identical_action_pair.
  Definition extracted_clight_relational_witness :=
    GuardSelectedLoadAttrClightCertificate.extracted_action_execution_agreement.
  Definition extracted_action_globalenv : genv :=
    GuardSelectedLoadAttrClightCertificate.extracted_action_globalenv.
  Definition extracted_fast_globalenv_binding :=
    GuardSelectedLoadAttrClightCertificate.extracted_fast_globalenv_binding.
  Definition extracted_generic_globalenv_binding :=
    GuardSelectedLoadAttrClightCertificate.extracted_generic_globalenv_binding.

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
    }.
    Definition Outcome : Type := MacroObservation -> Prop.

    Definition extracted_observable_postlude
        (conditional_tail : bool)
        (action_observation : CObservation)
        (observation : MacroObservation) : Prop :=
      macro_action_observation observation = action_observation /\
      observed_input_consumption observation =
        1%nat /\
      observed_primary_output_count observation =
        1%nat /\
      observed_conditional_output_count observation =
        0%nat.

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
        (conditional_tail : bool) (action : COutcome) : Outcome :=
      fun observation =>
        exists action_observation,
          action action_observation /\
          extracted_observable_postlude
            conditional_tail action_observation observation.

    Record State : Type := {
      runtime_guard : bool;
      oparg_low_bit : bool;
      initial_env : env;
      initial_temps : temp_env;
      initial_memory : Memory.Mem.mem;
      context_frontier_1 : Prop;
      context_frontier_2 : Prop;
      context_frontier_3 : Prop;
      installed_frontiers :
        runtime_guard = true ->
        context_frontier_1 /\
        context_frontier_2 /\
        context_frontier_3;
      (** Generic behavior outside the checked guard stays opaque. *)
      opaque_generic_outside_guard : Outcome;
    }.

    Definition extracted_guard (s : State) : bool := runtime_guard s.
    Definition extracted_fast_path_precondition (s : State) : Prop :=
      context_frontier_1 s /\
        context_frontier_2 s /\
        context_frontier_3 s.

    Definition execute_body (body : statement) (s : State) : COutcome :=
      execute_body_at body
        (initial_env s) (initial_temps s) (initial_memory s).

    Definition extracted_specialized (s : State) : Outcome :=
      selected_macro (oparg_low_bit s)
        (execute_body
          (fn_body (ciap_fast_function extracted_checked_clight_pair)) s).

    Definition extracted_selected_generic (s : State) : Outcome :=
      selected_macro (oparg_low_bit s)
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

    Theorem extracted_guarded_refinement :
      forall s,
        extracted_guard s = true ->
        contextual_refinement
          (extracted_specialized s) (extracted_generic s).
    Proof.
      intros s Hguard.
      assert (Haction :
        forall action_observation,
          execute_body
            (fn_body (ciap_fast_function
              extracted_checked_clight_pair)) s action_observation <->
          execute_body
            (fn_body (ciap_generic_function
              extracted_checked_clight_pair)) s action_observation).
      {
        intro action_observation.
        unfold execute_body, execute_body_at.
        exact (GuardSelectedLoadAttrClightCertificate.extracted_action_execution_agreement
          (initial_env s) (initial_temps s) (initial_memory s)
          (observed_trace action_observation)
          (observed_temps action_observation)
          (observed_memory action_observation)
          (observed_outcome action_observation)).
      }
      unfold contextual_refinement.
      intro observation.
      unfold extracted_guard in Hguard.
      unfold extracted_generic.
      rewrite Hguard.
      unfold extracted_specialized, extracted_selected_generic,
        selected_macro.
      split.
      - intros (action_observation & Hrun & Hpostlude).
        exists action_observation. split.
        + apply (proj1 (Haction action_observation)). exact Hrun.
        + exact Hpostlude.
      - intros (action_observation & Hrun & Hpostlude).
        exists action_observation. split.
        + apply (proj2 (Haction action_observation)). exact Hrun.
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
End LoadAttrNondescriptorWithValuesExtracted.

Print Assumptions
  LoadAttrNondescriptorWithValuesExtracted.extracted_conditional_contextual_refinement.

(** Capability-parameterized intermediate proof bridges. *)
(** capability-bridge-plan-sha256: ebf3d0dde7fb4b9bcf2d2a551ff551ae0e9049eed243ab5818d7783fe24dfb6a *)
Definition proof_binding_capability_bridge_plan_sha256 : string :=
  "ebf3d0dde7fb4b9bcf2d2a551ff551ae0e9049eed243ab5818d7783fe24dfb6a".
Definition proof_binding_capability_bridge_sha256s : list string :=
  ["ec24881c8d1fd5f74dab2131f03b6923874fa8229b313887fa6a93cff26ecfef"; "f174cc4898d3ce3a591e6fd9bb27a2d6200f3662442f38d6750159a2cbdefe1f"; "6777d16afcfcc4cc7911cf7cb8007d07e53348de83052e746aea4803f302c79a"; "e9681721a4e2b484f6f8e9cc9c800fb662b0b4a3c3c1a7526195bebe3cf2be6f"].
(** capability-bridge: guard-sufficiency <- contract-establishes-action-domain,contract-establishes-action-domain; schema=proof-bridge.capability-conjunction.v1; sha256=ec24881c8d1fd5f74dab2131f03b6923874fa8229b313887fa6a93cff26ecfef *)
(** capability-bridge: fast-generic-agreement <- cache-stability-or-invalidation,installer-establishes-cache-invariant; schema=proof-bridge.capability-conjunction.v1; sha256=f174cc4898d3ce3a591e6fd9bb27a2d6200f3662442f38d6750159a2cbdefe1f *)
(** capability-bridge: effect-free-deopt <- direct; schema=proof-bridge.capability-conjunction.v1; sha256=6777d16afcfcc4cc7911cf7cb8007d07e53348de83052e746aea4803f302c79a *)
(** capability-bridge: conditional-dispatch-refinement <- effect-free-deopt,fast-generic-agreement,guard-sufficiency; schema=proof-bridge.conditional-dispatch.v1; sha256=e9681721a4e2b484f6f8e9cc9c800fb662b0b4a3c3c1a7526195bebe3cf2be6f *)
Definition extracted_capability_bridge_composition :=
  @CPythonEffectBridges.typed_conditional_contextual_refinement.

(** Goal-directed proof binding.  The hash is computed after erasing opcode, family, uop, helper, and provenance names. *)
(** Automatically synthesized stateful extraction adapter. *)
(** automatic-adapter-schema: effect-ir.semantic-atoms.v1 *)
(** automatic-adapter-sha256: b5c7a343ea0789d4cc13168a3567f8d5b4f7c1a08ed638aa56bdb100e7d83d3f *)
(** adapter-effect-ir-sha256: b08e18f6081ea8c0f9e0bcc9168b7afc9cf18bd18c835f635dc689feefc4a003 *)
(** semantic-binding-ir-sha256: 623519a818fcb198268e99010d07c223b15030750e72e4db08c8c938794ac7b3 *)
(** typed-layout-ir-sha256: 9811b8f4804fc04bfea5d27beefcbdb3c761010af7b615f1f80de6b2470c5ca8 *)
(** semantic-contract-id: structural-blueprint.a1df7331eea95ec543d4.v1 *)
(** semantic-contract-sha256: a1df7331eea95ec543d4479ad23b42239952e801cb6944096405bf30f95a1eb9 *)
(** proof-schema: proof-schema.conditional-dispatch.v1 *)
(** proof-goal-sha256: 1505c4a2d9ba6cfc29a26b8bba02adbf04ec7ea75a46aee262ac4ba295737195 *)
Definition extracted_goal_directed_composition :=
  CPythonSpecialization.conditional_contextual_refinement.
