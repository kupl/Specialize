From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallPyExactArgs CallNonPyGeneral.

Open Scope string_scope.

Module GuardMutation_4d9cc1104ff296401cf3.
  Import CPythonCallPyExactArgs CPythonCallNonPyGeneral.

  Definition mutation_identity : string := "4d9cc1104ff296401cf31a6bc0a1aca6340b96bc6d4fb74b993009f23200a6c0".

  Theorem safe_relaxation :
    forall input : NonPyState,
      external_vectorcall_contract input ->
      guard_call_non_py_general_without ExcludePyFunction input = true ->
      contextual_refinement
        (specialized_call_non_py_general_without ExcludePyFunction input)
        (generic_non_py_call input).
  Proof. intros input. exact (call_non_py_general_without_refinement input ExcludePyFunction). Qed.
End GuardMutation_4d9cc1104ff296401cf3.

Print Assumptions GuardMutation_4d9cc1104ff296401cf3.safe_relaxation.
