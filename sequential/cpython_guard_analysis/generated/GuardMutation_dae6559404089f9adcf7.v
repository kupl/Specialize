From Stdlib Require Import List String.
From CRIS.cpython_load_global Require Import LoadGlobal.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_dae6559404089f9adcf7.
  Import CPythonLoadGlobal.

  Definition mutation_identity : string := "dae6559404089f9adcf7c5e055d21c30808c75d18ebd48a6d66cb83c589a4dc2".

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
End GuardMutation_dae6559404089f9adcf7.

Print Assumptions GuardMutation_dae6559404089f9adcf7.guard_necessary.
