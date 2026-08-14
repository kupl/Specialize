(** The specialization installation path was checked against Python/specialize.c:2601 (_Py_Specialize_BinaryOp). *)
From CRIS.cpython_common Require Import Specialization.
(** Generated from [BINARY_OP_INPLACE_ADD_UNICODE] in CPython
    3.14.6 (c63aec69bd59c55314c06c23f4c22c03de76fe45). Do not edit. *)
From Stdlib Require Import List String Bool.
From CRIS.cpython_common Require Import Specialization.
From CRIS.cpython_unicode_add Require Import UnicodeAdd.
From CRIS.cpython_unicode_add.generated Require Import
  UnicodeAddConstructionExtracted__artifact_8fac4dff9b115cac46fb.

Import ListNotations.
Open Scope string_scope.

Module BinaryOpInplaceAddUnicodeExtracted__artifact_8fac4dff9b115cac46fb.
  Import CPythonUnicodeAdd UnicodeAddConstructionExtracted__artifact_8fac4dff9b115cac46fb.


  Definition proof_binding_source_rule_sha256 : string :=
    "1b319924ea273f88136fa55bba410ed34ca9a0b1b8df614c45f99c5056ce7519".
  Definition proof_binding_fast_action_kind : string :=
    "uop".
  Definition proof_binding_fast_action_uop : string :=
    "_BINARY_OP_INPLACE_ADD_UNICODE".
  Definition proof_binding_fast_action_helper : string :=
    "".
  Definition proof_binding_fast_action_operation : string :=
    "".
  Definition proof_binding_fast_action_body_sha256 : string :=
    "813ebef9a9d6ee3ef68ba538799897488a62b8f4acbcc5cfac3761a3a10bdd3b".
  Definition proof_binding_action_precondition_facts_sha256 : string :=
    "99e33b79d1e8a26c9a96b62fa659b331c156678923c8fcd697a7a0d2fdad54d9".
  Definition proof_binding_guard_facts_sha256 : string :=
    "040ad942609536e443e62c65abb1fe8184db62df3acf51f005b417fee2bb18d7".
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
    "3573761eeba00284c074be0e2109c7b476477a10f21afbc2e40abee46789ed57".

  Definition source_version : string :=
    "3.14.6".
  Definition source_commit : string := "c63aec69bd59c55314c06c23f4c22c03de76fe45".
  Definition source_file : string := "Python/bytecodes.c".
  Definition source_line : nat := 837.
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
End BinaryOpInplaceAddUnicodeExtracted__artifact_8fac4dff9b115cac46fb.

Print Assumptions BinaryOpInplaceAddUnicodeExtracted__artifact_8fac4dff9b115cac46fb.extracted_guard_sufficient.
Print Assumptions BinaryOpInplaceAddUnicodeExtracted__artifact_8fac4dff9b115cac46fb.extracted_refinement.
Print Assumptions BinaryOpInplaceAddUnicodeExtracted__artifact_8fac4dff9b115cac46fb.extracted_deopt_preservation.
Print Assumptions BinaryOpInplaceAddUnicodeExtracted__artifact_8fac4dff9b115cac46fb.extracted_conditional_contextual_refinement.
Print Assumptions BinaryOpInplaceAddUnicodeExtracted__artifact_8fac4dff9b115cac46fb.extracted_dispatch_matches_generic.

(** Goal-directed proof binding.  The hash is computed after erasing opcode, family, uop, helper, and provenance names. *)
(** proof-schema: proof-schema.conditional-dispatch.v1 *)
(** proof-goal-sha256: 0cd0006ae3abf96088ae7c84ac380626a0b49a7e78c2fc266454fdef63786fbc *)
Definition extracted_goal_directed_composition :=
  CPythonSpecialization.conditional_contextual_refinement.
