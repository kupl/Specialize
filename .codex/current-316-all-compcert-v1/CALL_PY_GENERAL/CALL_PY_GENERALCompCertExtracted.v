(** The specialization installation path was checked against Python/specialize.c:1793 (specialize_py_call). *)
From CRIS.cpython_common Require Import Specialization.
(** Generated from [CALL_PY_GENERAL] in CPython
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
  GuardSelectedCallGeneralFrameClightCertificate.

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
  CPythonEffectBridges.CacheStabilityOrInvalidation :: CPythonEffectBridges.CounterTransitionSafety :: CPythonEffectBridges.ExceptionObservationPreservation :: CPythonEffectBridges.FrameEntrySafety :: CPythonEffectBridges.InstallerEstablishesCacheInvariant :: CPythonEffectBridges.SelectorOrderAgreement :: nil.
Definition proof_binding_required_deopt_obligations :
    list (CPythonEffectBridges.LowerObligationKind
      CPythonEffectBridges.DeoptStage) :=
  nil.
Module CallPyGeneralExtracted.

  Definition proof_binding_source_rule_sha256 : string :=
    "43f72a9440deb22bdbf388879a256e7b235fbfc09d54d0ae498ced2e8703fcce".
  Definition proof_binding_fast_action_kind : string :=
    "macro".
  Definition proof_binding_fast_action_uop : string :=
    "macro:CALL_PY_GENERAL".
  Definition proof_binding_fast_action_helper : string :=
    "".
  Definition proof_binding_fast_action_operation : string :=
    "".
  Definition proof_binding_fast_action_body_sha256 : string :=
    "7bb73e9d15b0722e928c1a950c9f2ccad38266a60125a9a8936ee583549c382e".
  Definition proof_binding_action_precondition_facts_sha256 : string :=
    "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945".
  Definition proof_binding_guard_facts_sha256 : string :=
    "370c823982cc90a3c98641f887456451bdaece9e3a0ea64cf5a2d67974339719".
  Definition proof_binding_macro_parts_sha256 : string :=
    "91ad81d3b30eb4df9c86b666eed19cfb454394397d6bd3f716f834432026bb1f".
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
    "3b357f31a1dd5f1b71f3db492c669bcec45d0f6497b6ce759b4417af0c21eddd".

  Definition source_version : string :=
    "3.16.0a0".
  Definition source_commit : string := "87b120fdb58afd8f7cb79daa87122334e295b70c".
  Definition source_file : string := "Python/bytecodes.c".
  Definition source_line : nat := 4490.
  Definition opcode_name : string := "CALL_PY_GENERAL".
  Definition opcode_number : nat := 165.
  Definition family_name : string := "CALL".
  Definition deopt_target : string := "CALL".
  Definition generic_path_semantic_sha256 : string :=
    "b1322eb895230c2feca613806c8907b69a0af65debd5f2a03c318a0db7e92d45".
  Definition generic_path_binding_sha256 : string :=
    "768e121583290ba50abc41c8d62eea2107ba306046c45c90607dbb58c50ae9c8".
  Definition generic_path_source_content_sha256 : string :=
    "ea16d09adef1ff9fc7dc0199d4d2875c3a775c570ad68c082e0aae4b1810adfc".
  Definition compcert_evidence_id : string :=
    "6f0cb7eb65499db67f6ca960084e72dfe06d940b87a133f8515283fb8df9efcb".
  Definition cache_ir_semantic_sha256 : string :=
    "5a3c83d9bfcd6e6621b167f5998262a23edaa0b9059d4571eb4a1476cbef8551".
  Definition frame_ir_semantic_sha256 : string :=
    "a8606157626149e604cf2dfef53ad2d759b0ba38e174533ca838e33f452bc066".
  Definition frame_observation_model_id : string :=
    "cpython.call.general-frame-shared-provider-full-clight-observation.v1".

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
    GuardSelectedCallGeneralFrameClightCertificate.extracted_guard_selected_call_general_frame_globalenv.
  Definition extracted_fast_function : Clight.function :=
    GuardSelectedCallGeneralFrameClightCertificate.extracted_fast_call_general_frame_function.
  Definition extracted_selected_generic_function : Clight.function :=
    GuardSelectedCallGeneralFrameClightCertificate.extracted_generic_call_general_frame_function.
  Definition frame_transfer_projection :=
    GuardSelectedCallGeneralFrameClightCertificate.extracted_call_general_frame_projection.
  Definition recursion_entry_normalization :=
    GuardSelectedCallGeneralFrameClightCertificate.extracted_call_general_frame_recursion_normalization.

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
End CallPyGeneralExtracted.

Print Assumptions CallPyGeneralExtracted.extracted_live_default_vectorcall_selected.
Print Assumptions CallPyGeneralExtracted.extracted_guard_sufficient.
Print Assumptions CallPyGeneralExtracted.extracted_source_recursion_step.
Print Assumptions CallPyGeneralExtracted.extracted_refinement.
Print Assumptions CallPyGeneralExtracted.extracted_deopt_preservation.
Print Assumptions
  CallPyGeneralExtracted.extracted_conditional_contextual_refinement.
Print Assumptions CallPyGeneralExtracted.extracted_dispatch_matches_generic.

From CRIS.common Require Import CRIS.

Module CallPyGeneralExtractedRelationCRISProof.
  Definition Input : Type := CallPyGeneralExtracted.State.
  Definition Observation : Type := CallPyGeneralExtracted.CObservation.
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
      guarantee (CallPyGeneralExtracted.extracted_generic input observation);;;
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
      guarantee (CallPyGeneralExtracted.extracted_dispatch input observation);;;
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
        (CallPyGeneralExtracted.extracted_conditional_contextual_refinement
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
End CallPyGeneralExtractedRelationCRISProof.

Print Assumptions CallPyGeneralExtractedRelationCRISProof.relation_rule_local_ctx_refines.

(** Capability-parameterized intermediate proof bridges. *)
(** capability-bridge-plan-sha256: 5bc25f34a3bd2c52917c84be9c3a4610ad0203db45f7624fd00ddee3d5e812de *)
Definition proof_binding_capability_bridge_plan_sha256 : string :=
  "5bc25f34a3bd2c52917c84be9c3a4610ad0203db45f7624fd00ddee3d5e812de".
Definition proof_binding_capability_bridge_sha256s : list string :=
  ["e35e405e9797411ee8a2a3f161f0089e64cba32d5494661d76e6c6be1827a35d"; "3bb7764d6f99188a14853eb4c16fa62ae21327031eb51f94676bef6000dedfad"; "6777d16afcfcc4cc7911cf7cb8007d07e53348de83052e746aea4803f302c79a"; "bfbfe906a83aec5e8a54bfcde6fad16811efcb75db42991532595f99316207e0"].
(** capability-bridge: guard-sufficiency <- direct; schema=proof-bridge.capability-conjunction.v1; sha256=e35e405e9797411ee8a2a3f161f0089e64cba32d5494661d76e6c6be1827a35d *)
(** capability-bridge: fast-generic-agreement <- cache-stability-or-invalidation,counter-transition-safety,exception-observation-preservation,frame-entry-safety,installer-establishes-cache-invariant,selector-order-agreement; schema=proof-bridge.capability-conjunction.v1; sha256=3bb7764d6f99188a14853eb4c16fa62ae21327031eb51f94676bef6000dedfad *)
(** capability-bridge: effect-free-deopt <- direct; schema=proof-bridge.capability-conjunction.v1; sha256=6777d16afcfcc4cc7911cf7cb8007d07e53348de83052e746aea4803f302c79a *)
(** capability-bridge: conditional-dispatch-refinement <- effect-free-deopt,fast-generic-agreement,guard-sufficiency; schema=proof-bridge.conditional-dispatch.v1; sha256=bfbfe906a83aec5e8a54bfcde6fad16811efcb75db42991532595f99316207e0 *)
Definition extracted_capability_bridge_composition :=
  @CPythonEffectBridges.typed_conditional_contextual_refinement.

(** Goal-directed proof binding.  The hash is computed after erasing opcode, family, uop, helper, and provenance names. *)
(** Automatically synthesized stateful extraction adapter. *)
(** automatic-adapter-schema: effect-ir.semantic-atoms.v1 *)
(** automatic-adapter-sha256: 7db4d8faad058691925549fd1cc75cb19b6ec6b5c33932a9e80c5c39e0ff3102 *)
(** adapter-effect-ir-sha256: 5e21f18e5dbdb12eb2d8581aa58652a10c9c5bbd614f5801d3a7d35f247e6d9a *)
(** semantic-binding-ir-sha256: fd191473153ef8745ba10a0b8dbad23abb87db1b285446501148bff825df3cc7 *)
(** typed-layout-ir-sha256: 80445f132046f81bc761604a54299954691a18080aaa5b14a9ec749bf1d69f5c *)
(** semantic-contract-id: structural-blueprint.baaacfff16313cac0da1.v1 *)
(** semantic-contract-sha256: baaacfff16313cac0da102b70300f2ac0631144ecf1e2081818c79e393989792 *)
(** proof-schema: proof-schema.conditional-dispatch.v1 *)
(** proof-goal-sha256: fe11fbd1964399d7cb0c856273ee8a89cbaf5f548e35451049fc58de3126bebe *)
Definition extracted_goal_directed_composition :=
  CPythonSpecialization.conditional_contextual_refinement.
