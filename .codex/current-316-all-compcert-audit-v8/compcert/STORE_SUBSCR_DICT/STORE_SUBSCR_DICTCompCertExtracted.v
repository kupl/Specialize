(** The specialization installation path was checked against Python/specialize.c:1619 (_Py_Specialize_StoreSubscr). *)
From CRIS.cpython_common Require Import Specialization.
(** Generated from [STORE_SUBSCR_DICT] in CPython
    3.16.0a0 (87b120fdb58afd8f7cb79daa87122334e295b70c).  Source extraction
    follows only the generic branches selected by the runtime guard.  The
    observation compares the normalized C trace, final non-refcount memory,
    outcome, and generated 3-to-0 stack suffix.  Refcount/finalizer behavior
    remains an explicit frontier. *)
From Stdlib Require Import Bool List String ZArith.
From compcert Require Import Integers Clight ClightBigstep Events Memory Values Maps.
From CRIS.cpython_common Require Import Specialization.
From CRISCompCert Require Import CompCertIdenticalActionObservation.
From ClightGenerated Require Import GuardSelectedStoreSubscrClightCertificate.

Import ListNotations.
Open Scope string_scope.
Open Scope Z_scope.

(** Kernel-visible lower obligations selected from EffectIR. *)
Definition proof_binding_required_guard_obligations :
    list (CPythonEffectBridges.LowerObligationKind
      CPythonEffectBridges.GuardStage) :=
  CPythonEffectBridges.ContractEstablishesActionDomain :: nil.
Definition proof_binding_required_fast_obligations :
    list (CPythonEffectBridges.LowerObligationKind
      CPythonEffectBridges.FastStage) :=
  CPythonEffectBridges.ExceptionObservationPreservation :: CPythonEffectBridges.SelectorOrderAgreement :: nil.
Definition proof_binding_required_deopt_obligations :
    list (CPythonEffectBridges.LowerObligationKind
      CPythonEffectBridges.DeoptStage) :=
  nil.
Module StoreSubscrDictExtracted.

  Definition proof_binding_source_rule_sha256 : string :=
    "b2e81df7f9961f3b1f26e0ce5c79ce8141a93e1376a3fac9251f01b4c4bbd6ec".
  Definition proof_binding_fast_action_kind : string :=
    "uop".
  Definition proof_binding_fast_action_uop : string :=
    "_STORE_SUBSCR_DICT".
  Definition proof_binding_fast_action_helper : string :=
    "".
  Definition proof_binding_fast_action_operation : string :=
    "".
  Definition proof_binding_fast_action_body_sha256 : string :=
    "cf5e74309a7853c783cfe076a7801ca4863a36ad6914dd4d5651b616e6022302".
  Definition proof_binding_action_precondition_facts_sha256 : string :=
    "e95209fb57aa8c61b5088463da16255e378ecc8ad1e5f725aa274788a7cb0e53".
  Definition proof_binding_guard_facts_sha256 : string :=
    "663f97b6d30c581f9cd408ef1f5868e7e805ab9669ebf045182fb4312b13a686".
  Definition proof_binding_macro_parts_sha256 : string :=
    "80b3532e2df561ac5714e2a26437a6b6b8659205dc6d5056a5bc22d3d89a23eb".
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
    "c711ead5fe6631d593de1b318ca8937eedd24a756b76698ef03e5e3d5a7b5d31".

  Definition source_version : string :=
    "3.16.0a0".
  Definition source_commit : string := "87b120fdb58afd8f7cb79daa87122334e295b70c".
  Definition source_file : string := "Python/bytecodes.c".
  Definition source_line : nat := 1448.
  Definition opcode_name : string := "STORE_SUBSCR_DICT".
  Definition opcode_number : nat := 208.
  Definition family_name : string := "STORE_SUBSCR".
  Definition deopt_target : string := "STORE_SUBSCR".
  Definition generic_path_semantic_sha256 : string :=
    "b47326fb66c29d6c32e76722bc161a5172f235bdb4d99b4ed5cf3de29a1a4753".
  Definition generic_path_binding_sha256 : string :=
    "f8dcd4a744c9953a5743e96525c34466b068b30571de282932a4c72f362b839f".
  Definition compcert_evidence_id : string :=
    "eba4cfd3f0188eb424ecbfddeaefea015b2a23cc89d3049266f7053f33e6b39b".
  Definition selected_source_observation : string :=
    "_PyDict_SetItem_Take2".
  Definition source_observation_kind : string :=
    "guard-selected-shared-owned-leaf".
  Definition observation_model_id : string :=
    "cpython-guard-selected-store-subscr-trace-memory-error-stack.v2".
  Definition source_normalization_profile : string :=
    "cpython.store-subscr.guard-selected-dict-slot+object-identity-refcount-quotient+same-owned-input-leaf.v1".
  Definition retained_semantic_frontiers : string :=
    "reference ownership and finalizer effects follow the extracted ownership-transition contracts; allocation failure, free-threaded interference, tracing, Tier 2/JIT, signals, and profiling are outside the current profile".
  Definition generated_postlude_semantic_sha256 : string :=
    "af0c799f8b9d072e4e2f4248f61e9020ca1959257a90ef77ecb7f63c4bfd7a94".
  Definition generated_postlude_source_witness_sha256 : string :=
    "75f2926fc3f120a485b5d87eced93931288df19dc569556cf8296b93c7b99344".
  Definition generated_fast_target_sha256 : string :=
    "b68b3c8444c6423788f9515bfe92487b4f2bad6d18c9bff901df741f43a4cf74".
  Definition generated_generic_target_sha256 : string :=
    "31066277febb18f1eef8c1c5c5259bdfc1556d071774f2b2558cbbb35419d18d".

  Definition extracted_checked_clight_pair :
      checked_identical_action_pair :=
    GuardSelectedStoreSubscrClightCertificate.extracted_checked_identical_action_pair.
  Definition extracted_clight_relational_witness :=
    GuardSelectedStoreSubscrClightCertificate.extracted_action_execution_agreement.
  Definition extracted_action_globalenv : genv :=
    GuardSelectedStoreSubscrClightCertificate.extracted_action_globalenv.
  Definition extracted_fast_globalenv_binding :=
    GuardSelectedStoreSubscrClightCertificate.extracted_fast_globalenv_binding.
  Definition extracted_generic_globalenv_binding :=
    GuardSelectedStoreSubscrClightCertificate.extracted_generic_globalenv_binding.

  Section RelationalSpecialization.
    Record CObservation : Type := {
      observed_trace : Events.trace;
      observed_temps : temp_env;
      observed_memory : Memory.Mem.mem;
      observed_outcome : ClightBigstep.outcome;
    }.

    Definition COutcome : Type := CObservation -> Prop.

    Record GeneratedStoreSubscrPostludeReceipt : Type := {
      fast_logical_inputs : nat;
      fast_logical_outputs : nat;
      fast_success_stack_delta : Z;
      fast_error_stack_delta : option Z;
      fast_guard_deopt_count : nat;
      fast_guard_deopt_before_action : bool;
      generic_logical_inputs : nat;
      generic_logical_outputs : nat;
      generic_success_stack_delta : Z;
      generic_error_stack_delta : option Z;
    }.

    Definition extracted_generated_postlude_receipt :
        GeneratedStoreSubscrPostludeReceipt :=
      {| fast_logical_inputs := 3;
         fast_logical_outputs := 0;
         fast_success_stack_delta := (-3)%Z;
         fast_error_stack_delta := Some ((-3)%Z);
         fast_guard_deopt_count := 2;
         fast_guard_deopt_before_action :=
           true;
         generic_logical_inputs := 3;
         generic_logical_outputs := 0;
         generic_success_stack_delta :=
           (-3)%Z;
         generic_error_stack_delta := Some ((-3)%Z) |}.

    Definition generated_store_subscr_postlude_valid
        (receipt : GeneratedStoreSubscrPostludeReceipt) : bool :=
      Nat.eqb (fast_logical_inputs receipt) 3 &&
      Nat.eqb (fast_logical_outputs receipt) 0 &&
      Z.eqb (fast_success_stack_delta receipt) (-3) &&
      (match fast_error_stack_delta receipt with
       | None => true
       | Some delta => Z.eqb delta (-3)
       end) &&
      Nat.leb 1 (fast_guard_deopt_count receipt) &&
      fast_guard_deopt_before_action receipt &&
      Nat.eqb (generic_logical_inputs receipt) 3 &&
      Nat.eqb (generic_logical_outputs receipt) 0 &&
      Z.eqb (generic_success_stack_delta receipt) (-3) &&
      (match generic_error_stack_delta receipt with
       | None => true
       | Some delta => Z.eqb delta (-3)
       end).

    Theorem extracted_generated_postlude_valid_checked :
      generated_store_subscr_postlude_valid
        extracted_generated_postlude_receipt = true.
    Proof. vm_compute. reflexivity. Qed.

    Record MacroObservation : Type := {
      macro_action_observation : CObservation;
      observed_input_consumption : nat;
      observed_output_count : nat;
    }.
    Definition Outcome : Type := MacroObservation -> Prop.

    Definition extracted_observable_postlude
        (action_observation : CObservation)
        (observation : MacroObservation) : Prop :=
      macro_action_observation observation = action_observation /\
      observed_input_consumption observation = 3%nat /\
      observed_output_count observation = 0%nat.

    Theorem extracted_observable_postlude_stack_shape :
      forall action_observation observation,
        extracted_observable_postlude action_observation observation ->
        observed_input_consumption observation = 3%nat /\
        observed_output_count observation = 0%nat.
    Proof. intros action observation (_ & H); exact H. Qed.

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
          extracted_observable_postlude action_observation observation.

    Record State : Type := {
      runtime_guard : bool;
      initial_env : env;
      initial_temps : temp_env;
      initial_memory : Memory.Mem.mem;
      (** Behavior outside the checked mapping-slot guard is opaque. *)
      opaque_generic_outside_guard : Outcome;
    }.

    Definition extracted_guard (s : State) : bool := runtime_guard s.
    Definition extracted_fast_path_precondition (_s : State) : Prop := True.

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
    Proof. intros s _. exact I. Qed.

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
        exact (GuardSelectedStoreSubscrClightCertificate.extracted_action_execution_agreement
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
End StoreSubscrDictExtracted.

Print Assumptions
  StoreSubscrDictExtracted.extracted_conditional_contextual_refinement.

(** Capability-parameterized intermediate proof bridges. *)
(** capability-bridge-plan-sha256: 18da37d2b13a19ab541aea84d7cdd475fc4e2fe7f44781d3d311693424a27754 *)
Definition proof_binding_capability_bridge_plan_sha256 : string :=
  "18da37d2b13a19ab541aea84d7cdd475fc4e2fe7f44781d3d311693424a27754".
Definition proof_binding_capability_bridge_sha256s : list string :=
  ["6970edd220d9fd04729e12ceb2232b30dd9de002c5899de8291cc8dce52f2073"; "1a23977caee7fb39202356e9752b2610c5f62f7e57d1676c9faa9d504d8cf7f1"; "6777d16afcfcc4cc7911cf7cb8007d07e53348de83052e746aea4803f302c79a"; "78e768ea50027601618e75262b8d210aecfd1eec72fb7d9df160d2955dedbe19"].
(** capability-bridge: guard-sufficiency <- contract-establishes-action-domain; schema=proof-bridge.capability-conjunction.v1; sha256=6970edd220d9fd04729e12ceb2232b30dd9de002c5899de8291cc8dce52f2073 *)
(** capability-bridge: fast-generic-agreement <- exception-observation-preservation,selector-order-agreement; schema=proof-bridge.capability-conjunction.v1; sha256=1a23977caee7fb39202356e9752b2610c5f62f7e57d1676c9faa9d504d8cf7f1 *)
(** capability-bridge: effect-free-deopt <- direct; schema=proof-bridge.capability-conjunction.v1; sha256=6777d16afcfcc4cc7911cf7cb8007d07e53348de83052e746aea4803f302c79a *)
(** capability-bridge: conditional-dispatch-refinement <- effect-free-deopt,fast-generic-agreement,guard-sufficiency; schema=proof-bridge.conditional-dispatch.v1; sha256=78e768ea50027601618e75262b8d210aecfd1eec72fb7d9df160d2955dedbe19 *)
Definition extracted_capability_bridge_composition :=
  @CPythonEffectBridges.typed_conditional_contextual_refinement.

(** Goal-directed proof binding.  The hash is computed after erasing opcode, family, uop, helper, and provenance names. *)
(** Automatically synthesized stateful extraction adapter. *)
(** automatic-adapter-schema: effect-ir.semantic-atoms.v1 *)
(** automatic-adapter-sha256: 53a3baab79d8a17e4f525882a0e28f4ffec03faa1be4c5b6e3fcf8bf86c096f9 *)
(** adapter-effect-ir-sha256: 6d2b47b1ac0f348194c7580c6679086257528d5c3fe0b4ee6e00a77c58c6500d *)
(** semantic-binding-ir-sha256: 8f3b86251c6f3926bb85d218699ab19f479b22bec4572e92bd934e44c92c8dbc *)
(** typed-layout-ir-sha256: 32701957fb8d64d974666bae5a8c7c48fad9a63e2b80c31b24060f4a478cb954 *)
(** semantic-contract-id: structural-blueprint.88db31453d5143a4eacf.v1 *)
(** semantic-contract-sha256: 88db31453d5143a4eacf8819209744078ebde0243e1ce8d9ec024c6e6c6113ad *)
(** proof-schema: proof-schema.conditional-dispatch.v1 *)
(** proof-goal-sha256: aa4c1669abaadbf5e66a5d510c9b172b0737025efb49682f81391eb88fd62d7b *)
Definition extracted_goal_directed_composition :=
  CPythonSpecialization.conditional_contextual_refinement.
