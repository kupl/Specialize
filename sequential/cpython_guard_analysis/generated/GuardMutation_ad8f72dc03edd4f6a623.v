From Stdlib Require Import List String.
From CRIS.cpython_load_global Require Import LoadGlobal.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_ad8f72dc03edd4f6a623.
  Import CPythonLoadGlobal.

  Definition mutation_identity : string := "ad8f72dc03edd4f6a623243a2625174487ddc3c9ec450da7147d8765106756dd".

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
End GuardMutation_ad8f72dc03edd4f6a623.

Print Assumptions GuardMutation_ad8f72dc03edd4f6a623.guard_necessary.
