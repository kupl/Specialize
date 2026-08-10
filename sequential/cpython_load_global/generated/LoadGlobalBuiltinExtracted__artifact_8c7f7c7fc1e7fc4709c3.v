(** The specialization installation path was checked against Python/specialize.c:1447 (specialize_load_global_lock_held). *)
(** Generated from [LOAD_GLOBAL_BUILTIN] in CPython
    3.15.0rc1+dev (f20b504b17d1b35a1404b80ff3578dc9e4762660). Do not edit. *)
From Stdlib Require Import List String Bool.
From CRIS.cpython_common Require Import Specialization.
From CRIS.cpython_load_global Require Import LoadGlobal.
From CRIS.cpython_load_global.generated Require Import
  LoadGlobalConstructionExtracted__artifact_8c7f7c7fc1e7fc4709c3.

Import ListNotations.
Open Scope string_scope.

Module LoadGlobalBuiltinExtracted__artifact_8c7f7c7fc1e7fc4709c3.
  Import CPythonLoadGlobal LoadGlobalConstructionExtracted__artifact_8c7f7c7fc1e7fc4709c3.


  Definition proof_binding_source_rule_sha256 : string :=
    "888cb180c98b0d818ddebfe4b347df938dc82de68d2e42c1d335e1cf3d1c6d25".
  Definition proof_binding_fast_action_kind : string :=
    "macro".
  Definition proof_binding_fast_action_uop : string :=
    "macro:LOAD_GLOBAL_BUILTIN".
  Definition proof_binding_fast_action_helper : string :=
    "".
  Definition proof_binding_fast_action_operation : string :=
    "".
  Definition proof_binding_fast_action_body_sha256 : string :=
    "577b5844baab6d3d950151accfb57146b1733ed651727404f5015a02ee03ae17".
  Definition proof_binding_guard_facts_sha256 : string :=
    "dab167f7873232411512ce71b2864127ebce1be6945b520b549d2bf573931bc9".
  Definition proof_binding_macro_parts_sha256 : string :=
    "176de3418bb7b6390d52c062c6d20d2ef5ff5819ed65c0b8deeab26683095a4d".
  Definition proof_binding_state_counter_access_facts_sha256 : string :=
    "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945".
  Definition proof_binding_fact_provenance_sha256 : string :=
    "c4102dd5a8abd3634bbdedf4e39af59e49f76b2cc0894effebe2df8a938c2678".

  Definition source_version : string :=
    "3.15.0rc1+dev".
  Definition source_commit : string := "f20b504b17d1b35a1404b80ff3578dc9e4762660".
  Definition source_file : string := "Python/bytecodes.c".
  Definition source_line : nat := 2396.
  Definition opcode_name : string := "LOAD_GLOBAL_BUILTIN".
  Definition opcode_number : nat := 196.
  Definition family_name : string := "LOAD_GLOBAL".
  Definition deopt_target : string := "LOAD_GLOBAL".
  Definition macro_parts : list string :=
    ["unused/1"; "_GUARD_GLOBALS_VERSION"; "_LOAD_GLOBAL_BUILTINS"; "_PUSH_NULL_CONDITIONAL"].
  Definition guard_uops : list string :=
    ["_GUARD_GLOBALS_VERSION"; "_GUARD_GLOBALS_VERSION"; "_LOAD_GLOBAL_BUILTINS"; "_LOAD_GLOBAL_BUILTINS"; "_LOAD_GLOBAL_BUILTINS"].
  Definition guard_conditions : list string :=
    ["! PyDict_CheckExact ( dict )"; "FT_ATOMIC_LOAD_UINT32_RELAXED ( keys -> dk_version ) != version"; "! PyDict_CheckExact ( dict )"; "FT_ATOMIC_LOAD_UINT32_RELAXED ( keys -> dk_version ) != version"; "res_o == NULL"].
  Definition runtime_exit_classes : list string :=
    ["specialization_guard"; "specialization_guard"; "specialization_guard"; "specialization_guard"; "specialization_guard"; "free_threaded_retry"].
  Definition required_contract : string :=
    "trusted:macro:LOAD_GLOBAL_BUILTIN".

  Definition extracted_kind : LoadGlobalKind := LoadBuiltin.
  Definition extracted_cache
      (input : InstalledInput extracted_kind) : Cache :=
    installed_cache extracted_kind input.
  Definition extracted_state
      (input : InstalledInput extracted_kind) : State :=
    installed_state extracted_kind input.
  Definition extracted_guard
      (input : InstalledInput extracted_kind) : bool :=
    guard_load_global extracted_kind
      (extracted_cache input) (extracted_state input).
  Definition extracted_specialized
      (input : InstalledInput extracted_kind) : Outcome :=
    specialized_load_global extracted_kind
      (extracted_cache input) (extracted_state input).
  Definition extracted_generic
      (input : InstalledInput extracted_kind) : Outcome :=
    generic_load_global (extracted_state input).
  Definition extracted_deopt
      (input : InstalledInput extracted_kind) : InstalledInput extracted_kind :=
    input.
  Definition extracted_fast_path_precondition
      (input : InstalledInput extracted_kind) : Prop :=
    fast_path_precondition extracted_kind
      (extracted_cache input) (extracted_state input).

  Theorem extracted_guard_sufficient :
    forall input,
      extracted_guard input = true ->
      extracted_fast_path_precondition input.
  Proof.
    intros input Hguard. apply load_global_guard_sufficient. exact Hguard.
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
      extracted_dispatch input = generic_load_global (extracted_state input).
  Proof.
    intros input. exact (extracted_conditional_contextual_refinement input).
  Qed.
End LoadGlobalBuiltinExtracted__artifact_8c7f7c7fc1e7fc4709c3.

Print Assumptions LoadGlobalBuiltinExtracted__artifact_8c7f7c7fc1e7fc4709c3.extracted_guard_sufficient.
Print Assumptions LoadGlobalBuiltinExtracted__artifact_8c7f7c7fc1e7fc4709c3.extracted_refinement.
Print Assumptions LoadGlobalBuiltinExtracted__artifact_8c7f7c7fc1e7fc4709c3.extracted_deopt_preservation.
Print Assumptions
  LoadGlobalBuiltinExtracted__artifact_8c7f7c7fc1e7fc4709c3.extracted_conditional_contextual_refinement.
Print Assumptions LoadGlobalBuiltinExtracted__artifact_8c7f7c7fc1e7fc4709c3.extracted_dispatch_matches_generic.
