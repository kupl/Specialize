From Stdlib Require Import List String.
From CRIS.cpython_unpack_tuple Require Import UnpackSequenceTuple.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_f51f4efe5114ede10905.
  Import CPythonUnpackTuple.

  Definition mutation_identity : string := "f51f4efe5114ede1090561a3907fe211e4ab2430b7f893c346962ef8aa01b0f4".

  Theorem guard_necessary :
    guard_two_tuple_weakened two_tuple_subclass_counterexample = true /\
    guard_unpack_two_tuple two_tuple_subclass_counterexample = false /\
    ~ contextual_refinement
        (specialized_unpack_two_tuple_weakened
           two_tuple_subclass_counterexample)
        (generic_unpack 2 two_tuple_subclass_counterexample).
  Proof. exact weakened_two_tuple_guard_is_unsound. Qed.
End GuardMutation_f51f4efe5114ede10905.

Print Assumptions GuardMutation_f51f4efe5114ede10905.guard_necessary.
