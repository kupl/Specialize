From Stdlib Require Import List String.
From CRIS.cpython_unpack_tuple Require Import UnpackSequenceTuple.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_7ff9f1912c747c8af9ee.
  Import CPythonUnpackTuple.

  Definition mutation_identity : string := "7ff9f1912c747c8af9ee91b4ed429a779d1388128009520b8796d09e693addea".

  Theorem guard_necessary :
    guard_tuple_without_arity tuple_arity_counterexample = true /\
    guard_unpack_tuple 1 tuple_arity_counterexample = false /\
    ~ contextual_refinement
        (specialized_unpack_tuple_without_arity tuple_arity_counterexample)
        (generic_unpack 1 tuple_arity_counterexample).
  Proof. exact tuple_arity_guard_is_necessary. Qed.
End GuardMutation_7ff9f1912c747c8af9ee.

Print Assumptions GuardMutation_7ff9f1912c747c8af9ee.guard_necessary.
