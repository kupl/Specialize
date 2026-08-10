From Stdlib Require Import List String Bool Arith Lia.
From CRIS.cpython_call Require Import CallPyExactArgs CallEx.

Import ListNotations.
Open Scope string_scope.

Module GuardRepairMutation_eeb7a5c84c4d1a08cb62.
  Import CPythonCallPyExactArgs.
  Import CPythonCallEx.

  Definition mutation_identity : string := "eeb7a5c84c4d1a08cb626df84a7d8069520cdcbaf7c6d3129efd6cea9416723a".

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
End GuardRepairMutation_eeb7a5c84c4d1a08cb62.

Print Assumptions GuardRepairMutation_eeb7a5c84c4d1a08cb62.repaired_guard_necessary.
