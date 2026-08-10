From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallKw.

Open Scope string_scope.

Module GuardMutation_b2de344e91f87e5f0ef0.
  Import CPythonCallKw.

  Definition mutation_identity : string := "b2de344e91f87e5f0ef02c274d7e5bec06b3a3a0dd68278998c7e525636a1fbf".

  Theorem safe_relaxation :
    forall input : KwState,
      kw_external_vectorcall_contract input ->
      guard_call_kw_non_py_without ExcludeKwPyFunction input = true ->
      contextual_refinement
        (specialized_call_kw_non_py_without ExcludeKwPyFunction input)
        (generic_call_kw input).
  Proof. intros input. exact (call_kw_non_py_without_refinement input ExcludeKwPyFunction). Qed.
End GuardMutation_b2de344e91f87e5f0ef0.

Print Assumptions GuardMutation_b2de344e91f87e5f0ef0.safe_relaxation.
