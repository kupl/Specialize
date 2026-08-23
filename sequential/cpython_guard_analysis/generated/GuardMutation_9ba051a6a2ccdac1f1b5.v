From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallEx.

Open Scope string_scope.

Module GuardMutation_9ba051a6a2ccdac1f1b5.
  Import CPythonCallEx.

  Definition mutation_identity : string := "9ba051a6a2ccdac1f1b5345a8c2b1666018776adba070a444ae9c8d097bc1dba".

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
End GuardMutation_9ba051a6a2ccdac1f1b5.

Print Assumptions GuardMutation_9ba051a6a2ccdac1f1b5.safe_relaxation.
