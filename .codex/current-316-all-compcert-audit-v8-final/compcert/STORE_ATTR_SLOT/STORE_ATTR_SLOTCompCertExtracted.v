(** The specialization installation path was checked against Python/specialize.c:1090 (_Py_Specialize_StoreAttr). *)
From CRIS.cpython_common Require Import Specialization.
(** Generated from [STORE_ATTR_SLOT] in CPython
    3.16.0a0 (87b120fdb58afd8f7cb79daa87122334e295b70c).  The generic C
    extraction follows only the mutation route reachable under the
    installer/runtime guard.  Equality observes Clight trace, temporary
    environment, final memory, return outcome, and the source-shaped 2-to-0
    macro stack transition.  Descriptor/layout/refcount/free-threading
    assumptions remain explicit context frontiers. *)
From Stdlib Require Import Bool List String ZArith.
From compcert Require Import Integers Clight ClightBigstep Events Memory Values Maps.
From CRIS.cpython_common Require Import Specialization.
From CRISCompCert Require Import CompCertIdenticalActionObservation.
From ClightGenerated Require Import GuardSelectedStoreAttrClightCertificate.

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
  CPythonEffectBridges.CacheStabilityOrInvalidation :: CPythonEffectBridges.InstallerEstablishesCacheInvariant :: nil.
Definition proof_binding_required_deopt_obligations :
    list (CPythonEffectBridges.LowerObligationKind
      CPythonEffectBridges.DeoptStage) :=
  nil.
Module StoreAttrSlotExtracted.

  Definition proof_binding_source_rule_sha256 : string :=
    "72d8048cb5146e9f366d94e9709b4bb9c2983417239c39238be828fba3f9ec24".
  Definition proof_binding_fast_action_kind : string :=
    "uop".
  Definition proof_binding_fast_action_uop : string :=
    "_STORE_ATTR_SLOT".
  Definition proof_binding_fast_action_helper : string :=
    "".
  Definition proof_binding_fast_action_operation : string :=
    "".
  Definition proof_binding_fast_action_body_sha256 : string :=
    "9fcf48bb740df10a9a50fea30a0b726c7473c59fa940b1eef26fbf955b255dca".
  Definition proof_binding_action_precondition_facts_sha256 : string :=
    "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945".
  Definition proof_binding_guard_facts_sha256 : string :=
    "e1c9de3411f0c014c21b6501fc90ee780ff1a61dfd8461f408cefff5b9e9a6bb".
  Definition proof_binding_macro_parts_sha256 : string :=
    "74ab10cef1f9dd1169f8a773cc13b37792170f8176c395ad4aa098103818288c".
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
    "6585d7b9035791225ef1930bf9628e75e46df3728d31ff299704b801f0e97783".

  Definition source_version : string :=
    "3.16.0a0".
  Definition source_commit : string := "87b120fdb58afd8f7cb79daa87122334e295b70c".
  Definition source_file : string := "Python/bytecodes.c".
  Definition source_line : nat := 3213.
  Definition opcode_name : string := "STORE_ATTR_SLOT".
  Definition opcode_number : nat := 206.
  Definition family_name : string := "STORE_ATTR".
  Definition deopt_target : string := "STORE_ATTR".
  Definition generic_path_semantic_sha256 : string :=
    "ebe989fe303bc505e3d9944f7a453a4f07b0dcd4b256389da9119592ac91834e".
  Definition generic_path_binding_sha256 : string :=
    "ef1747e768336378abcc0a0119170350f6ea9188216304a816c684f79f18c3a5".
  Definition compcert_evidence_id : string :=
    "8e7aee53e4d78116703e347756320845d4a2f0992f15de6b096226fc59e7e6a9".
  Definition selected_source_profile : string :=
    "object-member-cell-replacement".
  Definition source_normalization_profile : string :=
    "cpython.store-attr.guard-selected-cell+event+stack.v1".
  Definition observation_model_id : string :=
    "cpython-guard-selected-store-attr-cell-event-stack.v1".
  Definition guard_scope : string :=
    "selected-object-member-descriptor-route-only".
  Definition mutation_normalization : string :=
    "same-selected-member-cell+same-new-object".
  Definition event_observation : string :=
    "no-python-visible-mutation-event".
  Definition stack_observation : string :=
    "two-input-zero-output-success".
  Definition retained_context_frontiers : list string :=
    ["descriptor-store-classification+type-version-invalidation"; "object-slot-offset+raw-pointer-write"; "reference-counting+free-threaded-lock-effects"].
  Definition macro_effect_semantic_sha256 : string :=
    "cc2d1beb5df66fbd804a514f002267e54d8db04f8107ba63338cc136efa33c3a".
  Definition macro_effect_source_witness_sha256 : string :=
    "51e4dc40e27e8b5892df419066aa7cea583cfb501ce9aeebbd6a5d130370e2f1".

  Definition extracted_checked_clight_pair :
      checked_identical_action_pair :=
    GuardSelectedStoreAttrClightCertificate.extracted_checked_identical_action_pair.
  Definition extracted_clight_relational_witness :=
    GuardSelectedStoreAttrClightCertificate.extracted_action_execution_agreement.
  Definition extracted_action_globalenv : genv :=
    GuardSelectedStoreAttrClightCertificate.extracted_action_globalenv.
  Definition extracted_fast_globalenv_binding :=
    GuardSelectedStoreAttrClightCertificate.extracted_fast_globalenv_binding.
  Definition extracted_generic_globalenv_binding :=
    GuardSelectedStoreAttrClightCertificate.extracted_generic_globalenv_binding.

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
        (action_observation : CObservation)
        (observation : MacroObservation) : Prop :=
      macro_action_observation observation = action_observation /\
      observed_input_consumption observation = 2%nat /\
      observed_primary_output_count observation = 0%nat /\
      observed_conditional_output_count observation = 0%nat.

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

    Definition selected_macro (action : COutcome) : Outcome :=
      fun observation =>
        exists action_observation,
          action action_observation /\
          extracted_observable_postlude
            action_observation observation.

    Record State : Type := {
      runtime_guard : bool;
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
      selected_macro
        (execute_body
          (fn_body (ciap_fast_function extracted_checked_clight_pair)) s).

    Definition extracted_selected_generic (s : State) : Outcome :=
      selected_macro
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
      exact (GuardSelectedStoreAttrClightCertificate.extracted_action_execution_agreement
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
End StoreAttrSlotExtracted.

Print Assumptions
  StoreAttrSlotExtracted.extracted_conditional_contextual_refinement.

(** Capability-parameterized intermediate proof bridges. *)
(** capability-bridge-plan-sha256: 72cfd843b0998162d55d4b4d9cf4d41d6d9e74d6933339d407e1a310b5e20584 *)
Definition proof_binding_capability_bridge_plan_sha256 : string :=
  "72cfd843b0998162d55d4b4d9cf4d41d6d9e74d6933339d407e1a310b5e20584".
Definition proof_binding_capability_bridge_sha256s : list string :=
  ["e35e405e9797411ee8a2a3f161f0089e64cba32d5494661d76e6c6be1827a35d"; "0de12682a166f96de43f00e7a8eca2b3f08398a2c005b4e145588a0ee045815b"; "6777d16afcfcc4cc7911cf7cb8007d07e53348de83052e746aea4803f302c79a"; "b65fe873c85bd19071f7a772568437012d1264219c113c79c1ecdf2526387c15"].
(** capability-bridge: guard-sufficiency <- direct; schema=proof-bridge.capability-conjunction.v1; sha256=e35e405e9797411ee8a2a3f161f0089e64cba32d5494661d76e6c6be1827a35d *)
(** capability-bridge: fast-generic-agreement <- cache-stability-or-invalidation,installer-establishes-cache-invariant; schema=proof-bridge.capability-conjunction.v1; sha256=0de12682a166f96de43f00e7a8eca2b3f08398a2c005b4e145588a0ee045815b *)
(** capability-bridge: effect-free-deopt <- direct; schema=proof-bridge.capability-conjunction.v1; sha256=6777d16afcfcc4cc7911cf7cb8007d07e53348de83052e746aea4803f302c79a *)
(** capability-bridge: conditional-dispatch-refinement <- effect-free-deopt,fast-generic-agreement,guard-sufficiency; schema=proof-bridge.conditional-dispatch.v1; sha256=b65fe873c85bd19071f7a772568437012d1264219c113c79c1ecdf2526387c15 *)
Definition extracted_capability_bridge_composition :=
  @CPythonEffectBridges.typed_conditional_contextual_refinement.

(** Goal-directed proof binding.  The hash is computed after erasing opcode, family, uop, helper, and provenance names. *)
(** Automatically synthesized stateful extraction adapter. *)
(** automatic-adapter-schema: effect-ir.semantic-atoms.v1 *)
(** automatic-adapter-sha256: d69c899e5b016576bb35870d9c891f12e067d235814629737c08b8fbe611b6dc *)
(** adapter-effect-ir-sha256: a8c0f601bea709a8ac249aafc6791773b2c80b7226bc25ccb74898fbb71d5146 *)
(** semantic-binding-ir-sha256: 698146e65b1ee7f20cc51a0692c160583dd4605736d07b33dee1d83541ea7ead *)
(** typed-layout-ir-sha256: 61c6ebee5dfbf87497d8e112e4e02636e2d42525ae0d1c8805cbe17253f25e8e *)
(** semantic-contract-id: structural-blueprint.bf54738bbe9d3c3839ad.v1 *)
(** semantic-contract-sha256: bf54738bbe9d3c3839adbecda906cc6d6013be491255d3aa8db49c91f5b9937c *)
(** proof-schema: proof-schema.conditional-dispatch.v1 *)
(** proof-goal-sha256: 38d6bfd7105fdb2ae4644524eb487a17baa533cb600d3cc8c8af52b36b3f063a *)
Definition extracted_goal_directed_composition :=
  CPythonSpecialization.conditional_contextual_refinement.
