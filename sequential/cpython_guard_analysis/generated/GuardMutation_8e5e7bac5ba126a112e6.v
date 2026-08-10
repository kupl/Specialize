From Stdlib Require Import List String.
From CRIS.cpython_unpack_tuple Require Import UnpackSequenceTuple.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_8e5e7bac5ba126a112e6.
  Import CPythonUnpackTuple.

  Definition mutation_identity : string := "8e5e7bac5ba126a112e676108c1c7988bbc6438b6042f15f85791cbbcb37b361".

  Theorem guard_necessary :
    guard_tuple_weakened 1 subclass_counterexample = true /\
    guard_unpack_tuple 1 subclass_counterexample = false /\
    ~ contextual_refinement
        (specialized_unpack_weakened 1 subclass_counterexample)
        (generic_unpack 1 subclass_counterexample).
  Proof. exact weakened_tuple_guard_is_unsound. Qed.
End GuardMutation_8e5e7bac5ba126a112e6.

Print Assumptions GuardMutation_8e5e7bac5ba126a112e6.guard_necessary.
