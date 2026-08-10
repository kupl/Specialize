From Stdlib Require Import List String.
From CRIS.cpython_load_global Require Import LoadGlobal.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_83c4220394c6999a1190.
  Import CPythonLoadGlobal.

  Definition mutation_identity : string := "83c4220394c6999a11908f3b65001ce2a3a49e2365295a56d388d5ecf19289ea".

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
End GuardMutation_83c4220394c6999a1190.

Print Assumptions GuardMutation_83c4220394c6999a1190.guard_necessary.
