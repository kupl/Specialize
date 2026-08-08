From Stdlib Require Import List String.
From CRIS.cpython_load_global Require Import LoadGlobal.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_e994baa800157fb5ccbf.
  Import CPythonLoadGlobal.

  Definition mutation_identity : string := "e994baa800157fb5ccbf3067306e61aa6dcfd5ee006c833f3c27a23b12e94599".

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
End GuardMutation_e994baa800157fb5ccbf.

Print Assumptions GuardMutation_e994baa800157fb5ccbf.guard_necessary.
