(** The specialization installation path was checked against Python/specialize.c:690 (specialize_dict_access_hint). *)
From CRIS.cpython_common Require Import Specialization.
(** Generated from [LOAD_ATTR_WITH_HINT] in CPython
    3.16.0a0 (87b120fdb58afd8f7cb79daa87122334e295b70c).  The generic C
    extraction follows only the ordinary attribute branch reachable under
    the installer/runtime guard.  CompCert compares result identity,
    new-reference event, trace, final memory, return outcome, and the common
    one-input/one-result plus conditional-null-marker macro suffix. *)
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
  CPythonEffectBridges.ContractEstablishesActionDomain :: CPythonEffectBridges.GuardEntailsActionDomain :: nil.
Definition proof_binding_required_fast_obligations :
    list (CPythonEffectBridges.LowerObligationKind
      CPythonEffectBridges.FastStage) :=
  CPythonEffectBridges.CacheStabilityOrInvalidation :: CPythonEffectBridges.InstallerEstablishesCacheInvariant :: nil.
Definition proof_binding_required_deopt_obligations :
    list (CPythonEffectBridges.LowerObligationKind
      CPythonEffectBridges.DeoptStage) :=
  nil.
Module LoadAttrWithHintExtracted.

  Definition proof_binding_source_rule_sha256 : string :=
    "5906085997faa7ae1028927b2e6874e94a69589493252d92c07ff36ff8ec60ac".
  Definition proof_binding_fast_action_kind : string :=
    "uop".
  Definition proof_binding_fast_action_uop : string :=
    "_LOAD_ATTR_WITH_HINT".
  Definition proof_binding_fast_action_helper : string :=
    "".
  Definition proof_binding_fast_action_operation : string :=
    "".
  Definition proof_binding_fast_action_body_sha256 : string :=
    "24cb15b6584bda362e61c81bd739a2b4aba21175d75ea8ca5e581e51c9f9a607".
  Definition proof_binding_action_precondition_facts_sha256 : string :=
    "3b0e96aef89c67960b80eac657627d93f901037b1b7b22764fb8b97c58ef8039".
  Definition proof_binding_guard_facts_sha256 : string :=
    "b7f01aefd1afa05d07a0238dfe05f22c8103ac79452785323c3e294bbf1a67be".
  Definition proof_binding_macro_parts_sha256 : string :=
    "42b473ecbfc5880f4ddd888559ab63d8feff973a39d9e46734cb13eb9ea71d05".
  Definition proof_binding_state_counter_access_facts_sha256 : string :=
    "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945".
  Definition proof_binding_predicate_semantic_ids : list string :=
    ["cpython.predicate.exact-dict.v1"].
  Definition proof_binding_predicate_semantic_sha256s : list string :=
    ["957ed8ccbdd3957c0d20140a5aab9245fdc8465c2f23cadb4c617a9a032faf03"].
  Definition proof_binding_predicate_semantic_contexts : list string :=
    ["fast-action-assert"].
  Definition proof_binding_predicate_semantics_sha256 : string :=
    "fb6da923b3487a35634925460ab0739d8d99db6f502bf416a379f9d8d3e6903f".
  Definition proof_binding_fact_provenance_sha256 : string :=
    "c4523296ebd18e75aa29a5f08e7f2a1c6379dd25d369760bfce3696ecbf10b6b".

  Definition source_version : string :=
    "3.16.0a0".
  Definition source_commit : string := "87b120fdb58afd8f7cb79daa87122334e295b70c".
  Definition source_file : string := "Python/bytecodes.c".
  Definition source_line : nat := 2996.
  Definition opcode_name : string := "LOAD_ATTR_WITH_HINT".
  Definition opcode_number : nat := 195.
  Definition family_name : string := "LOAD_ATTR".
  Definition deopt_target : string := "LOAD_ATTR".
  Definition generic_path_semantic_sha256 : string :=
    "b0500db08907defe63182ef11ec1177b34f740d322e784f489fe7ee648c2df00".
  Definition generic_path_binding_sha256 : string :=
    "fc37711f07d89ad412cefdda988d07df838f1148e4651ec7453d270319513ae8".
  Definition compcert_evidence_id : string :=
    "e675df8f9f2ddcb5740476928cb96eff12680109f75711e656fa4a1f43097966".
  Definition selected_source_profile : string :=
    "materialized-dict-value".
  Definition source_normalization_profile : string :=
    "cpython.load-attr.guard-selected-selected-cell+nonnull+new-reference-event+conditional-null-tail.v1".
  Definition observation_model_id : string :=
    "cpython-guard-selected-load-attr-result-newref-conditional-stack.v1".
  Definition retained_descriptor_frontier : string :=
    "descriptor-classification+type-version-invalidation".
  Definition retained_layout_frontier : string :=
    "managed-dict-routing+hint-revalidation".
  Definition macro_effect_semantic_sha256 : string :=
    "093cba0b36a2a3951a05fd0e00d45f44cd344b4888db5e3dc4a8b3e6cb8e79ae".
  Definition macro_effect_source_witness_sha256 : string :=
    "34247b403cbbfed11fb24ebfd7de3f5b45814c4bf1b3dd5663ea6851013eaf78".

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
      observed_input_consumption observation = 1%nat /\
      observed_primary_output_count observation = 1%nat /\
      observed_conditional_output_count observation =
        if conditional_tail then 1%nat else 0%nat.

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
      descriptor_frontier : Prop;
      layout_frontier : Prop;
      installed_frontiers :
        runtime_guard = true -> descriptor_frontier /\ layout_frontier;
      (** Generic behavior outside the checked guard stays opaque. *)
      opaque_generic_outside_guard : Outcome;
    }.

    Definition extracted_guard (s : State) : bool := runtime_guard s.
    Definition extracted_fast_path_precondition (s : State) : Prop :=
      descriptor_frontier s /\ layout_frontier s.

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
End LoadAttrWithHintExtracted.

Print Assumptions
  LoadAttrWithHintExtracted.extracted_conditional_contextual_refinement.

(** Capability-parameterized intermediate proof bridges. *)
(** capability-bridge-plan-sha256: 1792418672e376467d5c0b17a3b2866f093beb1e96e55870d88f5dd19898a18b *)
Definition proof_binding_capability_bridge_plan_sha256 : string :=
  "1792418672e376467d5c0b17a3b2866f093beb1e96e55870d88f5dd19898a18b".
Definition proof_binding_capability_bridge_sha256s : list string :=
  ["022faca3086e2b715b93299c9814fd85365ce844ea37fd73114517ba3bed1f51"; "0a7e6e38bbe5747c93ff31b59d47e4ba49c0518090a4e655d2a7ff5899385670"; "6777d16afcfcc4cc7911cf7cb8007d07e53348de83052e746aea4803f302c79a"; "87a9e1eef46218610aa433637af7d2efa310e9c0504d0032dc635cb698c24dfc"].
(** capability-bridge: guard-sufficiency <- contract-establishes-action-domain,guard-entails-action-domain; schema=proof-bridge.capability-conjunction.v1; sha256=022faca3086e2b715b93299c9814fd85365ce844ea37fd73114517ba3bed1f51 *)
(** capability-bridge: fast-generic-agreement <- cache-stability-or-invalidation,installer-establishes-cache-invariant; schema=proof-bridge.capability-conjunction.v1; sha256=0a7e6e38bbe5747c93ff31b59d47e4ba49c0518090a4e655d2a7ff5899385670 *)
(** capability-bridge: effect-free-deopt <- direct; schema=proof-bridge.capability-conjunction.v1; sha256=6777d16afcfcc4cc7911cf7cb8007d07e53348de83052e746aea4803f302c79a *)
(** capability-bridge: conditional-dispatch-refinement <- effect-free-deopt,fast-generic-agreement,guard-sufficiency; schema=proof-bridge.conditional-dispatch.v1; sha256=87a9e1eef46218610aa433637af7d2efa310e9c0504d0032dc635cb698c24dfc *)
Definition extracted_capability_bridge_composition :=
  @CPythonEffectBridges.typed_conditional_contextual_refinement.

(** Goal-directed proof binding.  The hash is computed after erasing opcode, family, uop, helper, and provenance names. *)
(** Automatically synthesized stateful extraction adapter. *)
(** automatic-adapter-schema: effect-ir.semantic-atoms.v1 *)
(** automatic-adapter-sha256: 0288c7e5d8bb98286f832abcc8e17dbdb0c3a669c8ae27b10b242f1ea150ce93 *)
(** adapter-effect-ir-sha256: 7075ecd53fa302b77fb56ad57d3c447eafd6a73875c0b1f5f644b91f06ff0c20 *)
(** semantic-binding-ir-sha256: 1af59f19be338861973136ab8d34f5d0d96e0daab7716585e2a9d979c7811968 *)
(** typed-layout-ir-sha256: 3cafb623fe0656d04e30ef882101a10cf0dcb165f4678fb11d48a256bd505e4e *)
(** semantic-contract-id: structural-blueprint.d9357adde38c8119fc74.v1 *)
(** semantic-contract-sha256: d9357adde38c8119fc7430901e4fb7b958442a9a6c56ec9df9a86af15347fcae *)
(** proof-schema: proof-schema.conditional-dispatch.v1 *)
(** proof-goal-sha256: 6f8e92e067dec31a72a1e0f3c0a9a8290133aca09c2af094d094816374232d18 *)
Definition extracted_goal_directed_composition :=
  CPythonSpecialization.conditional_contextual_refinement.
