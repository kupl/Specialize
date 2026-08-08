From Stdlib Require Import List String.
From CRIS.cpython_load_global Require Import LoadGlobal.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_c4839dc1b15d6c89e893.
  Import CPythonLoadGlobal.

  Definition mutation_identity : string := "c4839dc1b15d6c89e89314c2fa2cb92ab87c1bd9b847411cf1ee27e9696d2761".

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
End GuardMutation_c4839dc1b15d6c89e893.

Print Assumptions GuardMutation_c4839dc1b15d6c89e893.guard_necessary.
