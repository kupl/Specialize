From Stdlib Require Import List String.
From CRIS.cpython_unpack_tuple Require Import UnpackSequenceTuple.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_b3156785ac10df30c0d6.
  Import CPythonUnpackTuple.

  Definition mutation_identity : string := "b3156785ac10df30c0d6089d6f51ff22fdb76d2bbacd89809ed70f3e630156e5".

  Theorem guard_necessary :
    guard_tuple_weakened 1 subclass_counterexample = true /\
    guard_unpack_tuple 1 subclass_counterexample = false /\
    ~ contextual_refinement
        (specialized_unpack_weakened 1 subclass_counterexample)
        (generic_unpack 1 subclass_counterexample).
  Proof. exact weakened_tuple_guard_is_unsound. Qed.
End GuardMutation_b3156785ac10df30c0d6.

Print Assumptions GuardMutation_b3156785ac10df30c0d6.guard_necessary.
