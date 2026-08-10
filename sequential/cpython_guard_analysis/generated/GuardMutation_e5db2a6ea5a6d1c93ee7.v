From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallKw.

Open Scope string_scope.

Module GuardMutation_e5db2a6ea5a6d1c93ee7.
  Import CPythonCallKw.

  Definition mutation_identity : string := "e5db2a6ea5a6d1c93ee7edce76234834d2cbc9f0dd44350de3aaaff9f0c207b8".

  Theorem safe_relaxation :
    forall input : KwState,
      kw_external_vectorcall_contract input ->
      guard_call_kw_non_py_without ExcludeKwBoundMethod input = true ->
      contextual_refinement
        (specialized_call_kw_non_py_without ExcludeKwBoundMethod input)
        (generic_call_kw input).
  Proof. intros input. exact (call_kw_non_py_without_refinement input ExcludeKwBoundMethod). Qed.
End GuardMutation_e5db2a6ea5a6d1c93ee7.

Print Assumptions GuardMutation_e5db2a6ea5a6d1c93ee7.safe_relaxation.
