From Stdlib Require Import List String.
From CRIS.cpython_unpack_tuple Require Import UnpackSequenceTuple.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_be582cb7197ae572ce6b.
  Import CPythonUnpackTuple.

  Definition mutation_identity : string := "be582cb7197ae572ce6b2470292dcafb3d635517bb095f86d1e989d2879b76a8".

  Theorem guard_necessary :
    guard_tuple_weakened 1 subclass_counterexample = true /\
    guard_unpack_tuple 1 subclass_counterexample = false /\
    ~ contextual_refinement
        (specialized_unpack_weakened 1 subclass_counterexample)
        (generic_unpack 1 subclass_counterexample).
  Proof. exact weakened_tuple_guard_is_unsound. Qed.
End GuardMutation_be582cb7197ae572ce6b.

Print Assumptions GuardMutation_be582cb7197ae572ce6b.guard_necessary.
