From Stdlib Require Import List String.
From CRIS.cpython_load_global Require Import LoadGlobal.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_939ae2abe5f528c5be41.
  Import CPythonLoadGlobal.

  Definition mutation_identity : string := "939ae2abe5f528c5be41cf5e7d9de750b08dc0a2a6f33190fd1a3d004d539c4a".

  Theorem guard_necessary :
    guard_load_global_weakened RemoveIndexedNonNull LoadModule module_null_cache module_null_state = true /\
    guard_load_global LoadModule module_null_cache module_null_state = false /\
    ~ contextual_refinement
        (specialized_load_global_weakened RemoveIndexedNonNull LoadModule module_null_cache module_null_state)
        (generic_load_global module_null_state).
  Proof.
    pose proof module_nonnull_guard_is_necessary as
      (_ & Horiginal & Hmutated & Hrefinement).
    repeat split; assumption.
  Qed.
End GuardMutation_939ae2abe5f528c5be41.

Print Assumptions GuardMutation_939ae2abe5f528c5be41.guard_necessary.
