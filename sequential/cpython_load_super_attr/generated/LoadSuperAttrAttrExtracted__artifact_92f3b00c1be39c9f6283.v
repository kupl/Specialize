(** The specialization installation path was checked against Python/specialize.c:484 (_Py_Specialize_LoadSuperAttr). *)
From CRIS.cpython_common Require Import Specialization.
(** Generated from [LOAD_SUPER_ATTR_ATTR] in CPython
    3.15.0rc1+dev (10c48a93598883bc8882909f9d5f56f99f9d2c38). Do not edit. *)
From Stdlib Require Import List String Bool.
From CRIS.cpython_common Require Import Specialization.
From CRIS.cpython_load_super_attr Require Import LoadSuperAttr.
From CRIS.cpython_load_super_attr.generated Require Import
  LoadSuperAttrConstructionExtracted__artifact_92f3b00c1be39c9f6283.

Import ListNotations.
Open Scope string_scope.

Module LoadSuperAttrAttrExtracted__artifact_92f3b00c1be39c9f6283.
  Import CPythonLoadSuperAttr LoadSuperAttrConstructionExtracted__artifact_92f3b00c1be39c9f6283.


  Definition proof_binding_source_rule_sha256 : string :=
    "336810f88f0ba7d34e5ce95292b5582ac95934b0c3826260b42e9ce1527f5825".
  Definition proof_binding_fast_action_kind : string :=
    "uop".
  Definition proof_binding_fast_action_uop : string :=
    "_LOAD_SUPER_ATTR_ATTR".
  Definition proof_binding_fast_action_helper : string :=
    "".
  Definition proof_binding_fast_action_operation : string :=
    "".
  Definition proof_binding_fast_action_body_sha256 : string :=
    "4431222bda4c05cd31dca54ce1925462ce3db66322b331348765294d0c30dec5".
  Definition proof_binding_action_precondition_facts_sha256 : string :=
    "d5a9d4f2ec21c84509a4eff76776e227e249b8905e49154dc5a48c28cf65bdb2".
  Definition proof_binding_guard_facts_sha256 : string :=
    "fbe092996ccaed239f5a741696e2a02c8f0e8535eee4e0df4f90e76c805df8e8".
  Definition proof_binding_macro_parts_sha256 : string :=
    "63b8278e88eb63ff8d213a42e1fb12d9b4da44aeb81f5aeed56c69d3c6b41582".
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
    "c273b3f79f88ae455c7343fa3d431a5e585da6624568a68bda169d878ebb4328".

  Definition source_version : string :=
    "3.15.0rc1+dev".
  Definition source_commit : string := "10c48a93598883bc8882909f9d5f56f99f9d2c38".
  Definition source_file : string := "Python/bytecodes.c".
  Definition source_line : nat := 2786.
  Definition opcode_name : string := "LOAD_SUPER_ATTR_ATTR".
  Definition opcode_number : nat := 198.
  Definition family_name : string := "LOAD_SUPER_ATTR".
  Definition deopt_target : string := "LOAD_SUPER_ATTR".
  Definition macro_parts : list string :=
    ["unused/1"; "_LOAD_SUPER_ATTR_ATTR"].
  Definition guard_uops : list string :=
    ["_LOAD_SUPER_ATTR_ATTR"; "_LOAD_SUPER_ATTR_ATTR"].
  Definition guard_conditions : list string :=
    ["global_super != ( PyObject * ) & PySuper_Type"; "! PyType_Check ( class )"].
  Definition runtime_effects : list string :=
    ["_LOAD_SUPER_ATTR_ATTR:ERROR_IF:python_exception"].
  Definition required_contract : string :=
    "trusted:uop:_LOAD_SUPER_ATTR_ATTR".

  Definition extracted_kind : SuperAttrKind := SuperAttrPlain.
  Definition extracted_state
      (input : InstalledInput extracted_kind) : State :=
    installed_state extracted_kind input.
  Definition extracted_guard
      (input : InstalledInput extracted_kind) : bool :=
    guard_super_attr extracted_kind (extracted_state input).
  Definition extracted_specialized
      (input : InstalledInput extracted_kind) : Outcome :=
    specialized_super_attr extracted_kind (extracted_state input).
  Definition extracted_generic
      (input : InstalledInput extracted_kind) : Outcome :=
    generic_load_super_attr extracted_kind (extracted_state input).
  Definition extracted_deopt
      (input : InstalledInput extracted_kind) : InstalledInput extracted_kind :=
    input.
  Definition extracted_fast_path_precondition
      (input : InstalledInput extracted_kind) : Prop :=
    fast_path_precondition extracted_kind (extracted_state input).
  Definition extracted_contextual_refinement : Outcome -> Outcome -> Prop :=
    contextual_refinement extracted_kind.

  Theorem extracted_guard_sufficient :
    forall input,
      extracted_guard input = true ->
      extracted_fast_path_precondition input.
  Proof.
    intros input Hguard.
    apply super_attr_guard_sufficient. exact Hguard.
  Qed.

  Theorem extracted_refinement :
    forall input,
      extracted_guard input = true ->
      extracted_contextual_refinement
        (extracted_specialized input) (extracted_generic input).
  Proof.
    intros input Hguard.
    apply source_generic_context_sound. exact Hguard.
  Qed.

  Theorem extracted_deopt_preservation :
    forall input,
      extracted_guard input = false ->
      extracted_contextual_refinement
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
       CPythonSpecialization.contextual_refinement :=
         extracted_contextual_refinement |}.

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
    dispatch extracted_kind (extracted_state input).

  Theorem extracted_conditional_contextual_refinement :
    forall input,
      extracted_contextual_refinement
        (extracted_dispatch input) (extracted_generic input).
  Proof.
    intros input.
    apply dispatch_matches_generic.
    apply source_installation_sound.
  Qed.

  Theorem extracted_dispatch_observation_matches_generic :
    forall input,
      extracted_dispatch input =
      extracted_generic input.
  Proof.
    intros input.
    pose proof
      (extracted_conditional_contextual_refinement input) as Hrefinement.
    exact Hrefinement.
  Qed.
End LoadSuperAttrAttrExtracted__artifact_92f3b00c1be39c9f6283.

Print Assumptions LoadSuperAttrAttrExtracted__artifact_92f3b00c1be39c9f6283.extracted_guard_sufficient.
Print Assumptions LoadSuperAttrAttrExtracted__artifact_92f3b00c1be39c9f6283.extracted_refinement.
Print Assumptions LoadSuperAttrAttrExtracted__artifact_92f3b00c1be39c9f6283.extracted_deopt_preservation.
Print Assumptions
  LoadSuperAttrAttrExtracted__artifact_92f3b00c1be39c9f6283.extracted_conditional_contextual_refinement.
Print Assumptions
  LoadSuperAttrAttrExtracted__artifact_92f3b00c1be39c9f6283.extracted_dispatch_observation_matches_generic.

(** Goal-directed proof binding.  The hash is computed after erasing opcode, family, uop, helper, and provenance names. *)
(** proof-schema: proof-schema.conditional-dispatch.v1 *)
(** proof-goal-sha256: 80858d2d09c1ded457cdb10ec5164bf0e331d2104bad788f17c74def1cb4c176 *)
Definition extracted_goal_directed_composition :=
  CPythonSpecialization.conditional_contextual_refinement.
