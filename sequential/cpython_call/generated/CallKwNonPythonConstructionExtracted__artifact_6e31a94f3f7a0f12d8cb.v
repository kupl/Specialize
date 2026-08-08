(** Generated from one source-isolated CPython CALL_KW
    capability in 3.15.0rc1+dev (10c48a93598883bc8882909f9d5f56f99f9d2c38).  Do not edit. *)
From Stdlib Require Import List String Bool.
From CRIS.cpython_call Require Import CallKw.

Import ListNotations.
Open Scope string_scope.

Module CallKwNonPythonConstructionExtracted__artifact_6e31a94f3f7a0f12d8cb.
  Import CPythonCallKw.
  Definition source_version : string := "3.15.0rc1+dev".
  Definition source_commit : string := "10c48a93598883bc8882909f9d5f56f99f9d2c38".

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
End CallKwNonPythonConstructionExtracted__artifact_6e31a94f3f7a0f12d8cb.

Print Assumptions
  CallKwNonPythonConstructionExtracted__artifact_6e31a94f3f7a0f12d8cb.source_call_kw_non_py_refinement.
