From Stdlib Require Import List String.
From CRIS.cpython_unpack_tuple Require Import UnpackSequenceTuple.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_130373f79045e8f42dd3.
  Import CPythonUnpackTuple.

  Definition mutation_identity : string := "130373f79045e8f42dd3137252c53aa83327a03aaadf06ea4a5a9d8e5c81c20b".

  Theorem guard_necessary :
    guard_tuple_weakened 1 subclass_counterexample = true /\
    guard_unpack_tuple 1 subclass_counterexample = false /\
    ~ contextual_refinement
        (specialized_unpack_weakened 1 subclass_counterexample)
        (generic_unpack 1 subclass_counterexample).
  Proof. exact weakened_tuple_guard_is_unsound. Qed.
End GuardMutation_130373f79045e8f42dd3.

Print Assumptions GuardMutation_130373f79045e8f42dd3.guard_necessary.
