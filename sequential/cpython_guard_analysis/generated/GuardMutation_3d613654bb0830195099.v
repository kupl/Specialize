From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallKw.

Open Scope string_scope.

Module GuardMutation_3d613654bb0830195099.
  Import CPythonCallKw.

  Definition mutation_identity : string := "3d613654bb0830195099d07d4e7fe9d1a9051e5a1b2ccfd2a38141f4ac22de82".

  Theorem safe_relaxation :
    forall input : KwState,
      kw_external_vectorcall_contract input ->
      guard_call_kw_non_py_without ExcludeKwBoundMethod input = true ->
      contextual_refinement
        (specialized_call_kw_non_py_without ExcludeKwBoundMethod input)
        (generic_call_kw input).
  Proof. intros input. exact (call_kw_non_py_without_refinement input ExcludeKwBoundMethod). Qed.
End GuardMutation_3d613654bb0830195099.

Print Assumptions GuardMutation_3d613654bb0830195099.safe_relaxation.
