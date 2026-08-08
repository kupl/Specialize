(** Generated from one source-isolated CPython CALL_KW
    capability in 3.16.0a0 (3e12d54923814dcca2a228d8f2bd0c69081d4974).  Do not edit. *)
From Stdlib Require Import List String Bool.
From CRIS.cpython_call Require Import CallKw.

Import ListNotations.
Open Scope string_scope.

Module CallKwPythonFrameConstructionExtracted__artifact_47e14bfd4f7fb37358ac.
  Import CPythonCallKw.
  Definition source_version : string := "3.16.0a0".
  Definition source_commit : string := "3e12d54923814dcca2a228d8f2bd0c69081d4974".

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
End CallKwPythonFrameConstructionExtracted__artifact_47e14bfd4f7fb37358ac.

Print Assumptions
  CallKwPythonFrameConstructionExtracted__artifact_47e14bfd4f7fb37358ac.source_call_kw_py_refinement.
