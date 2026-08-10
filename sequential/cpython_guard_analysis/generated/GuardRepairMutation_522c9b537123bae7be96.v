From Stdlib Require Import List String Bool Arith Lia.
From CRIS.cpython_call Require Import CallPyExactArgs CallKw.

Import ListNotations.
Open Scope string_scope.

Module GuardRepairMutation_522c9b537123bae7be96.
  Import CPythonCallPyExactArgs.
  Import CPythonCallKw.

  Definition mutation_identity : string := "522c9b537123bae7be968e5478eca586c2554520b6a827c36f13b70a6182a2f9".

  Theorem repaired_guard_necessary :
    guard_call_kw_bound_method bound_method_recursion_counterexample = true /\
    guard_call_kw_bound_method_guarded
      bound_method_recursion_counterexample = false /\
    ~ contextual_refinement
        (specialized_call_kw_bound_method
          bound_method_recursion_counterexample)
        (generic_call_kw bound_method_recursion_counterexample).
  Proof.
    split.
    - apply bound_method_extracted_guard_allows_recursion_counterexample.
    - split; [reflexivity|].
      apply
        call_kw_bound_method_extracted_guard_not_sufficient_for_refinement.
  Qed.
End GuardRepairMutation_522c9b537123bae7be96.

Print Assumptions GuardRepairMutation_522c9b537123bae7be96.repaired_guard_necessary.
