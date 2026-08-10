From Stdlib Require Import List String.
From CRIS.cpython_load_global Require Import LoadGlobal.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_c0e70eeaddf056894970.
  Import CPythonLoadGlobal.

  Definition mutation_identity : string := "c0e70eeaddf05689497063a0a5b664111de7ac3413bad15594d76cea79e1b0ff".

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
End GuardMutation_c0e70eeaddf056894970.

Print Assumptions GuardMutation_c0e70eeaddf056894970.guard_necessary.
