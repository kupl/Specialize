From Stdlib Require Import List String.
From CRIS.cpython_load_global Require Import LoadGlobal.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_767bf11a96109b3746f6.
  Import CPythonLoadGlobal.

  Definition mutation_identity : string := "767bf11a96109b3746f61891e6bf88e6efec63164704444d53e706151ca2b0f6".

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
End GuardMutation_767bf11a96109b3746f6.

Print Assumptions GuardMutation_767bf11a96109b3746f6.guard_necessary.
