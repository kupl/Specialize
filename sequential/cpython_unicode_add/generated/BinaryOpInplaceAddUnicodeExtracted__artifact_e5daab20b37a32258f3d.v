(** The specialization installation path was checked against Python/specialize.c:2387 (_Py_Specialize_BinaryOp). *)
From CRIS.cpython_common Require Import Specialization.
(** Generated from [BINARY_OP_INPLACE_ADD_UNICODE] in CPython
    3.15.0rc1+dev (10c48a93598883bc8882909f9d5f56f99f9d2c38). Do not edit. *)
From Stdlib Require Import List String Bool.
From CRIS.cpython_common Require Import Specialization.
From CRIS.cpython_unicode_add Require Import UnicodeAdd.
From CRIS.cpython_unicode_add.generated Require Import
  UnicodeAddConstructionExtracted__artifact_e5daab20b37a32258f3d.

Import ListNotations.
Open Scope string_scope.

Module BinaryOpInplaceAddUnicodeExtracted__artifact_e5daab20b37a32258f3d.
  Import CPythonUnicodeAdd UnicodeAddConstructionExtracted__artifact_e5daab20b37a32258f3d.


  Definition proof_binding_source_rule_sha256 : string :=
    "58a3f40593f536875bca5cdbf1e410000f0e743d20445daf33d98fb271a55bec".
  Definition proof_binding_fast_action_kind : string :=
    "uop".
  Definition proof_binding_fast_action_uop : string :=
    "_BINARY_OP_INPLACE_ADD_UNICODE".
  Definition proof_binding_fast_action_helper : string :=
    "".
  Definition proof_binding_fast_action_operation : string :=
    "".
  Definition proof_binding_fast_action_body_sha256 : string :=
    "03ea3aae1e3f8d9ed4d33d95c95ef6a3bae47859b31f2dca8147a5b683de974e".
  Definition proof_binding_action_precondition_facts_sha256 : string :=
    "ddc21002cc22cb12cf4b811bd7e43b35984c6391a5da68fe27f0e76d9649b054".
  Definition proof_binding_guard_facts_sha256 : string :=
    "769894543c4df06fc9b6d910b3c8ed54d642a349aa4c2d601d02129dfd185a0b".
  Definition proof_binding_macro_parts_sha256 : string :=
    "426341ccf79e272c3afe21d3c263335263e10e9d9bd2fdcb8553f469beeb4235".
  Definition proof_binding_state_counter_access_facts_sha256 : string :=
    "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945".
  Definition proof_binding_predicate_semantic_ids : list string :=
    ["cpython.predicate.exact-string.v1"; "cpython.predicate.exact-string.v1"; "cpython.predicate.exact-string.v1"; "cpython.predicate.exact-string.v1"; "cpython.predicate.exact-string.v1"].
  Definition proof_binding_predicate_semantic_sha256s : list string :=
    ["f57dc9793f9576da55212536f2012e34168fa4138a7cf83de9e8af16724ac121"; "f57dc9793f9576da55212536f2012e34168fa4138a7cf83de9e8af16724ac121"; "f57dc9793f9576da55212536f2012e34168fa4138a7cf83de9e8af16724ac121"; "f57dc9793f9576da55212536f2012e34168fa4138a7cf83de9e8af16724ac121"; "f57dc9793f9576da55212536f2012e34168fa4138a7cf83de9e8af16724ac121"].
  Definition proof_binding_predicate_semantic_contexts : list string :=
    ["guard"; "guard"; "fast-action-assert"; "fast-action-assert"; "installation"].
  Definition proof_binding_predicate_semantics_sha256 : string :=
    "908f8342852e26ae6dbfa8a075842dd9baaaa3f068b42d29d1a5f1a5af553182".
  Definition proof_binding_fact_provenance_sha256 : string :=
    "d0765305bfe9ae2ffbb494980ad1432fa80ebdfb110f3ba1ab3ed15f2fbe3dc3".

  Definition source_version : string :=
    "3.15.0rc1+dev".
  Definition source_commit : string := "10c48a93598883bc8882909f9d5f56f99f9d2c38".
  Definition source_file : string := "Python/bytecodes.c".
  Definition source_line : nat := 1069.
  Definition opcode_name : string := "BINARY_OP_INPLACE_ADD_UNICODE".
  Definition opcode_number : nat := 3.
  Definition family_name : string := "BINARY_OP".
  Definition deopt_target : string := "BINARY_OP".
  Definition macro_parts : list string :=
    ["_GUARD_TOS_UNICODE"; "_GUARD_NOS_UNICODE"; "unused/5"; "_BINARY_OP_INPLACE_ADD_UNICODE"].
  Definition guard_conditions : list string :=
    ["! PyUnicode_CheckExact ( value_o )"; "! PyUnicode_CheckExact ( o )"; "PyStackRef_AsPyObjectBorrow ( * target_local ) != left_o"].
  Definition runtime_effects : list string :=
    ["_BINARY_OP_INPLACE_ADD_UNICODE:ERROR_IF:python_exception"].
  Definition required_contract : string :=
    "trusted:uop:_BINARY_OP_INPLACE_ADD_UNICODE".

  Definition extracted_kind : UnicodeAddKind := UnicodeAddInplace.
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
End BinaryOpInplaceAddUnicodeExtracted__artifact_e5daab20b37a32258f3d.

Print Assumptions BinaryOpInplaceAddUnicodeExtracted__artifact_e5daab20b37a32258f3d.extracted_guard_sufficient.
Print Assumptions BinaryOpInplaceAddUnicodeExtracted__artifact_e5daab20b37a32258f3d.extracted_refinement.
Print Assumptions BinaryOpInplaceAddUnicodeExtracted__artifact_e5daab20b37a32258f3d.extracted_deopt_preservation.
Print Assumptions BinaryOpInplaceAddUnicodeExtracted__artifact_e5daab20b37a32258f3d.extracted_conditional_contextual_refinement.
Print Assumptions BinaryOpInplaceAddUnicodeExtracted__artifact_e5daab20b37a32258f3d.extracted_dispatch_matches_generic.

(** Goal-directed proof binding.  The hash is computed after erasing opcode, family, uop, helper, and provenance names. *)
(** proof-schema: proof-schema.conditional-dispatch.v1 *)
(** proof-goal-sha256: 7878f2a7aadcddbc5c1b5678ee09c56074dc3b668a5559516988420017839a84 *)
Definition extracted_goal_directed_composition :=
  CPythonSpecialization.conditional_contextual_refinement.
