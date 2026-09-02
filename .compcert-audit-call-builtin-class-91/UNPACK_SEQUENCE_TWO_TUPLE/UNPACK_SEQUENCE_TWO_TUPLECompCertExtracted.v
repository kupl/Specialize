(** The specialization installation path was checked against Python/specialize.c:2588 (_Py_Specialize_UnpackSequence). *)
From CRIS.cpython_common Require Import Specialization.
(** Generated from [UNPACK_SEQUENCE_TWO_TUPLE] in CPython
    3.16.0a0 (87b120fdb58afd8f7cb79daa87122334e295b70c).  Only the
    guard-selected exact-sequence success route is normalized.  The compared
    observation is the complete ordered stack write, logical output
    ownership, input close, trace, memory, and control outcome. *)
From Stdlib Require Import Bool List String ZArith.
From compcert Require Import Clight ClightBigstep Events Memory Maps Values.
From CRIS.cpython_common Require Import Specialization.
From CRISCompCert Require Import CompCertIdenticalActionObservation.
From ClightGenerated Require Import GuardSelectedSequenceUnpackClightCertificate.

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
  nil.
Definition proof_binding_required_deopt_obligations :
    list (CPythonEffectBridges.LowerObligationKind
      CPythonEffectBridges.DeoptStage) :=
  nil.
Module UnpackSequenceTwoTupleExtracted.

  Definition proof_binding_source_rule_sha256 : string :=
    "0ceb646d4ae15cbbb35cb96fe3107a8bbb423ab2aca39ecd0bd3b0e9dcbd7fcc".
  Definition proof_binding_fast_action_kind : string :=
    "uop".
  Definition proof_binding_fast_action_uop : string :=
    "_UNPACK_SEQUENCE_TWO_TUPLE".
  Definition proof_binding_fast_action_helper : string :=
    "".
  Definition proof_binding_fast_action_operation : string :=
    "".
  Definition proof_binding_fast_action_body_sha256 : string :=
    "6dc9fa818ddefee75780e1fe382626f7c30845ed48bff50658d52e0941985fde".
  Definition proof_binding_action_precondition_facts_sha256 : string :=
    "74140aa98bfccf137b627e526a7abf4c4ec38804c1aa1a80b4720aa43be2fe84".
  Definition proof_binding_guard_facts_sha256 : string :=
    "82e5373f55d49d709d3b1fd7b064ebf7f488a444663943d013ae7742a1d8e90a".
  Definition proof_binding_macro_parts_sha256 : string :=
    "2914900a005ab34138cba66f41681cc9d67bad927c6f3bf4d1949fc2881b3db5".
  Definition proof_binding_state_counter_access_facts_sha256 : string :=
    "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945".
  Definition proof_binding_predicate_semantic_ids : list string :=
    ["cpython.predicate.exact-tuple.v1"; "cpython.predicate.exact-tuple.v1"; "cpython.predicate.exact-tuple.v1"].
  Definition proof_binding_predicate_semantic_sha256s : list string :=
    ["19f0bac1d755d7dd47e57e4f4e87873bf43192c542fa9e233d57b7ab657b5299"; "19f0bac1d755d7dd47e57e4f4e87873bf43192c542fa9e233d57b7ab657b5299"; "19f0bac1d755d7dd47e57e4f4e87873bf43192c542fa9e233d57b7ab657b5299"].
  Definition proof_binding_predicate_semantic_contexts : list string :=
    ["guard"; "fast-action-assert"; "installation"].
  Definition proof_binding_predicate_semantics_sha256 : string :=
    "21209873d2a3609e6f04bc9558c8cee25ca601b3a359a654d90b9d099a5ec0f4".
  Definition proof_binding_fact_provenance_sha256 : string :=
    "45c2db1ab5956684823ecabc4d30d1cc54cc2462760f30053c3e104901178465".

  Definition source_version : string :=
    "3.16.0a0".
  Definition source_commit : string := "87b120fdb58afd8f7cb79daa87122334e295b70c".
  Definition source_file : string := "Python/bytecodes.c".
  Definition source_line : nat := 2039.
  Definition opcode_name : string := "UNPACK_SEQUENCE_TWO_TUPLE".
  Definition opcode_number : nat := 218.
  Definition family_name : string := "UNPACK_SEQUENCE".
  Definition deopt_target : string := "UNPACK_SEQUENCE".
  Definition required_contract : string :=
    "compcert-guard-selected-sequence-unpack:a0120242f33fe603ba00cc30d8f9b5dd1da97480b642bc86f76fc53e10838c8c".
  Definition generic_path_semantic_sha256 : string :=
    "933350060a5974b5e89a2a99df2713aadc05fb60f19864b3eaad891d5c9362b4".
  Definition generic_path_binding_sha256 : string :=
    "0970d23f6d7355d7a982dfc61f1ba9b2cd110bc739b916c6f8f025a6a20d1664".
  Definition compcert_evidence_id : string :=
    "a0120242f33fe603ba00cc30d8f9b5dd1da97480b642bc86f76fc53e10838c8c".
  Definition observation_model_id : string :=
    "cpython-guard-selected-exact-sequence-unpack-ordered-stack+ownership+input-close.v1".
  Definition source_normalization_profile : string :=
    "cpython.exact-tuple.unpack.fixed-two-vs-iterator.ordered-stack+ownership+close.v1".
  Definition container_kind : string :=
    "exact-tuple".
  Definition arity_mode : string := "fixed".
  Definition fixed_arity : option nat := Some 2%nat.
  Definition output_order_projection_kind : string :=
    "ascending-iteration-to-descending-stack-addresses".
  Definition ownership_projection_kind : string :=
    "one-logical-new-reference-per-output".
  Definition input_cleanup_projection_kind : string :=
    "one-logical-close-of-consumed-input".
  Definition result_observation_kind : string :=
    "ordered-stack-writes+logical-new-references+input-close+success".
  Definition runtime_profile_exclusions : list string :=
    ["reference-counting"; "allocation-failure"; "free-threaded-mode"].
  Definition macro_input_extent : string :=
    "1; 0; 0".
  Definition macro_output_extent : string :=
    "2; 0; 0".
  Definition macro_effect_semantic_sha256 : string :=
    "fe98889200e1bdd4127615fc194f9e3f9b6cfc74883ecba91da0e0a79273bbec".
  Definition macro_effect_source_witness_sha256 : string :=
    "b09b127fc9a3be786066d0ac1a901aa180fef34604910be319c0d396d19c6eac".

  Definition extracted_checked_clight_pair :
      checked_identical_action_pair :=
    GuardSelectedSequenceUnpackClightCertificate.extracted_checked_identical_action_pair.
  Definition extracted_clight_relational_witness :=
    GuardSelectedSequenceUnpackClightCertificate.extracted_action_execution_agreement.
  Definition extracted_action_globalenv : genv :=
    GuardSelectedSequenceUnpackClightCertificate.extracted_action_globalenv.
  Definition extracted_fast_globalenv_binding :=
    GuardSelectedSequenceUnpackClightCertificate.extracted_fast_globalenv_binding.
  Definition extracted_generic_globalenv_binding :=
    GuardSelectedSequenceUnpackClightCertificate.extracted_generic_globalenv_binding.

  Section RelationalSpecialization.
    Record CObservation : Type := {
      observed_trace : Events.trace;
      observed_temps : temp_env;
      observed_memory : Memory.Mem.mem;
      observed_outcome : ClightBigstep.outcome;
    }.

    Definition Outcome : Type := CObservation -> Prop.

    Definition contextual_refinement (left right : Outcome) : Prop :=
      forall observation, left observation <-> right observation.

    Definition execute_body_at
        (body : statement)
        (initial_environment : env)
        (initial_temporary_environment : temp_env)
        (initial_memory : Memory.Mem.mem) : Outcome :=
      fun observation =>
        identical_action_execution Clight.function_entry2
          extracted_action_globalenv body initial_environment
          initial_temporary_environment initial_memory
          (observed_trace observation) (observed_temps observation)
          (observed_memory observation) (observed_outcome observation).

    Record State : Type := {
      runtime_guard : bool;
      (** This proposition is the kernel-visible scope of the source
          normalization: iterator allocation succeeds, the selected build is
          sequential, and refcount mechanics are observed only through the
          logical ownership/close events above. *)
      selected_sequence_runtime_profile : Prop;
      selected_sequence_runtime_profile_holds :
        runtime_guard = true -> selected_sequence_runtime_profile;
      initial_env : env;
      initial_temps : temp_env;
      initial_memory : Memory.Mem.mem;
      (** Behavior outside the exact-type/arity guard is deliberately opaque. *)
      opaque_generic_outside_guard : Outcome;
    }.

    Definition extracted_guard (s : State) : bool := runtime_guard s.
    Definition extracted_fast_path_precondition (s : State) : Prop :=
      selected_sequence_runtime_profile s.

    Definition execute_body (body : statement) (s : State) : Outcome :=
      execute_body_at body
        (initial_env s) (initial_temps s) (initial_memory s).

    Definition extracted_specialized (s : State) : Outcome :=
      execute_body
        (fn_body (ciap_fast_function extracted_checked_clight_pair)) s.

    Definition extracted_selected_generic (s : State) : Outcome :=
      execute_body
        (fn_body (ciap_generic_function extracted_checked_clight_pair)) s.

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
      exact (selected_sequence_runtime_profile_holds s Hguard).
    Qed.

    Theorem extracted_guarded_refinement :
      forall s,
        extracted_guard s = true ->
        contextual_refinement
          (extracted_specialized s) (extracted_generic s).
    Proof.
      intros s Hguard.
      unfold contextual_refinement.
      intro observation.
      unfold extracted_guard in Hguard.
      unfold extracted_generic.
      rewrite Hguard.
      unfold extracted_specialized, extracted_selected_generic,
        execute_body, execute_body_at.
      exact (GuardSelectedSequenceUnpackClightCertificate.extracted_action_execution_agreement
        (initial_env s) (initial_temps s) (initial_memory s)
        (observed_trace observation) (observed_temps observation)
        (observed_memory observation) (observed_outcome observation)).
    Qed.

    Theorem extracted_deopt_preservation :
      forall s,
        extracted_guard s = false ->
        contextual_refinement
          (extracted_generic (extracted_deopt s))
          (extracted_generic s).
    Proof.
      intros s _.
      unfold extracted_deopt, contextual_refinement.
      tauto.
    Qed.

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
End UnpackSequenceTwoTupleExtracted.

Print Assumptions
  UnpackSequenceTwoTupleExtracted.extracted_conditional_contextual_refinement.

(** Capability-parameterized intermediate proof bridges. *)
(** capability-bridge-plan-sha256: 6dc0ca01548e143951a51f54f9d25bf853c315f2d94e39fbee255ad93efbae5c *)
Definition proof_binding_capability_bridge_plan_sha256 : string :=
  "6dc0ca01548e143951a51f54f9d25bf853c315f2d94e39fbee255ad93efbae5c".
Definition proof_binding_capability_bridge_sha256s : list string :=
  ["1cad6720b0b9668df83bb2bc6c64f55d6217900e995ea6c145339f65bbc6ccce"; "babc26c6209935c89c9e591c91f01abc7997c6427eb175d1161abc527ead6196"; "6777d16afcfcc4cc7911cf7cb8007d07e53348de83052e746aea4803f302c79a"; "cc828b24bde5f0505f2e653785bfca2954e63ed9e27c221a145381d2928fba5b"].
(** capability-bridge: guard-sufficiency <- contract-establishes-action-domain,guard-entails-action-domain; schema=proof-bridge.capability-conjunction.v1; sha256=1cad6720b0b9668df83bb2bc6c64f55d6217900e995ea6c145339f65bbc6ccce *)
(** capability-bridge: fast-generic-agreement <- direct; schema=proof-bridge.capability-conjunction.v1; sha256=babc26c6209935c89c9e591c91f01abc7997c6427eb175d1161abc527ead6196 *)
(** capability-bridge: effect-free-deopt <- direct; schema=proof-bridge.capability-conjunction.v1; sha256=6777d16afcfcc4cc7911cf7cb8007d07e53348de83052e746aea4803f302c79a *)
(** capability-bridge: conditional-dispatch-refinement <- effect-free-deopt,fast-generic-agreement,guard-sufficiency; schema=proof-bridge.conditional-dispatch.v1; sha256=cc828b24bde5f0505f2e653785bfca2954e63ed9e27c221a145381d2928fba5b *)
Definition extracted_capability_bridge_composition :=
  @CPythonEffectBridges.typed_conditional_contextual_refinement.

(** Goal-directed proof binding.  The hash is computed after erasing opcode, family, uop, helper, and provenance names. *)
(** Automatically synthesized atomic extraction adapter. *)
(** automatic-adapter-schema: effect-ir.semantic-atoms.v1 *)
(** automatic-adapter-sha256: 29219a11824ea072e0c3c148f600466b61a41866f40578d6202b69563b959853 *)
(** adapter-effect-ir-sha256: 452e1bc81473b2c9e79b07596be5f902a12a8786c6dcd00b596403d1a25be503 *)
(** semantic-binding-ir-sha256: 934f12a0f12a0025e11e16a9d9484e120faf29745271228def29b562360281fb *)
(** semantic-contract-id: direct.atomic.25a0c47e4b42e158e3f0.v1 *)
(** semantic-contract-sha256: 25a0c47e4b42e158e3f04f92ac6e9ae0a7b5bc5dfcbc9b73c747f7c1bbb321cf *)
(** proof-schema: proof-schema.conditional-dispatch.v1 *)
(** proof-goal-sha256: 46c45bf9f23b8efd1efc73e76ed87a8e7ec89262aa7c5b48b450fa0b3ed86a4e *)
Definition extracted_goal_directed_composition :=
  CPythonSpecialization.conditional_contextual_refinement.
