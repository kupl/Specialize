From Stdlib Require Import List String.
From CRIS.cpython_unpack_tuple Require Import UnpackSequenceTuple.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_4d154cdcf912c33761d4.
  Import CPythonUnpackTuple.

  Definition mutation_identity : string := "4d154cdcf912c33761d425873a072fa81ef590198c5320f24e7261309db2d4ed".

  Theorem guard_necessary :
    guard_tuple_weakened 1 subclass_counterexample = true /\
    guard_unpack_tuple 1 subclass_counterexample = false /\
    ~ contextual_refinement
        (specialized_unpack_weakened 1 subclass_counterexample)
        (generic_unpack 1 subclass_counterexample).
  Proof. exact weakened_tuple_guard_is_unsound. Qed.
End GuardMutation_4d154cdcf912c33761d4.

Print Assumptions GuardMutation_4d154cdcf912c33761d4.guard_necessary.
