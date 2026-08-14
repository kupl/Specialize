(** The specialization installation path was checked against Python/specialize.c:2390 (_Py_Specialize_BinaryOp). *)
From CRIS.cpython_common Require Import MetaTemplates.
(** Generated from [BINARY_OP_ADD_UNICODE] in CPython
    3.15.0b4 (0a6fa6274a6c0ab38758302e85e1625920dbd2ad). Do not edit. *)
From Stdlib Require Import List String Bool.
From CRIS.cpython_common Require Import Specialization.
From CRIS.cpython_unicode_add Require Import UnicodeAdd.
From CRIS.cpython_unicode_add.generated Require Import
  UnicodeAddConstructionExtracted__artifact_51a1fea216bfeeb2f836.

Import ListNotations.
Open Scope string_scope.

Module BinaryOpAddUnicodeExtracted__artifact_51a1fea216bfeeb2f836.
  Import CPythonUnicodeAdd UnicodeAddConstructionExtracted__artifact_51a1fea216bfeeb2f836.


  Definition proof_binding_source_rule_sha256 : string :=
    "1988de3a67a5fe9e9c88f0e1d8f133117d8b745fcb6f85a539c7e37f8acccf58".
  Definition proof_binding_fast_action_kind : string :=
    "uop".
  Definition proof_binding_fast_action_uop : string :=
    "_BINARY_OP_ADD_UNICODE".
  Definition proof_binding_fast_action_helper : string :=
    "".
  Definition proof_binding_fast_action_operation : string :=
    "".
  Definition proof_binding_fast_action_body_sha256 : string :=
    "a1aa024ca2e4d4d0a154f8cc10c5616ecd4bc70f08e601cb20184474f7995822".
  Definition proof_binding_action_precondition_facts_sha256 : string :=
    "727e1f6416e5b33b2f5ce7c1061984b30118c37dc46b4b81cdfcd5a334654549".
  Definition proof_binding_guard_facts_sha256 : string :=
    "dc40f7daca67d86580a76ff12937827d3bf2b30dac7305df6397e3f6b4165dcd".
  Definition proof_binding_macro_parts_sha256 : string :=
    "f4109a533562333b75544629df84242cb308ecc999e4c71b6cb632b8e9747a41".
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
    "97d7af75beade2dd0ffee3f59706fcade6c893272874b977a8fb5568b2394a46".

  Definition source_version : string :=
    "3.15.0b4".
  Definition source_commit : string := "0a6fa6274a6c0ab38758302e85e1625920dbd2ad".
  Definition source_file : string := "Python/bytecodes.c".
  Definition source_line : nat := 962.
  Definition opcode_name : string := "BINARY_OP_ADD_UNICODE".
  Definition opcode_number : nat := 131.
  Definition family_name : string := "BINARY_OP".
  Definition deopt_target : string := "BINARY_OP".
  Definition macro_parts : list string :=
    ["_GUARD_TOS_UNICODE"; "_GUARD_NOS_UNICODE"; "unused/5"; "_BINARY_OP_ADD_UNICODE"; "_POP_TOP_UNICODE"; "_POP_TOP_UNICODE"].
  Definition guard_conditions : list string :=
    ["! PyUnicode_CheckExact ( value_o )"; "! PyUnicode_CheckExact ( o )"].
  Definition runtime_effects : list string :=
    ["_BINARY_OP_ADD_UNICODE:ERROR_NO_POP:python_exception"].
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
    dispatch_unicode_add extracted_kind (extracted_state input).

  Theorem extracted_conditional_contextual_refinement :
    forall input,
      contextual_refinement
        (extracted_dispatch input)
        (extracted_generic input).
  Proof.
    intros input.
    apply dispatch_unicode_add_matches_generic.
    exact (installed_precondition extracted_kind input).
  Qed.

  Theorem extracted_dispatch_matches_generic :
    forall input,
      extracted_dispatch input =
        generic_binary_add extracted_kind (extracted_state input).
  Proof.
    intros input.
    exact (extracted_conditional_contextual_refinement input).
  Qed.
End BinaryOpAddUnicodeExtracted__artifact_51a1fea216bfeeb2f836.

Print Assumptions BinaryOpAddUnicodeExtracted__artifact_51a1fea216bfeeb2f836.extracted_guard_sufficient.
Print Assumptions BinaryOpAddUnicodeExtracted__artifact_51a1fea216bfeeb2f836.extracted_refinement.
Print Assumptions BinaryOpAddUnicodeExtracted__artifact_51a1fea216bfeeb2f836.extracted_deopt_preservation.
Print Assumptions BinaryOpAddUnicodeExtracted__artifact_51a1fea216bfeeb2f836.extracted_conditional_contextual_refinement.
Print Assumptions BinaryOpAddUnicodeExtracted__artifact_51a1fea216bfeeb2f836.extracted_dispatch_matches_generic.

(** meta.pure-guarded-operation.v1 *)
Definition extracted_meta_template_lifting := PureGuardedOperation.conditional_refinement.
