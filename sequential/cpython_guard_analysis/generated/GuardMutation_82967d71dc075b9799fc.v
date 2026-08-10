From Stdlib Require Import List String.
From CRIS.cpython_load_global Require Import LoadGlobal.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_82967d71dc075b9799fc.
  Import CPythonLoadGlobal.

  Definition mutation_identity : string := "82967d71dc075b9799fc3a138dde9906feeedd7dc758f7773e3697f3c438e080".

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
End GuardMutation_82967d71dc075b9799fc.

Print Assumptions GuardMutation_82967d71dc075b9799fc.guard_necessary.
