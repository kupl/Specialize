From Stdlib Require Import List String.
From CRIS.cpython_load_global Require Import LoadGlobal.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_fe8a1f0ad0871d4a797b.
  Import CPythonLoadGlobal.

  Definition mutation_identity : string := "fe8a1f0ad0871d4a797b102f8aa7efa87e7ea676e02b0c068a5533706f4c4caf".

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
End GuardMutation_fe8a1f0ad0871d4a797b.

Print Assumptions GuardMutation_fe8a1f0ad0871d4a797b.guard_necessary.
