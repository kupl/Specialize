(** The specialization installation path was checked against Python/specialize.c:2556 (_Py_Specialize_CompareOp). *)
From CRIS.cpython_common Require Import Specialization.
(** Generated from [COMPARE_OP_INT] in CPython
    3.16.0a0 (87b120fdb58afd8f7cb79daa87122334e295b70c).  the distinct fast and guard-selected generic C routes are source-normalized to one typed binary observation;
    only the generated Tier-1 canonical-bool/success-stack under an explicit generic C-stack precondition postlude is compared. *)
From Stdlib Require Import Bool List String ZArith.
From compcert Require Import Integers Clight ClightBigstep Events Memory Values Maps.
From CRIS.cpython_common Require Import Specialization.
From CRISCompCert Require Import CompCertIdenticalActionObservation.
From ClightGenerated Require Import GuardSelectedNormalizedBinaryClightCertificate.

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
Module CompareOpIntExtracted.

  Definition proof_binding_source_rule_sha256 : string :=
    "66773f928207c49edb1e853bc7179b9d85cea55d6a4d570ac409bc44c12992d2".
  Definition proof_binding_fast_action_kind : string :=
    "uop".
  Definition proof_binding_fast_action_uop : string :=
    "_COMPARE_OP_INT".
  Definition proof_binding_fast_action_helper : string :=
    "".
  Definition proof_binding_fast_action_operation : string :=
    "".
  Definition proof_binding_fast_action_body_sha256 : string :=
    "fbf00989e74165ac685dd88ad89de0dbf466dbc4cd1da2e0b7f747c1de378fc4".
  Definition proof_binding_action_precondition_facts_sha256 : string :=
    "ee4369920abbc0c8109a75203c2a1a28449300c64a8236b776a33f8d91980a63".
  Definition proof_binding_guard_facts_sha256 : string :=
    "f8cbe244d618edc64138752e8eb16dc6e9e48f45962daca64e766ec521d02bf7".
  Definition proof_binding_macro_parts_sha256 : string :=
    "bed7a902ec831726f212b2d992d1dfc1e2cce1dc94b60251635e6121978ce3fa".
  Definition proof_binding_state_counter_access_facts_sha256 : string :=
    "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945".
  Definition proof_binding_predicate_semantic_ids : list string :=
    ["cpython.predicate.exact-compact-int.v1"; "cpython.predicate.exact-compact-int.v1"; "cpython.predicate.compact-int.v1"; "cpython.predicate.compact-int.v1"; "cpython.predicate.exact-int.v1"; "cpython.predicate.compact-int.v1"; "cpython.predicate.compact-int.v1"].
  Definition proof_binding_predicate_semantic_sha256s : list string :=
    ["860f3e1e647dc49f192dd37fb3e2ac68b57e46a7c89deebd0b2aad0c758bfb3e"; "860f3e1e647dc49f192dd37fb3e2ac68b57e46a7c89deebd0b2aad0c758bfb3e"; "239705cbd3cea03dba0ee476e5bc3e9f84af33c297bc16309f3656a9832bead9"; "239705cbd3cea03dba0ee476e5bc3e9f84af33c297bc16309f3656a9832bead9"; "e56b799ac325e5adbb8da65286e6bcda7187966980a72bfb0d63681adf339b81"; "239705cbd3cea03dba0ee476e5bc3e9f84af33c297bc16309f3656a9832bead9"; "239705cbd3cea03dba0ee476e5bc3e9f84af33c297bc16309f3656a9832bead9"].
  Definition proof_binding_predicate_semantic_contexts : list string :=
    ["guard"; "guard"; "fast-action-assert"; "fast-action-assert"; "installation"; "installation"; "installation"].
  Definition proof_binding_predicate_semantics_sha256 : string :=
    "afcf315832a3819a49ffdcb927ffd21c237714ebc9569e7f87b54a4bfe89cdd5".
  Definition proof_binding_fact_provenance_sha256 : string :=
    "c20e712116da2a7130740bd3ccd03a3265f69561f90a26c21999c3db85824ad9".

  Definition source_version : string :=
    "3.16.0a0".
  Definition source_commit : string := "87b120fdb58afd8f7cb79daa87122334e295b70c".
  Definition source_file : string := "Python/bytecodes.c".
  Definition source_line : nat := 3262.
  Definition opcode_name : string := "COMPARE_OP_INT".
  Definition opcode_number : nat := 170.
  Definition family_name : string := "COMPARE_OP".
  Definition deopt_target : string := "COMPARE_OP".
  Definition generic_path_semantic_sha256 : string :=
    "e7c15a54c07bbd34b2937de5aac01b9f7273d0f8271695d0a2a1f3c83f83432d".
  Definition generic_path_binding_sha256 : string :=
    "b5e53c6698e323b62f086901938a64e4196bd2827cb661dbecef6f650a23e383".
  Definition compcert_evidence_id : string :=
    "0b9f7ed23640d6ba5547b8d18b2e7d1f5cea4d748e141e831b12a8a60e2b657b".
  Definition observation_model_id : string :=
    "cpython-guard-selected-normalized-binary-result-stack.v1".

  Definition operand_projection_kind : string :=
    "exact-compact-long-to-py-ssize-value".
  Definition selector_projection_kind : string :=
    "compiler-compare-mask-and-richcompare-op-to-six-way-selector".
  Definition selector_cases : string :=
    "(0,2); (1,10); (2,8); (3,7); (4,4); (5,12)".
  Definition result_projection_kind : string :=
    "canonical-false-or-true-bool-tag".
  Definition resource_preconditions : list string :=
    ["the PyObject_RichCompare C-stack recursion check succeeds on the guard-selected generic route"].

  Definition source_normalization_profile : string :=
    "cpython.compare.exact-compact-int.guard-selected-selector-table.canonical-bool.v1".
  Definition canonical_postlude_profile : string :=
    "cpython.guard-selected-normalized-binary.success-result+retained-action+two-pops.v1".
  Definition fast_macro_body_sha256 : string :=
    "fbf00989e74165ac685dd88ad89de0dbf466dbc4cd1da2e0b7f747c1de378fc4".
  Definition macro_effect_semantic_sha256 : string :=
    "b40840ea80cc158828f2891aad3bedfced914004c33dd388a958e59a3b963c98".
  Definition macro_effect_source_witness_sha256 : string :=
    "c983348eb8a6bbbe342627a2d1e8c21544fed0b6595e1da508842c51dfbbbf5d".
  Definition generated_postlude_semantic_sha256 : string :=
    "d028d01a0fdd4b8c4656cf0bd0ca9204bbe39c8fea1905a2f5db02422a776897".
  Definition generated_postlude_source_witness_sha256 : string :=
    "042fddb282c28b200abd55467cc63d02b75e48e36d747ff5e760be51a518bd1b".
  Definition generated_fast_target_sha256 : string :=
    "54f290a0f0a778e121410ed68ab310387aabde2e268be49bd1b5e517c002cde4".
  Definition generated_fast_action_sha256 : string :=
    "ca343cf81f447ba235dab67a184d09cbd26fa02885c7aac8a0091db1632f8850".
  Definition generated_fast_error_label_sha256 : string :=
    "none".
  Definition generated_generic_target_sha256 : string :=
    "19cc3201631e7db2b58a983dd2454678e8e17c74fa613191ee1e03248272bd7d".
  Definition generated_generic_action_sha256 : string :=
    "94e389328f1a7eae341fed0eeab4324b0857256b03f1509510524373744589eb".
  Definition generated_generic_error_label_sha256 : string :=
    "469b05e9e7ea53005c616c9f3f82bb6d839f511b118881de9489a643ec4d9a99".

  Definition extracted_checked_clight_pair :
      checked_identical_action_pair :=
    GuardSelectedNormalizedBinaryClightCertificate.extracted_checked_identical_action_pair.
  Definition extracted_clight_relational_witness :=
    GuardSelectedNormalizedBinaryClightCertificate.extracted_action_execution_agreement.
  Definition extracted_action_globalenv : genv :=
    GuardSelectedNormalizedBinaryClightCertificate.extracted_action_globalenv.
  Definition extracted_fast_globalenv_binding :=
    GuardSelectedNormalizedBinaryClightCertificate.extracted_fast_globalenv_binding.
  Definition extracted_generic_globalenv_binding :=
    GuardSelectedNormalizedBinaryClightCertificate.extracted_generic_globalenv_binding.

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
         gbpr_generic_cleanup := GeneratedActionConsumesTwo;
         gbpr_fast_error := GeneratedNoActionErrorTransfer;
         gbpr_generic_error := GeneratedActionPopTwoBeforeInterpreterErrorUnwind;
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
      generated_success_only_mixed_binary_postlude_valid
        extracted_generated_postlude_receipt.

    Theorem extracted_generated_postlude_valid_checked :
      extracted_generated_postlude_valid = true.
    Proof. vm_compute. reflexivity. Qed.


    Definition MacroObservation : Type := retained_binary_macro_observation.
    Definition Outcome : Type := MacroObservation -> Prop.

    Definition extracted_observable_postlude :
        CObservation -> MacroObservation -> Prop :=
      generated_success_only_mixed_binary_postlude
        extracted_generated_postlude_receipt observed_outcome.

    Theorem extracted_observable_postlude_stack_shape :
      forall action_observation observation,
        extracted_observable_postlude action_observation observation ->
        retained_binary_observed_input_consumption observation = 2%nat /\
        retained_binary_observed_output_count observation = 1%nat.
    Proof.
      intros action_observation observation Hpostlude.
      exact (generated_success_only_mixed_binary_postlude_stack_shape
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

      (** The source-selected generic route enters [do_richcompare] only
          after its C-stack recursion check succeeds.  This is a real
          precondition of the observational quotient, not metadata. *)
      selected_generic_resource_precondition : Prop;
      selected_generic_resource_precondition_holds :
        runtime_guard = true ->
        selected_generic_resource_precondition;

      initial_env : env;
      initial_temps : temp_env;
      initial_memory : Memory.Mem.mem;
      (** Generic behavior outside the source-checked slot guard is not
          parsed and is intentionally opaque. *)
      opaque_generic_outside_guard : Outcome;
    }.

    Definition extracted_guard (s : State) : bool := runtime_guard s.
    Definition extracted_fast_path_precondition (s : State) : Prop :=
      selected_generic_resource_precondition s.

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
    Proof. intros s Hguard.
      exact (selected_generic_resource_precondition_holds s Hguard). Qed.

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
        exact (GuardSelectedNormalizedBinaryClightCertificate.extracted_action_execution_agreement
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
End CompareOpIntExtracted.

Print Assumptions
  CompareOpIntExtracted.extracted_conditional_contextual_refinement.

(** Capability-parameterized intermediate proof bridges. *)
(** capability-bridge-plan-sha256: 26c97fb06342b6778874dba1ca09feedd35bd4c7fbf432919746f32ad2436a4e *)
Definition proof_binding_capability_bridge_plan_sha256 : string :=
  "26c97fb06342b6778874dba1ca09feedd35bd4c7fbf432919746f32ad2436a4e".
Definition proof_binding_capability_bridge_sha256s : list string :=
  ["d899d084f6311a69133f5c74f9c3af877c9451f88a8c119d5eb739889126f9e8"; "36056fdd57a6bd8b65f542454089cc55af423b6d12c1ba28f57a665a400e996f"; "6777d16afcfcc4cc7911cf7cb8007d07e53348de83052e746aea4803f302c79a"; "bf102cc936125bd77d5a2b83b6d6f98526d5f86dbd641f122c9e6c9f237c5a27"].
(** capability-bridge: guard-sufficiency <- contract-establishes-action-domain,guard-entails-action-domain,guard-entails-action-domain; schema=proof-bridge.capability-conjunction.v1; sha256=d899d084f6311a69133f5c74f9c3af877c9451f88a8c119d5eb739889126f9e8 *)
(** capability-bridge: fast-generic-agreement <- direct; schema=proof-bridge.capability-conjunction.v1; sha256=36056fdd57a6bd8b65f542454089cc55af423b6d12c1ba28f57a665a400e996f *)
(** capability-bridge: effect-free-deopt <- direct; schema=proof-bridge.capability-conjunction.v1; sha256=6777d16afcfcc4cc7911cf7cb8007d07e53348de83052e746aea4803f302c79a *)
(** capability-bridge: conditional-dispatch-refinement <- effect-free-deopt,fast-generic-agreement,guard-sufficiency; schema=proof-bridge.conditional-dispatch.v1; sha256=bf102cc936125bd77d5a2b83b6d6f98526d5f86dbd641f122c9e6c9f237c5a27 *)
Definition extracted_capability_bridge_composition :=
  @CPythonEffectBridges.typed_conditional_contextual_refinement.

(** Goal-directed proof binding.  The hash is computed after erasing opcode, family, uop, helper, and provenance names. *)
(** Automatically synthesized atomic extraction adapter. *)
(** automatic-adapter-schema: effect-ir.semantic-atoms.v1 *)
(** automatic-adapter-sha256: 56a55f7825605f06b57ada79d7990ccdc4509254eeb9a756a9985eedc79e9724 *)
(** adapter-effect-ir-sha256: 06998eeca65b8f66a4f31fda99aa9532b5b18491ca4390c59328a2936ca1b02e *)
(** semantic-binding-ir-sha256: 484920e330316b9f177379eb826dcd584980c60d1608976edb27e1482a5f7dc1 *)
(** semantic-contract-id: direct.atomic.6fc0a7999706e92e3a02.v1 *)
(** semantic-contract-sha256: 6fc0a7999706e92e3a0275bc7cb2b781dabf5cbdede209903f2bc5f51bac6269 *)
(** proof-schema: proof-schema.conditional-dispatch.v1 *)
(** proof-goal-sha256: 3dddc90f20566e67063982ad490061d389c656ce0261877c893262fb08c5e1bc *)
Definition extracted_goal_directed_composition :=
  CPythonSpecialization.conditional_contextual_refinement.
