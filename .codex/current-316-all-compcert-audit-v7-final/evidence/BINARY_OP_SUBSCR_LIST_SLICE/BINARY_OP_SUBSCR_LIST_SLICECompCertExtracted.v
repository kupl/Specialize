(** The specialization installation path was checked against Python/specialize.c:2435 (_Py_Specialize_BinaryOp). *)
From CRIS.cpython_common Require Import Specialization.
(** Generated from [BINARY_OP_SUBSCR_LIST_SLICE] in CPython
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
  CPythonEffectBridges.GuardEntailsActionDomain :: CPythonEffectBridges.GuardEntailsActionDomain :: nil.
Definition proof_binding_required_fast_obligations :
    list (CPythonEffectBridges.LowerObligationKind
      CPythonEffectBridges.FastStage) :=
  CPythonEffectBridges.ExceptionObservationPreservation :: nil.
Definition proof_binding_required_deopt_obligations :
    list (CPythonEffectBridges.LowerObligationKind
      CPythonEffectBridges.DeoptStage) :=
  nil.
Module BinaryOpSubscrListSliceExtracted.

  Definition proof_binding_source_rule_sha256 : string :=
    "ea0ae1e744f575779b51b12a7dc7576cc77637b63ed7678c09573d565b1dd279".
  Definition proof_binding_fast_action_kind : string :=
    "uop".
  Definition proof_binding_fast_action_uop : string :=
    "_BINARY_OP_SUBSCR_LIST_SLICE".
  Definition proof_binding_fast_action_helper : string :=
    "".
  Definition proof_binding_fast_action_operation : string :=
    "".
  Definition proof_binding_fast_action_body_sha256 : string :=
    "2ce5910c61d7c69b85c766a26748c210a18532acdbe07ad65e679e876de8f44b".
  Definition proof_binding_action_precondition_facts_sha256 : string :=
    "9390621e5288ddb832a864a93fec55449a7d527faea4a7b015732980ec23582e".
  Definition proof_binding_guard_facts_sha256 : string :=
    "3dbc2bee2d78f3634870acff7557c7f85ff0c230b680527dd004fc3e8995bc2f".
  Definition proof_binding_macro_parts_sha256 : string :=
    "3cb4e480a79b4ad59bc03517aa9083372a48e419487f983eaa92e30942d5a122".
  Definition proof_binding_state_counter_access_facts_sha256 : string :=
    "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945".
  Definition proof_binding_predicate_semantic_ids : list string :=
    ["cpython.predicate.slice.v1"; "cpython.predicate.exact-list.v1"; "cpython.predicate.slice.v1"; "cpython.predicate.exact-list.v1"; "cpython.predicate.exact-list.v1"; "cpython.predicate.slice.v1"].
  Definition proof_binding_predicate_semantic_sha256s : list string :=
    ["19304f9d4b5f6331ef8c411f1f67ff3e13bf7b5b94e8a7911d72d8868e53177a"; "02db6b0f0c14237fc5715c0c5d1e94b8c913940d7cf0dd1b6b0b75055bd989ca"; "19304f9d4b5f6331ef8c411f1f67ff3e13bf7b5b94e8a7911d72d8868e53177a"; "02db6b0f0c14237fc5715c0c5d1e94b8c913940d7cf0dd1b6b0b75055bd989ca"; "02db6b0f0c14237fc5715c0c5d1e94b8c913940d7cf0dd1b6b0b75055bd989ca"; "19304f9d4b5f6331ef8c411f1f67ff3e13bf7b5b94e8a7911d72d8868e53177a"].
  Definition proof_binding_predicate_semantic_contexts : list string :=
    ["guard"; "guard"; "fast-action-assert"; "fast-action-assert"; "installation"; "installation"].
  Definition proof_binding_predicate_semantics_sha256 : string :=
    "5ecbde5e3ba53d4009916f36d307846233ed6c1a7411d276da05deffbcce831f".
  Definition proof_binding_fact_provenance_sha256 : string :=
    "841aecb0e6b8442f3997ecc4f152ec3218d61e4e2d2a3b80848e2cfafa9cc2ba".

  Definition source_version : string :=
    "3.16.0a0".
  Definition source_commit : string := "87b120fdb58afd8f7cb79daa87122334e295b70c".
  Definition source_file : string := "Python/bytecodes.c".
  Definition source_line : nat := 1166.
  Definition opcode_name : string := "BINARY_OP_SUBSCR_LIST_SLICE".
  Definition opcode_number : nat := 138.
  Definition family_name : string := "BINARY_OP".
  Definition deopt_target : string := "BINARY_OP".
  Definition generic_path_semantic_sha256 : string :=
    "36aee3eaba5385a76b88dec034c3e67e4ea08cccac38761353da40401eba73c9".
  Definition generic_path_binding_sha256 : string :=
    "dd3eced6ded94f3b1d1da7fc4fa66c21940ef6421ecbe3a689290fa0fa7a9d45".
  Definition compcert_evidence_id : string :=
    "eb69758bdd01b83075eb64970746c409d6adfd3bc64dfc8ab8494f9b16ed0624".
  Definition observation_model_id : string :=
    "cpython-guard-selected-opaque-binary-call-result-null-error-stack.v1".

  Definition selected_opaque_c_leaf : string :=
    "list_slice_subscript".

  Definition source_normalization_profile : string :=
    "cpython.mapping-slot.slice-branch.same-opaque-binary-leaf-under-exact-container-guard.v1".
  Definition canonical_postlude_profile : string :=
    "cpython.guard-selected-opaque-binary-call.retained-action+two-pops.v1".
  Definition fast_macro_body_sha256 : string :=
    "2ce5910c61d7c69b85c766a26748c210a18532acdbe07ad65e679e876de8f44b".
  Definition macro_effect_semantic_sha256 : string :=
    "b40840ea80cc158828f2891aad3bedfced914004c33dd388a958e59a3b963c98".
  Definition macro_effect_source_witness_sha256 : string :=
    "1b7de579f04a1c09a92aa6a426df9d9a5da3e236bf90905a205d848a29d86df7".
  Definition generated_postlude_semantic_sha256 : string :=
    "0dcc4746a4ff07adc2db9e0faa0ec36b510fee5848e7d3aaf99d5e61af8d4903".
  Definition generated_postlude_source_witness_sha256 : string :=
    "e3a7f05ef75df2526a18becf2e768eeaa643263cdf801c0c1a4cce034d4737fa".
  Definition generated_fast_target_sha256 : string :=
    "778891602a5208d75d3cc116c3b899372ee6b8fb8b54f499ce44962500a7b1f5".
  Definition generated_fast_action_sha256 : string :=
    "319cc95987b03d78fabadd6b9aefc9c9a8b257afcbb6af4803e5b36252bb8a5c".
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
End BinaryOpSubscrListSliceExtracted.

Print Assumptions
  BinaryOpSubscrListSliceExtracted.extracted_conditional_contextual_refinement.

(** Capability-parameterized intermediate proof bridges. *)
(** capability-bridge-plan-sha256: ff453a894d25cf2363fbdd277c32b0a20aec215dfcee37fb91720672d90d4a31 *)
Definition proof_binding_capability_bridge_plan_sha256 : string :=
  "ff453a894d25cf2363fbdd277c32b0a20aec215dfcee37fb91720672d90d4a31".
Definition proof_binding_capability_bridge_sha256s : list string :=
  ["d3400c0b600e32a49ba52ae8a2ba1fa83e674759f41625b7b14d69984ff4e718"; "c9bcd91a6ed5905fee746af00ba17875c5c26a3c591fab565d9d04d8fe4cc9ee"; "6777d16afcfcc4cc7911cf7cb8007d07e53348de83052e746aea4803f302c79a"; "28063ed1ea16d8d5552736fcedb243563f339035c5f41cc23b32368d8fdb9cbf"].
(** capability-bridge: guard-sufficiency <- guard-entails-action-domain,guard-entails-action-domain; schema=proof-bridge.capability-conjunction.v1; sha256=d3400c0b600e32a49ba52ae8a2ba1fa83e674759f41625b7b14d69984ff4e718 *)
(** capability-bridge: fast-generic-agreement <- exception-observation-preservation; schema=proof-bridge.capability-conjunction.v1; sha256=c9bcd91a6ed5905fee746af00ba17875c5c26a3c591fab565d9d04d8fe4cc9ee *)
(** capability-bridge: effect-free-deopt <- direct; schema=proof-bridge.capability-conjunction.v1; sha256=6777d16afcfcc4cc7911cf7cb8007d07e53348de83052e746aea4803f302c79a *)
(** capability-bridge: conditional-dispatch-refinement <- effect-free-deopt,fast-generic-agreement,guard-sufficiency; schema=proof-bridge.conditional-dispatch.v1; sha256=28063ed1ea16d8d5552736fcedb243563f339035c5f41cc23b32368d8fdb9cbf *)
Definition extracted_capability_bridge_composition :=
  @CPythonEffectBridges.typed_conditional_contextual_refinement.

(** Goal-directed proof binding.  The hash is computed after erasing opcode, family, uop, helper, and provenance names. *)
(** Automatically synthesized atomic extraction adapter. *)
(** automatic-adapter-schema: effect-ir.semantic-atoms.v1 *)
(** automatic-adapter-sha256: a65474b904dbbe842746be904d1001552afd7764b8da95c2221508d954e80724 *)
(** adapter-effect-ir-sha256: 506457f353781571d2f7ff89f71a1af438656ee6ca14aa0893c9843cc1009a1f *)
(** semantic-binding-ir-sha256: fb95d13b3ed38b853b7b490b0a62f1dbd7887d06e4c92652670b70c3f088c537 *)
(** semantic-contract-id: direct.atomic.ab5ae1817c4de7bfceae.v1 *)
(** semantic-contract-sha256: ab5ae1817c4de7bfceaeba1d585c187405a1d7ac7d32a10b5c8ea9db71b89937 *)
(** proof-schema: proof-schema.conditional-dispatch.v1 *)
(** proof-goal-sha256: d7bc588489f965046625cc631683e8c76e54c774b6a6cd41d397c2700cc9076e *)
Definition extracted_goal_directed_composition :=
  CPythonSpecialization.conditional_contextual_refinement.
