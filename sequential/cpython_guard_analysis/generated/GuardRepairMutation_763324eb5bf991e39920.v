From Stdlib Require Import List String Bool Arith Lia.
From CRIS.cpython_call Require Import CallPyExactArgs CallEx.

Import ListNotations.
Open Scope string_scope.

Module GuardRepairMutation_763324eb5bf991e39920.
  Import CPythonCallPyExactArgs.
  Import CPythonCallEx.

  Definition mutation_identity : string := "763324eb5bf991e3992091e4eda9ba93ad6a41486e18ded4b54b0ce51b82c58b".

  Theorem repaired_guard_necessary :
    guard_call_ex_py ex_recursion_counterexample = true /\
    guard_call_ex_py_guarded ex_recursion_counterexample = false /\
    ~ contextual_refinement
        (specialized_call_ex_py ex_recursion_counterexample)
        (generic_call_ex ex_recursion_counterexample).
  Proof.
    split.
    - apply ex_extracted_guard_allows_recursion_counterexample.
    - split; [reflexivity|].
      apply call_ex_py_extracted_guard_not_sufficient_for_refinement.
  Qed.
End GuardRepairMutation_763324eb5bf991e39920.

Print Assumptions GuardRepairMutation_763324eb5bf991e39920.repaired_guard_necessary.
