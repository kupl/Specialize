(** The specialization installation path was checked against Python/specialize.c:2600 (_Py_Specialize_UnpackSequence). *)
From CRIS.cpython_common Require Import Specialization.
(** Generated from [UNPACK_SEQUENCE_LIST] in CPython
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
Module UnpackSequenceListExtracted.

  Definition proof_binding_source_rule_sha256 : string :=
    "4b55b4aa2181348587e4bcf79e5c964f4b727e3a9895760bb5d6be36988a2114".
  Definition proof_binding_fast_action_kind : string :=
    "uop".
  Definition proof_binding_fast_action_uop : string :=
    "_UNPACK_SEQUENCE_LIST".
  Definition proof_binding_fast_action_helper : string :=
    "".
  Definition proof_binding_fast_action_operation : string :=
    "".
  Definition proof_binding_fast_action_body_sha256 : string :=
    "c5596fd46b86199b2837614c5eaf802cbd2d72fb5fd44b5a9da90b6e00d50b4f".
  Definition proof_binding_action_precondition_facts_sha256 : string :=
    "deb840a757e68353cf2c9f1970d560fbb9fb0352b02f56aa4608fa1fc66278d7".
  Definition proof_binding_guard_facts_sha256 : string :=
    "42c5e704f59c4e0654c803ac2346675a4864024b223fa132a81e79c811f386e4".
  Definition proof_binding_macro_parts_sha256 : string :=
    "6c1fb63b74c2b71f4065cb37f87ad32f5ba4872f1d74a7628719b330b81bb810".
  Definition proof_binding_state_counter_access_facts_sha256 : string :=
    "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945".
  Definition proof_binding_predicate_semantic_ids : list string :=
    ["cpython.predicate.exact-list.v1"; "cpython.predicate.exact-list.v1"; "cpython.predicate.exact-list.v1"].
  Definition proof_binding_predicate_semantic_sha256s : list string :=
    ["02db6b0f0c14237fc5715c0c5d1e94b8c913940d7cf0dd1b6b0b75055bd989ca"; "02db6b0f0c14237fc5715c0c5d1e94b8c913940d7cf0dd1b6b0b75055bd989ca"; "02db6b0f0c14237fc5715c0c5d1e94b8c913940d7cf0dd1b6b0b75055bd989ca"].
  Definition proof_binding_predicate_semantic_contexts : list string :=
    ["guard"; "fast-action-assert"; "installation"].
  Definition proof_binding_predicate_semantics_sha256 : string :=
    "7392c6cb2cbad20638bd446a9754e20b05bb3011c57ca711b5b8186b789e04dd".
  Definition proof_binding_fact_provenance_sha256 : string :=
    "dd27065fe885fdf8daa5f72ac5ca1a21a66bdfbc620595c56c40bdc2c6952dee".

  Definition source_version : string :=
    "3.16.0a0".
  Definition source_commit : string := "87b120fdb58afd8f7cb79daa87122334e295b70c".
  Definition source_file : string := "Python/bytecodes.c".
  Definition source_line : nat := 2101.
  Definition opcode_name : string := "UNPACK_SEQUENCE_LIST".
  Definition opcode_number : nat := 216.
  Definition family_name : string := "UNPACK_SEQUENCE".
  Definition deopt_target : string := "UNPACK_SEQUENCE".
  Definition required_contract : string :=
    "compcert-guard-selected-sequence-unpack:813da9071d14f67e3aa2dfc4ffe6e81f6f70138cd9e7313494d64c1d9b0738b3".
  Definition generic_path_semantic_sha256 : string :=
    "fbf71ba7db8bd32d258cf476389c4ef743f0ca25aba7e55c60e55a160e44b58d".
  Definition generic_path_binding_sha256 : string :=
    "7365067eb06a42ff3dc015d9b31d4aeec4f5ede9ef8c81df7861dbd744042c0c".
  Definition compcert_evidence_id : string :=
    "813da9071d14f67e3aa2dfc4ffe6e81f6f70138cd9e7313494d64c1d9b0738b3".
  Definition observation_model_id : string :=
    "cpython-guard-selected-exact-sequence-unpack-ordered-stack+ownership+input-close.v1".
  Definition source_normalization_profile : string :=
    "cpython.exact-list.unpack.direct-storage-vs-sequential-iterator.ordered-stack+ownership+close.v1".
  Definition container_kind : string :=
    "exact-list".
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
End UnpackSequenceListExtracted.

Print Assumptions
  UnpackSequenceListExtracted.extracted_conditional_contextual_refinement.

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
(** automatic-adapter-sha256: aedae0fe6b221d30374a6b3a7913515812562179200e5aeafec06b1656ed37e2 *)
(** adapter-effect-ir-sha256: cb3f9f11263c66e90f65765bd21db81d7dd894b72a94d1fa7c0ba2eddef7a5b3 *)
(** semantic-binding-ir-sha256: 869045ac2b2165108f75150df217d8090c7862b13b53e795648dc4ab2304cb2f *)
(** semantic-contract-id: direct.atomic.7230b7be49c00d093730.v1 *)
(** semantic-contract-sha256: 7230b7be49c00d093730129d4ef3365cc0d18cc298da3c6c660f1be04ec46d76 *)
(** proof-schema: proof-schema.conditional-dispatch.v1 *)
(** proof-goal-sha256: 15391bb1715b232344eb61cf7bccb7fc822433610e8a55b98ebcc96146822951 *)
Definition extracted_goal_directed_composition :=
  CPythonSpecialization.conditional_contextual_refinement.
