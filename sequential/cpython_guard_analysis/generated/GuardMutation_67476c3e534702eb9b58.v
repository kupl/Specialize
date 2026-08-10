From Stdlib Require Import List String.
From CRIS.cpython_unpack_tuple Require Import UnpackSequenceTuple.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_67476c3e534702eb9b58.
  Import CPythonUnpackTuple.

  Definition mutation_identity : string := "67476c3e534702eb9b588b6ceefe1a382b618bba29ee7e7cfa9e3bc9edd2d979".

  Theorem guard_necessary :
    guard_two_tuple_weakened two_tuple_subclass_counterexample = true /\
    guard_unpack_two_tuple two_tuple_subclass_counterexample = false /\
    ~ contextual_refinement
        (specialized_unpack_two_tuple_weakened
           two_tuple_subclass_counterexample)
        (generic_unpack 2 two_tuple_subclass_counterexample).
  Proof. exact weakened_two_tuple_guard_is_unsound. Qed.
End GuardMutation_67476c3e534702eb9b58.

Print Assumptions GuardMutation_67476c3e534702eb9b58.guard_necessary.
