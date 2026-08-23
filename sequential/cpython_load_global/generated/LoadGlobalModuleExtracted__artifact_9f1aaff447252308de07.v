(** The specialization installation path was checked against Python/specialize.c:1397 (specialize_load_global_lock_held). *)
From CRIS.cpython_common Require Import Specialization.
(** Generated from [LOAD_GLOBAL_MODULE] in CPython
    3.15.0b4 (0a6fa6274a6c0ab38758302e85e1625920dbd2ad). Do not edit. *)
From Stdlib Require Import List String Bool.
From CRIS.cpython_common Require Import Specialization.
From CRIS.cpython_load_global Require Import LoadGlobal.
From CRIS.cpython_load_global.generated Require Import
  LoadGlobalConstructionExtracted__artifact_9f1aaff447252308de07.

Import ListNotations.
Open Scope string_scope.

(** Kernel-visible lower obligations selected from EffectIR. *)
Definition proof_binding_required_guard_obligations :
    list (CPythonEffectBridges.LowerObligationKind
      CPythonEffectBridges.GuardStage) :=
  CPythonEffectBridges.ContractEstablishesActionDomain :: CPythonEffectBridges.ContractEstablishesActionDomain :: nil.
Definition proof_binding_required_fast_obligations :
    list (CPythonEffectBridges.LowerObligationKind
      CPythonEffectBridges.FastStage) :=
  CPythonEffectBridges.CacheStabilityOrInvalidation :: CPythonEffectBridges.InstallerEstablishesCacheInvariant :: CPythonEffectBridges.SelectorOrderAgreement :: nil.
Definition proof_binding_required_deopt_obligations :
    list (CPythonEffectBridges.LowerObligationKind
      CPythonEffectBridges.DeoptStage) :=
  nil.
Module LoadGlobalModuleExtracted__artifact_9f1aaff447252308de07.
  Import CPythonLoadGlobal LoadGlobalConstructionExtracted__artifact_9f1aaff447252308de07.


  Definition proof_binding_source_rule_sha256 : string :=
    "dac7313b43003b33d09c0fe6ffb33d56027f07c88af7b08ab0eb7d085d9e8f7f".
  Definition proof_binding_fast_action_kind : string :=
    "uop".
  Definition proof_binding_fast_action_uop : string :=
    "_LOAD_GLOBAL_MODULE".
  Definition proof_binding_fast_action_helper : string :=
    "".
  Definition proof_binding_fast_action_operation : string :=
    "".
  Definition proof_binding_fast_action_body_sha256 : string :=
    "f842d31d3a4818d544702bef82c6a21083998162fa1881b30edcddf3cdda4b5d".
  Definition proof_binding_action_precondition_facts_sha256 : string :=
    "f2f7e1d3b831f66b9288f2c40f3f06b416b65b46cd8842432b048b38bdf86381".
  Definition proof_binding_guard_facts_sha256 : string :=
    "52f1920447c34d85dc79cb53c40e569788bd9c0618ad5494667abdfc2f534f5a".
  Definition proof_binding_macro_parts_sha256 : string :=
    "33d27aca8b5a61262c62560f7010a9bbef1509ebd73f22318d12b8c9f7694ee0".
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
    "648fa58513d4ffc0c708e8174d2a8b88e13ae1bfdb289ee29489536cada7007d".

  Definition source_version : string :=
    "3.15.0b4".
  Definition source_commit : string := "0a6fa6274a6c0ab38758302e85e1625920dbd2ad".
  Definition source_file : string := "Python/bytecodes.c".
  Definition source_line : nat := 2382.
  Definition opcode_name : string := "LOAD_GLOBAL_MODULE".
  Definition opcode_number : nat := 197.
  Definition family_name : string := "LOAD_GLOBAL".
  Definition deopt_target : string := "LOAD_GLOBAL".
  Definition macro_parts : list string :=
    ["unused/1"; "_NOP"; "_LOAD_GLOBAL_MODULE"; "_PUSH_NULL_CONDITIONAL"].
  Definition guard_uops : list string :=
    ["_LOAD_GLOBAL_MODULE"; "_LOAD_GLOBAL_MODULE"; "_LOAD_GLOBAL_MODULE"].
  Definition guard_conditions : list string :=
    ["! PyDict_CheckExact ( dict )"; "FT_ATOMIC_LOAD_UINT32_RELAXED ( keys -> dk_version ) != version"; "res_o == NULL"].
  Definition runtime_exit_classes : list string :=
    ["specialization_guard"; "specialization_guard"; "specialization_guard"; "free_threaded_retry"].
  Definition required_contract : string :=
    "trusted:uop:_LOAD_GLOBAL_MODULE".

  Definition extracted_kind : LoadGlobalKind := LoadModule.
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
    "5e8cc1306755e207d329fdb99db19e7922fc26f6d9087402a244c088f7238995".
  Definition generic_path_binding_sha256 : string :=
    "d37b106e23a6e56c8973454dce8c9e1975d151b732d23bac36b3fa1f28bbe5e9".
  Definition generic_path_source_content_sha256 : string :=
    "a255f996b60f11d06c83556dfb851646167555d3ee8cceef0c957d31c6d76baa".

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
End LoadGlobalModuleExtracted__artifact_9f1aaff447252308de07.

Print Assumptions LoadGlobalModuleExtracted__artifact_9f1aaff447252308de07.extracted_guard_sufficient.
Print Assumptions LoadGlobalModuleExtracted__artifact_9f1aaff447252308de07.extracted_refinement.
Print Assumptions LoadGlobalModuleExtracted__artifact_9f1aaff447252308de07.extracted_deopt_preservation.
Print Assumptions
  LoadGlobalModuleExtracted__artifact_9f1aaff447252308de07.extracted_conditional_contextual_refinement.
Print Assumptions LoadGlobalModuleExtracted__artifact_9f1aaff447252308de07.extracted_dispatch_matches_generic.

(** Capability-parameterized intermediate proof bridges. *)
(** capability-bridge-plan-sha256: 029e4e218d4b3a57f0f6284dcf9e8d189142bec004a56cdbe8461f25f4c17272 *)
Definition proof_binding_capability_bridge_plan_sha256 : string :=
  "029e4e218d4b3a57f0f6284dcf9e8d189142bec004a56cdbe8461f25f4c17272".
Definition proof_binding_capability_bridge_sha256s : list string :=
  ["7bac36ff31d333bee2d7b7e96362ee04dcc1212bda6a0f1c7f33286caf8d1739"; "0dcf5725117095f3e78ce63af386bd8a9449a73ed1099bdbfed04e8ccf17b990"; "6777d16afcfcc4cc7911cf7cb8007d07e53348de83052e746aea4803f302c79a"; "4baf532ef5f2216259cae0cd16812489ab1412e5db94377590076db12777dd58"].
(** capability-bridge: guard-sufficiency <- contract-establishes-action-domain,contract-establishes-action-domain; schema=proof-bridge.capability-conjunction.v1; sha256=7bac36ff31d333bee2d7b7e96362ee04dcc1212bda6a0f1c7f33286caf8d1739 *)
(** capability-bridge: fast-generic-agreement <- cache-stability-or-invalidation,installer-establishes-cache-invariant,selector-order-agreement; schema=proof-bridge.capability-conjunction.v1; sha256=0dcf5725117095f3e78ce63af386bd8a9449a73ed1099bdbfed04e8ccf17b990 *)
(** capability-bridge: effect-free-deopt <- direct; schema=proof-bridge.capability-conjunction.v1; sha256=6777d16afcfcc4cc7911cf7cb8007d07e53348de83052e746aea4803f302c79a *)
(** capability-bridge: conditional-dispatch-refinement <- effect-free-deopt,fast-generic-agreement,guard-sufficiency; schema=proof-bridge.conditional-dispatch.v1; sha256=4baf532ef5f2216259cae0cd16812489ab1412e5db94377590076db12777dd58 *)
Definition extracted_capability_bridge_composition :=
  @CPythonEffectBridges.typed_conditional_contextual_refinement.

(** Goal-directed proof binding.  The hash is computed after erasing opcode, family, uop, helper, and provenance names. *)
(** Automatically synthesized stateful extraction adapter. *)
(** automatic-adapter-schema: effect-ir.semantic-atoms.v1 *)
(** automatic-adapter-sha256: bb031163bfdbf2c0eef44df98bde515b26b33e1958a7aca4f0ce686f4778b3d8 *)
(** adapter-effect-ir-sha256: 850da7f205d9fa07e419b5df8af4e758dcc2703bc6fe82d3d9d7f2ca07a4f44b *)
(** semantic-binding-ir-sha256: 8facf9407aa167d32fdb9af90f78802aa6a52c9e44a0aaec7f6e0c043805d62d *)
(** typed-layout-ir-sha256: 632a9c79793189123502bab3c41c144156471688d8a7f39e14ae114fa3bb7162 *)
(** semantic-contract-id: structural-blueprint.6424a21eebc3d93e3026.v1 *)
(** semantic-contract-sha256: 6424a21eebc3d93e30268ba5589aab0a04f5a8e177370cff1744b31dec5697c7 *)
(** proof-schema: proof-schema.conditional-dispatch.v1 *)
(** proof-goal-sha256: 22a5fb03e9b5ba6110f3150a91928aa549248fe8e5bfbad1b99f0565af4b9935 *)
Definition extracted_goal_directed_composition :=
  CPythonSpecialization.conditional_contextual_refinement.
