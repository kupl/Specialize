(** The specialization installation path was checked against Python/specialize.c:2820 (_Py_Specialize_UnpackSequence). *)
From CRIS.cpython_common Require Import Specialization.
(** Generated from [UNPACK_SEQUENCE_TUPLE] in CPython
    3.14.6+ (8ece4da730f21e7fb1bf1f14fb0c66ba7f7cec9d).  Only the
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
    "e3d6382d24f5efa5c82e635331246e425c0fc43f1c515bdd4120e251638dcfa4".
  Definition proof_binding_fast_action_kind : string :=
    "uop".
  Definition proof_binding_fast_action_uop : string :=
    "_UNPACK_SEQUENCE_TUPLE".
  Definition proof_binding_fast_action_helper : string :=
    "".
  Definition proof_binding_fast_action_operation : string :=
    "".
  Definition proof_binding_fast_action_body_sha256 : string :=
    "ef0a1e06fb2b4aaf2123f3f5efa9bf350ab840831c339575d13a1a28fba21f01".
  Definition proof_binding_action_precondition_facts_sha256 : string :=
    "5db0970c3a8e4c057b31e96f2547e7e493e3348fffd056c477d661f00646b981".
  Definition proof_binding_guard_facts_sha256 : string :=
    "58baeb03f86de460ccd5f3ad6b7429efd3afbefaf014e9be721c147b919fdde8".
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
    "b055bf7b4caa8b58ad374718eba4f74cb0b5967333adbd796d55833c95b9e656".

  Definition source_version : string :=
    "3.14.6+".
  Definition source_commit : string := "8ece4da730f21e7fb1bf1f14fb0c66ba7f7cec9d".
  Definition source_file : string := "Python/bytecodes.c".
  Definition source_line : nat := 1590.
  Definition opcode_name : string := "UNPACK_SEQUENCE_TUPLE".
  Definition opcode_number : nat := 210.
  Definition family_name : string := "UNPACK_SEQUENCE".
  Definition deopt_target : string := "UNPACK_SEQUENCE".
  Definition required_contract : string :=
    "compcert-guard-selected-sequence-unpack:542cb302236fade7e729a7623d0a8c1c3590bc1f1b6d57a215411204de263f61".
  Definition generic_path_semantic_sha256 : string :=
    "44c1ca5342724164065e8e8f44aabf4817a59dd0e74e801da61dcba9abba99b9".
  Definition generic_path_binding_sha256 : string :=
    "0c3c2ed007de0f01bcf827a65f96c977fb93dcec754e0ebc7bc0c9dc0705944a".
  Definition compcert_evidence_id : string :=
    "542cb302236fade7e729a7623d0a8c1c3590bc1f1b6d57a215411204de263f61".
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
(** automatic-adapter-sha256: adbc0c41a32711d85a13b23523eef88adf1189a677375de40bed9b573da2f6be *)
(** adapter-effect-ir-sha256: e5a82af108a749ab2d9ca0cd4a5447d0f6025dbc385e7bf490ff9d23faeafe36 *)
(** semantic-binding-ir-sha256: 2d792d3ea0a129a35991e84756c1c6c7787b12c63edc8305c37817eff0effd0c *)
(** semantic-contract-id: direct.atomic.66c20faf93df728faefa.v1 *)
(** semantic-contract-sha256: 66c20faf93df728faefa9856a05752996018d749f876d2c3742b1e34cb6602c4 *)
(** proof-schema: proof-schema.conditional-dispatch.v1 *)
(** proof-goal-sha256: 15391bb1715b232344eb61cf7bccb7fc822433610e8a55b98ebcc96146822951 *)
Definition extracted_goal_directed_composition :=
  CPythonSpecialization.conditional_contextual_refinement.
