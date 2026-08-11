(** The specialization installation path was checked against Python/specialize.c:484 (_Py_Specialize_LoadSuperAttr). *)
(** Generated from [LOAD_SUPER_ATTR_METHOD] in CPython
    3.16.0a0 (198a83581cfdcf9f6c4050e3d1567ab49af754eb). Do not edit. *)
From Stdlib Require Import List String Bool.
From CRIS.cpython_common Require Import Specialization.
From CRIS.cpython_load_super_attr Require Import LoadSuperAttr.
From CRIS.cpython_load_super_attr.generated Require Import
  LoadSuperAttrConstructionExtracted__artifact_5b83a8fc917b7dda34f7.

Import ListNotations.
Open Scope string_scope.

Module LoadSuperAttrMethodExtracted__artifact_5b83a8fc917b7dda34f7.
  Import CPythonLoadSuperAttr LoadSuperAttrConstructionExtracted__artifact_5b83a8fc917b7dda34f7.


  Definition proof_binding_source_rule_sha256 : string :=
    "8123ae9b3932f0cdb5537dd81fb698d6cb9ed74486475fcdf5f4272fb7bb81a4".
  Definition proof_binding_fast_action_kind : string :=
    "uop".
  Definition proof_binding_fast_action_uop : string :=
    "_LOAD_SUPER_ATTR_METHOD".
  Definition proof_binding_fast_action_helper : string :=
    "".
  Definition proof_binding_fast_action_operation : string :=
    "".
  Definition proof_binding_fast_action_body_sha256 : string :=
    "22a117e18de6690f9583fa98a83d490f3e057f7067b315c72c2da391d39d20df".
  Definition proof_binding_guard_facts_sha256 : string :=
    "12379b2a9ddd0365a65ddc9a95a7edbec5a70407185ca2c3270d05956e856410".
  Definition proof_binding_macro_parts_sha256 : string :=
    "0129e35163636f723749bf6d9ed504d5985c6d0bb0dcba14b9e9c5af65e60ef1".
  Definition proof_binding_state_counter_access_facts_sha256 : string :=
    "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945".
  Definition proof_binding_fact_provenance_sha256 : string :=
    "be953006087d241b2beb051ebcfe9ce0d43775286884d5cdafc57b5104cda7f1".

  Definition source_version : string :=
    "3.16.0a0".
  Definition source_commit : string := "198a83581cfdcf9f6c4050e3d1567ab49af754eb".
  Definition source_file : string := "Python/bytecodes.c".
  Definition source_line : nat := 2767.
  Definition opcode_name : string := "LOAD_SUPER_ATTR_METHOD".
  Definition opcode_number : nat := 199.
  Definition family_name : string := "LOAD_SUPER_ATTR".
  Definition deopt_target : string := "LOAD_SUPER_ATTR".
  Definition macro_parts : list string :=
    ["_RECORD_NOS"; "unused/1"; "_GUARD_LOAD_SUPER_ATTR_METHOD"; "_LOAD_SUPER_ATTR_METHOD"].
  Definition guard_uops : list string :=
    ["_GUARD_LOAD_SUPER_ATTR_METHOD"; "_GUARD_LOAD_SUPER_ATTR_METHOD"].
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
End LoadSuperAttrMethodExtracted__artifact_5b83a8fc917b7dda34f7.

Print Assumptions LoadSuperAttrMethodExtracted__artifact_5b83a8fc917b7dda34f7.extracted_guard_sufficient.
Print Assumptions LoadSuperAttrMethodExtracted__artifact_5b83a8fc917b7dda34f7.extracted_refinement.
Print Assumptions LoadSuperAttrMethodExtracted__artifact_5b83a8fc917b7dda34f7.extracted_deopt_preservation.
Print Assumptions
  LoadSuperAttrMethodExtracted__artifact_5b83a8fc917b7dda34f7.extracted_conditional_contextual_refinement.
Print Assumptions
  LoadSuperAttrMethodExtracted__artifact_5b83a8fc917b7dda34f7.extracted_dispatch_observation_matches_generic.
