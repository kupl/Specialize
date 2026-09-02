(** The specialization installation path was checked against Python/specialize.c:2415 (_Py_Specialize_BinaryOp). *)
From CRIS.cpython_common Require Import Specialization.
(** Generated from [BINARY_OP_SUBSCR_TUPLE_INT] in CPython
    3.16.0a0 (87b120fdb58afd8f7cb79daa87122334e295b70c).  the distinct fast and guard-selected generic C routes are independently normalized to one indexed-result/ownership observation;
    only the generated Tier-1 indexed-cell/new-reference/success-stack postlude is compared. *)
From Stdlib Require Import Bool List String ZArith.
From compcert Require Import Integers Clight ClightBigstep Events Memory Values Maps.
From CRIS.cpython_common Require Import Specialization.
From CRISCompCert Require Import CompCertIdenticalActionObservation.
From ClightGenerated Require Import GuardSelectedIndexedSequenceClightCertificate.

Import ListNotations.
Open Scope string_scope.

(** Kernel-visible lower obligations selected from EffectIR. *)
Definition proof_binding_required_guard_obligations :
    list (CPythonEffectBridges.LowerObligationKind
      CPythonEffectBridges.GuardStage) :=
  CPythonEffectBridges.ContractEstablishesActionDomain :: CPythonEffectBridges.GuardEntailsActionDomain :: CPythonEffectBridges.GuardEntailsActionDomain :: nil.
Definition proof_binding_required_fast_obligations :
    list (CPythonEffectBridges.LowerObligationKind
      CPythonEffectBridges.FastStage) :=
  nil.
Definition proof_binding_required_deopt_obligations :
    list (CPythonEffectBridges.LowerObligationKind
      CPythonEffectBridges.DeoptStage) :=
  nil.
Module BinaryOpSubscrTupleIntExtracted.

  Definition proof_binding_source_rule_sha256 : string :=
    "e2bdf5c2f1a43d7cb9a768fc06d92015f9727ba6c09fa37dbb3083907ac7b144".
  Definition proof_binding_fast_action_kind : string :=
    "uop".
  Definition proof_binding_fast_action_uop : string :=
    "_BINARY_OP_SUBSCR_TUPLE_INT".
  Definition proof_binding_fast_action_helper : string :=
    "".
  Definition proof_binding_fast_action_operation : string :=
    "".
  Definition proof_binding_fast_action_body_sha256 : string :=
    "e53071ad2562be7d5bb40a20be504c09a51e1ae120e07df2d784b3b43aed7b35".
  Definition proof_binding_action_precondition_facts_sha256 : string :=
    "3c103a5874c69c0ceb05d49b04b76979448fea182def67a132840dcbaa38ae4e".
  Definition proof_binding_guard_facts_sha256 : string :=
    "d3da61d0523bebad1c9e6585bea0cfce45159e30ae14ffba55254f812ddacbbe".
  Definition proof_binding_macro_parts_sha256 : string :=
    "43806d3c057a155e3a30dc30e9332f5184f532242f94bd9b61e883b70fc5f380".
  Definition proof_binding_state_counter_access_facts_sha256 : string :=
    "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945".
  Definition proof_binding_predicate_semantic_ids : list string :=
    ["cpython.predicate.exact-compact-int.v1"; "cpython.predicate.exact-tuple.v1"; "cpython.predicate.exact-int.v1"; "cpython.predicate.exact-tuple.v1"; "cpython.predicate.exact-int.v1"; "cpython.predicate.exact-tuple.v1"].
  Definition proof_binding_predicate_semantic_sha256s : list string :=
    ["860f3e1e647dc49f192dd37fb3e2ac68b57e46a7c89deebd0b2aad0c758bfb3e"; "19f0bac1d755d7dd47e57e4f4e87873bf43192c542fa9e233d57b7ab657b5299"; "e56b799ac325e5adbb8da65286e6bcda7187966980a72bfb0d63681adf339b81"; "19f0bac1d755d7dd47e57e4f4e87873bf43192c542fa9e233d57b7ab657b5299"; "e56b799ac325e5adbb8da65286e6bcda7187966980a72bfb0d63681adf339b81"; "19f0bac1d755d7dd47e57e4f4e87873bf43192c542fa9e233d57b7ab657b5299"].
  Definition proof_binding_predicate_semantic_contexts : list string :=
    ["guard"; "guard"; "fast-action-assert"; "fast-action-assert"; "installation"; "installation"].
  Definition proof_binding_predicate_semantics_sha256 : string :=
    "687a3f5719460b1eaa8c89a1eef458bc83fd09dbefdaaa5cd15da0de11cf0570".
  Definition proof_binding_fact_provenance_sha256 : string :=
    "173d5c4c6d83e84feb3a7e9bc19a7e844f4b9306058a1cbee0c45a863ad3d7ef".

  Definition source_version : string :=
    "3.16.0a0".
  Definition source_commit : string := "87b120fdb58afd8f7cb79daa87122334e295b70c".
  Definition source_file : string := "Python/bytecodes.c".
  Definition source_line : nat := 1242.
  Definition opcode_name : string := "BINARY_OP_SUBSCR_TUPLE_INT".
  Definition opcode_number : nat := 140.
  Definition family_name : string := "BINARY_OP".
  Definition deopt_target : string := "BINARY_OP".
  Definition generic_path_semantic_sha256 : string :=
    "b0d2d38214a097bac9742da187c3a0f615ad4e017120678bc925ac112ee8afc8".
  Definition generic_path_binding_sha256 : string :=
    "6133612f1de9d893fa67a5c5d6030893b909108086d1f29066806490fc02b8bf".
  Definition compcert_evidence_id : string :=
    "962eedf853ff90338a1ee4cb7663e23eedcda432c902d846a387872e72ec6b85".
  Definition observation_model_id : string :=
    "cpython-guard-selected-indexed-sequence-result-ownership-stack.v2".

  Definition fast_cell_reader : string :=
    "PyTuple_GET_ITEM".
  Definition generic_cell_reader : string :=
    "tuple_item".
  Definition index_projection_kind : string :=
    "nonnegative-compact-long-digit-equals-py-ssize-index".
  Definition cell_projection_kind : string :=
    "exact-tuple-ob-item-at-selected-index".
  Definition ownership_projection_kind : string :=
    "logical-new-reference-acquisition".

  Definition source_normalization_profile : string :=
    "cpython.indexed-sequence.exact-tuple.compact-index.cell-new-reference-under-runtime-guard.v1".
  Definition canonical_postlude_profile : string :=
    "cpython.guard-selected-indexed-sequence.indexed-result+retained-action+two-pops.v2".
  Definition fast_macro_body_sha256 : string :=
    "e53071ad2562be7d5bb40a20be504c09a51e1ae120e07df2d784b3b43aed7b35".
  Definition macro_effect_semantic_sha256 : string :=
    "b40840ea80cc158828f2891aad3bedfced914004c33dd388a958e59a3b963c98".
  Definition macro_effect_source_witness_sha256 : string :=
    "c79fccd09659b639acbae3e10b59a9f037d85735a78109f2bba01c53c03830a0".
  Definition generated_postlude_semantic_sha256 : string :=
    "11326bda31d0c5294355a94bf9145e856c18ca112e36a71c91c9529e4e1ee622".
  Definition generated_postlude_source_witness_sha256 : string :=
    "3a1f0e46a5e8de05151490ebbc40fd2220e8b6b019663f1c7cdaf26ec7685e6d".
  Definition generated_fast_target_sha256 : string :=
    "51dd4e6b8f0dfe651f209dea4817ee37df12881d37144bb62c1d32b1d7f67963".
  Definition generated_fast_action_sha256 : string :=
    "334ddd47f6a429254a0f813d0381c0b76a06fe6fcd355fa6bfb78ed4d0cf8153".
  Definition generated_fast_error_label_sha256 : string :=
    "none".
  Definition generated_generic_target_sha256 : string :=
    "2ff460ac801236f817ae7384d577eadb7121e4f8a3fe66aabe9b951301e14e93".
  Definition generated_generic_action_sha256 : string :=
    "46a1c21449ed560721a005466f70968d1e54697d9a9b3a49008de466d3caad26".
  Definition generated_generic_error_label_sha256 : string :=
    "469b05e9e7ea53005c616c9f3f82bb6d839f511b118881de9489a643ec4d9a99".

  Definition extracted_checked_clight_pair :
      checked_identical_action_pair :=
    GuardSelectedIndexedSequenceClightCertificate.extracted_checked_identical_action_pair.
  Definition extracted_clight_relational_witness :=
    GuardSelectedIndexedSequenceClightCertificate.extracted_action_execution_agreement.
  Definition extracted_action_globalenv : genv :=
    GuardSelectedIndexedSequenceClightCertificate.extracted_action_globalenv.
  Definition extracted_fast_globalenv_binding :=
    GuardSelectedIndexedSequenceClightCertificate.extracted_fast_globalenv_binding.
  Definition extracted_generic_globalenv_binding :=
    GuardSelectedIndexedSequenceClightCertificate.extracted_generic_globalenv_binding.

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
         gbpr_fast_error := GeneratedNoActionErrorTransfer;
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
      generated_success_only_retained_binary_postlude_valid
        extracted_generated_postlude_receipt.

    Theorem extracted_generated_postlude_valid_checked :
      extracted_generated_postlude_valid = true.
    Proof. vm_compute. reflexivity. Qed.


    Definition MacroObservation : Type := retained_binary_macro_observation.
    Definition Outcome : Type := MacroObservation -> Prop.

    Definition extracted_observable_postlude :
        CObservation -> MacroObservation -> Prop :=
      generated_success_only_retained_binary_postlude
        extracted_generated_postlude_receipt observed_outcome.

    Theorem extracted_observable_postlude_stack_shape :
      forall action_observation observation,
        extracted_observable_postlude action_observation observation ->
        retained_binary_observed_input_consumption observation = 2%nat /\
        retained_binary_observed_output_count observation = 1%nat.
    Proof.
      intros action_observation observation Hpostlude.
      exact (generated_success_only_retained_binary_postlude_stack_shape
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
        exact (GuardSelectedIndexedSequenceClightCertificate.extracted_action_execution_agreement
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
End BinaryOpSubscrTupleIntExtracted.

Print Assumptions
  BinaryOpSubscrTupleIntExtracted.extracted_conditional_contextual_refinement.

(** Capability-parameterized intermediate proof bridges. *)
(** capability-bridge-plan-sha256: 5f76fd282637e0921f25d3c889f8510ed59afd9618126dac45fda7d752d6d890 *)
Definition proof_binding_capability_bridge_plan_sha256 : string :=
  "5f76fd282637e0921f25d3c889f8510ed59afd9618126dac45fda7d752d6d890".
Definition proof_binding_capability_bridge_sha256s : list string :=
  ["65a018e7a91e8d379839f7a31c9e7c8202133a2c2a6cd44d83762c3e580741fb"; "e9c86c95db4995384c88c6cf5088be6d46af1096c94c34e1d0d20539ce4a5513"; "6777d16afcfcc4cc7911cf7cb8007d07e53348de83052e746aea4803f302c79a"; "2301f44680d731b55e4ac7602aae2b275be4b4d0271dfb53ca14a031aa549e17"].
(** capability-bridge: guard-sufficiency <- contract-establishes-action-domain,guard-entails-action-domain,guard-entails-action-domain; schema=proof-bridge.capability-conjunction.v1; sha256=65a018e7a91e8d379839f7a31c9e7c8202133a2c2a6cd44d83762c3e580741fb *)
(** capability-bridge: fast-generic-agreement <- direct; schema=proof-bridge.capability-conjunction.v1; sha256=e9c86c95db4995384c88c6cf5088be6d46af1096c94c34e1d0d20539ce4a5513 *)
(** capability-bridge: effect-free-deopt <- direct; schema=proof-bridge.capability-conjunction.v1; sha256=6777d16afcfcc4cc7911cf7cb8007d07e53348de83052e746aea4803f302c79a *)
(** capability-bridge: conditional-dispatch-refinement <- effect-free-deopt,fast-generic-agreement,guard-sufficiency; schema=proof-bridge.conditional-dispatch.v1; sha256=2301f44680d731b55e4ac7602aae2b275be4b4d0271dfb53ca14a031aa549e17 *)
Definition extracted_capability_bridge_composition :=
  @CPythonEffectBridges.typed_conditional_contextual_refinement.

(** Goal-directed proof binding.  The hash is computed after erasing opcode, family, uop, helper, and provenance names. *)
(** Automatically synthesized atomic extraction adapter. *)
(** automatic-adapter-schema: effect-ir.semantic-atoms.v1 *)
(** automatic-adapter-sha256: 96b823d3a1907cd66a665c1da430411d8a071949ae75d7542033fdf7cb37a030 *)
(** adapter-effect-ir-sha256: ce987e765eb3b8ec6c2305ec5c1db7120f4eeee0b3f0638214fb795a1237fc27 *)
(** semantic-binding-ir-sha256: a0762c2d32b1277ace296c31118234b30d77348bac5ff3c3cefc44f641c98a51 *)
(** semantic-contract-id: direct.atomic.57ae3ae61fb9a546107e.v1 *)
(** semantic-contract-sha256: 57ae3ae61fb9a546107e8c2eef5935c1d201c97bb087735aebd0e2e9a46d42f0 *)
(** proof-schema: proof-schema.conditional-dispatch.v1 *)
(** proof-goal-sha256: 91edbfb8c28eca76b749856e62d3d088ba4ad5b96543bd16b9b48f9a088a25b2 *)
Definition extracted_goal_directed_composition :=
  CPythonSpecialization.conditional_contextual_refinement.
