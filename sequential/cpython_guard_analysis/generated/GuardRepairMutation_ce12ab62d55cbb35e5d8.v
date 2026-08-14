From Stdlib Require Import List String Bool Arith Lia.
From CRIS.cpython_call Require Import CallPyExactArgs CallKw.

Import ListNotations.
Open Scope string_scope.

Module GuardRepairMutation_ce12ab62d55cbb35e5d8.
  Import CPythonCallPyExactArgs.
  Import CPythonCallKw.

  Definition mutation_identity : string := "ce12ab62d55cbb35e5d8b107d2e353952103d3694ff54ba6a170f59e7b96d1cd".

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
End GuardRepairMutation_ce12ab62d55cbb35e5d8.

Print Assumptions GuardRepairMutation_ce12ab62d55cbb35e5d8.repaired_guard_necessary.
