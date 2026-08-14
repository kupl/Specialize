(** Generated from one source-isolated CPython CALL_KW
    capability in 3.14.6 (c63aec69bd59c55314c06c23f4c22c03de76fe45).  Do not edit. *)
From Stdlib Require Import List String Bool.
From CRIS.cpython_call Require Import CallKw.

Import ListNotations.
Open Scope string_scope.

Module CallKwPythonFrameConstructionExtracted__artifact_e31f64f0d90debd5f7f1.
  Import CPythonCallKw.
  Definition source_version : string := "3.14.6".
  Definition source_commit : string := "c63aec69bd59c55314c06c23f4c22c03de76fe45".

  Record PyInstalledInput : Type := {
    py_installed_state : KwState;
    py_installed_cache_sound : kw_cache_sound py_installed_state;
  }.

  Theorem source_call_kw_py_refinement :
    forall input,
      guard_call_kw_py (py_installed_state input) = true ->
      contextual_refinement
        (specialized_call_kw_py (py_installed_state input))
        (generic_call_kw (py_installed_state input)).
  Proof.
    intros input Hguard. apply call_kw_py_refinement.
    - exact (py_installed_cache_sound input).
    - exact Hguard.
  Qed.

  Theorem source_call_kw_py_deopt_preservation :
    forall input,
      guard_call_kw_py (py_installed_state input) = false ->
      contextual_refinement
        (generic_call_kw (deopt_kw (py_installed_state input)))
        (generic_call_kw (py_installed_state input)).
  Proof. intros. apply call_kw_py_deopt_preservation. assumption. Qed.
End CallKwPythonFrameConstructionExtracted__artifact_e31f64f0d90debd5f7f1.

Print Assumptions
  CallKwPythonFrameConstructionExtracted__artifact_e31f64f0d90debd5f7f1.source_call_kw_py_refinement.
