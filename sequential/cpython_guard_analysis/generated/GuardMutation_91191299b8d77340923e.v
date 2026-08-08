From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallKw.

Open Scope string_scope.

Module GuardMutation_91191299b8d77340923e.
  Import CPythonCallKw.

  Definition mutation_identity : string := "91191299b8d77340923e3e8802b9dfc70b891026ce7cf33b3b9ed59ba5afd334".

  Theorem safe_relaxation :
    forall input : KwState,
      kw_external_vectorcall_contract input ->
      guard_call_kw_non_py_without ExcludeKwBoundMethod input = true ->
      contextual_refinement
        (specialized_call_kw_non_py_without ExcludeKwBoundMethod input)
        (generic_call_kw input).
  Proof. intros input. exact (call_kw_non_py_without_refinement input ExcludeKwBoundMethod). Qed.
End GuardMutation_91191299b8d77340923e.

Print Assumptions GuardMutation_91191299b8d77340923e.safe_relaxation.
