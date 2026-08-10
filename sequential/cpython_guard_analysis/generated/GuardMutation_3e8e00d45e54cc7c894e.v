From Stdlib Require Import List String.
From CRIS.cpython_load_global Require Import LoadGlobal.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_3e8e00d45e54cc7c894e.
  Import CPythonLoadGlobal.

  Definition mutation_identity : string := "3e8e00d45e54cc7c894ea8026cff2ea2d76ab510aca0fe3a01e70ed4293e28e3".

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
End GuardMutation_3e8e00d45e54cc7c894e.

Print Assumptions GuardMutation_3e8e00d45e54cc7c894e.guard_necessary.
