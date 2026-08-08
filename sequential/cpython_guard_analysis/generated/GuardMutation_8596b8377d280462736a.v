From Stdlib Require Import List String.
From CRIS.cpython_unpack_tuple Require Import UnpackSequenceTuple.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_8596b8377d280462736a.
  Import CPythonUnpackTuple.

  Definition mutation_identity : string := "8596b8377d280462736af01d176018c9d9fab89f9cdb215eb072fae2b638eac3".

  Theorem guard_necessary :
    guard_two_tuple_weakened two_tuple_subclass_counterexample = true /\
    guard_unpack_two_tuple two_tuple_subclass_counterexample = false /\
    ~ contextual_refinement
        (specialized_unpack_two_tuple_weakened
           two_tuple_subclass_counterexample)
        (generic_unpack 2 two_tuple_subclass_counterexample).
  Proof. exact weakened_two_tuple_guard_is_unsound. Qed.
End GuardMutation_8596b8377d280462736a.

Print Assumptions GuardMutation_8596b8377d280462736a.guard_necessary.
