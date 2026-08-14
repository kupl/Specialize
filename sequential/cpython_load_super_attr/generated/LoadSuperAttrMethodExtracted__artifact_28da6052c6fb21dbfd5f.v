(** The specialization installation path was checked against Python/specialize.c:843 (_Py_Specialize_LoadSuperAttr). *)
From CRIS.cpython_common Require Import Specialization.
(** Generated from [LOAD_SUPER_ATTR_METHOD] in CPython
    3.14.6 (c63aec69bd59c55314c06c23f4c22c03de76fe45). Do not edit. *)
From Stdlib Require Import List String Bool.
From CRIS.cpython_common Require Import Specialization.
From CRIS.cpython_load_super_attr Require Import LoadSuperAttr.
From CRIS.cpython_load_super_attr.generated Require Import
  LoadSuperAttrConstructionExtracted__artifact_28da6052c6fb21dbfd5f.

Import ListNotations.
Open Scope string_scope.

Module LoadSuperAttrMethodExtracted__artifact_28da6052c6fb21dbfd5f.
  Import CPythonLoadSuperAttr LoadSuperAttrConstructionExtracted__artifact_28da6052c6fb21dbfd5f.


  Definition proof_binding_source_rule_sha256 : string :=
    "719a20372202bec42242ca5793d162d4cf83f469bb50b1aaee4e73a192b23027".
  Definition proof_binding_fast_action_kind : string :=
    "uop".
  Definition proof_binding_fast_action_uop : string :=
    "_LOAD_SUPER_ATTR_METHOD".
  Definition proof_binding_fast_action_helper : string :=
    "".
  Definition proof_binding_fast_action_operation : string :=
    "".
  Definition proof_binding_fast_action_body_sha256 : string :=
    "4e1d6ff9861f3a23733ce2bbd50e86f0198f3bd8513922bc7ad78a08c14587bb".
  Definition proof_binding_action_precondition_facts_sha256 : string :=
    "b438fd4fec03b465a9aaed5a4241761d64fec82e495b5ef45223e17b101481d9".
  Definition proof_binding_guard_facts_sha256 : string :=
    "4135d105d6b85a4676b6de405023fd209e219054877314671b8a56d9c0c6965e".
  Definition proof_binding_macro_parts_sha256 : string :=
    "aad6fc60b09b03204aa6cd1e97e025ec7b4a292ef1305f8ed1d86b57ace4cd8a".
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
    "40d6844bf66f260947baf3b353c83141c5d9a0c00a27bf49929f40b54c5a6839".

  Definition source_version : string :=
    "3.14.6".
  Definition source_commit : string := "c63aec69bd59c55314c06c23f4c22c03de76fe45".
  Definition source_file : string := "Python/bytecodes.c".
  Definition source_line : nat := 2237.
  Definition opcode_name : string := "LOAD_SUPER_ATTR_METHOD".
  Definition opcode_number : nat := 195.
  Definition family_name : string := "LOAD_SUPER_ATTR".
  Definition deopt_target : string := "LOAD_SUPER_ATTR".
  Definition macro_parts : list string :=
    ["unused/1"; "_LOAD_SUPER_ATTR_METHOD"].
  Definition guard_uops : list string :=
    ["_LOAD_SUPER_ATTR_METHOD"; "_LOAD_SUPER_ATTR_METHOD"].
  Definition guard_conditions : list string :=
    ["global_super != ( PyObject * ) & PySuper_Type"; "! PyType_Check ( class )"].
  Definition runtime_effects : list string :=
    ["_LOAD_SUPER_ATTR_METHOD:ERROR_NO_POP:python_exception"].
  Definition required_contract : string :=
    "trusted:uop:_LOAD_SUPER_ATTR_METHOD".

  Definition extracted_kind : SuperAttrKind := SuperAttrMethod.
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
      observe_method (extracted_dispatch input) =
      observe_method (extracted_generic input).
  Proof.
    intros input.
    pose proof
      (extracted_conditional_contextual_refinement input) as Hrefinement.
    exact Hrefinement.
  Qed.
End LoadSuperAttrMethodExtracted__artifact_28da6052c6fb21dbfd5f.

Print Assumptions LoadSuperAttrMethodExtracted__artifact_28da6052c6fb21dbfd5f.extracted_guard_sufficient.
Print Assumptions LoadSuperAttrMethodExtracted__artifact_28da6052c6fb21dbfd5f.extracted_refinement.
Print Assumptions LoadSuperAttrMethodExtracted__artifact_28da6052c6fb21dbfd5f.extracted_deopt_preservation.
Print Assumptions
  LoadSuperAttrMethodExtracted__artifact_28da6052c6fb21dbfd5f.extracted_conditional_contextual_refinement.
Print Assumptions
  LoadSuperAttrMethodExtracted__artifact_28da6052c6fb21dbfd5f.extracted_dispatch_observation_matches_generic.

(** Goal-directed proof binding.  The hash is computed after erasing opcode, family, uop, helper, and provenance names. *)
(** proof-schema: proof-schema.conditional-dispatch.v1 *)
(** proof-goal-sha256: 3c230f4bde3ed32e08982691323abcf0679063b2b5944b2d6be6c48ed02b1a84 *)
Definition extracted_goal_directed_composition :=
  CPythonSpecialization.conditional_contextual_refinement.
