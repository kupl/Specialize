From Stdlib Require Import List String.
From CRIS.cpython_unpack_tuple Require Import UnpackSequenceTuple.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_42843e4c3fc14f945137.
  Import CPythonUnpackTuple.

  Definition mutation_identity : string := "42843e4c3fc14f9451373a9aeb777c003e59acc50edd602acc015cc7f602e85f".

  Theorem guard_necessary :
    guard_list_without_arity list_arity_counterexample = true /\
    guard_unpack_list 1 list_arity_counterexample = false /\
    ~ contextual_refinement
        (specialized_unpack_list_without_arity list_arity_counterexample)
        (generic_unpack 1 list_arity_counterexample).
  Proof. exact list_arity_guard_is_necessary. Qed.
End GuardMutation_42843e4c3fc14f945137.

Print Assumptions GuardMutation_42843e4c3fc14f945137.guard_necessary.
