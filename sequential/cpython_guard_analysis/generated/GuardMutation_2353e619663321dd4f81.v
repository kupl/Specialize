From Stdlib Require Import List String.
From CRIS.cpython_unpack_tuple Require Import UnpackSequenceTuple.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_2353e619663321dd4f81.
  Import CPythonUnpackTuple.

  Definition mutation_identity : string := "2353e619663321dd4f81442b47e08eceabe7fd6fdee8553bb0b2f7c88799e009".

  Theorem guard_necessary :
    guard_two_tuple_weakened two_tuple_subclass_counterexample = true /\
    guard_unpack_two_tuple two_tuple_subclass_counterexample = false /\
    ~ contextual_refinement
        (specialized_unpack_two_tuple_weakened
           two_tuple_subclass_counterexample)
        (generic_unpack 2 two_tuple_subclass_counterexample).
  Proof. exact weakened_two_tuple_guard_is_unsound. Qed.
End GuardMutation_2353e619663321dd4f81.

Print Assumptions GuardMutation_2353e619663321dd4f81.guard_necessary.
