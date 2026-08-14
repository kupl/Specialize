(** The specialization installation path was checked against Python/specialize.c:2945 (_Py_Specialize_ContainsOp). *)
From CRIS.cpython_common Require Import MetaTemplates.
(** Generated from [CONTAINS_OP_DICT] in CPython
    3.15.0b4 (0a6fa6274a6c0ab38758302e85e1625920dbd2ad). Do not edit. *)
From Stdlib Require Import List String Bool.
From CRIS.cpython_common Require Import Specialization.
From CRIS.cpython_contains_op Require Import ContainsOp.
From CRIS.cpython_contains_op.generated Require Import
  ContainsOpConstructionExtracted__artifact_499109d0a2318aadefc2.

Import ListNotations.
Open Scope string_scope.

Module ContainsOpDictExtracted__artifact_499109d0a2318aadefc2.
  Import CPythonContainsOp ContainsOpConstructionExtracted__artifact_499109d0a2318aadefc2.


  Definition proof_binding_source_rule_sha256 : string :=
    "1be173e378b4ce3036e76289d4f2010386fc239ecd7c864e632e7cff57a4c502".
  Definition proof_binding_fast_action_kind : string :=
    "uop".
  Definition proof_binding_fast_action_uop : string :=
    "_CONTAINS_OP_DICT".
  Definition proof_binding_fast_action_helper : string :=
    "".
  Definition proof_binding_fast_action_operation : string :=
    "".
  Definition proof_binding_fast_action_body_sha256 : string :=
    "448db37c3c67271184fae5a5be68c79cd1db805e0dc53810f77fbb092e979604".
  Definition proof_binding_action_precondition_facts_sha256 : string :=
    "aadc8c9524302de017fcf4e75f5071a65999c2c273e427d70e8a4f4e9cbaca27".
  Definition proof_binding_guard_facts_sha256 : string :=
    "dbdf7a39131ec71844d458652e621a2ca316cc71556fb57b2fae78ec3a7ebe5f".
  Definition proof_binding_macro_parts_sha256 : string :=
    "188359a05bd5050c8afd51c030a25956f3bc057ebebc7e2743deed30c8f5418b".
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
    "15bf83c70825c70a21970c1b3409f5706af93daed3db68da71cf5e65a3a4d6ea".

  Definition source_version : string :=
    "3.15.0b4".
  Definition source_commit : string := "0a6fa6274a6c0ab38758302e85e1625920dbd2ad".
  Definition source_file : string := "Python/bytecodes.c".
  Definition source_line : nat := 3430.
  Definition opcode_name : string := "CONTAINS_OP_DICT".
  Definition opcode_number : nat := 172.
  Definition family_name : string := "CONTAINS_OP".
  Definition deopt_target : string := "CONTAINS_OP".
  Definition macro_parts : list string :=
    ["_GUARD_TOS_ANY_DICT"; "unused/1"; "_CONTAINS_OP_DICT"; "_POP_TOP"; "_POP_TOP"].
  Definition guard_conditions : list string :=
    ["! PyAnyDict_CheckExact ( o )"].
  Definition runtime_effects : list string :=
    ["_CONTAINS_OP_DICT:ERROR_NO_POP:python_exception"].
  Definition required_contract : string :=
    "trusted:uop:_CONTAINS_OP_DICT".

  Definition extracted_kind : ContainsKind := ContainsDict.
  Definition extracted_state
      (input : InstalledInput extracted_kind) : State :=
    installed_state extracted_kind input.
  Definition extracted_guard
      (input : InstalledInput extracted_kind) : bool :=
    guard_contains extracted_kind (extracted_state input).
  Definition extracted_specialized
      (input : InstalledInput extracted_kind) : Outcome :=
    specialized_contains extracted_kind (extracted_state input).
  Definition extracted_generic
      (input : InstalledInput extracted_kind) : Outcome :=
    generic_contains (extracted_state input).
  Definition extracted_deopt
      (input : InstalledInput extracted_kind) : InstalledInput extracted_kind :=
    input.
  Definition extracted_fast_path_precondition
      (input : InstalledInput extracted_kind) : Prop :=
    fast_path_precondition extracted_kind (extracted_state input).

  Theorem extracted_guard_sufficient :
    forall input,
      extracted_guard input = true ->
      extracted_fast_path_precondition input.
  Proof.
    intros input Hguard. apply contains_guard_sufficient. exact Hguard.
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
    dispatch_contains extracted_kind (extracted_state input).

  Theorem extracted_conditional_contextual_refinement :
    forall input,
      contextual_refinement
        (extracted_dispatch input)
        (extracted_generic input).
  Proof.
    intros input.
    apply dispatch_contains_matches_generic.
  Qed.

  Theorem extracted_dispatch_matches_generic :
    forall input,
      extracted_dispatch input = generic_contains (extracted_state input).
  Proof.
    intros input. exact (extracted_conditional_contextual_refinement input).
  Qed.
End ContainsOpDictExtracted__artifact_499109d0a2318aadefc2.

Print Assumptions ContainsOpDictExtracted__artifact_499109d0a2318aadefc2.extracted_guard_sufficient.
Print Assumptions ContainsOpDictExtracted__artifact_499109d0a2318aadefc2.extracted_refinement.
Print Assumptions ContainsOpDictExtracted__artifact_499109d0a2318aadefc2.extracted_deopt_preservation.
Print Assumptions
  ContainsOpDictExtracted__artifact_499109d0a2318aadefc2.extracted_conditional_contextual_refinement.
Print Assumptions ContainsOpDictExtracted__artifact_499109d0a2318aadefc2.extracted_dispatch_matches_generic.

(** meta.pure-guarded-operation.v1 *)
Definition extracted_meta_template_lifting := PureGuardedOperation.conditional_refinement.
