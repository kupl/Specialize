From Stdlib Require Import List String.
From CRIS.cpython_load_global Require Import LoadGlobal.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_bb11109a8caef2151bf8.
  Import CPythonLoadGlobal.

  Definition mutation_identity : string := "bb11109a8caef2151bf8b3b3699282863a96bab4c20b2739b183a0eb53ee8a7c".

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
End GuardMutation_bb11109a8caef2151bf8.

Print Assumptions GuardMutation_bb11109a8caef2151bf8.guard_necessary.
