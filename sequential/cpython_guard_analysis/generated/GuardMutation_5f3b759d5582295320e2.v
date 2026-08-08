From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallPyExactArgs CallNonPyGeneral.

Open Scope string_scope.

Module GuardMutation_5f3b759d5582295320e2.
  Import CPythonCallPyExactArgs CPythonCallNonPyGeneral.

  Definition mutation_identity : string := "5f3b759d5582295320e2110e2a08039d4dd47e374043696b9859bbd98347539c".

  Theorem safe_relaxation :
    forall input : NonPyState,
      external_vectorcall_contract input ->
      guard_call_non_py_general_without ExcludePyFunction input = true ->
      contextual_refinement
        (specialized_call_non_py_general_without ExcludePyFunction input)
        (generic_non_py_call input).
  Proof. intros input. exact (call_non_py_general_without_refinement input ExcludePyFunction). Qed.
End GuardMutation_5f3b759d5582295320e2.

Print Assumptions GuardMutation_5f3b759d5582295320e2.safe_relaxation.
