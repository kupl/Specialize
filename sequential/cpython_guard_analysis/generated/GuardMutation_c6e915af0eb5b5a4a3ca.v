From Stdlib Require Import List String.
From CRIS.cpython_load_global Require Import LoadGlobal.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_c6e915af0eb5b5a4a3ca.
  Import CPythonLoadGlobal.

  Definition mutation_identity : string := "c6e915af0eb5b5a4a3ca4dd6dc96b61a9ca7eaf24df0f14524ccdbbbc493cd62".

  Theorem guard_necessary :
    guard_load_global_weakened RemoveGlobalsVersion LoadBuiltin builtin_stale_globals_cache builtin_stale_globals_state = true /\
    guard_load_global LoadBuiltin builtin_stale_globals_cache builtin_stale_globals_state = false /\
    ~ contextual_refinement
        (specialized_load_global_weakened RemoveGlobalsVersion LoadBuiltin builtin_stale_globals_cache builtin_stale_globals_state)
        (generic_load_global builtin_stale_globals_state).
  Proof.
    pose proof builtin_globals_version_guard_is_necessary as
      (_ & Horiginal & Hmutated & Hrefinement).
    repeat split; assumption.
  Qed.
End GuardMutation_c6e915af0eb5b5a4a3ca.

Print Assumptions GuardMutation_c6e915af0eb5b5a4a3ca.guard_necessary.
