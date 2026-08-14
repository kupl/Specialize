From Stdlib Require Import List String Bool Arith Lia.
From CRIS.cpython_call Require Import CallPyExactArgs CallKw.

Import ListNotations.
Open Scope string_scope.

Module GuardRepairMutation_0de8a9d6ec62ee1911cb.
  Import CPythonCallPyExactArgs.
  Import CPythonCallKw.

  Definition mutation_identity : string := "0de8a9d6ec62ee1911cbf25e3383e16db3e23c0bfd0b537625cd15d8b3c5a730".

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
End GuardRepairMutation_0de8a9d6ec62ee1911cb.

Print Assumptions GuardRepairMutation_0de8a9d6ec62ee1911cb.repaired_guard_necessary.
