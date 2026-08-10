From Stdlib Require Import List String.
From CRIS.cpython_unpack_tuple Require Import UnpackSequenceTuple.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_09918c9df085516fb0a3.
  Import CPythonUnpackTuple.

  Definition mutation_identity : string := "09918c9df085516fb0a35e673274e38dea7f08865bdeaf3b68bdb38c82959e49".

  Theorem guard_necessary :
    guard_tuple_without_arity two_tuple_arity_counterexample = true /\
    guard_unpack_two_tuple two_tuple_arity_counterexample = false /\
    ~ contextual_refinement
        (specialized_unpack_two_tuple_without_arity
           two_tuple_arity_counterexample)
        (generic_unpack 2 two_tuple_arity_counterexample).
  Proof. exact two_tuple_arity_guard_is_necessary. Qed.
End GuardMutation_09918c9df085516fb0a3.

Print Assumptions GuardMutation_09918c9df085516fb0a3.guard_necessary.
