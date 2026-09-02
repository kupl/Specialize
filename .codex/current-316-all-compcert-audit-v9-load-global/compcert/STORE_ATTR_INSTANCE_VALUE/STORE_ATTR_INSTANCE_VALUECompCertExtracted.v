(** The specialization installation path was checked against Python/specialize.c:658 (specialize_dict_access_inline). *)
From CRIS.cpython_common Require Import Specialization.
(** Generated from [STORE_ATTR_INSTANCE_VALUE] in CPython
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
  CPythonEffectBridges.ContractEstablishesActionDomain :: nil.
Definition proof_binding_required_fast_obligations :
    list (CPythonEffectBridges.LowerObligationKind
      CPythonEffectBridges.FastStage) :=
  CPythonEffectBridges.CacheStabilityOrInvalidation :: CPythonEffectBridges.InstallerEstablishesCacheInvariant :: nil.
Definition proof_binding_required_deopt_obligations :
    list (CPythonEffectBridges.LowerObligationKind
      CPythonEffectBridges.DeoptStage) :=
  nil.
Module StoreAttrInstanceValueExtracted.

  Definition proof_binding_source_rule_sha256 : string :=
    "30f27fb16e47cb61c462657627f1f65b0efb78268f568f3d38ea5defff5a4fe3".
  Definition proof_binding_fast_action_kind : string :=
    "uop".
  Definition proof_binding_fast_action_uop : string :=
    "_STORE_ATTR_INSTANCE_VALUE".
  Definition proof_binding_fast_action_helper : string :=
    "".
  Definition proof_binding_fast_action_operation : string :=
    "".
  Definition proof_binding_fast_action_body_sha256 : string :=
    "d9dc4061dd450bff14b265cea824bd27f01fd230f17a235fd55d185d7bae2133".
  Definition proof_binding_action_precondition_facts_sha256 : string :=
    "19631b632deef093e708ef87f9a96c88e56525f53c317fc93bccd45b76a17e12".
  Definition proof_binding_guard_facts_sha256 : string :=
    "70cef31d0ab30a47d5c45c5fe5db44924201540d290979f297e5c8bc734f7841".
  Definition proof_binding_macro_parts_sha256 : string :=
    "6eb33aaaae15e2d6d453c18445858a5cb5b3d1fdb5720cd57863617bf99080ee".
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
    "9bfb7a7239dddcea493c4cf9f6929a81f6af0212d67960ff38b05bb8ee85dad8".

  Definition source_version : string :=
    "3.16.0a0".
  Definition source_commit : string := "87b120fdb58afd8f7cb79daa87122334e295b70c".
  Definition source_file : string := "Python/bytecodes.c".
  Definition source_line : nat := 3148.
  Definition opcode_name : string := "STORE_ATTR_INSTANCE_VALUE".
  Definition opcode_number : nat := 205.
  Definition family_name : string := "STORE_ATTR".
  Definition deopt_target : string := "STORE_ATTR".
  Definition generic_path_semantic_sha256 : string :=
    "a543626df8f8c86aa0e224e5c0ee598456fdc658d687e7a7d00161b1b79ac45c".
  Definition generic_path_binding_sha256 : string :=
    "8ba248c1d835c35fe0b86219330c2d8276179c6d63b824b46b2d531f11319393".
  Definition compcert_evidence_id : string :=
    "1ad2280d8117496896a5b3fe5a383f99a60856f9c4216e6ff4cef3bcabaa3917".
  Definition selected_source_profile : string :=
    "managed-inline-cell-replacement".
  Definition source_normalization_profile : string :=
    "cpython.store-attr.guard-selected-cell+event+stack.v1".
  Definition observation_model_id : string :=
    "cpython-guard-selected-store-attr-cell-event-stack.v1".
  Definition guard_scope : string :=
    "selected-valid-unmaterialized-inline-value-route-only".
  Definition mutation_normalization : string :=
    "same-selected-inline-cell+same-new-object".
  Definition event_observation : string :=
    "same-old-null-conditional-insertion-order-event".
  Definition stack_observation : string :=
    "two-input-zero-output-success".
  Definition retained_context_frontiers : list string :=
    ["descriptor-store-classification+type-version-invalidation"; "managed-inline-layout+insertion-order"; "reference-counting+free-threaded-lock-effects"].
  Definition macro_effect_semantic_sha256 : string :=
    "cc2d1beb5df66fbd804a514f002267e54d8db04f8107ba63338cc136efa33c3a".
  Definition macro_effect_source_witness_sha256 : string :=
    "7ae420bad7a66ec08e96286c0382f8673b4c9471738664d1c003868c4eff1031".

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
End StoreAttrInstanceValueExtracted.

Print Assumptions
  StoreAttrInstanceValueExtracted.extracted_conditional_contextual_refinement.

(** Capability-parameterized intermediate proof bridges. *)
(** capability-bridge-plan-sha256: 3d5aca7766c950c365edb6c329c7d3200b702c8359a07357a19c66531d7482aa *)
Definition proof_binding_capability_bridge_plan_sha256 : string :=
  "3d5aca7766c950c365edb6c329c7d3200b702c8359a07357a19c66531d7482aa".
Definition proof_binding_capability_bridge_sha256s : list string :=
  ["0976e3fbf7419c71871507765e9b27397ec423f47da740f5268a039167710d9f"; "0de12682a166f96de43f00e7a8eca2b3f08398a2c005b4e145588a0ee045815b"; "6777d16afcfcc4cc7911cf7cb8007d07e53348de83052e746aea4803f302c79a"; "b65fe873c85bd19071f7a772568437012d1264219c113c79c1ecdf2526387c15"].
(** capability-bridge: guard-sufficiency <- contract-establishes-action-domain; schema=proof-bridge.capability-conjunction.v1; sha256=0976e3fbf7419c71871507765e9b27397ec423f47da740f5268a039167710d9f *)
(** capability-bridge: fast-generic-agreement <- cache-stability-or-invalidation,installer-establishes-cache-invariant; schema=proof-bridge.capability-conjunction.v1; sha256=0de12682a166f96de43f00e7a8eca2b3f08398a2c005b4e145588a0ee045815b *)
(** capability-bridge: effect-free-deopt <- direct; schema=proof-bridge.capability-conjunction.v1; sha256=6777d16afcfcc4cc7911cf7cb8007d07e53348de83052e746aea4803f302c79a *)
(** capability-bridge: conditional-dispatch-refinement <- effect-free-deopt,fast-generic-agreement,guard-sufficiency; schema=proof-bridge.conditional-dispatch.v1; sha256=b65fe873c85bd19071f7a772568437012d1264219c113c79c1ecdf2526387c15 *)
Definition extracted_capability_bridge_composition :=
  @CPythonEffectBridges.typed_conditional_contextual_refinement.

(** Goal-directed proof binding.  The hash is computed after erasing opcode, family, uop, helper, and provenance names. *)
(** Automatically synthesized stateful extraction adapter. *)
(** automatic-adapter-schema: effect-ir.semantic-atoms.v1 *)
(** automatic-adapter-sha256: f6c87a5b2809acfafc653b811299776c1dd7a470f298c4283bd284a23692c651 *)
(** adapter-effect-ir-sha256: cab396648d04bbbf7979007e7ad81833425b28fb5879a1b591e3f85e3f09e8e3 *)
(** semantic-binding-ir-sha256: 090592988539c957cf7beea0f7f80759954241613a8e3ea2c48a86c1663c917e *)
(** typed-layout-ir-sha256: f66649f0507de547da57dce5efcefbe0e19cd0f5addf70fa00f3adad8b6a2ed9 *)
(** semantic-contract-id: structural-blueprint.41df396788d0d006a980.v1 *)
(** semantic-contract-sha256: 41df396788d0d006a980df5a45b6f1f250cfedf39eb7884ae9e17eeafd78e6d4 *)
(** proof-schema: proof-schema.conditional-dispatch.v1 *)
(** proof-goal-sha256: 477ad1910317bf4004e5f3d574f3deac5cc7767114260897e3fe4c033730062a *)
Definition extracted_goal_directed_composition :=
  CPythonSpecialization.conditional_contextual_refinement.
