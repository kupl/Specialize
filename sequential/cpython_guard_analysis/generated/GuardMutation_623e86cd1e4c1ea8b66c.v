From Stdlib Require Import List String.
From CRIS.cpython_unpack_tuple Require Import UnpackSequenceTuple.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_623e86cd1e4c1ea8b66c.
  Import CPythonUnpackTuple.

  Definition mutation_identity : string := "623e86cd1e4c1ea8b66cc6fc805c6244de770d4141d0b0680540fc1ccd76fc07".

  Theorem guard_necessary :
    guard_list_without_arity list_arity_counterexample = true /\
    guard_unpack_list 1 list_arity_counterexample = false /\
    ~ contextual_refinement
        (specialized_unpack_list_without_arity list_arity_counterexample)
        (generic_unpack 1 list_arity_counterexample).
  Proof. exact list_arity_guard_is_necessary. Qed.
End GuardMutation_623e86cd1e4c1ea8b66c.

Print Assumptions GuardMutation_623e86cd1e4c1ea8b66c.guard_necessary.
