(** Generated from one source-isolated CPython CALL_KW
    capability in 3.16.0a0 (8ed1479619a3487af72a7c44bf61c9711370d4da).  Do not edit. *)
From Stdlib Require Import List String Bool.
From CRIS.cpython_call Require Import CallKw.

Import ListNotations.
Open Scope string_scope.

Module CallKwNonPythonConstructionExtracted__artifact_397b7b81d1f40f2f3d99.
  Import CPythonCallKw.
  Definition source_version : string := "3.16.0a0".
  Definition source_commit : string := "8ed1479619a3487af72a7c44bf61c9711370d4da".

  Record NonPyInstalledInput : Type := {
    non_py_installed_state : KwState;
    non_py_installed_vectorcall_contract :
      kw_external_vectorcall_contract non_py_installed_state;
  }.

  Theorem source_call_kw_non_py_refinement :
    forall input,
      guard_call_kw_non_py (non_py_installed_state input) = true ->
      contextual_refinement
        (specialized_call_kw_non_py (non_py_installed_state input))
        (generic_call_kw (non_py_installed_state input)).
  Proof.
    intros input Hguard. apply call_kw_non_py_refinement.
    - exact (non_py_installed_vectorcall_contract input).
    - exact Hguard.
  Qed.

  Theorem source_call_kw_non_py_deopt_preservation :
    forall input,
      guard_call_kw_non_py (non_py_installed_state input) = false ->
      contextual_refinement
        (generic_call_kw (deopt_kw (non_py_installed_state input)))
        (generic_call_kw (non_py_installed_state input)).
  Proof. intros. apply call_kw_non_py_deopt_preservation. assumption. Qed.
End CallKwNonPythonConstructionExtracted__artifact_397b7b81d1f40f2f3d99.

Print Assumptions
  CallKwNonPythonConstructionExtracted__artifact_397b7b81d1f40f2f3d99.source_call_kw_non_py_refinement.
