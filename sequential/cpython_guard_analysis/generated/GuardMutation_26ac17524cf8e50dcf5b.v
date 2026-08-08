From Stdlib Require Import List String.
From CRIS.cpython_unpack_tuple Require Import UnpackSequenceTuple.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_26ac17524cf8e50dcf5b.
  Import CPythonUnpackTuple.

  Definition mutation_identity : string := "26ac17524cf8e50dcf5b5555c481a1f0b7f63117f85c810c1f4b3084b0e465d1".

  Theorem guard_necessary :
    guard_two_tuple_weakened two_tuple_subclass_counterexample = true /\
    guard_unpack_two_tuple two_tuple_subclass_counterexample = false /\
    ~ contextual_refinement
        (specialized_unpack_two_tuple_weakened
           two_tuple_subclass_counterexample)
        (generic_unpack 2 two_tuple_subclass_counterexample).
  Proof. exact weakened_two_tuple_guard_is_unsound. Qed.
End GuardMutation_26ac17524cf8e50dcf5b.

Print Assumptions GuardMutation_26ac17524cf8e50dcf5b.guard_necessary.
