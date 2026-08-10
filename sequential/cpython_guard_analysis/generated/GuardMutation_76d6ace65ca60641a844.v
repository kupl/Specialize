From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallPyExactArgs CallNonPyGeneral.

Open Scope string_scope.

Module GuardMutation_76d6ace65ca60641a844.
  Import CPythonCallPyExactArgs CPythonCallNonPyGeneral.

  Definition mutation_identity : string := "76d6ace65ca60641a844eaaff1e3e2b74bf340e61f6d6e98eb1d37bffc697b7f".

  Theorem safe_relaxation :
    forall input : NonPyState,
      external_vectorcall_contract input ->
      guard_call_non_py_general_without ExcludeBoundMethod input = true ->
      contextual_refinement
        (specialized_call_non_py_general_without ExcludeBoundMethod input)
        (generic_non_py_call input).
  Proof. intros input. exact (call_non_py_general_without_refinement input ExcludeBoundMethod). Qed.
End GuardMutation_76d6ace65ca60641a844.

Print Assumptions GuardMutation_76d6ace65ca60641a844.safe_relaxation.
