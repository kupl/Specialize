From Stdlib Require Import List String.
From CRIS.cpython_unpack_tuple Require Import UnpackSequenceTuple.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_b7dab021d551be1fdb8e.
  Import CPythonUnpackTuple.

  Definition mutation_identity : string := "b7dab021d551be1fdb8efdaec0c0ab2f9c0f2269de4e14752b0202ba65b41110".

  Theorem guard_necessary :
    guard_list_without_arity list_arity_counterexample = true /\
    guard_unpack_list 1 list_arity_counterexample = false /\
    ~ contextual_refinement
        (specialized_unpack_list_without_arity list_arity_counterexample)
        (generic_unpack 1 list_arity_counterexample).
  Proof. exact list_arity_guard_is_necessary. Qed.
End GuardMutation_b7dab021d551be1fdb8e.

Print Assumptions GuardMutation_b7dab021d551be1fdb8e.guard_necessary.
