(** The specialization installation path was checked against Python/specialize.c:2591 (_Py_Specialize_UnpackSequence). *)
From CRIS.cpython_common Require Import Specialization.
(** Generated from [UNPACK_SEQUENCE_TUPLE] in CPython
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
  CPythonEffectBridges.GuardEntailsActionDomain :: nil.
Definition proof_binding_required_fast_obligations :
    list (CPythonEffectBridges.LowerObligationKind
      CPythonEffectBridges.FastStage) :=
  nil.
Definition proof_binding_required_deopt_obligations :
    list (CPythonEffectBridges.LowerObligationKind
      CPythonEffectBridges.DeoptStage) :=
  nil.
Module UnpackSequenceTupleExtracted.

  Definition proof_binding_source_rule_sha256 : string :=
    "90aff1bca6c3162bd4431a284461ab61c525bbf0e0eaa8ceaeeef93e15603d42".
  Definition proof_binding_fast_action_kind : string :=
    "uop".
  Definition proof_binding_fast_action_uop : string :=
    "_UNPACK_SEQUENCE_TUPLE".
  Definition proof_binding_fast_action_helper : string :=
    "".
  Definition proof_binding_fast_action_operation : string :=
    "".
  Definition proof_binding_fast_action_body_sha256 : string :=
    "0747d561713d7e16be1576a5e2b3d8b9bc12202ace3ecd26dcdb3afcf2976b48".
  Definition proof_binding_action_precondition_facts_sha256 : string :=
    "3e9946d36ec6ca6da6fee7fa8d1b973cb814ef4f3ec229d12b60198b6598d860".
  Definition proof_binding_guard_facts_sha256 : string :=
    "3af995b8a972d5c489ea04b292d0e5770ca7f0c88d21830c137e6ece48a7ee95".
  Definition proof_binding_macro_parts_sha256 : string :=
    "6528f546f7f44703d12abdf4930b60453c3534d14e6a988a1f9946d70193676d".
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
    "7f6d36e6218580ad9c4185bbe2f0b6cc877b12e899091b98fa678a51d4585922".

  Definition source_version : string :=
    "3.16.0a0".
  Definition source_commit : string := "87b120fdb58afd8f7cb79daa87122334e295b70c".
  Definition source_file : string := "Python/bytecodes.c".
  Definition source_line : nat := 2072.
  Definition opcode_name : string := "UNPACK_SEQUENCE_TUPLE".
  Definition opcode_number : nat := 217.
  Definition family_name : string := "UNPACK_SEQUENCE".
  Definition deopt_target : string := "UNPACK_SEQUENCE".
  Definition required_contract : string :=
    "compcert-guard-selected-sequence-unpack:75371692681b98ca673fe999f8854154a41a343c814a5e5ac373483a821e1fca".
  Definition generic_path_semantic_sha256 : string :=
    "72c8f5ea94e43f381e7888edb6fb53a3819ff8aa059efff33af2d67da6ba3d17".
  Definition generic_path_binding_sha256 : string :=
    "b85c0f756de5d7011c56270b3f140c6a9437da84bb62573266bcd10f29b69c64".
  Definition compcert_evidence_id : string :=
    "75371692681b98ca673fe999f8854154a41a343c814a5e5ac373483a821e1fca".
  Definition observation_model_id : string :=
    "cpython-guard-selected-exact-sequence-unpack-ordered-stack+ownership+input-close.v1".
  Definition source_normalization_profile : string :=
    "cpython.exact-tuple.unpack.direct-storage-vs-iterator.ordered-stack+ownership+close.v1".
  Definition container_kind : string :=
    "exact-tuple".
  Definition arity_mode : string := "dynamic".
  Definition fixed_arity : option nat := None.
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
    "0; 1; 0".
  Definition macro_effect_semantic_sha256 : string :=
    "b9249f33f1c9d9a0a4053de4a561d6f4b4f8f412e8510dac4beebcc6886909ee".
  Definition macro_effect_source_witness_sha256 : string :=
    "aaffa6ce1abf05031e84e19c37ba5e45bd1c985ec635caffd21f299586e9bbf4".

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
End UnpackSequenceTupleExtracted.

Print Assumptions
  UnpackSequenceTupleExtracted.extracted_conditional_contextual_refinement.

(** Capability-parameterized intermediate proof bridges. *)
(** capability-bridge-plan-sha256: 47016bb1402fb51655e07d74859cbb0891c08d8c8ab93061401a2f4fa356d785 *)
Definition proof_binding_capability_bridge_plan_sha256 : string :=
  "47016bb1402fb51655e07d74859cbb0891c08d8c8ab93061401a2f4fa356d785".
Definition proof_binding_capability_bridge_sha256s : list string :=
  ["4b257e6da4eeb8c5c447703774aea405442bcbd7aaf29a45f72388d2ead25b39"; "babc26c6209935c89c9e591c91f01abc7997c6427eb175d1161abc527ead6196"; "6777d16afcfcc4cc7911cf7cb8007d07e53348de83052e746aea4803f302c79a"; "cc828b24bde5f0505f2e653785bfca2954e63ed9e27c221a145381d2928fba5b"].
(** capability-bridge: guard-sufficiency <- guard-entails-action-domain; schema=proof-bridge.capability-conjunction.v1; sha256=4b257e6da4eeb8c5c447703774aea405442bcbd7aaf29a45f72388d2ead25b39 *)
(** capability-bridge: fast-generic-agreement <- direct; schema=proof-bridge.capability-conjunction.v1; sha256=babc26c6209935c89c9e591c91f01abc7997c6427eb175d1161abc527ead6196 *)
(** capability-bridge: effect-free-deopt <- direct; schema=proof-bridge.capability-conjunction.v1; sha256=6777d16afcfcc4cc7911cf7cb8007d07e53348de83052e746aea4803f302c79a *)
(** capability-bridge: conditional-dispatch-refinement <- effect-free-deopt,fast-generic-agreement,guard-sufficiency; schema=proof-bridge.conditional-dispatch.v1; sha256=cc828b24bde5f0505f2e653785bfca2954e63ed9e27c221a145381d2928fba5b *)
Definition extracted_capability_bridge_composition :=
  @CPythonEffectBridges.typed_conditional_contextual_refinement.

(** Goal-directed proof binding.  The hash is computed after erasing opcode, family, uop, helper, and provenance names. *)
(** Automatically synthesized atomic extraction adapter. *)
(** automatic-adapter-schema: effect-ir.semantic-atoms.v1 *)
(** automatic-adapter-sha256: 963922e4c5c7fb3c8ad26fa85ba3fa3a1a6e5ca67914b2eba3264414839a328f *)
(** adapter-effect-ir-sha256: b527a780cb0cf7ac504d5f9e2b3fd087f26bb541657a1912816ce228a9fc6e9f *)
(** semantic-binding-ir-sha256: 476d7e586111ccaa81152629493ebf857b720697f8217bc5e550c7d0f2600f54 *)
(** semantic-contract-id: direct.atomic.371bed1ca3248da1b7c4.v1 *)
(** semantic-contract-sha256: 371bed1ca3248da1b7c4376740ef4b076890d350611ee1cac64d9064651728dd *)
(** proof-schema: proof-schema.conditional-dispatch.v1 *)
(** proof-goal-sha256: 15391bb1715b232344eb61cf7bccb7fc822433610e8a55b98ebcc96146822951 *)
Definition extracted_goal_directed_composition :=
  CPythonSpecialization.conditional_contextual_refinement.
