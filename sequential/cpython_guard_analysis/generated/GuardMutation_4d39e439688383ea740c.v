From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallPyExactArgs CallNonPyGeneral.

Open Scope string_scope.

Module GuardMutation_4d39e439688383ea740c.
  Import CPythonCallPyExactArgs CPythonCallNonPyGeneral.

  Definition mutation_identity : string := "4d39e439688383ea740c2d4c027a81df1a53795f53c5a29d4288fb8d73754bec".

  Theorem safe_relaxation :
    forall input : NonPyState,
      external_vectorcall_contract input ->
      guard_call_non_py_general_without ExcludeBoundMethod input = true ->
      contextual_refinement
        (specialized_call_non_py_general_without ExcludeBoundMethod input)
        (generic_non_py_call input).
  Proof. intros input. exact (call_non_py_general_without_refinement input ExcludeBoundMethod). Qed.
End GuardMutation_4d39e439688383ea740c.

Print Assumptions GuardMutation_4d39e439688383ea740c.safe_relaxation.
