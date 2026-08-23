(** Generated from one source-isolated CPython CALL_KW
    capability in 3.16.0a0 (87b120fdb58afd8f7cb79daa87122334e295b70c).  Do not edit. *)
From Stdlib Require Import List String Bool.
From CRIS.cpython_call Require Import CallKw.

Import ListNotations.
Open Scope string_scope.

Module CallKwBoundMethodConstructionExtracted__artifact_5ee5b3eb035daad79b70.
  Import CPythonCallKw.
  Definition source_version : string := "3.16.0a0".
  Definition source_commit : string := "87b120fdb58afd8f7cb79daa87122334e295b70c".

  Record BoundPyInstalledInput : Type := {
    bound_py_installed_state : KwState;
    bound_py_installed_cache_sound :
      kw_cache_sound bound_py_installed_state;
  }.

  Theorem source_call_kw_bound_method_refinement :
    forall input,
      guard_call_kw_bound_method_guarded
        (bound_py_installed_state input) = true ->
      contextual_refinement
        (specialized_call_kw_bound_method
          (bound_py_installed_state input))
        (generic_call_kw (bound_py_installed_state input)).
  Proof.
    intros input Hguard. apply call_kw_bound_method_guarded_refinement.
    - exact (bound_py_installed_cache_sound input).
    - exact Hguard.
  Qed.

  Theorem source_call_kw_bound_method_deopt_preservation :
    forall input,
      guard_call_kw_bound_method_guarded
        (bound_py_installed_state input) = false ->
      contextual_refinement
        (generic_call_kw (deopt_kw (bound_py_installed_state input)))
        (generic_call_kw (bound_py_installed_state input)).
  Proof.
    intros. apply call_kw_bound_method_guarded_deopt_preservation. assumption.
  Qed.
End CallKwBoundMethodConstructionExtracted__artifact_5ee5b3eb035daad79b70.

Print Assumptions
  CallKwBoundMethodConstructionExtracted__artifact_5ee5b3eb035daad79b70.source_call_kw_bound_method_refinement.
