(** The specialization installation path was checked against Python/specialize.c:1596 (_Py_Specialize_StoreSubscr). *)
From CRIS.cpython_common Require Import Specialization.
(** Generated from [STORE_SUBSCR_LIST_INT] in CPython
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
  CPythonEffectBridges.ContractEstablishesActionDomain :: CPythonEffectBridges.GuardEntailsActionDomain :: CPythonEffectBridges.GuardEntailsActionDomain :: nil.
Definition proof_binding_required_fast_obligations :
    list (CPythonEffectBridges.LowerObligationKind
      CPythonEffectBridges.FastStage) :=
  CPythonEffectBridges.SelectorOrderAgreement :: nil.
Definition proof_binding_required_deopt_obligations :
    list (CPythonEffectBridges.LowerObligationKind
      CPythonEffectBridges.DeoptStage) :=
  nil.
Module StoreSubscrListIntExtracted.

  Definition proof_binding_source_rule_sha256 : string :=
    "286ff3e4b1c9a83591b4926a3487c92e50b81b6e4738e12eb9dc849bdc9e747b".
  Definition proof_binding_fast_action_kind : string :=
    "uop".
  Definition proof_binding_fast_action_uop : string :=
    "_STORE_SUBSCR_LIST_INT".
  Definition proof_binding_fast_action_helper : string :=
    "".
  Definition proof_binding_fast_action_operation : string :=
    "".
  Definition proof_binding_fast_action_body_sha256 : string :=
    "e913aa963912305ffdbf4a76630e2a4ed39892708a187a97eb6a0ed69cba8f94".
  Definition proof_binding_action_precondition_facts_sha256 : string :=
    "a06031a023fbe3bd3437297e1d4ab1de77f0281556996a8c30de59891c84a722".
  Definition proof_binding_guard_facts_sha256 : string :=
    "10c7bae816aed54d1d726203d13c1509537641d23b8cfda7da5675607d276f8e".
  Definition proof_binding_macro_parts_sha256 : string :=
    "109bb75beb92e257be99aa31bf750a8967a77a5fd8d419e0a9ac13d65c6fb838".
  Definition proof_binding_state_counter_access_facts_sha256 : string :=
    "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945".
  Definition proof_binding_predicate_semantic_ids : list string :=
    ["cpython.predicate.exact-compact-int.v1"; "cpython.predicate.exact-list.v1"; "cpython.predicate.exact-int.v1"; "cpython.predicate.exact-list.v1"; "cpython.predicate.exact-int.v1"].
  Definition proof_binding_predicate_semantic_sha256s : list string :=
    ["860f3e1e647dc49f192dd37fb3e2ac68b57e46a7c89deebd0b2aad0c758bfb3e"; "02db6b0f0c14237fc5715c0c5d1e94b8c913940d7cf0dd1b6b0b75055bd989ca"; "e56b799ac325e5adbb8da65286e6bcda7187966980a72bfb0d63681adf339b81"; "02db6b0f0c14237fc5715c0c5d1e94b8c913940d7cf0dd1b6b0b75055bd989ca"; "e56b799ac325e5adbb8da65286e6bcda7187966980a72bfb0d63681adf339b81"].
  Definition proof_binding_predicate_semantic_contexts : list string :=
    ["guard"; "guard"; "fast-action-assert"; "fast-action-assert"; "installation"].
  Definition proof_binding_predicate_semantics_sha256 : string :=
    "f4d06fde07f06d3287d828b12974a7e51a067c31a74a670caa2d1ca84ca8461e".
  Definition proof_binding_fact_provenance_sha256 : string :=
    "5412622a12a9ce24ccaffb77e4e2e22be69bfca15f703e0ea82b5a684efd0ee9".

  Definition source_version : string :=
    "3.16.0a0".
  Definition source_commit : string := "87b120fdb58afd8f7cb79daa87122334e295b70c".
  Definition source_file : string := "Python/bytecodes.c".
  Definition source_line : nat := 1414.
  Definition opcode_name : string := "STORE_SUBSCR_LIST_INT".
  Definition opcode_number : nat := 209.
  Definition family_name : string := "STORE_SUBSCR".
  Definition deopt_target : string := "STORE_SUBSCR".
  Definition generic_path_semantic_sha256 : string :=
    "d7b97488cc7e30a7f8a28fb563e6f1ce806a4468b43a9f0d5ceec9a77c02314e".
  Definition generic_path_binding_sha256 : string :=
    "58cecf986c50b6e7dbd5f6ffcc4c08bec73fa7d06270462c0f1a1b97e550a57f".
  Definition compcert_evidence_id : string :=
    "8cba4d58e082c0c1b02491abd1fe946616532555c633e6a63f8535655908f3dc".
  Definition selected_source_observation : string :=
    "guard-selected-indexed-cell-store".
  Definition source_observation_kind : string :=
    "guard-selected-indexed-cell-store".
  Definition observation_model_id : string :=
    "cpython-guard-selected-store-subscr-trace-memory-error-stack.v2".
  Definition source_normalization_profile : string :=
    "cpython.store-subscr.guard-selected-exact-list+signed-compact-index+same-indexed-cell+object-identity-refcount-quotient.v1".
  Definition retained_semantic_frontiers : string :=
    "reference ownership and finalizer effects follow the extracted ownership-transition contracts; allocation failure, free-threaded interference, tracing, Tier 2/JIT, signals, and profiling are outside the current profile".
  Definition generated_postlude_semantic_sha256 : string :=
    "89995e0f0105fa2fec0cda5f186d1b6b1476cf60935c4d2bed1db68847e54853".
  Definition generated_postlude_source_witness_sha256 : string :=
    "6baeaa07a1603e7b64a7bc3149a2711a23fd29a4ad32da75ab942f723eae8f7c".
  Definition generated_fast_target_sha256 : string :=
    "1b92d020e54aec0d4c7a7241a4b620e2cc04500dc7d0c2a3ed2552fa894d312c".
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
         fast_error_stack_delta := None;
         fast_guard_deopt_count := 4;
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
End StoreSubscrListIntExtracted.

Print Assumptions
  StoreSubscrListIntExtracted.extracted_conditional_contextual_refinement.

(** Capability-parameterized intermediate proof bridges. *)
(** capability-bridge-plan-sha256: bc03185e345d84a17e19d3701679f71f469d4b83fc14d2be99a2c2471e1a2302 *)
Definition proof_binding_capability_bridge_plan_sha256 : string :=
  "bc03185e345d84a17e19d3701679f71f469d4b83fc14d2be99a2c2471e1a2302".
Definition proof_binding_capability_bridge_sha256s : list string :=
  ["155012a0c8c42ffdb9d994c84761e92ceefcb7aef1c4787396cee162c152378c"; "99ccb23a94e39eb5c6a610294553ce856bd2fcad3e49a4c4196187c02b36ec98"; "6777d16afcfcc4cc7911cf7cb8007d07e53348de83052e746aea4803f302c79a"; "ceec165ca80512f4b741f6479b5b4399bddc8c6c7fd36cbb5976480f61fd76e3"].
(** capability-bridge: guard-sufficiency <- contract-establishes-action-domain,guard-entails-action-domain,guard-entails-action-domain; schema=proof-bridge.capability-conjunction.v1; sha256=155012a0c8c42ffdb9d994c84761e92ceefcb7aef1c4787396cee162c152378c *)
(** capability-bridge: fast-generic-agreement <- selector-order-agreement; schema=proof-bridge.capability-conjunction.v1; sha256=99ccb23a94e39eb5c6a610294553ce856bd2fcad3e49a4c4196187c02b36ec98 *)
(** capability-bridge: effect-free-deopt <- direct; schema=proof-bridge.capability-conjunction.v1; sha256=6777d16afcfcc4cc7911cf7cb8007d07e53348de83052e746aea4803f302c79a *)
(** capability-bridge: conditional-dispatch-refinement <- effect-free-deopt,fast-generic-agreement,guard-sufficiency; schema=proof-bridge.conditional-dispatch.v1; sha256=ceec165ca80512f4b741f6479b5b4399bddc8c6c7fd36cbb5976480f61fd76e3 *)
Definition extracted_capability_bridge_composition :=
  @CPythonEffectBridges.typed_conditional_contextual_refinement.

(** Goal-directed proof binding.  The hash is computed after erasing opcode, family, uop, helper, and provenance names. *)
(** Automatically synthesized stateful extraction adapter. *)
(** automatic-adapter-schema: effect-ir.semantic-atoms.v1 *)
(** automatic-adapter-sha256: dccd5f8913bfec6c9ef980283c5689f5422d75e6fe360741b15e792b5aa3d2dd *)
(** adapter-effect-ir-sha256: c9f30e319d4d0118d5f74baa89b0e551fe9f97764b86fc0401bf5259cec1c502 *)
(** semantic-binding-ir-sha256: 4116eeef8248d86d47871c8d60644f8d9bf7228132d53cf799ac9199f6ec38dd *)
(** typed-layout-ir-sha256: f46765ced767aabd8053875df6d1dccac960e95aefd93dca497e52d24de9f8f4 *)
(** semantic-contract-id: structural-blueprint.ecb4f167753815adb968.v1 *)
(** semantic-contract-sha256: ecb4f167753815adb968463b190510b68fee56feca31ff61d663413797c31ed5 *)
(** proof-schema: proof-schema.conditional-dispatch.v1 *)
(** proof-goal-sha256: 450338a26f5ed94de85c88c9c63f64417546376d19d44f0a9300e2b7ce38d4a4 *)
Definition extracted_goal_directed_composition :=
  CPythonSpecialization.conditional_contextual_refinement.
