From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallPyExactArgs CallNonPyGeneral.

Open Scope string_scope.

Module GuardMutation_b8ebb5fd7108f9b9dc3d.
  Import CPythonCallPyExactArgs CPythonCallNonPyGeneral.

  Definition mutation_identity : string := "b8ebb5fd7108f9b9dc3d86132e671ea77b58d7c34327bf563338ff63a46ed0d9".

  Theorem safe_relaxation :
    forall input : NonPyState,
      external_vectorcall_contract input ->
      guard_call_non_py_general_without ExcludePyFunction input = true ->
      contextual_refinement
        (specialized_call_non_py_general_without ExcludePyFunction input)
        (generic_non_py_call input).
  Proof. intros input. exact (call_non_py_general_without_refinement input ExcludePyFunction). Qed.
End GuardMutation_b8ebb5fd7108f9b9dc3d.

Print Assumptions GuardMutation_b8ebb5fd7108f9b9dc3d.safe_relaxation.
