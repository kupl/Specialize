From Stdlib Require Import List String.
From CRIS.cpython_unpack_tuple Require Import UnpackSequenceTuple.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_63c84761c90a132f49de.
  Import CPythonUnpackTuple.

  Definition mutation_identity : string := "63c84761c90a132f49de2bc1998c18cb1fbd4ffad49c8e428157eab3911086a5".

  Theorem guard_necessary :
    guard_two_tuple_weakened two_tuple_subclass_counterexample = true /\
    guard_unpack_two_tuple two_tuple_subclass_counterexample = false /\
    ~ contextual_refinement
        (specialized_unpack_two_tuple_weakened
           two_tuple_subclass_counterexample)
        (generic_unpack 2 two_tuple_subclass_counterexample).
  Proof. exact weakened_two_tuple_guard_is_unsound. Qed.
End GuardMutation_63c84761c90a132f49de.

Print Assumptions GuardMutation_63c84761c90a132f49de.guard_necessary.
