From Stdlib Require Import List String.
From CRIS.cpython_load_global Require Import LoadGlobal.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_36e4a63a646cc365ed69.
  Import CPythonLoadGlobal.

  Definition mutation_identity : string := "36e4a63a646cc365ed692d1d8adc01ba13e1993bf189100b7f6573b4154a19ea".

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
End GuardMutation_36e4a63a646cc365ed69.

Print Assumptions GuardMutation_36e4a63a646cc365ed69.guard_necessary.
