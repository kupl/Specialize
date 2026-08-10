From Stdlib Require Import List String.
From CRIS.cpython_load_global Require Import LoadGlobal.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_f7f7672adf24ae4c65df.
  Import CPythonLoadGlobal.

  Definition mutation_identity : string := "f7f7672adf24ae4c65df6f24b5ae0b13e6300c6cb017c354b1566e294aa13d29".

  Theorem guard_necessary :
    guard_load_global_weakened RemoveGlobalsVersion LoadModule module_stale_version_cache module_stale_version_state = true /\
    guard_load_global LoadModule module_stale_version_cache module_stale_version_state = false /\
    ~ contextual_refinement
        (specialized_load_global_weakened RemoveGlobalsVersion LoadModule module_stale_version_cache module_stale_version_state)
        (generic_load_global module_stale_version_state).
  Proof.
    pose proof module_version_guard_is_necessary as
      (_ & Horiginal & Hmutated & Hrefinement).
    repeat split; assumption.
  Qed.
End GuardMutation_f7f7672adf24ae4c65df.

Print Assumptions GuardMutation_f7f7672adf24ae4c65df.guard_necessary.
