(** The specialization installation path was checked against Python/specialize.c:1292 (specialize_attr_loadclassattr). *)
From CRIS.cpython_common Require Import Specialization.
(** Generated from [LOAD_ATTR_METHOD_WITH_VALUES] in CPython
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
  CPythonEffectBridges.ContractEstablishesActionDomain :: CPythonEffectBridges.ContractEstablishesActionDomain :: CPythonEffectBridges.ContractEstablishesActionDomain :: nil.
Definition proof_binding_required_fast_obligations :
    list (CPythonEffectBridges.LowerObligationKind
      CPythonEffectBridges.FastStage) :=
  CPythonEffectBridges.CacheStabilityOrInvalidation :: CPythonEffectBridges.InstallerEstablishesCacheInvariant :: nil.
Definition proof_binding_required_deopt_obligations :
    list (CPythonEffectBridges.LowerObligationKind
      CPythonEffectBridges.DeoptStage) :=
  nil.
Module LoadAttrMethodWithValuesExtracted.

  Definition proof_binding_source_rule_sha256 : string :=
    "a81a5c44f301f0bd6729dbd5ad5dbf34a3f2bea397e0d40a4c3fed442f471379".
  Definition proof_binding_fast_action_kind : string :=
    "uop".
  Definition proof_binding_fast_action_uop : string :=
    "_LOAD_ATTR_METHOD_WITH_VALUES".
  Definition proof_binding_fast_action_helper : string :=
    "".
  Definition proof_binding_fast_action_operation : string :=
    "".
  Definition proof_binding_fast_action_body_sha256 : string :=
    "dd2f57018fa9f80645c1c41d7818fa24581719e6e8cfd958d9124f54d6b383d6".
  Definition proof_binding_action_precondition_facts_sha256 : string :=
    "50aceba88d331049a454c71db694b27ec03765314a8c67c92f32afebdffd305e".
  Definition proof_binding_guard_facts_sha256 : string :=
    "9df75bfd6ef0aeb2e00177afef2de372ea0673182127543e49af900fd29be5fc".
  Definition proof_binding_macro_parts_sha256 : string :=
    "e3d069c9f25aa74e333d54a2f634637e0004a3d2e876e17dce74009fe6f24b06".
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
    "f55468609def4cb2f751a069fa63e26de0222a322cae117f10cdba3cc726c38c".

  Definition source_version : string :=
    "3.16.0a0".
  Definition source_commit : string := "87b120fdb58afd8f7cb79daa87122334e295b70c".
  Definition source_file : string := "Python/bytecodes.c".
  Definition source_line : nat := 4245.
  Definition opcode_name : string := "LOAD_ATTR_METHOD_WITH_VALUES".
  Definition opcode_number : nat := 189.
  Definition family_name : string := "LOAD_ATTR".
  Definition deopt_target : string := "LOAD_ATTR".
  Definition generic_path_semantic_sha256 : string :=
    "a568dd07010e670ce67bb3ed4961260505dfd0efec2c21af9a7802156f17d165".
  Definition generic_path_binding_sha256 : string :=
    "91dd913653183230a9b77bafcc0d85ba2c844fd5580c7af7a733b3f7d24c9b48".
  Definition compcert_evidence_id : string :=
    "acd585af470776ef9e7fb78c8a7196e509cc9bd5a3a777c19fd7f33a6c83e2de".
  Definition selected_source_profile : string :=
    "method-descriptor".
  Definition source_normalization_profile : string :=
    "cpython.load-attr.guard-selected-result+ownership+stack.v2".
  Definition observation_model_id : string :=
    "cpython-guard-selected-load-attr-result-ownership-stack.v2".
  Definition retained_context_frontiers : list string :=
    ["descriptor-classification+type-version-invalidation"; "borrowed-descriptor-lifetime-under-mro-invalidation"; "instance-dict-layout+shared-keys-owner-type-invalidation"].
  Definition owner_transition : string :=
    "retain-owner-as-self".
  Definition result_normalization : string :=
    "same-selected-descriptor+nonnull+new-reference+retained-self".
  Definition stack_observation : string :=
    "one-input-two-results".
  Definition macro_effect_semantic_sha256 : string :=
    "b6f4c3b41402518e5795a1eb66510ab3f35a9c48e50490a4af371d2e58f061d1".
  Definition macro_effect_source_witness_sha256 : string :=
    "6b9d3e1f55dfa7dcc4be69c7ae0a2badb724c79e7350eaab6e4821629ea1cacf".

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
        2%nat /\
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
End LoadAttrMethodWithValuesExtracted.

Print Assumptions
  LoadAttrMethodWithValuesExtracted.extracted_conditional_contextual_refinement.

(** Capability-parameterized intermediate proof bridges. *)
(** capability-bridge-plan-sha256: 3871f60432cc1226aa8f6d953eeed09fc7e1e1c9603602eb503ea2986e1d25d2 *)
Definition proof_binding_capability_bridge_plan_sha256 : string :=
  "3871f60432cc1226aa8f6d953eeed09fc7e1e1c9603602eb503ea2986e1d25d2".
Definition proof_binding_capability_bridge_sha256s : list string :=
  ["c8f7f4f7df1b4eeb8a2157dab6ae7f60362cc3439916b8c16b9fcb65393b35e9"; "f174cc4898d3ce3a591e6fd9bb27a2d6200f3662442f38d6750159a2cbdefe1f"; "6777d16afcfcc4cc7911cf7cb8007d07e53348de83052e746aea4803f302c79a"; "e9681721a4e2b484f6f8e9cc9c800fb662b0b4a3c3c1a7526195bebe3cf2be6f"].
(** capability-bridge: guard-sufficiency <- contract-establishes-action-domain,contract-establishes-action-domain,contract-establishes-action-domain; schema=proof-bridge.capability-conjunction.v1; sha256=c8f7f4f7df1b4eeb8a2157dab6ae7f60362cc3439916b8c16b9fcb65393b35e9 *)
(** capability-bridge: fast-generic-agreement <- cache-stability-or-invalidation,installer-establishes-cache-invariant; schema=proof-bridge.capability-conjunction.v1; sha256=f174cc4898d3ce3a591e6fd9bb27a2d6200f3662442f38d6750159a2cbdefe1f *)
(** capability-bridge: effect-free-deopt <- direct; schema=proof-bridge.capability-conjunction.v1; sha256=6777d16afcfcc4cc7911cf7cb8007d07e53348de83052e746aea4803f302c79a *)
(** capability-bridge: conditional-dispatch-refinement <- effect-free-deopt,fast-generic-agreement,guard-sufficiency; schema=proof-bridge.conditional-dispatch.v1; sha256=e9681721a4e2b484f6f8e9cc9c800fb662b0b4a3c3c1a7526195bebe3cf2be6f *)
Definition extracted_capability_bridge_composition :=
  @CPythonEffectBridges.typed_conditional_contextual_refinement.

(** Goal-directed proof binding.  The hash is computed after erasing opcode, family, uop, helper, and provenance names. *)
(** Automatically synthesized stateful extraction adapter. *)
(** automatic-adapter-schema: effect-ir.semantic-atoms.v1 *)
(** automatic-adapter-sha256: 4c0f41d537edd1b0ce5596d2fa4f1fcf07d79088da0fc57c1a5ed645435e331f *)
(** adapter-effect-ir-sha256: 7c68618d92032c7975b192f4ccf44bb7b288a53742636b6e7f19f809c25b3611 *)
(** semantic-binding-ir-sha256: 181e6f458a7a08f69b8fa7d8a832e9864fce4d05f759ec7c871c5f0991b8a55b *)
(** typed-layout-ir-sha256: ad88229e26873d285f9469a3447c4ea2b572ceaed606266826a8bbe8e65ff9d8 *)
(** semantic-contract-id: structural-blueprint.d8b29032d86414c2c3ad.v1 *)
(** semantic-contract-sha256: d8b29032d86414c2c3adb1c98a740c904d5303008b79f4b5c94f7e91bb63fc7a *)
(** proof-schema: proof-schema.conditional-dispatch.v1 *)
(** proof-goal-sha256: a38cb26819960e64b237bdbb584dfb5aa69270a32a495feec895bb3a33a02882 *)
Definition extracted_goal_directed_composition :=
  CPythonSpecialization.conditional_contextual_refinement.
