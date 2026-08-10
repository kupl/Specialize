From Stdlib Require Import List String.
From CRIS.cpython_unpack_tuple Require Import UnpackSequenceTuple.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_0b1f0aad048ec33f81fe.
  Import CPythonUnpackTuple.

  Definition mutation_identity : string := "0b1f0aad048ec33f81fe3fec8c8e6b25e58644b0720b7ac24bf45e3f8463f63b".

  Theorem guard_necessary :
    guard_two_tuple_weakened two_tuple_subclass_counterexample = true /\
    guard_unpack_two_tuple two_tuple_subclass_counterexample = false /\
    ~ contextual_refinement
        (specialized_unpack_two_tuple_weakened
           two_tuple_subclass_counterexample)
        (generic_unpack 2 two_tuple_subclass_counterexample).
  Proof. exact weakened_two_tuple_guard_is_unsound. Qed.
End GuardMutation_0b1f0aad048ec33f81fe.

Print Assumptions GuardMutation_0b1f0aad048ec33f81fe.guard_necessary.
