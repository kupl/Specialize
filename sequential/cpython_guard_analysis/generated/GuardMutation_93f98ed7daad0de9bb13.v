From Stdlib Require Import List String.
From CRIS.cpython_unpack_tuple Require Import UnpackSequenceTuple.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_93f98ed7daad0de9bb13.
  Import CPythonUnpackTuple.

  Definition mutation_identity : string := "93f98ed7daad0de9bb131c8c4d796252733eda4d04f48e4efccae321db0484f3".

  Theorem guard_necessary :
    guard_tuple_weakened 1 subclass_counterexample = true /\
    guard_unpack_tuple 1 subclass_counterexample = false /\
    ~ contextual_refinement
        (specialized_unpack_weakened 1 subclass_counterexample)
        (generic_unpack 1 subclass_counterexample).
  Proof. exact weakened_tuple_guard_is_unsound. Qed.
End GuardMutation_93f98ed7daad0de9bb13.

Print Assumptions GuardMutation_93f98ed7daad0de9bb13.guard_necessary.
