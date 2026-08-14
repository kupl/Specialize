From Stdlib Require Import List String.
From CRIS.cpython_unpack_tuple Require Import UnpackSequenceTuple.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_88d2ff3c7dfcbfc8148d.
  Import CPythonUnpackTuple.

  Definition mutation_identity : string := "88d2ff3c7dfcbfc8148d9bb4c9328894ee91926077bf09e3a47631fc9b003445".

  Theorem guard_necessary :
    guard_list_weakened 1 list_subclass_counterexample = true /\
    guard_unpack_list 1 list_subclass_counterexample = false /\
    ~ contextual_refinement
        (specialized_unpack_list_weakened 1 list_subclass_counterexample)
        (generic_unpack 1 list_subclass_counterexample).
  Proof. exact weakened_list_guard_is_unsound. Qed.
End GuardMutation_88d2ff3c7dfcbfc8148d.

Print Assumptions GuardMutation_88d2ff3c7dfcbfc8148d.guard_necessary.
