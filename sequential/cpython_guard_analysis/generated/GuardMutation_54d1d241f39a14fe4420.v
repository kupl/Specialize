From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallPyExactArgs CallNonPyGeneral.

Open Scope string_scope.

Module GuardMutation_54d1d241f39a14fe4420.
  Import CPythonCallPyExactArgs CPythonCallNonPyGeneral.

  Definition mutation_identity : string := "54d1d241f39a14fe442045e1980d256668d6e8739fa506aa2d363ab7ab8d56c5".

  Theorem safe_relaxation :
    forall input : NonPyState,
      external_vectorcall_contract input ->
      guard_call_non_py_general_without ExcludeBoundMethod input = true ->
      contextual_refinement
        (specialized_call_non_py_general_without ExcludeBoundMethod input)
        (generic_non_py_call input).
  Proof. intros input. exact (call_non_py_general_without_refinement input ExcludeBoundMethod). Qed.
End GuardMutation_54d1d241f39a14fe4420.

Print Assumptions GuardMutation_54d1d241f39a14fe4420.safe_relaxation.
