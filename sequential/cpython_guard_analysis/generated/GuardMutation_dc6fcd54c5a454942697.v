From Stdlib Require Import List String.
From CRIS.cpython_unpack_tuple Require Import UnpackSequenceTuple.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_dc6fcd54c5a454942697.
  Import CPythonUnpackTuple.

  Definition mutation_identity : string := "dc6fcd54c5a4549426978bec3dbf14e17c606ebb5dbe1a7121b4838998072618".

  Theorem guard_necessary :
    guard_two_tuple_weakened two_tuple_subclass_counterexample = true /\
    guard_unpack_two_tuple two_tuple_subclass_counterexample = false /\
    ~ contextual_refinement
        (specialized_unpack_two_tuple_weakened
           two_tuple_subclass_counterexample)
        (generic_unpack 2 two_tuple_subclass_counterexample).
  Proof. exact weakened_two_tuple_guard_is_unsound. Qed.
End GuardMutation_dc6fcd54c5a454942697.

Print Assumptions GuardMutation_dc6fcd54c5a454942697.guard_necessary.
