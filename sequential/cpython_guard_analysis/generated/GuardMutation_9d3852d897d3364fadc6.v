From Stdlib Require Import List String.
From CRIS.cpython_unpack_tuple Require Import UnpackSequenceTuple.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_9d3852d897d3364fadc6.
  Import CPythonUnpackTuple.

  Definition mutation_identity : string := "9d3852d897d3364fadc6af7f81699d615f973674d5791f7256e284a11f6b5e17".

  Theorem guard_necessary :
    guard_tuple_weakened 1 subclass_counterexample = true /\
    guard_unpack_tuple 1 subclass_counterexample = false /\
    ~ contextual_refinement
        (specialized_unpack_weakened 1 subclass_counterexample)
        (generic_unpack 1 subclass_counterexample).
  Proof. exact weakened_tuple_guard_is_unsound. Qed.
End GuardMutation_9d3852d897d3364fadc6.

Print Assumptions GuardMutation_9d3852d897d3364fadc6.guard_necessary.
