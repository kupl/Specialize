(** The specialization installation path was checked against Python/specialize.c:1449 (specialize_load_global_lock_held). *)
From CRIS.cpython_common Require Import Specialization.
(** Generated from [LOAD_GLOBAL_BUILTIN] in CPython
    3.16.0a0 (87b120fdb58afd8f7cb79daa87122334e295b70c). Do not edit. *)
From Stdlib Require Import List String Bool.
From CRIS.cpython_common Require Import Specialization.
From CRIS.cpython_load_global Require Import LoadGlobal.
From CRIS.cpython_load_global.generated Require Import
  LoadGlobalConstructionExtracted__artifact_54098cae6160329385c5.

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
  CPythonEffectBridges.CacheStabilityOrInvalidation :: CPythonEffectBridges.InstallerEstablishesCacheInvariant :: CPythonEffectBridges.SelectorOrderAgreement :: nil.
Definition proof_binding_required_deopt_obligations :
    list (CPythonEffectBridges.LowerObligationKind
      CPythonEffectBridges.DeoptStage) :=
  nil.
Module LoadGlobalBuiltinExtracted__artifact_54098cae6160329385c5.
  Import CPythonLoadGlobal LoadGlobalConstructionExtracted__artifact_54098cae6160329385c5.


  Definition proof_binding_source_rule_sha256 : string :=
    "c59861249908724ed5662da06c8728c193d8d0c2c069b81c794bfe60873aa258".
  Definition proof_binding_fast_action_kind : string :=
    "macro".
  Definition proof_binding_fast_action_uop : string :=
    "macro:LOAD_GLOBAL_BUILTIN".
  Definition proof_binding_fast_action_helper : string :=
    "".
  Definition proof_binding_fast_action_operation : string :=
    "".
  Definition proof_binding_fast_action_body_sha256 : string :=
    "577b5844baab6d3d950151accfb57146b1733ed651727404f5015a02ee03ae17".
  Definition proof_binding_action_precondition_facts_sha256 : string :=
    "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945".
  Definition proof_binding_guard_facts_sha256 : string :=
    "dab167f7873232411512ce71b2864127ebce1be6945b520b549d2bf573931bc9".
  Definition proof_binding_macro_parts_sha256 : string :=
    "176de3418bb7b6390d52c062c6d20d2ef5ff5819ed65c0b8deeab26683095a4d".
  Definition proof_binding_state_counter_access_facts_sha256 : string :=
    "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945".
  Definition proof_binding_predicate_semantic_ids : list string :=
    ["cpython.predicate.exact-dict.v1"].
  Definition proof_binding_predicate_semantic_sha256s : list string :=
    ["957ed8ccbdd3957c0d20140a5aab9245fdc8465c2f23cadb4c617a9a032faf03"].
  Definition proof_binding_predicate_semantic_contexts : list string :=
    ["guard"].
  Definition proof_binding_predicate_semantics_sha256 : string :=
    "384f80743413f240b9980bffa07c596f907314cf190dec33fb45985eff251894".
  Definition proof_binding_fact_provenance_sha256 : string :=
    "dc041a6e2c3efa834a8dbae8d7666cd27c6d50c05c4e5442c970772261488937".

  Definition source_version : string :=
    "3.16.0a0".
  Definition source_commit : string := "87b120fdb58afd8f7cb79daa87122334e295b70c".
  Definition source_file : string := "Python/bytecodes.c".
  Definition source_line : nat := 2361.
  Definition opcode_name : string := "LOAD_GLOBAL_BUILTIN".
  Definition opcode_number : nat := 196.
  Definition family_name : string := "LOAD_GLOBAL".
  Definition deopt_target : string := "LOAD_GLOBAL".
  Definition macro_parts : list string :=
    ["unused/1"; "_GUARD_GLOBALS_VERSION"; "_LOAD_GLOBAL_BUILTINS"; "_PUSH_NULL_CONDITIONAL"].
  Definition guard_uops : list string :=
    ["_GUARD_GLOBALS_VERSION"; "_GUARD_GLOBALS_VERSION"; "_LOAD_GLOBAL_BUILTINS"; "_LOAD_GLOBAL_BUILTINS"; "_LOAD_GLOBAL_BUILTINS"].
  Definition guard_conditions : list string :=
    ["! PyDict_CheckExact ( dict )"; "FT_ATOMIC_LOAD_UINT32_RELAXED ( keys -> dk_version ) != version"; "! PyDict_CheckExact ( dict )"; "FT_ATOMIC_LOAD_UINT32_RELAXED ( keys -> dk_version ) != version"; "res_o == NULL"].
  Definition runtime_exit_classes : list string :=
    ["specialization_guard"; "specialization_guard"; "specialization_guard"; "specialization_guard"; "specialization_guard"; "free_threaded_retry"].
  Definition required_contract : string :=
    "trusted:macro:LOAD_GLOBAL_BUILTIN".

  Definition extracted_kind : LoadGlobalKind := LoadBuiltin.
  Definition extracted_cache
      (input : InstalledInput extracted_kind) : Cache :=
    installed_cache extracted_kind input.
  Definition extracted_state
      (input : InstalledInput extracted_kind) : State :=
    installed_state extracted_kind input.
  Definition extracted_guard
      (input : InstalledInput extracted_kind) : bool :=
    guard_load_global extracted_kind
      (extracted_cache input) (extracted_state input).
  Definition extracted_specialized
      (input : InstalledInput extracted_kind) : Outcome :=
    specialized_load_global extracted_kind
      (extracted_cache input) (extracted_state input).
  (** SourceEffectIR independently binds the
      generic lookup, installer/cache relation, and selected fast action. *)
  Definition generic_path_semantic_sha256 : string :=
    "a87237b45d48d79c47d8d88f231d8ebb3311145c6576df1e71b3bd5d3089a56d".
  Definition generic_path_binding_sha256 : string :=
    "6f6bf1129f06be24b04f09c407fa2577d3018ebab90cc6a47e4f93fc96803593".
  Definition generic_path_source_content_sha256 : string :=
    "8fefad38e7959a18e70cbd61108f5ba57a6e77969624de1c8f6790ca422a7ae3".

  Definition extracted_generic
      (input : InstalledInput extracted_kind) : Outcome :=
    if extracted_guard input
    then extracted_specialized input
    else generic_load_global (extracted_state input).
  Definition extracted_deopt
      (input : InstalledInput extracted_kind) : InstalledInput extracted_kind :=
    input.
  Definition extracted_fast_path_precondition
      (input : InstalledInput extracted_kind) : Prop :=
    fast_path_precondition extracted_kind
      (extracted_cache input) (extracted_state input).

  Theorem extracted_guard_sufficient :
    forall input,
      extracted_guard input = true ->
      extracted_fast_path_precondition input.
  Proof.
    intros input Hguard. apply load_global_guard_sufficient. exact Hguard.
  Qed.

  Theorem extracted_refinement :
    forall input,
      extracted_guard input = true ->
      contextual_refinement
        (extracted_specialized input)
        (extracted_generic input).
  Proof.
    intros input Hguard.
    unfold extracted_generic. rewrite Hguard. reflexivity.
  Qed.

  Theorem extracted_deopt_preservation :
    forall input,
      extracted_guard input = false ->
      contextual_refinement
        (extracted_generic (extracted_deopt input))
        (extracted_generic input).
  Proof. reflexivity. Qed.

  Definition extracted_semantics : CPythonSpecialization.Semantics :=
    {| CPythonSpecialization.State := InstalledInput extracted_kind;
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

  Definition extracted_dispatch
      (input : InstalledInput extracted_kind) : Outcome :=
    dispatch_load_global extracted_kind
      (extracted_cache input) (extracted_state input).

  Theorem extracted_conditional_contextual_refinement :
    forall input,
      contextual_refinement
        (extracted_dispatch input)
        (extracted_generic input).
  Proof.
    intros input.
    unfold extracted_dispatch, dispatch_load_global, extracted_generic,
      extracted_guard, extracted_specialized.
    destruct (guard_load_global extracted_kind
      (extracted_cache input) (extracted_state input)); reflexivity.
  Qed.

  Theorem extracted_dispatch_matches_generic :
    forall input, CPythonSpecialization.dispatch extracted_semantics input = generic_load_global (extracted_state input).
  Proof.
    intros input.
    change ((if extracted_guard input
      then extracted_specialized input
      else extracted_generic (extracted_deopt input)) =
      generic_load_global (extracted_state input)).
    destruct (extracted_guard input) eqn:Hguard.
    - unfold extracted_specialized.
      apply load_global_refinement.
      + apply source_installation_sound.
      + exact Hguard.
    - unfold extracted_deopt, extracted_generic.
      rewrite Hguard. reflexivity.
  Qed.
End LoadGlobalBuiltinExtracted__artifact_54098cae6160329385c5.

Print Assumptions LoadGlobalBuiltinExtracted__artifact_54098cae6160329385c5.extracted_guard_sufficient.
Print Assumptions LoadGlobalBuiltinExtracted__artifact_54098cae6160329385c5.extracted_refinement.
Print Assumptions LoadGlobalBuiltinExtracted__artifact_54098cae6160329385c5.extracted_deopt_preservation.
Print Assumptions
  LoadGlobalBuiltinExtracted__artifact_54098cae6160329385c5.extracted_conditional_contextual_refinement.
Print Assumptions LoadGlobalBuiltinExtracted__artifact_54098cae6160329385c5.extracted_dispatch_matches_generic.

(** Capability-parameterized intermediate proof bridges. *)
(** capability-bridge-plan-sha256: acd6d60a68df073a8326615da0fe1d72dc6db86045c9f1b2c43def4a1215dddb *)
Definition proof_binding_capability_bridge_plan_sha256 : string :=
  "acd6d60a68df073a8326615da0fe1d72dc6db86045c9f1b2c43def4a1215dddb".
Definition proof_binding_capability_bridge_sha256s : list string :=
  ["e35e405e9797411ee8a2a3f161f0089e64cba32d5494661d76e6c6be1827a35d"; "0dcf5725117095f3e78ce63af386bd8a9449a73ed1099bdbfed04e8ccf17b990"; "6777d16afcfcc4cc7911cf7cb8007d07e53348de83052e746aea4803f302c79a"; "4baf532ef5f2216259cae0cd16812489ab1412e5db94377590076db12777dd58"].
(** capability-bridge: guard-sufficiency <- direct; schema=proof-bridge.capability-conjunction.v1; sha256=e35e405e9797411ee8a2a3f161f0089e64cba32d5494661d76e6c6be1827a35d *)
(** capability-bridge: fast-generic-agreement <- cache-stability-or-invalidation,installer-establishes-cache-invariant,selector-order-agreement; schema=proof-bridge.capability-conjunction.v1; sha256=0dcf5725117095f3e78ce63af386bd8a9449a73ed1099bdbfed04e8ccf17b990 *)
(** capability-bridge: effect-free-deopt <- direct; schema=proof-bridge.capability-conjunction.v1; sha256=6777d16afcfcc4cc7911cf7cb8007d07e53348de83052e746aea4803f302c79a *)
(** capability-bridge: conditional-dispatch-refinement <- effect-free-deopt,fast-generic-agreement,guard-sufficiency; schema=proof-bridge.conditional-dispatch.v1; sha256=4baf532ef5f2216259cae0cd16812489ab1412e5db94377590076db12777dd58 *)
Definition extracted_capability_bridge_composition :=
  @CPythonEffectBridges.typed_conditional_contextual_refinement.

(** Goal-directed proof binding.  The hash is computed after erasing opcode, family, uop, helper, and provenance names. *)
(** Automatically synthesized stateful extraction adapter. *)
(** automatic-adapter-schema: effect-ir.semantic-atoms.v1 *)
(** automatic-adapter-sha256: 42d2899f381aa32a796cbebd6aeb961c4c78ffa84350bf9e76f343c12964530f *)
(** adapter-effect-ir-sha256: b0065eea84f8da01aa921fdde2e76eb982bc906195110344fb1f8128520fcb58 *)
(** semantic-binding-ir-sha256: 80f7a3dc12c04eb05ef53b9039fd849db2da0f6de4696be4653a585b06a64434 *)
(** typed-layout-ir-sha256: a9e9a9a5a3c48113408d5c29d81c36763771973b48cd369c90297b23073ec5f1 *)
(** semantic-contract-id: structural-blueprint.d54ac41190ea312bb4bf.v1 *)
(** semantic-contract-sha256: d54ac41190ea312bb4bf7d63640468e1fa4c7a34b53fb6a78054534613a934b8 *)
(** proof-schema: proof-schema.conditional-dispatch.v1 *)
(** proof-goal-sha256: 1a6e83820ffda8b37413018065bccf4199ec66ed25b8465d2fbe908622dc17ea *)
Definition extracted_goal_directed_composition :=
  CPythonSpecialization.conditional_contextual_refinement.
