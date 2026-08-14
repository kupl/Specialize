(** The specialization installation path was checked against Python/specialize.c:3116 (_Py_Specialize_ContainsOp). *)
From CRIS.cpython_common Require Import Specialization.
(** Generated from a typed semantic CONTAINS_OP component in
    CPython 3.14.6 (c63aec69bd59c55314c06c23f4c22c03de76fe45).
    Concrete opcode/uop spellings are diagnostic provenance only. *)
From Stdlib Require Import List String Bool.
From CRIS.cpython_common Require Import Specialization.
From CRIS.cpython_contains_op Require Import ContainsOp.
From CRIS.cpython_contains_op.generated Require Import
  ContainsOpConstructionExtracted__artifact_d8fc761f39d972a32893.

Import ListNotations.
Open Scope string_scope.

Module ContainsOpDictExtracted__artifact_d8fc761f39d972a32893.
  Import CPythonContainsOp ContainsOpConstructionExtracted__artifact_d8fc761f39d972a32893.


  Definition proof_binding_source_rule_sha256 : string :=
    "c8b3f38576f5ee541cdd5eac035c9b79908ab50160e22b99df7e1c475ba18dea".
  Definition proof_binding_fast_action_kind : string :=
    "uop".
  Definition proof_binding_fast_action_uop : string :=
    "_CONTAINS_OP_DICT".
  Definition proof_binding_fast_action_helper : string :=
    "".
  Definition proof_binding_fast_action_operation : string :=
    "".
  Definition proof_binding_fast_action_body_sha256 : string :=
    "3a62e44843e33169358aa3f399a62a8175c02e4b6b2e8ff0f969701e33b652a5".
  Definition proof_binding_action_precondition_facts_sha256 : string :=
    "f83bdac8b2e64127882e48f1eb7db4ee825f1bdc6c8436d67c7147b5d976f427".
  Definition proof_binding_guard_facts_sha256 : string :=
    "6f4bdb831c6cdc550fbdb5f387e6d55e47c97e6db252344ea46c5ee8f8b3b4ea".
  Definition proof_binding_macro_parts_sha256 : string :=
    "d547351498223d701583382ac8008179cf5a0df6879a590678db82ad75bd573e".
  Definition proof_binding_state_counter_access_facts_sha256 : string :=
    "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945".
  Definition proof_binding_predicate_semantic_ids : list string :=
    ["cpython.predicate.exact-dict.v1"; "cpython.predicate.exact-dict.v1"; "cpython.predicate.exact-dict.v1"].
  Definition proof_binding_predicate_semantic_sha256s : list string :=
    ["957ed8ccbdd3957c0d20140a5aab9245fdc8465c2f23cadb4c617a9a032faf03"; "957ed8ccbdd3957c0d20140a5aab9245fdc8465c2f23cadb4c617a9a032faf03"; "957ed8ccbdd3957c0d20140a5aab9245fdc8465c2f23cadb4c617a9a032faf03"].
  Definition proof_binding_predicate_semantic_contexts : list string :=
    ["guard"; "fast-action-assert"; "installation"].
  Definition proof_binding_predicate_semantics_sha256 : string :=
    "fbb73287e28dfee6b55deedd88915805b6a167b101e2e453fd51c73485dd99ee".
  Definition proof_binding_fact_provenance_sha256 : string :=
    "ad28b4ad37ad4775ededff91f263221a7aed6a289c0c0f34b25f71b489aaf2aa".

  Definition source_version : string :=
    "3.14.6".
  Definition source_commit : string := "c63aec69bd59c55314c06c23f4c22c03de76fe45".
  Definition source_file : string := "Python/bytecodes.c".
  Definition source_line : nat := 2807.
  Definition opcode_name : string := "CONTAINS_OP_DICT".
  Definition opcode_number : nat := 169.
  Definition family_name : string := "CONTAINS_OP".
  Definition deopt_target : string := "CONTAINS_OP".
  Definition macro_parts : list string :=
    ["_GUARD_TOS_DICT"; "unused/1"; "_CONTAINS_OP_DICT"].
  Definition guard_conditions : list string :=
    ["! PyDict_CheckExact ( o )"].
  Definition runtime_effects : list string :=
    ["_CONTAINS_OP_DICT:ERROR_IF:python_exception"].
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
End ContainsOpDictExtracted__artifact_d8fc761f39d972a32893.

Print Assumptions ContainsOpDictExtracted__artifact_d8fc761f39d972a32893.extracted_guard_sufficient.
Print Assumptions ContainsOpDictExtracted__artifact_d8fc761f39d972a32893.extracted_refinement.
Print Assumptions ContainsOpDictExtracted__artifact_d8fc761f39d972a32893.extracted_deopt_preservation.
Print Assumptions
  ContainsOpDictExtracted__artifact_d8fc761f39d972a32893.extracted_conditional_contextual_refinement.
Print Assumptions ContainsOpDictExtracted__artifact_d8fc761f39d972a32893.extracted_dispatch_matches_generic.

(** Goal-directed proof binding.  The hash is computed after erasing opcode, family, uop, helper, and provenance names. *)
(** proof-schema: proof-schema.conditional-dispatch.v1 *)
(** proof-goal-sha256: 202899947a812fbf301954a937caaa1ea0eb508470f81007cc4a25e3f76accd9 *)
Definition extracted_goal_directed_composition :=
  CPythonSpecialization.conditional_contextual_refinement.
