(** The specialization installation path was checked against Python/specialize.c:1242 (specialize_class_load_attr). *)
From CRIS.cpython_common Require Import Specialization.
(** Generated from [LOAD_ATTR_CLASS] in CPython
    3.16.0a0 (87b120fdb58afd8f7cb79daa87122334e295b70c).  The generic C
    extraction follows only the attribute branch reachable under the
    installer/runtime guard.  CompCert compares result identity,
    new-reference and owner-routing events, trace, final memory, return
    outcome, and the source-shaped macro stack transition. *)
From Stdlib Require Import Bool List String ZArith.
From compcert Require Import Integers Clight ClightBigstep Events Memory Values Maps.
From CRIS.cpython_common Require Import Specialization.
From CRISCompCert Require Import CompCertIdenticalActionObservation.
From ClightGenerated Require Import GuardSelectedLoadAttrClightCertificate.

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
  CPythonEffectBridges.CacheStabilityOrInvalidation :: CPythonEffectBridges.InstallerEstablishesCacheInvariant :: nil.
Definition proof_binding_required_deopt_obligations :
    list (CPythonEffectBridges.LowerObligationKind
      CPythonEffectBridges.DeoptStage) :=
  nil.
Module LoadAttrClassExtracted.

  Definition proof_binding_source_rule_sha256 : string :=
    "e9dc23904913b02b887798be632149e2f848809e7b52256be39fa4e21c5e31cd".
  Definition proof_binding_fast_action_kind : string :=
    "uop".
  Definition proof_binding_fast_action_uop : string :=
    "_LOAD_ATTR_CLASS".
  Definition proof_binding_fast_action_helper : string :=
    "".
  Definition proof_binding_fast_action_operation : string :=
    "".
  Definition proof_binding_fast_action_body_sha256 : string :=
    "9b38a7c6bd9c3be771f88a4763092464d208c098efd7778ed3c1ecfd07ef5205".
  Definition proof_binding_action_precondition_facts_sha256 : string :=
    "15f3f948c2bf64ba871616dac7fa5c4ef4dd82c1f010d3f3ba20b1b84e1f5bc9".
  Definition proof_binding_guard_facts_sha256 : string :=
    "ce8be89872fd7aa02b8ca4b307df815db4deeeec6c279b4e6a608335bbbc2afb".
  Definition proof_binding_macro_parts_sha256 : string :=
    "876cb7ff0608970c3cd76c960b4f2899d45628c01d359a8cae042354e5163bef".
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
    "ad00611b6a9b8da78283fd8e9ccabc661f49b16a60b312ff12ab86720dc2e433".

  Definition source_version : string :=
    "3.16.0a0".
  Definition source_commit : string := "87b120fdb58afd8f7cb79daa87122334e295b70c".
  Definition source_file : string := "Python/bytecodes.c".
  Definition source_line : nat := 3046.
  Definition opcode_name : string := "LOAD_ATTR_CLASS".
  Definition opcode_number : nat := 183.
  Definition family_name : string := "LOAD_ATTR".
  Definition deopt_target : string := "LOAD_ATTR".
  Definition generic_path_semantic_sha256 : string :=
    "42eb7c1aee0d8352bbd46376e701c2f5abf2b6c135c76e6ce31282163fe4ea12".
  Definition generic_path_binding_sha256 : string :=
    "d948bdb694921ffa927f7080112592429eab0c61d40aad0a19f3208831a4e956".
  Definition compcert_evidence_id : string :=
    "80a441efe08064402476301ab0e2d1ac1ce84ebd191372b6d51f612399ffad4b".
  Definition selected_source_profile : string :=
    "class-dict-descriptor".
  Definition source_normalization_profile : string :=
    "cpython.load-attr.guard-selected-result+ownership+stack.v2".
  Definition observation_model_id : string :=
    "cpython-guard-selected-load-attr-result-ownership-stack.v2".
  Definition retained_context_frontiers : list string :=
    ["metaclass-descriptor-classification+recursive-version-invalidation"; "class-descriptor-classification+recursive-version-invalidation"; "borrowed-class-descriptor-lifetime-under-mro-invalidation"].
  Definition owner_transition : string :=
    "close-owner-after-cached-class-descriptor+conditional-null-tail".
  Definition result_normalization : string :=
    "same-selected-class-descriptor+nonnull+new-reference-event".
  Definition stack_observation : string :=
    "one-input-one-result+oparg-low-bit-null-tail".
  Definition macro_effect_semantic_sha256 : string :=
    "8d8ec5766f4ed2f50606030d88d8b92842d89fab601a1ff50b4f8da2d29dd949".
  Definition macro_effect_source_witness_sha256 : string :=
    "4fe355187cc0a9125bcbfaa45f37c902c5e27039e69a45efd83120b3cd8e21b8".

  Definition extracted_checked_clight_pair :
      checked_identical_action_pair :=
    GuardSelectedLoadAttrClightCertificate.extracted_checked_identical_action_pair.
  Definition extracted_clight_relational_witness :=
    GuardSelectedLoadAttrClightCertificate.extracted_action_execution_agreement.
  Definition extracted_action_globalenv : genv :=
    GuardSelectedLoadAttrClightCertificate.extracted_action_globalenv.
  Definition extracted_fast_globalenv_binding :=
    GuardSelectedLoadAttrClightCertificate.extracted_fast_globalenv_binding.
  Definition extracted_generic_globalenv_binding :=
    GuardSelectedLoadAttrClightCertificate.extracted_generic_globalenv_binding.

  Section RelationalSpecialization.
    Record CObservation : Type := {
      observed_trace : Events.trace;
      observed_temps : temp_env;
      observed_memory : Memory.Mem.mem;
      observed_outcome : ClightBigstep.outcome;
    }.
    Definition COutcome : Type := CObservation -> Prop.

    Record MacroObservation : Type := {
      macro_action_observation : CObservation;
      observed_input_consumption : nat;
      observed_primary_output_count : nat;
      observed_conditional_output_count : nat;
    }.
    Definition Outcome : Type := MacroObservation -> Prop.

    Definition extracted_observable_postlude
        (conditional_tail : bool)
        (action_observation : CObservation)
        (observation : MacroObservation) : Prop :=
      macro_action_observation observation = action_observation /\
      observed_input_consumption observation =
        1%nat /\
      observed_primary_output_count observation =
        1%nat /\
      observed_conditional_output_count observation =
        if conditional_tail then 1%nat else 0%nat.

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

    Definition selected_macro
        (conditional_tail : bool) (action : COutcome) : Outcome :=
      fun observation =>
        exists action_observation,
          action action_observation /\
          extracted_observable_postlude
            conditional_tail action_observation observation.

    Record State : Type := {
      runtime_guard : bool;
      oparg_low_bit : bool;
      initial_env : env;
      initial_temps : temp_env;
      initial_memory : Memory.Mem.mem;
      context_frontier_1 : Prop;
      context_frontier_2 : Prop;
      context_frontier_3 : Prop;
      installed_frontiers :
        runtime_guard = true ->
        context_frontier_1 /\
        context_frontier_2 /\
        context_frontier_3;
      (** Generic behavior outside the checked guard stays opaque. *)
      opaque_generic_outside_guard : Outcome;
    }.

    Definition extracted_guard (s : State) : bool := runtime_guard s.
    Definition extracted_fast_path_precondition (s : State) : Prop :=
      context_frontier_1 s /\
        context_frontier_2 s /\
        context_frontier_3 s.

    Definition execute_body (body : statement) (s : State) : COutcome :=
      execute_body_at body
        (initial_env s) (initial_temps s) (initial_memory s).

    Definition extracted_specialized (s : State) : Outcome :=
      selected_macro (oparg_low_bit s)
        (execute_body
          (fn_body (ciap_fast_function extracted_checked_clight_pair)) s).

    Definition extracted_selected_generic (s : State) : Outcome :=
      selected_macro (oparg_low_bit s)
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
        exact (GuardSelectedLoadAttrClightCertificate.extracted_action_execution_agreement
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
End LoadAttrClassExtracted.

Print Assumptions
  LoadAttrClassExtracted.extracted_conditional_contextual_refinement.

(** Capability-parameterized intermediate proof bridges. *)
(** capability-bridge-plan-sha256: 142aee2f76620f0892a08742010a444572ad6120e72e0953e215e5b705c5824b *)
Definition proof_binding_capability_bridge_plan_sha256 : string :=
  "142aee2f76620f0892a08742010a444572ad6120e72e0953e215e5b705c5824b".
Definition proof_binding_capability_bridge_sha256s : list string :=
  ["e7961303de55461adf1cc7c9f64b9e7b0a45616d30395eb7a294df2ff0067b9e"; "f174cc4898d3ce3a591e6fd9bb27a2d6200f3662442f38d6750159a2cbdefe1f"; "6777d16afcfcc4cc7911cf7cb8007d07e53348de83052e746aea4803f302c79a"; "e9681721a4e2b484f6f8e9cc9c800fb662b0b4a3c3c1a7526195bebe3cf2be6f"].
(** capability-bridge: guard-sufficiency <- contract-establishes-action-domain; schema=proof-bridge.capability-conjunction.v1; sha256=e7961303de55461adf1cc7c9f64b9e7b0a45616d30395eb7a294df2ff0067b9e *)
(** capability-bridge: fast-generic-agreement <- cache-stability-or-invalidation,installer-establishes-cache-invariant; schema=proof-bridge.capability-conjunction.v1; sha256=f174cc4898d3ce3a591e6fd9bb27a2d6200f3662442f38d6750159a2cbdefe1f *)
(** capability-bridge: effect-free-deopt <- direct; schema=proof-bridge.capability-conjunction.v1; sha256=6777d16afcfcc4cc7911cf7cb8007d07e53348de83052e746aea4803f302c79a *)
(** capability-bridge: conditional-dispatch-refinement <- effect-free-deopt,fast-generic-agreement,guard-sufficiency; schema=proof-bridge.conditional-dispatch.v1; sha256=e9681721a4e2b484f6f8e9cc9c800fb662b0b4a3c3c1a7526195bebe3cf2be6f *)
Definition extracted_capability_bridge_composition :=
  @CPythonEffectBridges.typed_conditional_contextual_refinement.

(** Goal-directed proof binding.  The hash is computed after erasing opcode, family, uop, helper, and provenance names. *)
(** Automatically synthesized stateful extraction adapter. *)
(** automatic-adapter-schema: effect-ir.semantic-atoms.v1 *)
(** automatic-adapter-sha256: 940a2d593061d793fcfee1bc925ee23b1f0270f3d03331f413f99b70b372e56b *)
(** adapter-effect-ir-sha256: f6c52b117064e61b6390ccc417db50344b7f424ad26eb6174774b78199c24cbc *)
(** semantic-binding-ir-sha256: f9b9b18979c89135693291f793477fdc8505bf484e334b485a4b387ed5faeba3 *)
(** typed-layout-ir-sha256: 2d69db83c3fa5923fbbc41ac9340f597f69ba5996e5f38feed56f6899378865c *)
(** semantic-contract-id: structural-blueprint.c9b66e6bcef57b00b7fa.v1 *)
(** semantic-contract-sha256: c9b66e6bcef57b00b7fa9cc36c9d21b033b18eaf9c8caed5ad8de7b6199ea44e *)
(** proof-schema: proof-schema.conditional-dispatch.v1 *)
(** proof-goal-sha256: 58e32ec52a0bd513be63789ee7d34f74039cbb5b9af9d1e20c41437cf2ad69b6 *)
Definition extracted_goal_directed_composition :=
  CPythonSpecialization.conditional_contextual_refinement.
