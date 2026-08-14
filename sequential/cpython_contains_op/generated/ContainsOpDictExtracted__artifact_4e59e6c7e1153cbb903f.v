(** The specialization installation path was checked against Python/specialize.c:2923 (_Py_Specialize_ContainsOp). *)
From CRIS.cpython_common Require Import Specialization.
(** Generated from a typed semantic CONTAINS_OP component in
    CPython 3.16.0a0 (cd98657f0a8767e44c1db40dadedb5e278f7bdac).
    Concrete opcode/uop spellings are diagnostic provenance only. *)
From Stdlib Require Import List String Bool.
From CRIS.cpython_common Require Import Specialization.
From CRIS.cpython_contains_op Require Import ContainsOp.
From CRIS.cpython_contains_op.generated Require Import
  ContainsOpConstructionExtracted__artifact_4e59e6c7e1153cbb903f.

Import ListNotations.
Open Scope string_scope.

Module ContainsOpDictExtracted__artifact_4e59e6c7e1153cbb903f.
  Import CPythonContainsOp ContainsOpConstructionExtracted__artifact_4e59e6c7e1153cbb903f.


  Definition proof_binding_source_rule_sha256 : string :=
    "5d0e64f5762aca6a755567dde8f9e50e37f35487cd6203d5a94e4612c68088ab".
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
    "7761c87130c2b8917b1bac252904259ca019d6cf24de7b26772d0f694bfd6ef1".
  Definition proof_binding_guard_facts_sha256 : string :=
    "dbdf7a39131ec71844d458652e621a2ca316cc71556fb57b2fae78ec3a7ebe5f".
  Definition proof_binding_macro_parts_sha256 : string :=
    "188359a05bd5050c8afd51c030a25956f3bc057ebebc7e2743deed30c8f5418b".
  Definition proof_binding_state_counter_access_facts_sha256 : string :=
    "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945".
  Definition proof_binding_predicate_semantic_ids : list string :=
    ["cpython.predicate.exact-dict-family.v1"; "cpython.predicate.exact-dict-family.v1"; "cpython.predicate.exact-dict-family.v1"].
  Definition proof_binding_predicate_semantic_sha256s : list string :=
    ["05bacaceb89f35337ea7b3bd0d09a3d9f1c9341640a41e4d360e7e9a44a68ac5"; "05bacaceb89f35337ea7b3bd0d09a3d9f1c9341640a41e4d360e7e9a44a68ac5"; "05bacaceb89f35337ea7b3bd0d09a3d9f1c9341640a41e4d360e7e9a44a68ac5"].
  Definition proof_binding_predicate_semantic_contexts : list string :=
    ["guard"; "fast-action-assert"; "installation"].
  Definition proof_binding_predicate_semantics_sha256 : string :=
    "41f5f0e761c207c339dbdb2e953860543f37445dc3dc92baf6a3ee8e25309ab1".
  Definition proof_binding_fact_provenance_sha256 : string :=
    "7d4ca8d95d69331b231dac9808ab5bbb18bbe72bfdb71e3431d7cfd2d8c4c370".

  Definition source_version : string :=
    "3.16.0a0".
  Definition source_commit : string := "cd98657f0a8767e44c1db40dadedb5e278f7bdac".
  Definition source_file : string := "Python/bytecodes.c".
  Definition source_line : nat := 3408.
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
End ContainsOpDictExtracted__artifact_4e59e6c7e1153cbb903f.

Print Assumptions ContainsOpDictExtracted__artifact_4e59e6c7e1153cbb903f.extracted_guard_sufficient.
Print Assumptions ContainsOpDictExtracted__artifact_4e59e6c7e1153cbb903f.extracted_refinement.
Print Assumptions ContainsOpDictExtracted__artifact_4e59e6c7e1153cbb903f.extracted_deopt_preservation.
Print Assumptions
  ContainsOpDictExtracted__artifact_4e59e6c7e1153cbb903f.extracted_conditional_contextual_refinement.
Print Assumptions ContainsOpDictExtracted__artifact_4e59e6c7e1153cbb903f.extracted_dispatch_matches_generic.

(** Goal-directed proof binding.  The hash is computed after erasing opcode, family, uop, helper, and provenance names. *)
(** proof-schema: proof-schema.conditional-dispatch.v1 *)
(** proof-goal-sha256: 202899947a812fbf301954a937caaa1ea0eb508470f81007cc4a25e3f76accd9 *)
Definition extracted_goal_directed_composition :=
  CPythonSpecialization.conditional_contextual_refinement.
