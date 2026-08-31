(** The specialization installation path was checked against Python/specialize.c:1793 (specialize_py_call). *)
From CRIS.cpython_common Require Import Specialization.
(** Generated from [CALL_PY_EXACT_ARGS] in CPython
    3.16.0a0 (87b120fdb58afd8f7cb79daa87122334e295b70c).  Only the generic C
    branch selected by the extracted installer/runtime guards is retained.
    The Clight quotient observes callable/arguments, frame linkage, caller
    stack consumption, return offset, recursion, exception/outcome, trace,
    temporary environment and memory.  General calls retain the shared frame
    provider as an opaque external execution on both sides.  Unselected
    generic behavior is opaque. *)
From Stdlib Require Import Bool List String ZArith Lia.
From compcert Require Import Clight ClightBigstep Events Memory.
From CRIS.cpython_common Require Import Specialization.
From CRISCompCert Require Import CompCertIdenticalActionObservation
  CompCertVersionedCacheObservation.
From ClightGenerated Require Import GuardSelectedCallVersionCacheClightCertificate
  GuardSelectedCallExactFrameClightCertificate.

Import ListNotations.
Open Scope string_scope.
Open Scope Z_scope.

(** Kernel-visible lower obligations selected from EffectIR. *)
Definition proof_binding_required_guard_obligations :
    list (CPythonEffectBridges.LowerObligationKind
      CPythonEffectBridges.GuardStage) :=
  nil.
Definition proof_binding_required_fast_obligations :
    list (CPythonEffectBridges.LowerObligationKind
      CPythonEffectBridges.FastStage) :=
  CPythonEffectBridges.CacheStabilityOrInvalidation :: CPythonEffectBridges.CounterTransitionSafety :: CPythonEffectBridges.FrameEntrySafety :: CPythonEffectBridges.InstallerEstablishesCacheInvariant :: CPythonEffectBridges.SelectorOrderAgreement :: nil.
Definition proof_binding_required_deopt_obligations :
    list (CPythonEffectBridges.LowerObligationKind
      CPythonEffectBridges.DeoptStage) :=
  nil.
Module CallPyExactArgsExtracted.

  Definition proof_binding_source_rule_sha256 : string :=
    "2e122b5cc65e65655fb176045273716437088a3ab2c7055dacfbf6055c742cfa".
  Definition proof_binding_fast_action_kind : string :=
    "macro".
  Definition proof_binding_fast_action_uop : string :=
    "macro:CALL_PY_EXACT_ARGS".
  Definition proof_binding_fast_action_helper : string :=
    "".
  Definition proof_binding_fast_action_operation : string :=
    "".
  Definition proof_binding_fast_action_body_sha256 : string :=
    "88228b2c1229b318e14b11638a52403ed1a6c9ec486f409d796210ea5e49e8df".
  Definition proof_binding_action_precondition_facts_sha256 : string :=
    "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945".
  Definition proof_binding_guard_facts_sha256 : string :=
    "59e95496e9b5421e54f00d9b84e40541f2263bd587301fa59dca7e7d843ca7be".
  Definition proof_binding_macro_parts_sha256 : string :=
    "a8d61f1c3ea799e2fb712ebdb3df960e732aea48ace74c7e552e05e01f705be2".
  Definition proof_binding_state_counter_access_facts_sha256 : string :=
    "2a53bc8c02802867e864b5ec5796d1ec7da36af6d5c24c85cff400ca4e10b21c".
  Definition proof_binding_predicate_semantic_ids : list string :=
    [].
  Definition proof_binding_predicate_semantic_sha256s : list string :=
    [].
  Definition proof_binding_predicate_semantic_contexts : list string :=
    [].
  Definition proof_binding_predicate_semantics_sha256 : string :=
    "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945".
  Definition proof_binding_fact_provenance_sha256 : string :=
    "ea574357f98754173d3b0f8a10bbc9b035d0396b037e40bcaa10795ddbad6b59".

  Definition source_version : string :=
    "3.16.0a0".
  Definition source_commit : string := "87b120fdb58afd8f7cb79daa87122334e295b70c".
  Definition source_file : string := "Python/bytecodes.c".
  Definition source_line : nat := 4653.
  Definition opcode_name : string := "CALL_PY_EXACT_ARGS".
  Definition opcode_number : nat := 164.
  Definition family_name : string := "CALL".
  Definition deopt_target : string := "CALL".
  Definition generic_path_semantic_sha256 : string :=
    "63d2962a2da1f60930d8d67393523be8be9a223f42b371a5e5cc6bd594739ddc".
  Definition generic_path_binding_sha256 : string :=
    "58fe257c648ab09daf53cfb84b41cdc73a242685a341216c68b83872e0bd330d".
  Definition generic_path_source_content_sha256 : string :=
    "c26987249e11039c1a53978606254844f6a2ed5795d2c335a13c27c1bb7f6a28".
  Definition compcert_evidence_id : string :=
    "56c7b59a5e06f9684616e92bcc5a58b6b4a7741d47cdc3ff99d28d35fc11650c".
  Definition cache_ir_semantic_sha256 : string :=
    "5c696a22314537356a4295ee5f5ce856edde51b1617eaa05ce68719f0645104b".
  Definition frame_ir_semantic_sha256 : string :=
    "e9e09a33edf50d646adc575da3a1b8cb6e7ccd1ad352f440d856246a6c3639cf".
  Definition frame_observation_model_id : string :=
    "cpython.call.exact-frame-selected-observable-transition.v1".

  Definition cache_reachable_state : Type :=
    GuardSelectedCallVersionCacheClightCertificate.extracted_call_version_cache_reachable_state.
  Definition cache_lifecycle_receipt :=
    GuardSelectedCallVersionCacheClightCertificate.extracted_call_version_cache_reachable_lifecycle.
  Definition cache_cached_version :=
    GuardSelectedCallVersionCacheClightCertificate.extracted_call_version_cache_cached.
  Definition cache_live_version :=
    GuardSelectedCallVersionCacheClightCertificate.extracted_call_version_cache_live.
  Definition cache_current_fields :=
    GuardSelectedCallVersionCacheClightCertificate.extracted_call_version_cache_current_fields.
  Definition cache_initial_memory :=
    GuardSelectedCallVersionCacheClightCertificate.extracted_call_version_cache_memory.
  Definition cache_guard_heap_receipt :=
    GuardSelectedCallVersionCacheClightCertificate.extracted_call_version_cache_guard_heap_equivalence.
  Definition frame_transfer_clight_ge : genv :=
    GuardSelectedCallExactFrameClightCertificate.extracted_guard_selected_call_exact_frame_globalenv.
  Definition extracted_fast_function : Clight.function :=
    GuardSelectedCallExactFrameClightCertificate.extracted_fast_call_exact_frame_function.
  Definition extracted_selected_generic_function : Clight.function :=
    GuardSelectedCallExactFrameClightCertificate.extracted_generic_call_exact_frame_function.
  Definition frame_transfer_projection :=
    GuardSelectedCallExactFrameClightCertificate.extracted_call_exact_frame_projection.
  Definition recursion_entry_normalization :=
    GuardSelectedCallExactFrameClightCertificate.extracted_call_exact_frame_recursion_normalization.

  Record CObservation : Type := {
    observed_trace : Events.trace;
    observed_temps : temp_env;
    observed_memory : Memory.Mem.mem;
    observed_outcome : ClightBigstep.outcome;
  }.

  Definition Outcome : Type := CObservation -> Prop.

  Record State : Type := {
    runtime_selector_guard : bool;
    (** The state contains the concrete CompCert heap loads established by
        installation or clear-before-mutation execution. *)
    cache_runtime_state : cache_reachable_state;
    recursion_remaining : Z;
    initial_env : env;
    initial_temps : temp_env;
    (** The generic opcode outside the guard-selected source slice is not
        parsed or assigned the selected branch's semantics. *)
    opaque_generic_outside_guard : Outcome;
  }.

  Definition cached_version (s : State) : Z :=
    cache_cached_version (cache_runtime_state s).

  Definition live_version (s : State) : Z :=
    cache_live_version (cache_runtime_state s).

  Definition live_default_vectorcall (s : State) : Z :=
    match cache_current_fields (cache_runtime_state s) with
    | value :: _ => value
    | [] => 0
    end.

  Definition execute_function
      (function : Clight.function) (s : State) : Outcome :=
    fun observation =>
      ClightBigstep.exec_stmt Clight.function_entry2 frame_transfer_clight_ge
        (initial_env s) (initial_temps s)
        (cache_initial_memory (cache_runtime_state s))
        (Clight.fn_body function)
        (observed_trace observation)
        (observed_temps observation)
        (observed_memory observation)
        (observed_outcome observation).

  Definition extracted_guard (s : State) : bool :=
    runtime_selector_guard s &&
      (version_cache_guard (cached_version s) (live_version s) &&
       Z.ltb 1 (recursion_remaining s)).

  Definition selected_generic_guard (s : State) : bool :=
    runtime_selector_guard s &&
      (Z.eqb (live_default_vectorcall s) 1 &&
       Z.ltb 1 (recursion_remaining s)).

  Definition extracted_fast_path_precondition (s : State) : Prop :=
    runtime_selector_guard s = true /\
    live_default_vectorcall s = 1 /\
    1 < recursion_remaining s.

  Definition extracted_specialized (s : State) : Outcome :=
    execute_function extracted_fast_function s.
  Definition extracted_selected_generic (s : State) : Outcome :=
    execute_function extracted_selected_generic_function s.
  Definition extracted_generic (s : State) : Outcome :=
    if selected_generic_guard s
    then extracted_selected_generic s
    else opaque_generic_outside_guard s.
  Definition extracted_deopt (s : State) : State := s.
  Definition contextual_refinement (left right : Outcome) : Prop :=
    forall observation, left observation <-> right observation.

  Lemma extracted_live_default_vectorcall_selected :
    forall s,
      extracted_guard s = true ->
      live_default_vectorcall s = 1.
  Proof.
    intros s Hguard.
    unfold extracted_guard in Hguard.
    apply Bool.andb_true_iff in Hguard as [_ Hrest].
    apply Bool.andb_true_iff in Hrest as [Hversion _].
    pose proof ((proj1 (cache_guard_heap_receipt
      (cache_runtime_state s))) Hversion) as Hheap_version.
    pose proof ((proj2 (cache_guard_heap_receipt
      (cache_runtime_state s))) Hheap_version) as Hversion_from_heap.
    pose proof (cache_lifecycle_receipt
      (cache_runtime_state s) Hversion_from_heap) as Hfields.
    unfold live_default_vectorcall, cache_current_fields.
    rewrite Hfields. reflexivity.
  Qed.

  Theorem extracted_guard_sufficient :
    forall s,
      extracted_guard s = true ->
      extracted_fast_path_precondition s.
  Proof.
    intros s Hguard.
    unfold extracted_guard in Hguard.
    apply Bool.andb_true_iff in Hguard as [Hselector Hrest].
    apply Bool.andb_true_iff in Hrest as [Hversion Hremaining].
    split; [exact Hselector|].
    split.
    - apply extracted_live_default_vectorcall_selected.
      unfold extracted_guard.
      apply Bool.andb_true_iff. split; [exact Hselector|].
      apply Bool.andb_true_iff. split;
        [exact Hversion|exact Hremaining].
    - apply Z.ltb_lt. exact Hremaining.
  Qed.

  Lemma extracted_selected_generic_guard_true :
    forall s,
      extracted_guard s = true ->
      selected_generic_guard s = true.
  Proof.
    intros s Hguard.
    pose proof (extracted_guard_sufficient s Hguard)
      as [Hselector [Hvectorcall Hremaining]].
    unfold selected_generic_guard.
    apply Bool.andb_true_iff. split; [exact Hselector|].
    apply Bool.andb_true_iff. split.
    - apply Z.eqb_eq. exact Hvectorcall.
    - apply Z.ltb_lt. exact Hremaining.
  Qed.

  Theorem extracted_source_recursion_step :
    forall s slow_check_result,
      extracted_guard s = true ->
      direct_guarded_recursion_entry (recursion_remaining s) =
      checked_guarded_recursion_entry
        (recursion_remaining s) slow_check_result.
  Proof.
    intros s slow_check_result Hguard.
    apply extracted_guard_sufficient in Hguard as [_ [_ Hremaining]].
    exact (recursion_entry_normalization
      (recursion_remaining s) slow_check_result Hremaining).
  Qed.

  Theorem extracted_guard_selected_generic_route :
    forall s,
      extracted_guard s = true ->
      contextual_refinement
        (extracted_selected_generic s) (extracted_generic s).
  Proof.
    intros s Hguard observation.
    unfold extracted_generic.
    rewrite (extracted_selected_generic_guard_true s Hguard).
    reflexivity.
  Qed.

  Theorem extracted_refinement :
    forall s,
      extracted_guard s = true ->
      contextual_refinement
        (extracted_specialized s) (extracted_generic s).
  Proof.
    intros s Hguard observation.
    eapply iff_trans.
    - unfold extracted_specialized, extracted_selected_generic,
        execute_function.
      exact (frame_transfer_projection
        Clight.function_entry2 frame_transfer_clight_ge
        (initial_env s) (initial_temps s)
        (cache_initial_memory (cache_runtime_state s))
        (observed_trace observation)
        (observed_temps observation)
        (observed_memory observation)
        (observed_outcome observation)).
    - exact (extracted_guard_selected_generic_route
        s Hguard observation).
  Qed.

  Theorem extracted_deopt_preservation :
    forall s,
      extracted_guard s = false ->
      contextual_refinement
        (extracted_generic (extracted_deopt s))
        (extracted_generic s).
  Proof. intros s _ observation; reflexivity. Qed.

  Definition extracted_semantics : CPythonSpecialization.Semantics :=
    {| CPythonSpecialization.State := State;
       CPythonSpecialization.Outcome := Outcome;
       CPythonSpecialization.guard := extracted_guard;
       CPythonSpecialization.fast_path_precondition :=
         extracted_fast_path_precondition;
       CPythonSpecialization.specialized := extracted_specialized;
       CPythonSpecialization.generic := extracted_generic;
       CPythonSpecialization.deopt := extracted_deopt;
       CPythonSpecialization.contextual_refinement := contextual_refinement |}.

  Definition extracted_proof_obligations :
      CPythonSpecialization.ProofObligations extracted_semantics.
  Proof.
    apply (CPythonEffectBridges.assemble_selected_stage_obligations
      proof_binding_required_guard_obligations
      proof_binding_required_fast_obligations
      proof_binding_required_deopt_obligations).
    - exact extracted_guard_sufficient.
    - exact extracted_refinement.
    - exact extracted_deopt_preservation.
  Defined.

  Definition extracted_dispatch (s : State) : Outcome :=
    CPythonSpecialization.dispatch extracted_semantics s.

  Theorem extracted_conditional_contextual_refinement :
    forall s,
      contextual_refinement
        (extracted_dispatch s)
        (extracted_generic s).
  Proof.
    intros s.
    exact (CPythonSpecialization.conditional_contextual_refinement
      extracted_semantics extracted_proof_obligations s).
  Qed.

  Theorem extracted_dispatch_matches_generic :
    forall s,
      contextual_refinement
        (extracted_dispatch s)
        (extracted_generic s).
  Proof. exact extracted_conditional_contextual_refinement. Qed.
End CallPyExactArgsExtracted.

Print Assumptions CallPyExactArgsExtracted.extracted_live_default_vectorcall_selected.
Print Assumptions CallPyExactArgsExtracted.extracted_guard_sufficient.
Print Assumptions CallPyExactArgsExtracted.extracted_source_recursion_step.
Print Assumptions CallPyExactArgsExtracted.extracted_refinement.
Print Assumptions CallPyExactArgsExtracted.extracted_deopt_preservation.
Print Assumptions
  CallPyExactArgsExtracted.extracted_conditional_contextual_refinement.
Print Assumptions CallPyExactArgsExtracted.extracted_dispatch_matches_generic.

From CRIS.common Require Import CRIS.

Module CallPyExactArgsExtractedRelationCRISProof.
  Definition Input : Type := CallPyExactArgsExtracted.State.
  Definition Observation : Type := CallPyExactArgsExtracted.CObservation.
  Definition Query : Type := Input * Observation.
  Definition Output : Type := unit.
  Definition dispatch_sig :=
    fnsig "CPython.specialization.rule-local.observe"
      (fntyp Query Output).

  Module Generic. Section Generic.
    Context `{!crisG Γ Σ α β τ _S _I}.
    Definition scopes : list string := [].
    Definition run (query : Query) : itree crisE Output :=
      let '(input, observation) := query in
      guarantee (CallPyExactArgsExtracted.extracted_generic input observation);;;
      Ret tt.
    Definition fnsems : fnsemmap :=
      {[fid dispatch_sig #
        (msk_scp scopes msk_true, (None, cfunU dispatch_sig run))]}.
    Program Definition smod : SMod.t := {|
      SMod.scopes := scopes;
      SMod.fnsems := fnsems;
      SMod.initial_st := ∅;
    |}.
    Solve All Obligations with mod_tac.
    Definition t : Mod.t := SMod.to_mod ∅ smod.
  End Generic. End Generic.

  Module Specialized. Section Specialized.
    Context `{!crisG Γ Σ α β τ _S _I}.
    Definition scopes : list string := [].
    Definition run (query : Query) : itree crisE Output :=
      let '(input, observation) := query in
      guarantee (CallPyExactArgsExtracted.extracted_dispatch input observation);;;
      Ret tt.
    Definition fnsems : fnsemmap :=
      {[fid dispatch_sig #
        (msk_scp scopes msk_true, (None, cfunU dispatch_sig run))]}.
    Program Definition smod : SMod.t := {|
      SMod.scopes := scopes;
      SMod.fnsems := fnsems;
      SMod.initial_st := ∅;
    |}.
    Solve All Obligations with mod_tac.
    Definition t : Mod.t := SMod.to_mod ∅ smod.
  End Specialized. End Specialized.

  Section Proof.
  Context `{!crisG Γ Σ α β τ _S _I}.
  Local Notation GMod := Generic.t.
  Local Notation SMod := Specialized.t.
  Local Definition IstFull :=
    IstProd (IstSB GMod.(Mod.scopes) IstTrue) IstEq.

  Lemma simF :
    ⊢ ISim.sim_fun open GMod SMod IstFull (fid dispatch_sig).
  Proof.
    cStartFunSim.
    unfold Generic.run, Specialized.run.
    destruct Any.downcast as [[input observation]|] eqn:Hdowncast;
      cStepsS; des_ifs.
    cStepsT.
    cForceS. iSplit.
    - iPureIntro.
      exact (proj1
        (CallPyExactArgsExtracted.extracted_conditional_contextual_refinement
          input observation) GRT).
    - cStepsS.
      cStep. iSplit; et.
  Qed.

  Lemma sim : ⊢ ISim.t open GMod SMod IstFull.
  Proof.
    cStartModSim.
    try (unfold GMod, Generic.t, SMod.to_mod, Generic.smod,
        Generic.fnsems; mod_tac).
    - iIntros "_". unfold IstFull, IstProd.
      repeat (iExists ∅). ss.
    - iApply simF.
  Qed.

  Theorem relation_rule_local_ctx_refines : ⊢ ctx_refines SMod GMod.
  Proof. iApply main_adequacy; iApply sim. Qed.
  End Proof.
End CallPyExactArgsExtractedRelationCRISProof.

Print Assumptions CallPyExactArgsExtractedRelationCRISProof.relation_rule_local_ctx_refines.

(** Capability-parameterized intermediate proof bridges. *)
(** capability-bridge-plan-sha256: 180a2706f397be2e36de6168428135b643bfdf8bc6bd9cee40eef2aff10923ba *)
Definition proof_binding_capability_bridge_plan_sha256 : string :=
  "180a2706f397be2e36de6168428135b643bfdf8bc6bd9cee40eef2aff10923ba".
Definition proof_binding_capability_bridge_sha256s : list string :=
  ["e35e405e9797411ee8a2a3f161f0089e64cba32d5494661d76e6c6be1827a35d"; "5949cd9601ff7b3ac7fa00b250fb53b4a653c7be6fd01da60af97363ea9636f4"; "6777d16afcfcc4cc7911cf7cb8007d07e53348de83052e746aea4803f302c79a"; "8670fa12f64f91e2c9d13f96e92d6a6869a30e0c8bde06f5e3d232a511da09c7"].
(** capability-bridge: guard-sufficiency <- direct; schema=proof-bridge.capability-conjunction.v1; sha256=e35e405e9797411ee8a2a3f161f0089e64cba32d5494661d76e6c6be1827a35d *)
(** capability-bridge: fast-generic-agreement <- cache-stability-or-invalidation,counter-transition-safety,frame-entry-safety,installer-establishes-cache-invariant,selector-order-agreement; schema=proof-bridge.capability-conjunction.v1; sha256=5949cd9601ff7b3ac7fa00b250fb53b4a653c7be6fd01da60af97363ea9636f4 *)
(** capability-bridge: effect-free-deopt <- direct; schema=proof-bridge.capability-conjunction.v1; sha256=6777d16afcfcc4cc7911cf7cb8007d07e53348de83052e746aea4803f302c79a *)
(** capability-bridge: conditional-dispatch-refinement <- effect-free-deopt,fast-generic-agreement,guard-sufficiency; schema=proof-bridge.conditional-dispatch.v1; sha256=8670fa12f64f91e2c9d13f96e92d6a6869a30e0c8bde06f5e3d232a511da09c7 *)
Definition extracted_capability_bridge_composition :=
  @CPythonEffectBridges.typed_conditional_contextual_refinement.

(** Goal-directed proof binding.  The hash is computed after erasing opcode, family, uop, helper, and provenance names. *)
(** Automatically synthesized stateful extraction adapter. *)
(** automatic-adapter-schema: effect-ir.semantic-atoms.v1 *)
(** automatic-adapter-sha256: fd27ccf4be26dcfdba0b40d9d49a1f0c63f5a8fe43a469384fbb0a601d7e861c *)
(** adapter-effect-ir-sha256: b540523daf5031ec2f2093858fbb87151c1e07f8908a73329346d786291a2fdc *)
(** semantic-binding-ir-sha256: 24f0624f2e140ff281489e4d2433e8999ec249462e5c1d8474fe399212f8bae3 *)
(** typed-layout-ir-sha256: 32ea95064259cb2417f2696943ea0943082e98a3c9043be09b89e2c3edd32f35 *)
(** semantic-contract-id: structural-blueprint.6a920353afc5e46ca3ca.v1 *)
(** semantic-contract-sha256: 6a920353afc5e46ca3ca5341c3f9f4a99899d2581533c3c5ab0d60b400fa6c61 *)
(** proof-schema: proof-schema.conditional-dispatch.v1 *)
(** proof-goal-sha256: 50252381db0a55a3a6d0c1f70f524e6a2e493310cafc0936bb4a5074bc16c3f7 *)
Definition extracted_goal_directed_composition :=
  CPythonSpecialization.conditional_contextual_refinement.
