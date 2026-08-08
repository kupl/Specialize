From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallKw.

Open Scope string_scope.

Module GuardMutation_62910be877a31ac9b830.
  Import CPythonCallKw.

  Definition mutation_identity : string := "62910be877a31ac9b8307f0da5abad485ac57670d4fe7fd55d3fb374dedcbf5d".

  Theorem safe_relaxation :
    forall input : KwState,
      kw_external_vectorcall_contract input ->
      guard_call_kw_non_py_without ExcludeKwPyFunction input = true ->
      contextual_refinement
        (specialized_call_kw_non_py_without ExcludeKwPyFunction input)
        (generic_call_kw input).
  Proof. intros input. exact (call_kw_non_py_without_refinement input ExcludeKwPyFunction). Qed.
End GuardMutation_62910be877a31ac9b830.

Print Assumptions GuardMutation_62910be877a31ac9b830.safe_relaxation.
