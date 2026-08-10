(** The specialization installation path was checked against Python/specialize.c:2604 (_Py_Specialize_BinaryOp). *)
(** Generated from [BINARY_OP_ADD_UNICODE] in CPython
    3.14.6+ (8ece4da730f21e7fb1bf1f14fb0c66ba7f7cec9d). Do not edit. *)
From Stdlib Require Import List String Bool.
From CRIS.cpython_common Require Import Specialization.
From CRIS.cpython_unicode_add Require Import UnicodeAdd.
From CRIS.cpython_unicode_add.generated Require Import
  UnicodeAddConstructionExtracted__artifact_c5426e757ed644e4766f.

Import ListNotations.
Open Scope string_scope.

Module BinaryOpAddUnicodeExtracted__artifact_c5426e757ed644e4766f.
  Import CPythonUnicodeAdd UnicodeAddConstructionExtracted__artifact_c5426e757ed644e4766f.


  Definition proof_binding_source_rule_sha256 : string :=
    "9f0f9fb2e96c8650dc46c62ea86f22bcc08900a800faba87c5d71042f38e19d5".
  Definition proof_binding_fast_action_kind : string :=
    "uop".
  Definition proof_binding_fast_action_uop : string :=
    "_BINARY_OP_ADD_UNICODE".
  Definition proof_binding_fast_action_helper : string :=
    "".
  Definition proof_binding_fast_action_operation : string :=
    "".
  Definition proof_binding_fast_action_body_sha256 : string :=
    "1605f218ba4783410460a5d50634ec39235727ddc63beeb89d75416453057d59".
  Definition proof_binding_guard_facts_sha256 : string :=
    "dc40f7daca67d86580a76ff12937827d3bf2b30dac7305df6397e3f6b4165dcd".
  Definition proof_binding_macro_parts_sha256 : string :=
    "d6313b1069294951ba9af6f836c008ce4a1c4e1c6f06d33b168e28e80b248aae".
  Definition proof_binding_state_counter_access_facts_sha256 : string :=
    "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945".
  Definition proof_binding_fact_provenance_sha256 : string :=
    "c557315fa3e2c04aeddad3b6d479ce64159619dcb93f718a1dfb905984aac8c3".

  Definition source_version : string :=
    "3.14.6+".
  Definition source_commit : string := "8ece4da730f21e7fb1bf1f14fb0c66ba7f7cec9d".
  Definition source_file : string := "Python/bytecodes.c".
  Definition source_line : nat := 754.
  Definition opcode_name : string := "BINARY_OP_ADD_UNICODE".
  Definition opcode_number : nat := 131.
  Definition family_name : string := "BINARY_OP".
  Definition deopt_target : string := "BINARY_OP".
  Definition macro_parts : list string :=
    ["_GUARD_TOS_UNICODE"; "_GUARD_NOS_UNICODE"; "unused/5"; "_BINARY_OP_ADD_UNICODE"].
  Definition guard_conditions : list string :=
    ["! PyUnicode_CheckExact ( value_o )"; "! PyUnicode_CheckExact ( o )"].
  Definition runtime_effects : list string :=
    ["_BINARY_OP_ADD_UNICODE:ERROR_IF:python_exception"].
  Definition required_contract : string :=
    "trusted:uop:_BINARY_OP_ADD_UNICODE".

  Definition extracted_kind : UnicodeAddKind := UnicodeAddPlain.
  Definition extracted_state
      (input : InstalledInput extracted_kind) : State :=
    installed_state extracted_kind input.
  Definition extracted_guard
      (input : InstalledInput extracted_kind) : bool :=
    runtime_guard extracted_kind (extracted_state input).
  Definition extracted_specialized
      (input : InstalledInput extracted_kind) : Outcome :=
    specialized_unicode_add extracted_kind (extracted_state input).
  Definition extracted_generic
      (input : InstalledInput extracted_kind) : Outcome :=
    generic_binary_add extracted_kind (extracted_state input).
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
    intros input Hguard. apply unicode_add_guard_sufficient.
    - exact (installed_precondition extracted_kind input).
    - exact Hguard.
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
    CPythonSpecialization.dispatch extracted_semantics input.

  Theorem extracted_conditional_contextual_refinement :
    forall input,
      contextual_refinement
        (extracted_dispatch input)
        (extracted_generic input).
  Proof.
    intros input.
    exact (CPythonSpecialization.conditional_contextual_refinement
      extracted_semantics extracted_proof_obligations input).
  Qed.

  Theorem extracted_dispatch_matches_generic :
    forall input,
      extracted_dispatch input =
        generic_binary_add extracted_kind (extracted_state input).
  Proof.
    intros input.
    exact (extracted_conditional_contextual_refinement input).
  Qed.
End BinaryOpAddUnicodeExtracted__artifact_c5426e757ed644e4766f.

Print Assumptions BinaryOpAddUnicodeExtracted__artifact_c5426e757ed644e4766f.extracted_guard_sufficient.
Print Assumptions BinaryOpAddUnicodeExtracted__artifact_c5426e757ed644e4766f.extracted_refinement.
Print Assumptions BinaryOpAddUnicodeExtracted__artifact_c5426e757ed644e4766f.extracted_deopt_preservation.
Print Assumptions BinaryOpAddUnicodeExtracted__artifact_c5426e757ed644e4766f.extracted_conditional_contextual_refinement.
Print Assumptions BinaryOpAddUnicodeExtracted__artifact_c5426e757ed644e4766f.extracted_dispatch_matches_generic.
