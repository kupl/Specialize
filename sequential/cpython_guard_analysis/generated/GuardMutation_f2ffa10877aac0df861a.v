From Stdlib Require Import List String.
From CRIS.cpython_unpack_tuple Require Import UnpackSequenceTuple.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_f2ffa10877aac0df861a.
  Import CPythonUnpackTuple.

  Definition mutation_identity : string := "f2ffa10877aac0df861ae85148224a26a1b78b6be620d3b2e9a8ec54ddee15a7".

  Theorem guard_necessary :
    guard_tuple_weakened 1 subclass_counterexample = true /\
    guard_unpack_tuple 1 subclass_counterexample = false /\
    ~ contextual_refinement
        (specialized_unpack_weakened 1 subclass_counterexample)
        (generic_unpack 1 subclass_counterexample).
  Proof. exact weakened_tuple_guard_is_unsound. Qed.
End GuardMutation_f2ffa10877aac0df861a.

Print Assumptions GuardMutation_f2ffa10877aac0df861a.guard_necessary.
