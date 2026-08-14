From Stdlib Require Import List String.
From CRIS.cpython_unpack_tuple Require Import UnpackSequenceTuple.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_6a8377adc5e3783f704f.
  Import CPythonUnpackTuple.

  Definition mutation_identity : string := "6a8377adc5e3783f704ffc9d883822db4235433e82534efc7d29d18ebecd40c9".

  Theorem guard_necessary :
    guard_tuple_weakened 1 subclass_counterexample = true /\
    guard_unpack_tuple 1 subclass_counterexample = false /\
    ~ contextual_refinement
        (specialized_unpack_weakened 1 subclass_counterexample)
        (generic_unpack 1 subclass_counterexample).
  Proof. exact weakened_tuple_guard_is_unsound. Qed.
End GuardMutation_6a8377adc5e3783f704f.

Print Assumptions GuardMutation_6a8377adc5e3783f704f.guard_necessary.
