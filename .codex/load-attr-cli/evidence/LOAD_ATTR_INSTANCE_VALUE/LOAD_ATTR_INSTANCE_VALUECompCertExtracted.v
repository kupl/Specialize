(** The specialization installation path was checked against Python/specialize.c:658 (specialize_dict_access_inline). *)
From CRIS.cpython_common Require Import Specialization.
(** Generated from [LOAD_ATTR_INSTANCE_VALUE] in CPython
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
  nil.
Definition proof_binding_required_fast_obligations :
    list (CPythonEffectBridges.LowerObligationKind
      CPythonEffectBridges.FastStage) :=
  CPythonEffectBridges.CacheStabilityOrInvalidation :: CPythonEffectBridges.InstallerEstablishesCacheInvariant :: nil.
Definition proof_binding_required_deopt_obligations :
    list (CPythonEffectBridges.LowerObligationKind
      CPythonEffectBridges.DeoptStage) :=
  nil.
Module LoadAttrInstanceValueExtracted.

  Definition proof_binding_source_rule_sha256 : string :=
    "a4175663bf4180b90b8177e6c3da46b03d3943cd74f8b4a6f0d3c081c37648a5".
  Definition proof_binding_fast_action_kind : string :=
    "uop".
  Definition proof_binding_fast_action_uop : string :=
    "_LOAD_ATTR_INSTANCE_VALUE".
  Definition proof_binding_fast_action_helper : string :=
    "".
  Definition proof_binding_fast_action_operation : string :=
    "".
  Definition proof_binding_fast_action_body_sha256 : string :=
    "aa568f5340eea6b427c5857da2b0d395b246a67d41d8aeb7f34b5f5ecf5dd862".
  Definition proof_binding_action_precondition_facts_sha256 : string :=
    "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945".
  Definition proof_binding_guard_facts_sha256 : string :=
    "f4827f32b0568c24d656f18c4135373df444ebad2ae7d61acd678155b1214ee5".
  Definition proof_binding_macro_parts_sha256 : string :=
    "266d3cb31a4fc52a4c0799fda811c2797070a8e1ee01548d0e47aee3526a434e".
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
    "c42ed22deb90c6373ebc22ac2ff676335f9c1aeec3d6199d36d359650fb86df6".

  Definition source_version : string :=
    "3.16.0a0".
  Definition source_commit : string := "87b120fdb58afd8f7cb79daa87122334e295b70c".
  Definition source_file : string := "Python/bytecodes.c".
  Definition source_line : nat := 2914.
  Definition opcode_name : string := "LOAD_ATTR_INSTANCE_VALUE".
  Definition opcode_number : nat := 186.
  Definition family_name : string := "LOAD_ATTR".
  Definition deopt_target : string := "LOAD_ATTR".
  Definition generic_path_semantic_sha256 : string :=
    "1391e901afd9f4735b60852b93e0a0fd687038572f842f3baedb0ceb6006bc2a".
  Definition generic_path_binding_sha256 : string :=
    "533e885dbc8bb49a3e8769e28614e08eb04af28a9452b6a05ceef6df20416bf2".
  Definition compcert_evidence_id : string :=
    "b9a01c1948ad83e5021923de2ef796151a8543d8941c1906e494cabffeac184a".
  Definition selected_source_profile : string :=
    "inline-instance-value".
  Definition source_normalization_profile : string :=
    "cpython.load-attr.guard-selected-selected-cell+nonnull+new-reference-event+conditional-null-tail.v1".
  Definition observation_model_id : string :=
    "cpython-guard-selected-load-attr-result-newref-conditional-stack.v1".
  Definition retained_descriptor_frontier : string :=
    "descriptor-classification+type-version-invalidation".
  Definition retained_layout_frontier : string :=
    "inline-values-routing+offset+shared-keys-stability".
  Definition macro_effect_semantic_sha256 : string :=
    "093cba0b36a2a3951a05fd0e00d45f44cd344b4888db5e3dc4a8b3e6cb8e79ae".
  Definition macro_effect_source_witness_sha256 : string :=
    "a43b352071806aa6a005890863b5f934bf946b344ff6688bf39eb0e8c0058aa9".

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
End LoadAttrInstanceValueExtracted.

Print Assumptions
  LoadAttrInstanceValueExtracted.extracted_conditional_contextual_refinement.

(** Capability-parameterized intermediate proof bridges. *)
(** capability-bridge-plan-sha256: c903f98969c4e467b8bee195a17b9a199bcff948600166167161efa753ca1a72 *)
Definition proof_binding_capability_bridge_plan_sha256 : string :=
  "c903f98969c4e467b8bee195a17b9a199bcff948600166167161efa753ca1a72".
Definition proof_binding_capability_bridge_sha256s : list string :=
  ["e35e405e9797411ee8a2a3f161f0089e64cba32d5494661d76e6c6be1827a35d"; "0a7e6e38bbe5747c93ff31b59d47e4ba49c0518090a4e655d2a7ff5899385670"; "6777d16afcfcc4cc7911cf7cb8007d07e53348de83052e746aea4803f302c79a"; "87a9e1eef46218610aa433637af7d2efa310e9c0504d0032dc635cb698c24dfc"].
(** capability-bridge: guard-sufficiency <- direct; schema=proof-bridge.capability-conjunction.v1; sha256=e35e405e9797411ee8a2a3f161f0089e64cba32d5494661d76e6c6be1827a35d *)
(** capability-bridge: fast-generic-agreement <- cache-stability-or-invalidation,installer-establishes-cache-invariant; schema=proof-bridge.capability-conjunction.v1; sha256=0a7e6e38bbe5747c93ff31b59d47e4ba49c0518090a4e655d2a7ff5899385670 *)
(** capability-bridge: effect-free-deopt <- direct; schema=proof-bridge.capability-conjunction.v1; sha256=6777d16afcfcc4cc7911cf7cb8007d07e53348de83052e746aea4803f302c79a *)
(** capability-bridge: conditional-dispatch-refinement <- effect-free-deopt,fast-generic-agreement,guard-sufficiency; schema=proof-bridge.conditional-dispatch.v1; sha256=87a9e1eef46218610aa433637af7d2efa310e9c0504d0032dc635cb698c24dfc *)
Definition extracted_capability_bridge_composition :=
  @CPythonEffectBridges.typed_conditional_contextual_refinement.

(** Goal-directed proof binding.  The hash is computed after erasing opcode, family, uop, helper, and provenance names. *)
(** Automatically synthesized stateful extraction adapter. *)
(** automatic-adapter-schema: effect-ir.semantic-atoms.v1 *)
(** automatic-adapter-sha256: 82e9fc1ba147d25e9e8d9ebc3ae80780265d2b24fec45cdfd5b6bc72079cf52b *)
(** adapter-effect-ir-sha256: 4c0d38db79c7405c397883ebc22f2c2e62e26de42b575f4fd5d74f0172bd4f67 *)
(** semantic-binding-ir-sha256: 14226a2357e51551450a0e5e2ac0167d6f3610ccf2f764bf09027f2b44f50a50 *)
(** typed-layout-ir-sha256: 98ee39a3241aa2c0d1ad5f74a0b43396b695f1e33635a43a47efa658b8df046f *)
(** semantic-contract-id: structural-blueprint.742c8eefadc12e5b7362.v1 *)
(** semantic-contract-sha256: 742c8eefadc12e5b7362e7b97a39a808a0ba78bb3b91de42f697a4e521f81490 *)
(** proof-schema: proof-schema.conditional-dispatch.v1 *)
(** proof-goal-sha256: 9a07274c6ed57025f7fa3c38820430a74fa9891f9e86f54e5e66b4cadd0fefea *)
Definition extracted_goal_directed_composition :=
  CPythonSpecialization.conditional_contextual_refinement.
