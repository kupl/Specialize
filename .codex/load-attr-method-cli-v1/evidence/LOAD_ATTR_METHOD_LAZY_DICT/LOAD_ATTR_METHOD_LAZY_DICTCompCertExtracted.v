(** The specialization installation path was checked against Python/specialize.c:1322 (specialize_attr_loadclassattr). *)
From CRIS.cpython_common Require Import Specialization.
(** Generated from [LOAD_ATTR_METHOD_LAZY_DICT] in CPython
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
Module LoadAttrMethodLazyDictExtracted.

  Definition proof_binding_source_rule_sha256 : string :=
    "06f8d805da93cb0430fda7984ac3b259c6196e7905456e5545220c4a351f7cf5".
  Definition proof_binding_fast_action_kind : string :=
    "uop".
  Definition proof_binding_fast_action_uop : string :=
    "_LOAD_ATTR_METHOD_LAZY_DICT".
  Definition proof_binding_fast_action_helper : string :=
    "".
  Definition proof_binding_fast_action_operation : string :=
    "".
  Definition proof_binding_fast_action_body_sha256 : string :=
    "dd2f57018fa9f80645c1c41d7818fa24581719e6e8cfd958d9124f54d6b383d6".
  Definition proof_binding_action_precondition_facts_sha256 : string :=
    "99411b51905bdca2124ab318b5729a3679f212ebe28067c785cb4f2739c90834".
  Definition proof_binding_guard_facts_sha256 : string :=
    "d03570e2af51cba6379c40839a7fce69cad93bcfe8194f1556af357e120f60d6".
  Definition proof_binding_macro_parts_sha256 : string :=
    "7b119ed038d7ba6818250069e18b0d0af587d6276b74ec751998248683e0a0bf".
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
    "a4694e1dc01373f83f8dca23454ad5531eded52d26a242c80050250b2a01317d".

  Definition source_version : string :=
    "3.16.0a0".
  Definition source_commit : string := "87b120fdb58afd8f7cb79daa87122334e295b70c".
  Definition source_file : string := "Python/bytecodes.c".
  Definition source_line : nat := 4320.
  Definition opcode_name : string := "LOAD_ATTR_METHOD_LAZY_DICT".
  Definition opcode_number : nat := 187.
  Definition family_name : string := "LOAD_ATTR".
  Definition deopt_target : string := "LOAD_ATTR".
  Definition generic_path_semantic_sha256 : string :=
    "3332b32bc92dc5358e2e8a9eca04181ea1d295f9a5729107697c090096d6692f".
  Definition generic_path_binding_sha256 : string :=
    "b62964a7c053212826bba1f36759c294ba1b8919dee9bed108f703fe1d39b93c".
  Definition compcert_evidence_id : string :=
    "e39da6fc0950b09c71e3fa7a392e1249d07f2f0675d780c0b486154e4ab6bbed".
  Definition selected_source_profile : string :=
    "method-descriptor".
  Definition source_normalization_profile : string :=
    "cpython.load-attr.guard-selected-result+ownership+stack.v2".
  Definition observation_model_id : string :=
    "cpython-guard-selected-load-attr-result-ownership-stack.v2".
  Definition retained_context_frontiers : list string :=
    ["descriptor-classification+type-version-invalidation"; "borrowed-descriptor-lifetime-under-mro-invalidation"; "instance-dict-layout+keys-version-invalidation"].
  Definition owner_transition : string :=
    "retain-owner-as-self".
  Definition result_normalization : string :=
    "same-selected-descriptor+nonnull+new-reference+retained-self".
  Definition stack_observation : string :=
    "one-input-two-results".
  Definition macro_effect_semantic_sha256 : string :=
    "8a386c1a48acb2b5d09c39d525c613cd6ecf3525bf2e02d288158fde9ea655bf".
  Definition macro_effect_source_witness_sha256 : string :=
    "5fb565815d25517cb1984e1440536ed5f21612966357a95ccc297fc70e4f20b5".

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
End LoadAttrMethodLazyDictExtracted.

Print Assumptions
  LoadAttrMethodLazyDictExtracted.extracted_conditional_contextual_refinement.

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
(** automatic-adapter-sha256: 248ebe772adf46c50fd2f3f83d9874e50cf6b10dc1e20bd4ff39e8f198db2104 *)
(** adapter-effect-ir-sha256: e3eefb05ba03f766e0a8ef8d0978c3f027f65cffd6549c183bd8a498d7cb76d0 *)
(** semantic-binding-ir-sha256: 2edea6e953875ae199c344b1720ce055eb9f8da232cb59a8b426479aaa01eec6 *)
(** typed-layout-ir-sha256: 951fbd83e398c23935c37156c10d2503bda90abc7b11e537bcd4043f5d0ce643 *)
(** semantic-contract-id: structural-blueprint.da6abe8f01c45904dd5b.v1 *)
(** semantic-contract-sha256: da6abe8f01c45904dd5b4a2792a65db56f1a4595b8f2a1588a34e88fb6530222 *)
(** proof-schema: proof-schema.conditional-dispatch.v1 *)
(** proof-goal-sha256: a38cb26819960e64b237bdbb584dfb5aa69270a32a495feec895bb3a33a02882 *)
Definition extracted_goal_directed_composition :=
  CPythonSpecialization.conditional_contextual_refinement.
