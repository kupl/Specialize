From Stdlib Require Import List String.
From CRIS.cpython_load_global Require Import LoadGlobal.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_24cf6b9e0b2f50fac7eb.
  Import CPythonLoadGlobal.

  Definition mutation_identity : string := "24cf6b9e0b2f50fac7ebbba9c9bd45c33f7f9e0d2e384087939104166825bc18".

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
End GuardMutation_24cf6b9e0b2f50fac7eb.

Print Assumptions GuardMutation_24cf6b9e0b2f50fac7eb.guard_necessary.
