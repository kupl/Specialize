From Stdlib Require Import List String Bool Arith Lia.
From CRIS.cpython_call Require Import CallPyExactArgs CallKw.

Import ListNotations.
Open Scope string_scope.

Module GuardRepairMutation_2a242c43311191897b35.
  Import CPythonCallPyExactArgs.
  Import CPythonCallKw.

  Definition mutation_identity : string := "2a242c43311191897b357dd81c7a5a7caf9a6774ed46806095cfb71b52d8dc11".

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
End GuardRepairMutation_2a242c43311191897b35.

Print Assumptions GuardRepairMutation_2a242c43311191897b35.repaired_guard_necessary.
