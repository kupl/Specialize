From Stdlib Require Import List String.
From CRIS.cpython_unpack_tuple Require Import UnpackSequenceTuple.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_f998ed946c6195ef5fe2.
  Import CPythonUnpackTuple.

  Definition mutation_identity : string := "f998ed946c6195ef5fe2d6c0e0559e5f95236dba9f2031db26e98ea613bda535".

  Theorem guard_necessary :
    guard_tuple_without_arity two_tuple_arity_counterexample = true /\
    guard_unpack_two_tuple two_tuple_arity_counterexample = false /\
    ~ contextual_refinement
        (specialized_unpack_two_tuple_without_arity
           two_tuple_arity_counterexample)
        (generic_unpack 2 two_tuple_arity_counterexample).
  Proof. exact two_tuple_arity_guard_is_necessary. Qed.
End GuardMutation_f998ed946c6195ef5fe2.

Print Assumptions GuardMutation_f998ed946c6195ef5fe2.guard_necessary.
