(** The specialization installation path was checked against Python/specialize.c:3120 (_Py_Specialize_ContainsOp). *)
From CRIS.cpython_common Require Import Specialization.
(** Generated from a typed semantic CONTAINS_OP component in
    CPython 3.14.6 (c63aec69bd59c55314c06c23f4c22c03de76fe45).
    Concrete opcode/uop spellings are diagnostic provenance only. *)
From Stdlib Require Import List String Bool.
From CRIS.cpython_common Require Import Specialization.
From CRIS.cpython_contains_op Require Import ContainsOp.
From CRIS.cpython_contains_op.generated Require Import
  ContainsOpConstructionExtracted__artifact_45c331267a0ffa18d58a.

Import ListNotations.
Open Scope string_scope.

Module ContainsOpSetExtracted__artifact_45c331267a0ffa18d58a.
  Import CPythonContainsOp ContainsOpConstructionExtracted__artifact_45c331267a0ffa18d58a.


  Definition proof_binding_source_rule_sha256 : string :=
    "9f3de8eb5af8eaf4786100047ab17bd0bf52edd0ab73d931bcf21713b15e1bea".
  Definition proof_binding_fast_action_kind : string :=
    "uop".
  Definition proof_binding_fast_action_uop : string :=
    "_CONTAINS_OP_SET".
  Definition proof_binding_fast_action_helper : string :=
    "".
  Definition proof_binding_fast_action_operation : string :=
    "".
  Definition proof_binding_fast_action_body_sha256 : string :=
    "b5c126bb26f9e21dcc5b368c2163044537656c53fbbe518505df3b1c95b54e04".
  Definition proof_binding_action_precondition_facts_sha256 : string :=
    "06649bbc370013fe4c0871bb6dae0c3d3255236b8c43a75ec71151c8091d434a".
  Definition proof_binding_guard_facts_sha256 : string :=
    "952ed9c126c99575ca308fbe453736b18083b971ea56259db33fa178dd58f54b".
  Definition proof_binding_macro_parts_sha256 : string :=
    "a1b3b41d9082c9c69eb14c5a23841d82a7d2b52be6d440c043485b033d2e7c54".
  Definition proof_binding_state_counter_access_facts_sha256 : string :=
    "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945".
  Definition proof_binding_predicate_semantic_ids : list string :=
    ["cpython.predicate.exact-set-family.v1"; "cpython.predicate.exact-set-family.v1"; "cpython.predicate.exact-frozenset.v1"; "cpython.predicate.exact-set.v1"].
  Definition proof_binding_predicate_semantic_sha256s : list string :=
    ["516cf4550fa577f7314442255854b1bb1eaf4b5fcebfeb184b8116605cf24bd9"; "516cf4550fa577f7314442255854b1bb1eaf4b5fcebfeb184b8116605cf24bd9"; "55b602e22eef61491f0eef4bd124f85ad5a1977af0e87d9125159cca74f6fc65"; "5dba38481b5f62e95dde0669dd19e540edeee4bad7d59b6456d49ea0e596ffb8"].
  Definition proof_binding_predicate_semantic_contexts : list string :=
    ["guard"; "fast-action-assert"; "installation"; "installation"].
  Definition proof_binding_predicate_semantics_sha256 : string :=
    "8ea0511afb0251cea70d241011c5075dff239c94a9ec8614e8b447f987a3bf69".
  Definition proof_binding_fact_provenance_sha256 : string :=
    "dc356464e63d8cc0bf37ad9702cee19d5f146325b0afd834b24d97cd74dd9520".

  Definition source_version : string :=
    "3.14.6".
  Definition source_commit : string := "c63aec69bd59c55314c06c23f4c22c03de76fe45".
  Definition source_file : string := "Python/bytecodes.c".
  Definition source_line : nat := 2792.
  Definition opcode_name : string := "CONTAINS_OP_SET".
  Definition opcode_number : nat := 170.
  Definition family_name : string := "CONTAINS_OP".
  Definition deopt_target : string := "CONTAINS_OP".
  Definition macro_parts : list string :=
    ["_GUARD_TOS_ANY_SET"; "unused/1"; "_CONTAINS_OP_SET"].
  Definition guard_conditions : list string :=
    ["! PyAnySet_CheckExact ( o )"].
  Definition runtime_effects : list string :=
    ["_CONTAINS_OP_SET:ERROR_IF:python_exception"].
  Definition required_contract : string :=
    "trusted:uop:_CONTAINS_OP_SET".

  Definition extracted_kind : ContainsKind := ContainsSet.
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
End ContainsOpSetExtracted__artifact_45c331267a0ffa18d58a.

Print Assumptions ContainsOpSetExtracted__artifact_45c331267a0ffa18d58a.extracted_guard_sufficient.
Print Assumptions ContainsOpSetExtracted__artifact_45c331267a0ffa18d58a.extracted_refinement.
Print Assumptions ContainsOpSetExtracted__artifact_45c331267a0ffa18d58a.extracted_deopt_preservation.
Print Assumptions
  ContainsOpSetExtracted__artifact_45c331267a0ffa18d58a.extracted_conditional_contextual_refinement.
Print Assumptions ContainsOpSetExtracted__artifact_45c331267a0ffa18d58a.extracted_dispatch_matches_generic.

(** Goal-directed proof binding.  The hash is computed after erasing opcode, family, uop, helper, and provenance names. *)
(** proof-schema: proof-schema.conditional-dispatch.v1 *)
(** proof-goal-sha256: 202899947a812fbf301954a937caaa1ea0eb508470f81007cc4a25e3f76accd9 *)
Definition extracted_goal_directed_composition :=
  CPythonSpecialization.conditional_contextual_refinement.
