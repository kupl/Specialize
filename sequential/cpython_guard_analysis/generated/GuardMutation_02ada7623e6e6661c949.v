From Stdlib Require Import List String.
From CRIS.cpython_unpack_tuple Require Import UnpackSequenceTuple.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_02ada7623e6e6661c949.
  Import CPythonUnpackTuple.

  Definition mutation_identity : string := "02ada7623e6e6661c949424b3e40bf117f3254f0f4c7ad85e896ded7d95bd90d".

  Theorem guard_necessary :
    guard_tuple_weakened 1 subclass_counterexample = true /\
    guard_unpack_tuple 1 subclass_counterexample = false /\
    ~ contextual_refinement
        (specialized_unpack_weakened 1 subclass_counterexample)
        (generic_unpack 1 subclass_counterexample).
  Proof. exact weakened_tuple_guard_is_unsound. Qed.
End GuardMutation_02ada7623e6e6661c949.

Print Assumptions GuardMutation_02ada7623e6e6661c949.guard_necessary.
