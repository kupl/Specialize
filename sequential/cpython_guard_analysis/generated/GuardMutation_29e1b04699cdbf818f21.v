From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallEx.

Open Scope string_scope.

Module GuardMutation_29e1b04699cdbf818f21.
  Import CPythonCallEx.

  Definition mutation_identity : string := "29e1b04699cdbf818f212160c3f2e9341c8bc623813edf29a4618b377e0cf83d".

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
End GuardMutation_29e1b04699cdbf818f21.

Print Assumptions GuardMutation_29e1b04699cdbf818f21.safe_relaxation.
