(** The specialization installation path was checked against Python/specialize.c:484 (_Py_Specialize_LoadSuperAttr). *)
From CRIS.cpython_common Require Import Specialization.
(** Generated from [LOAD_SUPER_ATTR_ATTR] in CPython
    3.16.0a0 (cd98657f0a8767e44c1db40dadedb5e278f7bdac). Do not edit. *)
From Stdlib Require Import List String Bool.
From CRIS.cpython_common Require Import Specialization.
From CRIS.cpython_load_super_attr Require Import LoadSuperAttr.
From CRIS.cpython_load_super_attr.generated Require Import
  LoadSuperAttrConstructionExtracted__artifact_d634a0288aa2adc07376.

Import ListNotations.
Open Scope string_scope.

Module LoadSuperAttrAttrExtracted__artifact_d634a0288aa2adc07376.
  Import CPythonLoadSuperAttr LoadSuperAttrConstructionExtracted__artifact_d634a0288aa2adc07376.


  Definition proof_binding_source_rule_sha256 : string :=
    "1760effb7acfe68642e61863aacab0ae4f757140ae3ced60c81b48178b32d974".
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
    "e20a25c3ec2ee92caf57f4fedbba0f5e769c6aea9b1b03be6fffba080e1b45ec".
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
    "9e8e4b9761941de4e59adea90f08acdcff4d212965aa1e6826614d5085767257".

  Definition source_version : string :=
    "3.16.0a0".
  Definition source_commit : string := "cd98657f0a8767e44c1db40dadedb5e278f7bdac".
  Definition source_file : string := "Python/bytecodes.c".
  Definition source_line : nat := 2756.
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
End LoadSuperAttrAttrExtracted__artifact_d634a0288aa2adc07376.

Print Assumptions LoadSuperAttrAttrExtracted__artifact_d634a0288aa2adc07376.extracted_guard_sufficient.
Print Assumptions LoadSuperAttrAttrExtracted__artifact_d634a0288aa2adc07376.extracted_refinement.
Print Assumptions LoadSuperAttrAttrExtracted__artifact_d634a0288aa2adc07376.extracted_deopt_preservation.
Print Assumptions
  LoadSuperAttrAttrExtracted__artifact_d634a0288aa2adc07376.extracted_conditional_contextual_refinement.
Print Assumptions
  LoadSuperAttrAttrExtracted__artifact_d634a0288aa2adc07376.extracted_dispatch_observation_matches_generic.

(** Goal-directed proof binding.  The hash is computed after erasing opcode, family, uop, helper, and provenance names. *)
(** proof-schema: proof-schema.conditional-dispatch.v1 *)
(** proof-goal-sha256: 80858d2d09c1ded457cdb10ec5164bf0e331d2104bad788f17c74def1cb4c176 *)
Definition extracted_goal_directed_composition :=
  CPythonSpecialization.conditional_contextual_refinement.
