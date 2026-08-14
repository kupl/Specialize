(** The specialization installation path was checked against Python/specialize.c:1397 (specialize_load_global_lock_held). *)
From CRIS.cpython_common Require Import Specialization.
(** Generated from [LOAD_GLOBAL_MODULE] in CPython
    3.15.0rc1+dev (10c48a93598883bc8882909f9d5f56f99f9d2c38). Do not edit. *)
From Stdlib Require Import List String Bool.
From CRIS.cpython_common Require Import Specialization.
From CRIS.cpython_load_global Require Import LoadGlobal.
From CRIS.cpython_load_global.generated Require Import
  LoadGlobalConstructionExtracted__artifact_efccffeba6cb0616ae00.

Import ListNotations.
Open Scope string_scope.

Module LoadGlobalModuleExtracted__artifact_efccffeba6cb0616ae00.
  Import CPythonLoadGlobal LoadGlobalConstructionExtracted__artifact_efccffeba6cb0616ae00.


  Definition proof_binding_source_rule_sha256 : string :=
    "018d5f39c80b840996250d4ee98a7649e5f72a82297febf82f50454502d7f537".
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
    "8f8fc5c1977cb7849120c8fe8926cd262813d821590a1d3b92386969cf9f51ec".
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
    "304e38167d14d047306dc33fffe800a97aba35bbfe0f978b8cceb31803c39e3b".

  Definition source_version : string :=
    "3.15.0rc1+dev".
  Definition source_commit : string := "10c48a93598883bc8882909f9d5f56f99f9d2c38".
  Definition source_file : string := "Python/bytecodes.c".
  Definition source_line : nat := 2390.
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
  Definition extracted_generic
      (input : InstalledInput extracted_kind) : Outcome :=
    generic_load_global (extracted_state input).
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
    intros input Hguard. apply source_generic_step_sound. exact Hguard.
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
    constructor.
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
    apply dispatch_load_global_matches_generic.
    apply source_installation_sound.
  Qed.

  Theorem extracted_dispatch_matches_generic :
    forall input,
      extracted_dispatch input = generic_load_global (extracted_state input).
  Proof.
    intros input. exact (extracted_conditional_contextual_refinement input).
  Qed.
End LoadGlobalModuleExtracted__artifact_efccffeba6cb0616ae00.

Print Assumptions LoadGlobalModuleExtracted__artifact_efccffeba6cb0616ae00.extracted_guard_sufficient.
Print Assumptions LoadGlobalModuleExtracted__artifact_efccffeba6cb0616ae00.extracted_refinement.
Print Assumptions LoadGlobalModuleExtracted__artifact_efccffeba6cb0616ae00.extracted_deopt_preservation.
Print Assumptions
  LoadGlobalModuleExtracted__artifact_efccffeba6cb0616ae00.extracted_conditional_contextual_refinement.
Print Assumptions LoadGlobalModuleExtracted__artifact_efccffeba6cb0616ae00.extracted_dispatch_matches_generic.

(** Goal-directed proof binding.  The hash is computed after erasing opcode, family, uop, helper, and provenance names. *)
(** Automatically synthesized CALL/cache extraction adapter. *)
(** automatic-adapter-schema: effect-ir.call-cache.v1 *)
(** automatic-adapter-sha256: fa2c754cf2db77d170c68bb20d299c62574b0541633349c682bf85da840062b8 *)
(** adapter-effect-ir-sha256: e29d74247b4ad14855723baa7d621df60666365d6171c38558c57bfae1a39c9b *)
(** semantic-contract-id: structural.cache.7bb1cc93bcd52719e2c9.v1 *)
(** semantic-contract-sha256: 7bb1cc93bcd52719e2c99239390cd24d082c1733b1d07687b30e8413146d5f7d *)
(** proof-schema: proof-schema.conditional-dispatch.v1 *)
(** proof-goal-sha256: 2e7313c2965325cd0825b44e71cb2e1dcd4277a2389d4d8a581114db7785de0b *)
Definition extracted_goal_directed_composition :=
  CPythonSpecialization.conditional_contextual_refinement.
