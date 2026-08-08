From Stdlib Require Import List String.
From CRIS.cpython_load_global Require Import LoadGlobal.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_db59ebd4d905377d6303.
  Import CPythonLoadGlobal.

  Definition mutation_identity : string := "db59ebd4d905377d63033a8c3b5e48f54b4fc3879d6656f553ad1c105dcca7bc".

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
End GuardMutation_db59ebd4d905377d6303.

Print Assumptions GuardMutation_db59ebd4d905377d6303.guard_necessary.
