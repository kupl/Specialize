From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallEx.

Open Scope string_scope.

Module GuardMutation_549d3f0c07172753829a.
  Import CPythonCallEx.

  Definition mutation_identity : string := "549d3f0c07172753829ad2a2d62ca5a7bf3df72740cfc0d85b7d9f2c3086a09b".

  Theorem safe_relaxation :
    forall input : ExState,
      ex_external_call_contract input ->
      guard_call_ex_non_py_without_python_exclusion input = true ->
      contextual_refinement
        (specialized_call_ex_non_py_without_python_exclusion input)
        (generic_call_ex input).
  Proof.
    intros input. exact
      (call_ex_non_py_without_python_exclusion_refinement input).
  Qed.
End GuardMutation_549d3f0c07172753829a.

Print Assumptions GuardMutation_549d3f0c07172753829a.safe_relaxation.
