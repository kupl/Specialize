From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallKw.

Open Scope string_scope.

Module GuardMutation_bcbc55524f5f67e1a5f2.
  Import CPythonCallKw.

  Definition mutation_identity : string := "bcbc55524f5f67e1a5f2e1fae4f0e321000275ac39976aa0c06b031cdca81cfe".

  Theorem safe_relaxation :
    forall input : KwState,
      kw_external_vectorcall_contract input ->
      guard_call_kw_non_py_without ExcludeKwPyFunction input = true ->
      contextual_refinement
        (specialized_call_kw_non_py_without ExcludeKwPyFunction input)
        (generic_call_kw input).
  Proof. intros input. exact (call_kw_non_py_without_refinement input ExcludeKwPyFunction). Qed.
End GuardMutation_bcbc55524f5f67e1a5f2.

Print Assumptions GuardMutation_bcbc55524f5f67e1a5f2.safe_relaxation.
