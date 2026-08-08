From Stdlib Require Import List String.
From CRIS.cpython_load_global Require Import LoadGlobal.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_ba776cb88d86f58dd5d7.
  Import CPythonLoadGlobal.

  Definition mutation_identity : string := "ba776cb88d86f58dd5d7f2139df7801a22c0d1ed0ad9334147415c1d7e1da420".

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
End GuardMutation_ba776cb88d86f58dd5d7.

Print Assumptions GuardMutation_ba776cb88d86f58dd5d7.guard_necessary.
