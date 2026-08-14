From Stdlib Require Import List String Bool Arith Lia.
From CRIS.cpython_call Require Import CallPyExactArgs CallKw.

Import ListNotations.
Open Scope string_scope.

Module GuardRepairMutation_06e0dd5217c09f3197d7.
  Import CPythonCallPyExactArgs.
  Import CPythonCallKw.

  Definition mutation_identity : string := "06e0dd5217c09f3197d7273d0d4d1f7286a74f43377514c1962d17816286d282".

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
End GuardRepairMutation_06e0dd5217c09f3197d7.

Print Assumptions GuardRepairMutation_06e0dd5217c09f3197d7.repaired_guard_necessary.
