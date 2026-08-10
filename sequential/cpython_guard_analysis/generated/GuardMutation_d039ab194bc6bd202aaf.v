From Stdlib Require Import List String.
From CRIS.cpython_load_global Require Import LoadGlobal.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_d039ab194bc6bd202aaf.
  Import CPythonLoadGlobal.

  Definition mutation_identity : string := "d039ab194bc6bd202aaf497e9a47189d146fe5de35cfdf8385f5e847dad25299".

  Theorem guard_necessary :
    guard_load_global_weakened RemoveBuiltinsVersion LoadBuiltin builtin_stale_builtins_cache builtin_stale_builtins_state = true /\
    guard_load_global LoadBuiltin builtin_stale_builtins_cache builtin_stale_builtins_state = false /\
    ~ contextual_refinement
        (specialized_load_global_weakened RemoveBuiltinsVersion LoadBuiltin builtin_stale_builtins_cache builtin_stale_builtins_state)
        (generic_load_global builtin_stale_builtins_state).
  Proof.
    pose proof builtin_builtins_version_guard_is_necessary as
      (_ & Horiginal & Hmutated & Hrefinement).
    repeat split; assumption.
  Qed.
End GuardMutation_d039ab194bc6bd202aaf.

Print Assumptions GuardMutation_d039ab194bc6bd202aaf.guard_necessary.
