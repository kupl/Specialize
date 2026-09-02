(** The specialization installation path was checked against Python/specialize.c:2968 (_Py_Specialize_Resume). *)
From CRIS.cpython_common Require Import Specialization.
(** Generated from [RESUME_CHECK] in CPython
    3.16.0a0 (87b120fdb58afd8f7cb79daa87122334e295b70c).  The generic source
    extraction follows only the installer-selected tier-1 redispatch route.
    CompCert compares the selected control observation's trace, temporary
    environment, memory, and outcome.  Generic behavior outside that selected
    route stays opaque. *)
From Stdlib Require Import Bool List String ZArith.
From compcert Require Import Integers Clight ClightBigstep Events Memory Values Maps.
From CRIS.cpython_common Require Import Specialization.
From CRISCompCert Require Import CompCertIdenticalActionObservation.
From ClightGenerated Require Import GuardSelectedResumeMaintenanceClightCertificate.

Import ListNotations.
Open Scope string_scope.

(** Kernel-visible lower obligations selected from EffectIR. *)
Definition proof_binding_required_guard_obligations :
    list (CPythonEffectBridges.LowerObligationKind
      CPythonEffectBridges.GuardStage) :=
  CPythonEffectBridges.ContractEstablishesActionDomain :: nil.
Definition proof_binding_required_fast_obligations :
    list (CPythonEffectBridges.LowerObligationKind
      CPythonEffectBridges.FastStage) :=
  nil.
Definition proof_binding_required_deopt_obligations :
    list (CPythonEffectBridges.LowerObligationKind
      CPythonEffectBridges.DeoptStage) :=
  nil.
Module ResumeCheckCompCertExtracted.

  Definition proof_binding_source_rule_sha256 : string :=
    "96a906f78771cbafa718149520385aff7b046aaf53dd5e016ef74326e94adce3".
  Definition proof_binding_fast_action_kind : string :=
    "uop".
  Definition proof_binding_fast_action_uop : string :=
    "_RESUME_CHECK".
  Definition proof_binding_fast_action_helper : string :=
    "".
  Definition proof_binding_fast_action_operation : string :=
    "".
  Definition proof_binding_fast_action_body_sha256 : string :=
    "8851a49610731f9df5fe797cb49c7dcff427110bfbc423e65c583acac92dccc6".
  Definition proof_binding_action_precondition_facts_sha256 : string :=
    "cfb1a4e5804401ab986f989ab9263055703467e54e3a55fe4ea858b91c40ce22".
  Definition proof_binding_guard_facts_sha256 : string :=
    "7a88630e8771acd5df77d62fbe67832c7a9caf1fc448a68e28b01f6b11ab1689".
  Definition proof_binding_macro_parts_sha256 : string :=
    "267ef868e747d316bb4c4926f562fb6b2fbbdc6637faed7199b5e27b7670564a".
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
    "71e532036b87b4dde1fa170a8dc01d9498661b5119ca98fcbd9d87842fc2c979".

  Definition source_version : string :=
    "3.16.0a0".
  Definition source_commit : string := "87b120fdb58afd8f7cb79daa87122334e295b70c".
  Definition source_file : string := "Python/bytecodes.c".
  Definition source_line : nat := 226.
  Definition opcode_name : string := "RESUME_CHECK".
  Definition opcode_number : nat := 200.
  Definition family_name : string := "RESUME".
  Definition deopt_target : string := "RESUME".
  Definition generic_path_semantic_sha256 : string :=
    "6e18e4798ae375edb4ea1a5c820ff5f8697e72c11de595e6dcaeeb4ca355df52".
  Definition generic_path_binding_sha256 : string :=
    "7cafc293ce70af00be86e2280c372716b45a6d1490a12c6fc3660bb206eafb91".
  Definition compcert_evidence_id : string :=
    "6f14c48da3cf144862387bd68f2db8a6dcca8147be1d1a0c937f26dda316f011".
  Definition selected_source_profile : string :=
    "resume-maintenance-tier1".
  Definition source_normalization_profile : string :=
    "cpython.control.guard-selected-resume-maintenance.v1".
  Definition observation_model_id : string :=
    "cpython-guard-selected-resume-maintenance-silent-continuation.v1".
  Definition retained_context_frontiers : list string :=
    ["matching eval-breaker/instrumentation/TLBC checks make the omitted generic RESUME maintenance observationally silent"; "free-threaded bytecode replacement and Emscripten signal-clock mutation are represented only by their extracted guards"].
  Definition control_normalization : string :=
    "same-guard-selected-observationally-silent-resume-continuation".
  Definition stack_observation : string :=
    "zero-input+zero-output+no-python-visible-stack-change".
  Definition macro_effect_semantic_sha256 : string :=
    "437d56da355a49aff4b5d92c19e46bee9f6e41d74d36e899538d22edccb05b72".
  Definition macro_effect_source_witness_sha256 : string :=
    "030e69f906d27083b91277bda5546d0d7b3201996dd4f02a054a47c32877c7e8".

  Definition extracted_checked_clight_pair :
      checked_identical_action_pair :=
    GuardSelectedResumeMaintenanceClightCertificate.extracted_checked_identical_action_pair.
  Definition extracted_clight_relational_witness :=
    GuardSelectedResumeMaintenanceClightCertificate.extracted_action_execution_agreement.
  Definition extracted_action_globalenv : genv :=
    GuardSelectedResumeMaintenanceClightCertificate.extracted_action_globalenv.
  Definition extracted_fast_globalenv_binding :=
    GuardSelectedResumeMaintenanceClightCertificate.extracted_fast_globalenv_binding.
  Definition extracted_generic_globalenv_binding :=
    GuardSelectedResumeMaintenanceClightCertificate.extracted_generic_globalenv_binding.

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
      context_frontier_2 : Prop;
      installed_frontiers :
        runtime_guard = true ->
        context_frontier_1 /\
        context_frontier_2;
      (** Generic behavior outside the selected installer route is opaque. *)
      opaque_generic_outside_guard : Outcome;
    }.

    Definition extracted_guard (s : State) : bool := runtime_guard s.
    Definition extracted_fast_path_precondition (s : State) : Prop :=
      context_frontier_1 s /\
        context_frontier_2 s.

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
End ResumeCheckCompCertExtracted.

Print Assumptions
  ResumeCheckCompCertExtracted.extracted_conditional_contextual_refinement.

(** Capability-parameterized intermediate proof bridges. *)
(** capability-bridge-plan-sha256: 78905a6caf858e4891430b928f7a681a317c665cd1ec5833907f53a54eb12158 *)
Definition proof_binding_capability_bridge_plan_sha256 : string :=
  "78905a6caf858e4891430b928f7a681a317c665cd1ec5833907f53a54eb12158".
Definition proof_binding_capability_bridge_sha256s : list string :=
  ["3c9f230cb9e67cc18faddc699d63cba3adc19b03087b0bc5e5c6975e0ecf18d2"; "6151d7d451fd81334a141487c6a2568dfc9db1bba9f90b380d4e993960e15fad"; "6777d16afcfcc4cc7911cf7cb8007d07e53348de83052e746aea4803f302c79a"; "257f39a4e1978ccf80f8de838ee2d6d4628e16ca30460acf84005fa1251232f6"].
(** capability-bridge: guard-sufficiency <- contract-establishes-action-domain; schema=proof-bridge.capability-conjunction.v1; sha256=3c9f230cb9e67cc18faddc699d63cba3adc19b03087b0bc5e5c6975e0ecf18d2 *)
(** capability-bridge: fast-generic-agreement <- direct; schema=proof-bridge.capability-conjunction.v1; sha256=6151d7d451fd81334a141487c6a2568dfc9db1bba9f90b380d4e993960e15fad *)
(** capability-bridge: effect-free-deopt <- direct; schema=proof-bridge.capability-conjunction.v1; sha256=6777d16afcfcc4cc7911cf7cb8007d07e53348de83052e746aea4803f302c79a *)
(** capability-bridge: conditional-dispatch-refinement <- effect-free-deopt,fast-generic-agreement,guard-sufficiency; schema=proof-bridge.conditional-dispatch.v1; sha256=257f39a4e1978ccf80f8de838ee2d6d4628e16ca30460acf84005fa1251232f6 *)
Definition extracted_capability_bridge_composition :=
  @CPythonEffectBridges.typed_conditional_contextual_refinement.

(** Goal-directed proof binding.  The hash is computed after erasing opcode, family, uop, helper, and provenance names. *)
(** Automatically synthesized stateful extraction adapter. *)
(** automatic-adapter-schema: effect-ir.semantic-atoms.v1 *)
(** automatic-adapter-sha256: 9f8ceed1a68a969ddf0f6ef954705cf49323645d13d87e3d3a787d49be259d15 *)
(** adapter-effect-ir-sha256: 79cd5c183aa2fb977d3fb450f681110f3ed6e9454b8abcec2110f708efc062c5 *)
(** semantic-binding-ir-sha256: 2f50d56d9f98c60d0d4cf63008c2b49a755532e24b75e6f730350ed6863afd78 *)
(** typed-layout-ir-sha256: c6a710cf7d0554f99d064824a271ed0e2b3fc448f110d89f98d9c33386a4ac91 *)
(** semantic-contract-id: structural-blueprint.d2c9d12f270eb68b613e.v1 *)
(** semantic-contract-sha256: d2c9d12f270eb68b613e9fdee1053aff1e66c96b319c74b16deff84321706e48 *)
(** proof-schema: proof-schema.conditional-dispatch.v1 *)
(** proof-goal-sha256: adfdb36f74527857cf23d7eeaf5616449e799d0645a4614c35788017efd1c493 *)
Definition extracted_goal_directed_composition :=
  CPythonSpecialization.conditional_contextual_refinement.
