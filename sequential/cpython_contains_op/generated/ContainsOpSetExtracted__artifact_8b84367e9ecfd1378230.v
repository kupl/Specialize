(** The specialization installation path was checked against Python/specialize.c:2927 (_Py_Specialize_ContainsOp). *)
(** Generated from [CONTAINS_OP_SET] in CPython
    3.16.0a0 (1d90627f1660253b30e5efc2ca092a6231737993). Do not edit. *)
From Stdlib Require Import List String Bool.
From CRIS.cpython_common Require Import Specialization.
From CRIS.cpython_contains_op Require Import ContainsOp.
From CRIS.cpython_contains_op.generated Require Import
  ContainsOpConstructionExtracted.

Import ListNotations.
Open Scope string_scope.

Module ContainsOpSetExtracted__artifact_8b84367e9ecfd1378230.
  Import CPythonContainsOp ContainsOpConstructionExtracted.


  Definition proof_binding_source_rule_sha256 : string :=
    "4d92b372a69e08266f4eb0d5b1940291a3fbbfa04170f12586070f6bcbe6fec7".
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
  Definition proof_binding_guard_facts_sha256 : string :=
    "c1977c2c893454c90cfb65ecefe3d850201afee526c6285d806fa80246375717".
  Definition proof_binding_macro_parts_sha256 : string :=
    "1bc9e5392aa590271facc4f59ed8f795d0d3eba57be623f84db0ec4ef88820b3".
  Definition proof_binding_fact_provenance_sha256 : string :=
    "dd441dfd99133b8322fb38ec972939bfac8797d2b0948fb6cad0256ac2b35402".

  Definition source_version : string :=
    "3.16.0a0".
  Definition source_commit : string := "1d90627f1660253b30e5efc2ca092a6231737993".
  Definition source_file : string := "Python/bytecodes.c".
  Definition source_line : nat := 3384.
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
      extracted_dispatch input = generic_contains (extracted_state input).
  Proof.
    intros input. exact (extracted_conditional_contextual_refinement input).
  Qed.
End ContainsOpSetExtracted__artifact_8b84367e9ecfd1378230.

Print Assumptions ContainsOpSetExtracted__artifact_8b84367e9ecfd1378230.extracted_guard_sufficient.
Print Assumptions ContainsOpSetExtracted__artifact_8b84367e9ecfd1378230.extracted_refinement.
Print Assumptions ContainsOpSetExtracted__artifact_8b84367e9ecfd1378230.extracted_deopt_preservation.
Print Assumptions
  ContainsOpSetExtracted__artifact_8b84367e9ecfd1378230.extracted_conditional_contextual_refinement.
Print Assumptions ContainsOpSetExtracted__artifact_8b84367e9ecfd1378230.extracted_dispatch_matches_generic.
