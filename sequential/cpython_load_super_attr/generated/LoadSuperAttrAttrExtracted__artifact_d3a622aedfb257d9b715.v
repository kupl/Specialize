(** The specialization installation path was checked against Python/specialize.c:484 (_Py_Specialize_LoadSuperAttr). *)
(** Generated from [LOAD_SUPER_ATTR_ATTR] in CPython
    3.15.0rc1+dev (10c48a93598883bc8882909f9d5f56f99f9d2c38). Do not edit. *)
From Stdlib Require Import List String Bool.
From CRIS.cpython_common Require Import Specialization.
From CRIS.cpython_load_super_attr Require Import LoadSuperAttr.
From CRIS.cpython_load_super_attr.generated Require Import
  LoadSuperAttrConstructionExtracted.

Import ListNotations.
Open Scope string_scope.

Module LoadSuperAttrAttrExtracted__artifact_d3a622aedfb257d9b715.
  Import CPythonLoadSuperAttr LoadSuperAttrConstructionExtracted.


  Definition proof_binding_source_rule_sha256 : string :=
    "9cd532bc59c245c36dbf4ab3709130c63f38b6f9d2d23a0d2d87372f52b7b7ab".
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
  Definition proof_binding_guard_facts_sha256 : string :=
    "fbe092996ccaed239f5a741696e2a02c8f0e8535eee4e0df4f90e76c805df8e8".
  Definition proof_binding_macro_parts_sha256 : string :=
    "63b8278e88eb63ff8d213a42e1fb12d9b4da44aeb81f5aeed56c69d3c6b41582".
  Definition proof_binding_fact_provenance_sha256 : string :=
    "597741e639847092ed3002954767841207678c1a6d1339be27d9f524cb260425".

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
    CPythonSpecialization.dispatch extracted_semantics input.

  Theorem extracted_conditional_contextual_refinement :
    forall input,
      extracted_contextual_refinement
        (extracted_dispatch input) (extracted_generic input).
  Proof.
    intros input.
    exact (CPythonSpecialization.conditional_contextual_refinement
      extracted_semantics extracted_proof_obligations input).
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
End LoadSuperAttrAttrExtracted__artifact_d3a622aedfb257d9b715.

Print Assumptions LoadSuperAttrAttrExtracted__artifact_d3a622aedfb257d9b715.extracted_guard_sufficient.
Print Assumptions LoadSuperAttrAttrExtracted__artifact_d3a622aedfb257d9b715.extracted_refinement.
Print Assumptions LoadSuperAttrAttrExtracted__artifact_d3a622aedfb257d9b715.extracted_deopt_preservation.
Print Assumptions
  LoadSuperAttrAttrExtracted__artifact_d3a622aedfb257d9b715.extracted_conditional_contextual_refinement.
Print Assumptions
  LoadSuperAttrAttrExtracted__artifact_d3a622aedfb257d9b715.extracted_dispatch_observation_matches_generic.
