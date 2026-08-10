From Stdlib Require Import List String.
From CRIS.cpython_unpack_tuple Require Import UnpackSequenceTuple.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_cac4f73c9ca34e116642.
  Import CPythonUnpackTuple.

  Definition mutation_identity : string := "cac4f73c9ca34e116642761e6c7c0d0f9c9046fe9d900d0bae4c31f4320d0e84".

  Theorem guard_necessary :
    guard_tuple_weakened 1 subclass_counterexample = true /\
    guard_unpack_tuple 1 subclass_counterexample = false /\
    ~ contextual_refinement
        (specialized_unpack_weakened 1 subclass_counterexample)
        (generic_unpack 1 subclass_counterexample).
  Proof. exact weakened_tuple_guard_is_unsound. Qed.
End GuardMutation_cac4f73c9ca34e116642.

Print Assumptions GuardMutation_cac4f73c9ca34e116642.guard_necessary.
