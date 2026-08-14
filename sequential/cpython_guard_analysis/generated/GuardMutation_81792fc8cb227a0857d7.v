From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallKw.

Open Scope string_scope.

Module GuardMutation_81792fc8cb227a0857d7.
  Import CPythonCallKw.

  Definition mutation_identity : string := "81792fc8cb227a0857d7ee20e9f8cc90506067c53052284eef9c1e642a0e65fd".

  Theorem safe_relaxation :
    forall input : KwState,
      kw_external_vectorcall_contract input ->
      guard_call_kw_non_py_without ExcludeKwBoundMethod input = true ->
      contextual_refinement
        (specialized_call_kw_non_py_without ExcludeKwBoundMethod input)
        (generic_call_kw input).
  Proof. intros input. exact (call_kw_non_py_without_refinement input ExcludeKwBoundMethod). Qed.
End GuardMutation_81792fc8cb227a0857d7.

Print Assumptions GuardMutation_81792fc8cb227a0857d7.safe_relaxation.
