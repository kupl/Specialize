(** The specialization installation path was checked against Python/specialize.c:2420 (_Py_Specialize_BinaryOp). *)
From CRIS.cpython_common Require Import Specialization.
(** Generated from [BINARY_OP_SUBSCR_STR_INT] in CPython
    3.16.0a0 (87b120fdb58afd8f7cb79daa87122334e295b70c).  the distinct fast and guard-selected generic C routes are independently normalized to one indexed-result/ownership observation;
    only the generated Tier-1 indexed-codepoint/ASCII-singleton-borrow/success-stack postlude is compared. *)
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
Module BinaryOpSubscrStrIntExtracted.

  Definition proof_binding_source_rule_sha256 : string :=
    "7ad449bd4a33d210575b708f21aedc7804beef917811b5b97037e6bce622a99f".
  Definition proof_binding_fast_action_kind : string :=
    "uop".
  Definition proof_binding_fast_action_uop : string :=
    "_BINARY_OP_SUBSCR_STR_INT".
  Definition proof_binding_fast_action_helper : string :=
    "".
  Definition proof_binding_fast_action_operation : string :=
    "".
  Definition proof_binding_fast_action_body_sha256 : string :=
    "6143bb31128319fbbcf85fcabc5e453d7ccc54b781336a012b3f6c68f41aa93b".
  Definition proof_binding_action_precondition_facts_sha256 : string :=
    "589142eb247ad2abdaf77ad8eace497ac9f46f6403efe15a3c0c51ec65c2e587".
  Definition proof_binding_guard_facts_sha256 : string :=
    "bd372e1c23ef02dae8e828ed7581501c43e40e0db178401c225c77939d35f436".
  Definition proof_binding_macro_parts_sha256 : string :=
    "7dfc0b52cb796a44fab1cec6a617f293b5f02a1d5523aca4f039d71e4c4927ab".
  Definition proof_binding_state_counter_access_facts_sha256 : string :=
    "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945".
  Definition proof_binding_predicate_semantic_ids : list string :=
    ["cpython.predicate.exact-compact-int.v1"; "cpython.predicate.exact-string.v1"; "cpython.predicate.exact-int.v1"; "cpython.predicate.exact-string.v1"; "cpython.predicate.exact-int.v1"; "cpython.predicate.exact-string.v1"].
  Definition proof_binding_predicate_semantic_sha256s : list string :=
    ["860f3e1e647dc49f192dd37fb3e2ac68b57e46a7c89deebd0b2aad0c758bfb3e"; "f57dc9793f9576da55212536f2012e34168fa4138a7cf83de9e8af16724ac121"; "e56b799ac325e5adbb8da65286e6bcda7187966980a72bfb0d63681adf339b81"; "f57dc9793f9576da55212536f2012e34168fa4138a7cf83de9e8af16724ac121"; "e56b799ac325e5adbb8da65286e6bcda7187966980a72bfb0d63681adf339b81"; "f57dc9793f9576da55212536f2012e34168fa4138a7cf83de9e8af16724ac121"].
  Definition proof_binding_predicate_semantic_contexts : list string :=
    ["guard"; "guard"; "fast-action-assert"; "fast-action-assert"; "installation"; "installation"].
  Definition proof_binding_predicate_semantics_sha256 : string :=
    "e712e5bf45004c6c39fd69ff488382bd545341269e3b3f05466c8f6a4448992b".
  Definition proof_binding_fact_provenance_sha256 : string :=
    "ceb3ab25c1bd205102066780d1047f29b109cb563bd2a9800a06c1ba90ec570e".

  Definition source_version : string :=
    "3.16.0a0".
  Definition source_commit : string := "87b120fdb58afd8f7cb79daa87122334e295b70c".
  Definition source_file : string := "Python/bytecodes.c".
  Definition source_line : nat := 1187.
  Definition opcode_name : string := "BINARY_OP_SUBSCR_STR_INT".
  Definition opcode_number : nat := 139.
  Definition family_name : string := "BINARY_OP".
  Definition deopt_target : string := "BINARY_OP".
  Definition generic_path_semantic_sha256 : string :=
    "471684bd9a6daafdb83a17722da9e035a905865ac8131493d609cc84c2e1cd47".
  Definition generic_path_binding_sha256 : string :=
    "dc088b4fefdbaf042a8ad139511ac2e5ed20d2f0f8e059ece5fa8c45db6d62d5".
  Definition compcert_evidence_id : string :=
    "c926a78c87c97854fd7c5aefed61e216ad11bf3e5c5b459b98bbd312e2ddfb06".
  Definition observation_model_id : string :=
    "cpython-guard-selected-indexed-sequence-result-ownership-stack.v2".

  Definition fast_cell_reader : string :=
    "PyUnicode_1BYTE_DATA".
  Definition generic_cell_reader : string :=
    "unicode_getitem".
  Definition index_projection_kind : string :=
    "nonnegative-compact-long-digit-equals-py-ssize-index".
  Definition cell_projection_kind : string :=
    "exact-compact-ascii-one-byte-at-selected-index".
  Definition ownership_projection_kind : string :=
    "immortal-ascii-singleton-borrow".

  Definition source_normalization_profile : string :=
    "cpython.indexed-sequence.exact-compact-ascii.compact-index.ascii-singleton-under-runtime-guard.v1".
  Definition canonical_postlude_profile : string :=
    "cpython.guard-selected-indexed-sequence.indexed-result+retained-action+two-pops.v2".
  Definition fast_macro_body_sha256 : string :=
    "6143bb31128319fbbcf85fcabc5e453d7ccc54b781336a012b3f6c68f41aa93b".
  Definition macro_effect_semantic_sha256 : string :=
    "b40840ea80cc158828f2891aad3bedfced914004c33dd388a958e59a3b963c98".
  Definition macro_effect_source_witness_sha256 : string :=
    "1b7de579f04a1c09a92aa6a426df9d9a5da3e236bf90905a205d848a29d86df7".
  Definition generated_postlude_semantic_sha256 : string :=
    "2f320660ae485e94f0234f8e2a7ee6d1fe055c8ba5eb78215e9f85a2d2ce649a".
  Definition generated_postlude_source_witness_sha256 : string :=
    "3c824036eca675b41444c5ba487e690662a559f8172b767ec256e767e3c0bf9d".
  Definition generated_fast_target_sha256 : string :=
    "3edbc9fd02d69720b4b8dcf27f381d1dc77cc4831a0ebfc23161700264bd35ba".
  Definition generated_fast_action_sha256 : string :=
    "7b7db0af2fe4298f41c23736e832374c2031247565594eccd79c891206d3654a".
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
End BinaryOpSubscrStrIntExtracted.

Print Assumptions
  BinaryOpSubscrStrIntExtracted.extracted_conditional_contextual_refinement.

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
(** automatic-adapter-sha256: 76e9ddc53af8f5b8eafb2a01f0734524a4fdc396f81254f087b2a6931020b1e7 *)
(** adapter-effect-ir-sha256: f574c553ede1183289ebfda8725188f6576e496df3d1a4846ad72f913ab9d72c *)
(** semantic-binding-ir-sha256: f9c62f592ad650e8a805b1ba331d1341bde4dfbedffd58da40a24468959c2c32 *)
(** semantic-contract-id: direct.atomic.5aa124a0de329959a76b.v1 *)
(** semantic-contract-sha256: 5aa124a0de329959a76b11339e55ca0c0c0fac5eec03244da35f34f5017338ac *)
(** proof-schema: proof-schema.conditional-dispatch.v1 *)
(** proof-goal-sha256: 91edbfb8c28eca76b749856e62d3d088ba4ad5b96543bd16b9b48f9a088a25b2 *)
Definition extracted_goal_directed_composition :=
  CPythonSpecialization.conditional_contextual_refinement.
