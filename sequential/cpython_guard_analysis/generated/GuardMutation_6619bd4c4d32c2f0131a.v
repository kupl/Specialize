From Stdlib Require Import List String.
From CRIS.cpython_unpack_tuple Require Import UnpackSequenceTuple.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_6619bd4c4d32c2f0131a.
  Import CPythonUnpackTuple.

  Definition mutation_identity : string := "6619bd4c4d32c2f0131ad0f1bf3c897e91a565504b51bc50177ca1996d76c82f".

  Theorem guard_necessary :
    guard_two_tuple_weakened two_tuple_subclass_counterexample = true /\
    guard_unpack_two_tuple two_tuple_subclass_counterexample = false /\
    ~ contextual_refinement
        (specialized_unpack_two_tuple_weakened
           two_tuple_subclass_counterexample)
        (generic_unpack 2 two_tuple_subclass_counterexample).
  Proof. exact weakened_two_tuple_guard_is_unsound. Qed.
End GuardMutation_6619bd4c4d32c2f0131a.

Print Assumptions GuardMutation_6619bd4c4d32c2f0131a.guard_necessary.
