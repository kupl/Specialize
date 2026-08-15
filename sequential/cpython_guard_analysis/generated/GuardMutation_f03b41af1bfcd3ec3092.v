From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallKw.

Open Scope string_scope.

Module GuardMutation_f03b41af1bfcd3ec3092.
  Import CPythonCallKw.

  Definition mutation_identity : string := "f03b41af1bfcd3ec3092c1ce5209d07d39ed99e584380943b25e565263095fda".

  Theorem safe_relaxation :
    forall input : KwState,
      kw_external_vectorcall_contract input ->
      guard_call_kw_non_py_without ExcludeKwBoundMethod input = true ->
      contextual_refinement
        (specialized_call_kw_non_py_without ExcludeKwBoundMethod input)
        (generic_call_kw input).
  Proof. intros input. exact (call_kw_non_py_without_refinement input ExcludeKwBoundMethod). Qed.
End GuardMutation_f03b41af1bfcd3ec3092.

Print Assumptions GuardMutation_f03b41af1bfcd3ec3092.safe_relaxation.
