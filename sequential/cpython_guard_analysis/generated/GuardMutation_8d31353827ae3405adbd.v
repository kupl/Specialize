From Stdlib Require Import List String.
From CRIS.cpython_unpack_tuple Require Import UnpackSequenceTuple.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_8d31353827ae3405adbd.
  Import CPythonUnpackTuple.

  Definition mutation_identity : string := "8d31353827ae3405adbd3d6a92c7546c196d958bcdb2135ba688333c8a845a67".

  Theorem guard_necessary :
    guard_list_weakened 1 list_subclass_counterexample = true /\
    guard_unpack_list 1 list_subclass_counterexample = false /\
    ~ contextual_refinement
        (specialized_unpack_list_weakened 1 list_subclass_counterexample)
        (generic_unpack 1 list_subclass_counterexample).
  Proof. exact weakened_list_guard_is_unsound. Qed.
End GuardMutation_8d31353827ae3405adbd.

Print Assumptions GuardMutation_8d31353827ae3405adbd.guard_necessary.
