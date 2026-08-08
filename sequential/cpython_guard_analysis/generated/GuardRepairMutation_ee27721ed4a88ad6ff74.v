From Stdlib Require Import List String Bool Arith Lia.
From CRIS.cpython_call Require Import CallPyExactArgs CallEx.

Import ListNotations.
Open Scope string_scope.

Module GuardRepairMutation_ee27721ed4a88ad6ff74.
  Import CPythonCallPyExactArgs.
  Import CPythonCallEx.

  Definition mutation_identity : string := "ee27721ed4a88ad6ff748f945ea1ddd26c4be86b65a56ea626117551cb6f8719".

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
End GuardRepairMutation_ee27721ed4a88ad6ff74.

Print Assumptions GuardRepairMutation_ee27721ed4a88ad6ff74.repaired_guard_necessary.
