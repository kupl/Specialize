(** The specialization installation path was checked against Python/bytecodes.c:3513 (_SPECIALIZE_JUMP_BACKWARD). *)
From CRIS.cpython_common Require Import Specialization.
(** Generated from [JUMP_BACKWARD_NO_JIT] in CPython
    3.16.0a0 (87b120fdb58afd8f7cb79daa87122334e295b70c).  The generic source
    extraction follows only the installer-selected non-JIT redispatch route.
    CompCert compares the periodic-call trace/memory/outcome and the observed
    Python exception or backward target.  Generic behavior outside that
    selected route stays opaque. *)
From Stdlib Require Import Bool List String ZArith.
From compcert Require Import Integers Clight ClightBigstep Events Memory Values Maps.
From CRIS.cpython_common Require Import Specialization.
From CRISCompCert Require Import CompCertIdenticalActionObservation.
From ClightGenerated Require Import GuardSelectedControlTransferClightCertificate.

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
  CPythonEffectBridges.ExceptionObservationPreservation :: nil.
Definition proof_binding_required_deopt_obligations :
    list (CPythonEffectBridges.LowerObligationKind
      CPythonEffectBridges.DeoptStage) :=
  nil.
Module JumpBackwardNoJitCompCertExtracted.

  Definition proof_binding_source_rule_sha256 : string :=
    "94dc052faab7701f3b34e3a6edcbc06a60279b8c520596e6b1543ff669ae9e1e".
  Definition proof_binding_fast_action_kind : string :=
    "macro".
  Definition proof_binding_fast_action_uop : string :=
    "macro:JUMP_BACKWARD_NO_JIT".
  Definition proof_binding_fast_action_helper : string :=
    "".
  Definition proof_binding_fast_action_operation : string :=
    "".
  Definition proof_binding_fast_action_body_sha256 : string :=
    "790e1665a2d95a54f2221c6e4e877a7a98e5149195e7c99c3f789cee90e9c737".
  Definition proof_binding_action_precondition_facts_sha256 : string :=
    "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945".
  Definition proof_binding_guard_facts_sha256 : string :=
    "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945".
  Definition proof_binding_macro_parts_sha256 : string :=
    "dc6c802b301b44266d5a8c0a0713d82b3db31bd8049e5e65c3be93df0302e721".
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
    "8ed3d4233c719b9b8f06eb4bcd7be0d86fad3d03c6f2b3cb3ad747fda57936c2".

  Definition source_version : string :=
    "3.16.0a0".
  Definition source_commit : string := "87b120fdb58afd8f7cb79daa87122334e295b70c".
  Definition source_file : string := "Python/bytecodes.c".
  Definition source_line : nat := 3556.
  Definition opcode_name : string := "JUMP_BACKWARD_NO_JIT".
  Definition opcode_number : nat := 182.
  Definition family_name : string := "JUMP_BACKWARD".
  Definition deopt_target : string := "JUMP_BACKWARD".
  Definition generic_path_semantic_sha256 : string :=
    "c512862ca86a4b43f93d4989956c993d9334a0ad1a68822569c620ee4e7e707f".
  Definition generic_path_binding_sha256 : string :=
    "1cc80889208175a0bfe9998750dd6f14ad6df725e69d3a0761f05ff8316d0dfc".
  Definition compcert_evidence_id : string :=
    "332999e0648dd74b5381c85b4f7d1272a72366c6fe21b1bd23c2274ff779ea45".
  Definition selected_source_profile : string :=
    "periodic-backward-tier1".
  Definition source_normalization_profile : string :=
    "cpython.control.guard-selected-periodic+backward-target.v1".
  Definition observation_model_id : string :=
    "cpython-guard-selected-periodic-backward-target-exception.v1".
  Definition retained_context_frontiers : list string :=
    ["the bytecode verifier and instruction decoder establish oparg <= the current instruction offset for backward jumps"].
  Definition control_normalization : string :=
    "same-periodic-call+python-exception-or-current-offset-minus-oparg".
  Definition stack_observation : string :=
    "zero-input+zero-output+periodic-before-transfer".
  Definition macro_effect_semantic_sha256 : string :=
    "437d56da355a49aff4b5d92c19e46bee9f6e41d74d36e899538d22edccb05b72".
  Definition macro_effect_source_witness_sha256 : string :=
    "3430e5961f7853d5a3603740fd45b3a1ed599ae3291ab84e56965a4b1b5654af".

  Definition extracted_checked_clight_pair :
      checked_identical_action_pair :=
    GuardSelectedControlTransferClightCertificate.extracted_checked_identical_action_pair.
  Definition extracted_clight_relational_witness :=
    GuardSelectedControlTransferClightCertificate.extracted_action_execution_agreement.
  Definition extracted_action_globalenv : genv :=
    GuardSelectedControlTransferClightCertificate.extracted_action_globalenv.
  Definition extracted_fast_globalenv_binding :=
    GuardSelectedControlTransferClightCertificate.extracted_fast_globalenv_binding.
  Definition extracted_generic_globalenv_binding :=
    GuardSelectedControlTransferClightCertificate.extracted_generic_globalenv_binding.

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
      initial_env : env;
      initial_temps : temp_env;
      initial_memory : Memory.Mem.mem;
      context_frontier_1 : Prop;
      installed_frontiers :
        runtime_guard = true ->
        context_frontier_1;
      (** Generic behavior outside the selected installer route is opaque. *)
      opaque_generic_outside_guard : Outcome;
    }.

    Definition extracted_guard (s : State) : bool := runtime_guard s.
    Definition extracted_fast_path_precondition (s : State) : Prop :=
      context_frontier_1 s.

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
      exact (installed_frontiers s Hguard).
    Qed.

    Theorem extracted_guarded_refinement :
      forall s,
        extracted_guard s = true ->
        contextual_refinement
          (extracted_specialized s) (extracted_generic s).
    Proof.
      intros s Hguard.
      assert (Haction :
        forall observation,
          execute_body
            (fn_body (ciap_fast_function
              extracted_checked_clight_pair)) s observation <->
          execute_body
            (fn_body (ciap_generic_function
              extracted_checked_clight_pair)) s observation).
      {
        intro observation.
        unfold execute_body, execute_body_at.
        exact (extracted_clight_relational_witness
          (initial_env s) (initial_temps s) (initial_memory s)
          (observed_trace observation)
          (observed_temps observation)
          (observed_memory observation)
          (observed_outcome observation)).
      }
      unfold contextual_refinement.
      intro observation.
      unfold extracted_guard in Hguard.
      unfold extracted_generic.
      rewrite Hguard.
      exact (Haction observation).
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
End JumpBackwardNoJitCompCertExtracted.

Print Assumptions
  JumpBackwardNoJitCompCertExtracted.extracted_conditional_contextual_refinement.

(** Capability-parameterized intermediate proof bridges. *)
(** capability-bridge-plan-sha256: febf1c97bea76ad843914bfe1f6bb8b687f0048d8043cb82e723a7e1fcdd19f8 *)
Definition proof_binding_capability_bridge_plan_sha256 : string :=
  "febf1c97bea76ad843914bfe1f6bb8b687f0048d8043cb82e723a7e1fcdd19f8".
Definition proof_binding_capability_bridge_sha256s : list string :=
  ["0595a5c89c9d4a030d6ce15c5a09a0a563f5cc6b0f2847167ae3ae7a4ec2d6ee"; "ad143dfa57802b81a10c640f4c7e3a11e43db7098a6e1b989eaae349a2b8519a"; "12086fcf2810c0492984f8a98ea51a193e271bbcf1203539cb8b9580e9d52f07"; "bcd0a4e5cb0f1c897d5681f302573dd4ea33d1dd8df2be8bd9b26f74da0456c5"].
(** capability-bridge: guard-sufficiency <- direct; schema=proof-bridge.capability-conjunction.v1; sha256=0595a5c89c9d4a030d6ce15c5a09a0a563f5cc6b0f2847167ae3ae7a4ec2d6ee *)
(** capability-bridge: fast-generic-agreement <- exception-observation-preservation; schema=proof-bridge.capability-conjunction.v1; sha256=ad143dfa57802b81a10c640f4c7e3a11e43db7098a6e1b989eaae349a2b8519a *)
(** capability-bridge: effect-free-deopt <- direct; schema=proof-bridge.capability-conjunction.v1; sha256=12086fcf2810c0492984f8a98ea51a193e271bbcf1203539cb8b9580e9d52f07 *)
(** capability-bridge: conditional-dispatch-refinement <- effect-free-deopt,fast-generic-agreement,guard-sufficiency; schema=proof-bridge.conditional-dispatch.v1; sha256=bcd0a4e5cb0f1c897d5681f302573dd4ea33d1dd8df2be8bd9b26f74da0456c5 *)
Definition extracted_capability_bridge_composition :=
  @CPythonEffectBridges.typed_conditional_contextual_refinement.

(** Goal-directed proof binding.  The hash is computed after erasing opcode, family, uop, helper, and provenance names. *)
(** Automatically synthesized stateful extraction adapter. *)
(** automatic-adapter-schema: effect-ir.semantic-atoms.v1 *)
(** automatic-adapter-sha256: ff1f138e861fb56bc8b3c0ae2944e1bf151e22e76b4c934afc0af42e37c43cf9 *)
(** adapter-effect-ir-sha256: 50ea312baba34972ff564cf951f099c6bb61198d9e87bafb57f6b1d7bcf1c7ea *)
(** semantic-binding-ir-sha256: f1d4de2935884255b08f2b584928f5f7da7b9184416bbcc3e3b0afedebd9a600 *)
(** typed-layout-ir-sha256: b6ceb1e335432e5f804b81e75d28a5cae5cd330c1b54975642aa024d9a301d7a *)
(** semantic-contract-id: structural-blueprint.55bacbfc6467a6f0f082.v1 *)
(** semantic-contract-sha256: 55bacbfc6467a6f0f0821a8bd1c8c97f8e399b32714d470a4c6c8092d0c67b65 *)
(** proof-schema: proof-schema.conditional-dispatch.v1 *)
(** proof-goal-sha256: a88087602b7524f6e00c1cbb7f6c070671b81916c42fa6353726e029326a01d7 *)
Definition extracted_goal_directed_composition :=
  CPythonSpecialization.conditional_contextual_refinement.
