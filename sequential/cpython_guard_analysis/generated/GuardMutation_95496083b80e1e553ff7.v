From Stdlib Require Import List String.
From CRIS.cpython_unpack_tuple Require Import UnpackSequenceTuple.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_95496083b80e1e553ff7.
  Import CPythonUnpackTuple.

  Definition mutation_identity : string := "95496083b80e1e553ff735bcb1eb2c31a4cdf762cf2e29a7158d1bb3ee6a197a".

  Theorem guard_necessary :
    guard_two_tuple_weakened two_tuple_subclass_counterexample = true /\
    guard_unpack_two_tuple two_tuple_subclass_counterexample = false /\
    ~ contextual_refinement
        (specialized_unpack_two_tuple_weakened
           two_tuple_subclass_counterexample)
        (generic_unpack 2 two_tuple_subclass_counterexample).
  Proof. exact weakened_two_tuple_guard_is_unsound. Qed.
End GuardMutation_95496083b80e1e553ff7.

Print Assumptions GuardMutation_95496083b80e1e553ff7.guard_necessary.
