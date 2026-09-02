(** The specialization installation path was checked against Python/specialize.c:2431 (_Py_Specialize_BinaryOp). *)
From CRIS.cpython_common Require Import Specialization.
(** Generated from [BINARY_OP_SUBSCR_DICT] in CPython
    3.16.0a0 (87b120fdb58afd8f7cb79daa87122334e295b70c).  the selected C leaf is opaque and both routes select that same leaf;
    only the generated Tier-1 value/NULL-error/stack postlude is compared. *)
From Stdlib Require Import Bool List String ZArith.
From compcert Require Import Integers Clight ClightBigstep Events Memory Values Maps.
From CRIS.cpython_common Require Import Specialization.
From CRISCompCert Require Import CompCertIdenticalActionObservation.
From ClightGenerated Require Import GuardSelectedOpaqueBinaryCallClightCertificate.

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
  CPythonEffectBridges.ExceptionObservationPreservation :: nil.
Definition proof_binding_required_deopt_obligations :
    list (CPythonEffectBridges.LowerObligationKind
      CPythonEffectBridges.DeoptStage) :=
  nil.
Module BinaryOpSubscrDictExtracted.

  Definition proof_binding_source_rule_sha256 : string :=
    "d2f6f204809d6b231cb3717536e34e3b29b59600d59fa08a2b2b3b9e0b28bcdf".
  Definition proof_binding_fast_action_kind : string :=
    "uop".
  Definition proof_binding_fast_action_uop : string :=
    "_BINARY_OP_SUBSCR_DICT".
  Definition proof_binding_fast_action_helper : string :=
    "".
  Definition proof_binding_fast_action_operation : string :=
    "".
  Definition proof_binding_fast_action_body_sha256 : string :=
    "d6664383857498fe07a40ff10334b710b0497d216d1b1928155f860a3efefefd".
  Definition proof_binding_action_precondition_facts_sha256 : string :=
    "ea1ac0d8e42b835a2002881527038a42983b87fd4a442c7a5ef8f48bd9e3fda6".
  Definition proof_binding_guard_facts_sha256 : string :=
    "e8fcfdbb203da5e40f2b7c0cede92d6f6f2ec0810f34f6c2f37122d6f8cbfc25".
  Definition proof_binding_macro_parts_sha256 : string :=
    "6f9ad98ed25f349f01fe55ada7b01e8015310bd288c1f3fd70caac21f0262b83".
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
    "2216f4fc940bc3292b7e3bb875ed76ffabd0a58f661cdb20c09f424d0b82014d".

  Definition source_version : string :=
    "3.16.0a0".
  Definition source_commit : string := "87b120fdb58afd8f7cb79daa87122334e295b70c".
  Definition source_file : string := "Python/bytecodes.c".
  Definition source_line : nat := 1309.
  Definition opcode_name : string := "BINARY_OP_SUBSCR_DICT".
  Definition opcode_number : nat := 135.
  Definition family_name : string := "BINARY_OP".
  Definition deopt_target : string := "BINARY_OP".
  Definition generic_path_semantic_sha256 : string :=
    "236fde33c2800f22321153c1773a0b7f31569ee734901e5725e94c77af86854b".
  Definition generic_path_binding_sha256 : string :=
    "4b5605722e26f874ac3ff2db2fcac2e9c7b5e3c9af211e66111ddcf463744e8a".
  Definition compcert_evidence_id : string :=
    "5c571edfbbca1ebdf234854b5d547a91ab9f59c1a11cb8f4d5da6e0a07b49b2e".
  Definition observation_model_id : string :=
    "cpython-guard-selected-opaque-binary-call-result-null-error-stack.v1".

  Definition selected_opaque_c_leaf : string :=
    "_PyDict_Subscript".

  Definition source_normalization_profile : string :=
    "cpython.mapping-slot.same-opaque-binary-leaf-under-runtime-guard.v1".
  Definition canonical_postlude_profile : string :=
    "cpython.guard-selected-opaque-binary-call.retained-action+two-pops.v1".
  Definition fast_macro_body_sha256 : string :=
    "d6664383857498fe07a40ff10334b710b0497d216d1b1928155f860a3efefefd".
  Definition macro_effect_semantic_sha256 : string :=
    "b40840ea80cc158828f2891aad3bedfced914004c33dd388a958e59a3b963c98".
  Definition macro_effect_source_witness_sha256 : string :=
    "8597a8223313f9a7fc283745d3ba0b2d0155c878c5105f44546a60f153c27ee7".
  Definition generated_postlude_semantic_sha256 : string :=
    "5c76a323c127b72d8d8a01aabcf695cedeed8995791ae24b489f0b90f6e3fd46".
  Definition generated_postlude_source_witness_sha256 : string :=
    "c739133dd48885fa669fa61e6d6da7cb9233112a2f419c7ca30b943bddea447a".
  Definition generated_fast_target_sha256 : string :=
    "4be0dfdfbabf0ff950a3c42e573f60ef59f4fd804ba42b65c2b58ac58b18c936".
  Definition generated_fast_action_sha256 : string :=
    "b1fa303d9b4192c45d767644e3a932580ef8e92f85291051b006a8baaec767fb".
  Definition generated_fast_error_label_sha256 : string :=
    "469b05e9e7ea53005c616c9f3f82bb6d839f511b118881de9489a643ec4d9a99".
  Definition generated_generic_target_sha256 : string :=
    "2ff460ac801236f817ae7384d577eadb7121e4f8a3fe66aabe9b951301e14e93".
  Definition generated_generic_action_sha256 : string :=
    "46a1c21449ed560721a005466f70968d1e54697d9a9b3a49008de466d3caad26".
  Definition generated_generic_error_label_sha256 : string :=
    "469b05e9e7ea53005c616c9f3f82bb6d839f511b118881de9489a643ec4d9a99".

  Definition extracted_checked_clight_pair :
      checked_identical_action_pair :=
    GuardSelectedOpaqueBinaryCallClightCertificate.extracted_checked_identical_action_pair.
  Definition extracted_clight_relational_witness :=
    GuardSelectedOpaqueBinaryCallClightCertificate.extracted_action_execution_agreement.
  Definition extracted_action_globalenv : genv :=
    GuardSelectedOpaqueBinaryCallClightCertificate.extracted_action_globalenv.
  Definition extracted_fast_globalenv_binding :=
    GuardSelectedOpaqueBinaryCallClightCertificate.extracted_fast_globalenv_binding.
  Definition extracted_generic_globalenv_binding :=
    GuardSelectedOpaqueBinaryCallClightCertificate.extracted_generic_globalenv_binding.

  Section RelationalSpecialization.
    Record CObservation : Type := {
      observed_trace : Events.trace;
      observed_temps : temp_env;
      observed_memory : Memory.Mem.mem;
      observed_outcome : ClightBigstep.outcome;
    }.

    Definition COutcome : Type := CObservation -> Prop.
    Definition extracted_generated_postlude_receipt :
        generated_binary_postlude_receipt :=
      {| gbpr_fast_cleanup := GeneratedPostActionConsumesTwo;
         gbpr_generic_cleanup := GeneratedPostActionConsumesTwo;
         gbpr_fast_error := GeneratedInterpreterErrorUnwind;
         gbpr_generic_error := GeneratedInterpreterErrorUnwind;
         gbpr_fast_cleanup_call_count := 2%nat;
         gbpr_generic_cleanup_call_count :=
           2%nat;
         gbpr_fast_result_store_offset :=
           (-2)%Z;
         gbpr_generic_result_store_offset :=
           (-2)%Z;
         gbpr_fast_success_stack_delta :=
           (-1)%Z;
         gbpr_generic_success_stack_delta :=
           (-1)%Z |}.

    Definition extracted_generated_postlude_valid : bool :=
      generated_retained_binary_postlude_valid
        extracted_generated_postlude_receipt.

    Theorem extracted_generated_postlude_valid_checked :
      extracted_generated_postlude_valid = true.
    Proof. vm_compute. reflexivity. Qed.


    Definition MacroObservation : Type := retained_binary_macro_observation.
    Definition Outcome : Type := MacroObservation -> Prop.

    Definition extracted_observable_postlude :
        CObservation -> MacroObservation -> Prop :=
      generated_retained_binary_postlude
        extracted_generated_postlude_receipt observed_outcome.

    Theorem extracted_observable_postlude_stack_shape :
      forall action_observation observation,
        extracted_observable_postlude action_observation observation ->
        match observation with
        | DirectFloatBinarySuccess _ =>
            retained_binary_observed_input_consumption observation = 2%nat /\
            retained_binary_observed_output_count observation = 1%nat
        | DirectFloatBinaryNullError =>
            retained_binary_observed_input_consumption observation = 0%nat /\
            retained_binary_observed_output_count observation = 0%nat
        end.
    Proof.
      intros action_observation observation Hpostlude.
      exact (generated_retained_binary_postlude_stack_shape
        extracted_generated_postlude_receipt CObservation observed_outcome
        action_observation observation Hpostlude).
    Qed.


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
      (** Generic behavior outside the source-checked slot guard is not
          parsed and is intentionally opaque. *)
      opaque_generic_outside_guard : Outcome;
    }.

    Definition extracted_guard (s : State) : bool := runtime_guard s.
    Definition extracted_fast_path_precondition (s : State) : Prop :=
      True.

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
        exact (GuardSelectedOpaqueBinaryCallClightCertificate.extracted_action_execution_agreement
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
End BinaryOpSubscrDictExtracted.

Print Assumptions
  BinaryOpSubscrDictExtracted.extracted_conditional_contextual_refinement.

(** Capability-parameterized intermediate proof bridges. *)
(** capability-bridge-plan-sha256: 22897204638cee7eefeaef14e3b9494dc4a852dfd6fd112101700508814eed0f *)
Definition proof_binding_capability_bridge_plan_sha256 : string :=
  "22897204638cee7eefeaef14e3b9494dc4a852dfd6fd112101700508814eed0f".
Definition proof_binding_capability_bridge_sha256s : list string :=
  ["6aa73f4659567269eb5e21199506fcb823b3f1c19c9c3de9a2919b3c42ec74fc"; "c9bcd91a6ed5905fee746af00ba17875c5c26a3c591fab565d9d04d8fe4cc9ee"; "6777d16afcfcc4cc7911cf7cb8007d07e53348de83052e746aea4803f302c79a"; "28063ed1ea16d8d5552736fcedb243563f339035c5f41cc23b32368d8fdb9cbf"].
(** capability-bridge: guard-sufficiency <- contract-establishes-action-domain; schema=proof-bridge.capability-conjunction.v1; sha256=6aa73f4659567269eb5e21199506fcb823b3f1c19c9c3de9a2919b3c42ec74fc *)
(** capability-bridge: fast-generic-agreement <- exception-observation-preservation; schema=proof-bridge.capability-conjunction.v1; sha256=c9bcd91a6ed5905fee746af00ba17875c5c26a3c591fab565d9d04d8fe4cc9ee *)
(** capability-bridge: effect-free-deopt <- direct; schema=proof-bridge.capability-conjunction.v1; sha256=6777d16afcfcc4cc7911cf7cb8007d07e53348de83052e746aea4803f302c79a *)
(** capability-bridge: conditional-dispatch-refinement <- effect-free-deopt,fast-generic-agreement,guard-sufficiency; schema=proof-bridge.conditional-dispatch.v1; sha256=28063ed1ea16d8d5552736fcedb243563f339035c5f41cc23b32368d8fdb9cbf *)
Definition extracted_capability_bridge_composition :=
  @CPythonEffectBridges.typed_conditional_contextual_refinement.

(** Goal-directed proof binding.  The hash is computed after erasing opcode, family, uop, helper, and provenance names. *)
(** Automatically synthesized atomic extraction adapter. *)
(** automatic-adapter-schema: effect-ir.semantic-atoms.v1 *)
(** automatic-adapter-sha256: 35ada1144ad93a4b0cc9e93fc738928a85f4e772def8ad3f2455cb2f62c6c078 *)
(** adapter-effect-ir-sha256: 52ba68d2fca5c5302de9dd00b642f014f9b8cb424a45ff9b2dcdb20102fd4ee2 *)
(** semantic-binding-ir-sha256: 592cdbe58324381f893813394aafe1d9cb10ae9e142747f355e794ab8bc89d87 *)
(** semantic-contract-id: direct.atomic.b451943e5b32c1bbab19.v1 *)
(** semantic-contract-sha256: b451943e5b32c1bbab1956ac3fd6cc8cbefd79fa70d3e2b834ec907ddcc218b7 *)
(** proof-schema: proof-schema.conditional-dispatch.v1 *)
(** proof-goal-sha256: 8a78d523df663b47cd6988a82f940de934ac150ab0ae2e5bd69bf9728c2d406b *)
Definition extracted_goal_directed_composition :=
  CPythonSpecialization.conditional_contextual_refinement.
