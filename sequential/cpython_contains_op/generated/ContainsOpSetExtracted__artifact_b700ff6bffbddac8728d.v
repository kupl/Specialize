(** The specialization installation path was checked against Python/specialize.c:2949 (_Py_Specialize_ContainsOp). *)
From CRIS.cpython_common Require Import MetaTemplates.
(** Generated from [CONTAINS_OP_SET] in CPython
    3.15.0b4 (0a6fa6274a6c0ab38758302e85e1625920dbd2ad). Do not edit. *)
From Stdlib Require Import List String Bool.
From CRIS.cpython_common Require Import Specialization.
From CRIS.cpython_contains_op Require Import ContainsOp.
From CRIS.cpython_contains_op.generated Require Import
  ContainsOpConstructionExtracted__artifact_b700ff6bffbddac8728d.

Import ListNotations.
Open Scope string_scope.

Module ContainsOpSetExtracted__artifact_b700ff6bffbddac8728d.
  Import CPythonContainsOp ContainsOpConstructionExtracted__artifact_b700ff6bffbddac8728d.


  Definition proof_binding_source_rule_sha256 : string :=
    "0e713984882df885c33a6c6c03d89555bdc3850c5cc74609f26c58360c91bba4".
  Definition proof_binding_fast_action_kind : string :=
    "uop".
  Definition proof_binding_fast_action_uop : string :=
    "_CONTAINS_OP_SET".
  Definition proof_binding_fast_action_helper : string :=
    "".
  Definition proof_binding_fast_action_operation : string :=
    "".
  Definition proof_binding_fast_action_body_sha256 : string :=
    "5c7ca63628c90f591aba073b5ef968ab15f26758a0b740f325a393f05e11cd25".
  Definition proof_binding_action_precondition_facts_sha256 : string :=
    "a2a32a08b2e2cd1ffb742a766f6a92db5be490c6aeb2f0dd79360bb6d99eb7b9".
  Definition proof_binding_guard_facts_sha256 : string :=
    "c1977c2c893454c90cfb65ecefe3d850201afee526c6285d806fa80246375717".
  Definition proof_binding_macro_parts_sha256 : string :=
    "1bc9e5392aa590271facc4f59ed8f795d0d3eba57be623f84db0ec4ef88820b3".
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
    "855764e23c412282ead31b3f47555f115a119fa6368013a8a09f8cd6117c24bd".

  Definition source_version : string :=
    "3.15.0b4".
  Definition source_commit : string := "0a6fa6274a6c0ab38758302e85e1625920dbd2ad".
  Definition source_file : string := "Python/bytecodes.c".
  Definition source_line : nat := 3411.
  Definition opcode_name : string := "CONTAINS_OP_SET".
  Definition opcode_number : nat := 173.
  Definition family_name : string := "CONTAINS_OP".
  Definition deopt_target : string := "CONTAINS_OP".
  Definition macro_parts : list string :=
    ["_GUARD_TOS_ANY_SET"; "unused/1"; "_CONTAINS_OP_SET"; "_POP_TOP"; "_POP_TOP"].
  Definition guard_conditions : list string :=
    ["! PyAnySet_CheckExact ( o )"].
  Definition runtime_effects : list string :=
    ["_CONTAINS_OP_SET:ERROR_NO_POP:python_exception"].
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
End ContainsOpSetExtracted__artifact_b700ff6bffbddac8728d.

Print Assumptions ContainsOpSetExtracted__artifact_b700ff6bffbddac8728d.extracted_guard_sufficient.
Print Assumptions ContainsOpSetExtracted__artifact_b700ff6bffbddac8728d.extracted_refinement.
Print Assumptions ContainsOpSetExtracted__artifact_b700ff6bffbddac8728d.extracted_deopt_preservation.
Print Assumptions
  ContainsOpSetExtracted__artifact_b700ff6bffbddac8728d.extracted_conditional_contextual_refinement.
Print Assumptions ContainsOpSetExtracted__artifact_b700ff6bffbddac8728d.extracted_dispatch_matches_generic.

(** meta.pure-guarded-operation.v1 *)
Definition extracted_meta_template_lifting := PureGuardedOperation.conditional_refinement.
