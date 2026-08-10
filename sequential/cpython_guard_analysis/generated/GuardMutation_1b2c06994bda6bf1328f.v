From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallEx.

Open Scope string_scope.

Module GuardMutation_1b2c06994bda6bf1328f.
  Import CPythonCallEx.

  Definition mutation_identity : string := "1b2c06994bda6bf1328fa7efa0de889231ca6bb118e362b106db7f3909d5ef5e".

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
End GuardMutation_1b2c06994bda6bf1328f.

Print Assumptions GuardMutation_1b2c06994bda6bf1328f.safe_relaxation.
