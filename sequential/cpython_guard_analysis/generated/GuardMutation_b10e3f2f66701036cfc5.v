From Stdlib Require Import List String.
From CRIS.cpython_load_global Require Import LoadGlobal.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_b10e3f2f66701036cfc5.
  Import CPythonLoadGlobal.

  Definition mutation_identity : string := "b10e3f2f66701036cfc5384bd4b73a482dd881c2be396591d99d43d1a1793551".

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
End GuardMutation_b10e3f2f66701036cfc5.

Print Assumptions GuardMutation_b10e3f2f66701036cfc5.guard_necessary.
