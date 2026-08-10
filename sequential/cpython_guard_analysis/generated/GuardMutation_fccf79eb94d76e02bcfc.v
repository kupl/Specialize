From Stdlib Require Import List String.
From CRIS.cpython_load_global Require Import LoadGlobal.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_fccf79eb94d76e02bcfc.
  Import CPythonLoadGlobal.

  Definition mutation_identity : string := "fccf79eb94d76e02bcfcab8fbc278af6f8d01affc4b20179efbcffa56778e75f".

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
End GuardMutation_fccf79eb94d76e02bcfc.

Print Assumptions GuardMutation_fccf79eb94d76e02bcfc.guard_necessary.
