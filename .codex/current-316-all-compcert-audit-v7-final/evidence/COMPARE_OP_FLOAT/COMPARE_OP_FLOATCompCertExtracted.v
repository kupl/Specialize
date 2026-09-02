(** The specialization installation path was checked against Python/specialize.c:2556 (_Py_Specialize_CompareOp). *)
From CRIS.cpython_common Require Import Specialization.
(** Generated from [COMPARE_OP_FLOAT] in CPython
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
  nil.
Definition proof_binding_required_fast_obligations :
    list (CPythonEffectBridges.LowerObligationKind
      CPythonEffectBridges.FastStage) :=
  nil.
Definition proof_binding_required_deopt_obligations :
    list (CPythonEffectBridges.LowerObligationKind
      CPythonEffectBridges.DeoptStage) :=
  nil.
Module CompareOpFloatExtracted.

  Definition proof_binding_source_rule_sha256 : string :=
    "48b8ad5498d77b261544842fb59f1d668717d13010a8bdb66220564b054408af".
  Definition proof_binding_fast_action_kind : string :=
    "uop".
  Definition proof_binding_fast_action_uop : string :=
    "_COMPARE_OP_FLOAT".
  Definition proof_binding_fast_action_helper : string :=
    "".
  Definition proof_binding_fast_action_operation : string :=
    "".
  Definition proof_binding_fast_action_body_sha256 : string :=
    "08a28716e45ccd46b9ca8c99c8a9375b058ed0a7b6ffab5942d0f027de5b5686".
  Definition proof_binding_action_precondition_facts_sha256 : string :=
    "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945".
  Definition proof_binding_guard_facts_sha256 : string :=
    "3fdd51dd375f3855bd30b6ea9fef708e57b5843965083056ff61414155b75fdb".
  Definition proof_binding_macro_parts_sha256 : string :=
    "ea1207dabf47e2e0ff1e1cf8b0773187918a80e8dcc1a7b28c16d538722198d0".
  Definition proof_binding_state_counter_access_facts_sha256 : string :=
    "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945".
  Definition proof_binding_predicate_semantic_ids : list string :=
    ["cpython.predicate.exact-float.v1"; "cpython.predicate.exact-float.v1"; "cpython.predicate.exact-float.v1"].
  Definition proof_binding_predicate_semantic_sha256s : list string :=
    ["959e47580684abef6f06b68fb7598392341405d1935eec5a7e42d262f5e17c91"; "959e47580684abef6f06b68fb7598392341405d1935eec5a7e42d262f5e17c91"; "959e47580684abef6f06b68fb7598392341405d1935eec5a7e42d262f5e17c91"].
  Definition proof_binding_predicate_semantic_contexts : list string :=
    ["guard"; "guard"; "installation"].
  Definition proof_binding_predicate_semantics_sha256 : string :=
    "5e059d22f2449c595566ec9e9d5218e223f60226aa1fa087ca3bfa66bfd56ccd".
  Definition proof_binding_fact_provenance_sha256 : string :=
    "734d8034cafe48ab379a8fbde7679c80cddf5c450b8c4b960847760263bf3aac".

  Definition source_version : string :=
    "3.16.0a0".
  Definition source_commit : string := "87b120fdb58afd8f7cb79daa87122334e295b70c".
  Definition source_file : string := "Python/bytecodes.c".
  Definition source_line : nat := 3259.
  Definition opcode_name : string := "COMPARE_OP_FLOAT".
  Definition opcode_number : nat := 169.
  Definition family_name : string := "COMPARE_OP".
  Definition deopt_target : string := "COMPARE_OP".
  Definition generic_path_semantic_sha256 : string :=
    "dced652df476f54ac68b52b9e6b05e72cac82f95458d55d5465bb99592146eef".
  Definition generic_path_binding_sha256 : string :=
    "81e42a8958adee5d373468aa04e2bb79c250dfcdfbf8e9165aa4b6afa0d09381".
  Definition compcert_evidence_id : string :=
    "09dea0f3df6a38dd6ee3879cd6ad8c02a0d2425027e9d2621dc87eeb66a1abc9".
  Definition observation_model_id : string :=
    "cpython-guard-selected-normalized-binary-result-stack.v1".

  Definition operand_projection_kind : string :=
    "exact-float-to-c-double-value".
  Definition selector_projection_kind : string :=
    "compiler-compare-mask-and-richcompare-op-to-six-way-selector".
  Definition selector_cases : string :=
    "(0,2); (1,10); (2,8); (3,7); (4,4); (5,12)".
  Definition result_projection_kind : string :=
    "canonical-false-or-true-bool-tag".
  Definition resource_preconditions : list string :=
    ["the PyObject_RichCompare C-stack recursion check succeeds on the guard-selected generic route"].

  Definition source_normalization_profile : string :=
    "cpython.compare.exact-float.guard-selected-selector-table.canonical-bool.v1".
  Definition canonical_postlude_profile : string :=
    "cpython.guard-selected-normalized-binary.success-result+retained-action+two-pops.v1".
  Definition fast_macro_body_sha256 : string :=
    "08a28716e45ccd46b9ca8c99c8a9375b058ed0a7b6ffab5942d0f027de5b5686".
  Definition macro_effect_semantic_sha256 : string :=
    "b40840ea80cc158828f2891aad3bedfced914004c33dd388a958e59a3b963c98".
  Definition macro_effect_source_witness_sha256 : string :=
    "c983348eb8a6bbbe342627a2d1e8c21544fed0b6595e1da508842c51dfbbbf5d".
  Definition generated_postlude_semantic_sha256 : string :=
    "d29d68e3160d348ea46f2a9509b180d32374ace7b7347f9f2cfb25791c9e1883".
  Definition generated_postlude_source_witness_sha256 : string :=
    "edeba23fd9817446326de82ee148be391b1bf7b453103736cd8e444e219bc66c".
  Definition generated_fast_target_sha256 : string :=
    "26229119611f15005c5515b704e8b0239a7e76e3f07b03db7c3445d162dca1d2".
  Definition generated_fast_action_sha256 : string :=
    "b1a71013697fd09ba5416a039fad4064428a7b8cb4d692920cecfeebe0db175e".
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
End CompareOpFloatExtracted.

Print Assumptions
  CompareOpFloatExtracted.extracted_conditional_contextual_refinement.

(** Capability-parameterized intermediate proof bridges. *)
(** capability-bridge-plan-sha256: d13f24226520942e715be67ee76ed77b60930ccd464ff19a60d3cc781a05ced8 *)
Definition proof_binding_capability_bridge_plan_sha256 : string :=
  "d13f24226520942e715be67ee76ed77b60930ccd464ff19a60d3cc781a05ced8".
Definition proof_binding_capability_bridge_sha256s : list string :=
  ["e35e405e9797411ee8a2a3f161f0089e64cba32d5494661d76e6c6be1827a35d"; "36056fdd57a6bd8b65f542454089cc55af423b6d12c1ba28f57a665a400e996f"; "6777d16afcfcc4cc7911cf7cb8007d07e53348de83052e746aea4803f302c79a"; "bf102cc936125bd77d5a2b83b6d6f98526d5f86dbd641f122c9e6c9f237c5a27"].
(** capability-bridge: guard-sufficiency <- direct; schema=proof-bridge.capability-conjunction.v1; sha256=e35e405e9797411ee8a2a3f161f0089e64cba32d5494661d76e6c6be1827a35d *)
(** capability-bridge: fast-generic-agreement <- direct; schema=proof-bridge.capability-conjunction.v1; sha256=36056fdd57a6bd8b65f542454089cc55af423b6d12c1ba28f57a665a400e996f *)
(** capability-bridge: effect-free-deopt <- direct; schema=proof-bridge.capability-conjunction.v1; sha256=6777d16afcfcc4cc7911cf7cb8007d07e53348de83052e746aea4803f302c79a *)
(** capability-bridge: conditional-dispatch-refinement <- effect-free-deopt,fast-generic-agreement,guard-sufficiency; schema=proof-bridge.conditional-dispatch.v1; sha256=bf102cc936125bd77d5a2b83b6d6f98526d5f86dbd641f122c9e6c9f237c5a27 *)
Definition extracted_capability_bridge_composition :=
  @CPythonEffectBridges.typed_conditional_contextual_refinement.

(** Goal-directed proof binding.  The hash is computed after erasing opcode, family, uop, helper, and provenance names. *)
(** Automatically synthesized atomic extraction adapter. *)
(** automatic-adapter-schema: effect-ir.semantic-atoms.v1 *)
(** automatic-adapter-sha256: e06701b45884b4893260f3276149015eacab3c27752a38924be55295f45309e2 *)
(** adapter-effect-ir-sha256: e9de58a574210894be7d043c506e0826beb29e7be2302947f16c7e4d24dfbec9 *)
(** semantic-binding-ir-sha256: 2d5c38ced9ea4125e97642aa25e63978ca79813483fabf0fa4b03b0a10845130 *)
(** semantic-contract-id: direct.atomic.3b4da0fe9f1bd6132227.v1 *)
(** semantic-contract-sha256: 3b4da0fe9f1bd61322277b211e81ee4058370dbfe276566db7d86da36eb9711a *)
(** proof-schema: proof-schema.conditional-dispatch.v1 *)
(** proof-goal-sha256: 9c8a97fb3d34f8599bd054f1174ede0a4cf3eb074a69536055343586cd512d7c *)
Definition extracted_goal_directed_composition :=
  CPythonSpecialization.conditional_contextual_refinement.
