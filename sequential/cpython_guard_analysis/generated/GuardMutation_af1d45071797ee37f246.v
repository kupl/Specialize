From Stdlib Require Import List String.
From CRIS.cpython_unpack_tuple Require Import UnpackSequenceTuple.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_af1d45071797ee37f246.
  Import CPythonUnpackTuple.

  Definition mutation_identity : string := "af1d45071797ee37f246387ae60d18c87b10f2cc32d370c4c65de98c2cf2fee4".

  Theorem guard_necessary :
    guard_tuple_weakened 1 subclass_counterexample = true /\
    guard_unpack_tuple 1 subclass_counterexample = false /\
    ~ contextual_refinement
        (specialized_unpack_weakened 1 subclass_counterexample)
        (generic_unpack 1 subclass_counterexample).
  Proof. exact weakened_tuple_guard_is_unsound. Qed.
End GuardMutation_af1d45071797ee37f246.

Print Assumptions GuardMutation_af1d45071797ee37f246.guard_necessary.
