From Stdlib Require Import List String.
From CRIS.cpython_load_global Require Import LoadGlobal.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_be4ca67e8cff0e8137da.
  Import CPythonLoadGlobal.

  Definition mutation_identity : string := "be4ca67e8cff0e8137dad4c65b98170630fd1bbc961d6f5bde323b9e37cc0447".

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
End GuardMutation_be4ca67e8cff0e8137da.

Print Assumptions GuardMutation_be4ca67e8cff0e8137da.guard_necessary.
