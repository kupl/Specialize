From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallEx.

Open Scope string_scope.

Module GuardMutation_8440a2c43f6ab676854a.
  Import CPythonCallEx.

  Definition mutation_identity : string := "8440a2c43f6ab676854a88f4869ebbec6c1de5a04e9b40675161ac9dee109db6".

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
End GuardMutation_8440a2c43f6ab676854a.

Print Assumptions GuardMutation_8440a2c43f6ab676854a.safe_relaxation.
