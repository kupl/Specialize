From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallKw.

Open Scope string_scope.

Module GuardMutation_ed428a05b1bc238240ef.
  Import CPythonCallKw.

  Definition mutation_identity : string := "ed428a05b1bc238240ef1c2e7aac3fd6ae3c541cd2722370f73f2171669d84a3".

  Theorem safe_relaxation :
    forall input : KwState,
      kw_external_vectorcall_contract input ->
      guard_call_kw_non_py_without ExcludeKwBoundMethod input = true ->
      contextual_refinement
        (specialized_call_kw_non_py_without ExcludeKwBoundMethod input)
        (generic_call_kw input).
  Proof. intros input. exact (call_kw_non_py_without_refinement input ExcludeKwBoundMethod). Qed.
End GuardMutation_ed428a05b1bc238240ef.

Print Assumptions GuardMutation_ed428a05b1bc238240ef.safe_relaxation.
