From Stdlib Require Import List String.
From CRIS.cpython_load_global Require Import LoadGlobal.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_95a34a281f922823722c.
  Import CPythonLoadGlobal.

  Definition mutation_identity : string := "95a34a281f922823722c3ed3a216382c7305bf8b94b40a353de487c8472404a9".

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
End GuardMutation_95a34a281f922823722c.

Print Assumptions GuardMutation_95a34a281f922823722c.guard_necessary.
