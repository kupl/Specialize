From Stdlib Require Import List String Bool Arith Lia.
From CRIS.cpython_call Require Import CallPyExactArgs CallEx.

Import ListNotations.
Open Scope string_scope.

Module GuardRepairMutation_ced9b812f9f13fa69754.
  Import CPythonCallPyExactArgs.
  Import CPythonCallEx.

  Definition mutation_identity : string := "ced9b812f9f13fa69754bad3ec03a3f41f53da64bd8e4519c4926ebec8fd504e".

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
End GuardRepairMutation_ced9b812f9f13fa69754.

Print Assumptions GuardRepairMutation_ced9b812f9f13fa69754.repaired_guard_necessary.
