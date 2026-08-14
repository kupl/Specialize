From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallEx.

Open Scope string_scope.

Module GuardMutation_6dec4989d4cf8a1c85b8.
  Import CPythonCallEx.

  Definition mutation_identity : string := "6dec4989d4cf8a1c85b8a6af0e91e80ed0895342d76fd8b96d27c7b4a7afe0c2".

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
End GuardMutation_6dec4989d4cf8a1c85b8.

Print Assumptions GuardMutation_6dec4989d4cf8a1c85b8.safe_relaxation.
