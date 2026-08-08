From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallEx.

Open Scope string_scope.

Module GuardMutation_88bb96b8897492a386cc.
  Import CPythonCallEx.

  Definition mutation_identity : string := "88bb96b8897492a386ccbefd210b8d213a93742d39aca1504f5d5586e278ed71".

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
End GuardMutation_88bb96b8897492a386cc.

Print Assumptions GuardMutation_88bb96b8897492a386cc.safe_relaxation.
