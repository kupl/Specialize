From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallKw.

Open Scope string_scope.

Module GuardMutation_9e5a40f46ae56e3a6303.
  Import CPythonCallKw.

  Definition mutation_identity : string := "9e5a40f46ae56e3a63030a2ab52f8b5174c47b31a40580ed4d3c00b1ff330a54".

  Theorem safe_relaxation :
    forall input : KwState,
      kw_external_vectorcall_contract input ->
      guard_call_kw_non_py_without ExcludeKwBoundMethod input = true ->
      contextual_refinement
        (specialized_call_kw_non_py_without ExcludeKwBoundMethod input)
        (generic_call_kw input).
  Proof. intros input. exact (call_kw_non_py_without_refinement input ExcludeKwBoundMethod). Qed.
End GuardMutation_9e5a40f46ae56e3a6303.

Print Assumptions GuardMutation_9e5a40f46ae56e3a6303.safe_relaxation.
