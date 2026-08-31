(** The specialization installation path was checked against Python/specialize.c:1399 (specialize_load_global_lock_held). *)
From CRIS.cpython_common Require Import Specialization.
(** Generated from [LOAD_GLOBAL_MODULE] in CPython
    3.16.0a0 (87b120fdb58afd8f7cb79daa87122334e295b70c). Do not edit. *)
From Stdlib Require Import List String Bool.
From CRIS.cpython_common Require Import Specialization.
From CRIS.cpython_load_global Require Import LoadGlobal.
From CRIS.cpython_load_global.generated Require Import
  LoadGlobalConstructionExtracted__artifact_24a449f3ac1023de949e.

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
Module LoadGlobalModuleExtracted__artifact_24a449f3ac1023de949e.
  Import CPythonLoadGlobal LoadGlobalConstructionExtracted__artifact_24a449f3ac1023de949e.


  Definition proof_binding_source_rule_sha256 : string :=
    "62516f54a29e8843e4943f90be0881044897df59cc186ab6090d267f2444f861".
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
    "0665b490ba5a676a19a77562882504564669c22e84979073196ceb92c4c2db8b".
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
    "8584fc0bcb2356b51a3d40920718b20ad1c742e75ec4d2526e380c7311958a5d".

  Definition source_version : string :=
    "3.16.0a0".
  Definition source_commit : string := "87b120fdb58afd8f7cb79daa87122334e295b70c".
  Definition source_file : string := "Python/bytecodes.c".
  Definition source_line : nat := 2355.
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
    "78697f141a398d95421f41effbe7b7d3fb6565da770e8db344f0c8aa8574906a".
  Definition generic_path_binding_sha256 : string :=
    "bd67d20d4aadcf32b8810376fd2d5427a82b83a2e6116bc572c27486252ea148".
  Definition generic_path_source_content_sha256 : string :=
    "26258e6f5246da5429af1c5e49fcde2394a544764f52495483df8233315c752b".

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
End LoadGlobalModuleExtracted__artifact_24a449f3ac1023de949e.

Print Assumptions LoadGlobalModuleExtracted__artifact_24a449f3ac1023de949e.extracted_guard_sufficient.
Print Assumptions LoadGlobalModuleExtracted__artifact_24a449f3ac1023de949e.extracted_refinement.
Print Assumptions LoadGlobalModuleExtracted__artifact_24a449f3ac1023de949e.extracted_deopt_preservation.
Print Assumptions
  LoadGlobalModuleExtracted__artifact_24a449f3ac1023de949e.extracted_conditional_contextual_refinement.
Print Assumptions LoadGlobalModuleExtracted__artifact_24a449f3ac1023de949e.extracted_dispatch_matches_generic.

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
(** automatic-adapter-sha256: 0aac999e1b7e4f3117ecc0d03cc54c29bbfb2b66be3febc37295e106aa178588 *)
(** adapter-effect-ir-sha256: bf0a741a031c62a99b02977910efd990be855bbcbd86d3cf8ab6a41648ae4b52 *)
(** semantic-binding-ir-sha256: 359a41f9e6b07991aa95dcd6725439cd4d7088d9c05616b2b33e9fd0db1439ea *)
(** typed-layout-ir-sha256: 632a9c79793189123502bab3c41c144156471688d8a7f39e14ae114fa3bb7162 *)
(** semantic-contract-id: structural-blueprint.5f4edd5aabd495fa5b26.v1 *)
(** semantic-contract-sha256: 5f4edd5aabd495fa5b265d6dc7ba07a8628e1c96108c9d1d86c1eb0a8b47f38f *)
(** proof-schema: proof-schema.conditional-dispatch.v1 *)
(** proof-goal-sha256: 22a5fb03e9b5ba6110f3150a91928aa549248fe8e5bfbad1b99f0565af4b9935 *)
Definition extracted_goal_directed_composition :=
  CPythonSpecialization.conditional_contextual_refinement.
