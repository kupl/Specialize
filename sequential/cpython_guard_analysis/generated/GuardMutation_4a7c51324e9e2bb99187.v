From Stdlib Require Import List String.
From CRIS.cpython_unpack_tuple Require Import UnpackSequenceTuple.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_4a7c51324e9e2bb99187.
  Import CPythonUnpackTuple.

  Definition mutation_identity : string := "4a7c51324e9e2bb99187e8b34043705f7cc1e649132a9293d13f8682de82c96d".

  Theorem guard_necessary :
    guard_tuple_weakened 1 subclass_counterexample = true /\
    guard_unpack_tuple 1 subclass_counterexample = false /\
    ~ contextual_refinement
        (specialized_unpack_weakened 1 subclass_counterexample)
        (generic_unpack 1 subclass_counterexample).
  Proof. exact weakened_tuple_guard_is_unsound. Qed.
End GuardMutation_4a7c51324e9e2bb99187.

Print Assumptions GuardMutation_4a7c51324e9e2bb99187.guard_necessary.
