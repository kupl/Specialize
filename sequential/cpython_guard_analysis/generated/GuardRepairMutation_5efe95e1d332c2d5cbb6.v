From Stdlib Require Import List String Bool Arith Lia.
From CRIS.cpython_call Require Import CallPyExactArgs CallEx.

Import ListNotations.
Open Scope string_scope.

Module GuardRepairMutation_5efe95e1d332c2d5cbb6.
  Import CPythonCallPyExactArgs.
  Import CPythonCallEx.

  Definition mutation_identity : string := "5efe95e1d332c2d5cbb6fef5c6c002b5fe6713a5eea3887ac4bb85ceda9ef9a7".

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
End GuardRepairMutation_5efe95e1d332c2d5cbb6.

Print Assumptions GuardRepairMutation_5efe95e1d332c2d5cbb6.repaired_guard_necessary.
