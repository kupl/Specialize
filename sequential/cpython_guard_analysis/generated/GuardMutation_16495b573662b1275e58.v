From Stdlib Require Import List String.
From CRIS.cpython_unpack_tuple Require Import UnpackSequenceTuple.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_16495b573662b1275e58.
  Import CPythonUnpackTuple.

  Definition mutation_identity : string := "16495b573662b1275e584429edfb771b677f776b44c1b9af1c2b67b572b7890c".

  Theorem guard_necessary :
    guard_list_weakened 1 list_subclass_counterexample = true /\
    guard_unpack_list 1 list_subclass_counterexample = false /\
    ~ contextual_refinement
        (specialized_unpack_list_weakened 1 list_subclass_counterexample)
        (generic_unpack 1 list_subclass_counterexample).
  Proof. exact weakened_list_guard_is_unsound. Qed.
End GuardMutation_16495b573662b1275e58.

Print Assumptions GuardMutation_16495b573662b1275e58.guard_necessary.
