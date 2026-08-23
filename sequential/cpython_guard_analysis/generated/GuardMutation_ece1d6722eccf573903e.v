From Stdlib Require Import List String.
From CRIS.cpython_load_global Require Import LoadGlobal.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_ece1d6722eccf573903e.
  Import CPythonLoadGlobal.

  Definition mutation_identity : string := "ece1d6722eccf573903e5625beeb8b0ce76fb6a5c44d913fd5c20c9c51ae448a".

  Theorem guard_necessary :
    guard_load_global_weakened RemoveBuiltinsExactness LoadBuiltin builtin_builtins_subclass_cache builtin_builtins_subclass_state = true /\
    guard_load_global LoadBuiltin builtin_builtins_subclass_cache builtin_builtins_subclass_state = false /\
    ~ contextual_refinement
        (specialized_load_global_weakened RemoveBuiltinsExactness LoadBuiltin builtin_builtins_subclass_cache builtin_builtins_subclass_state)
        (generic_load_global builtin_builtins_subclass_state).
  Proof.
    pose proof builtin_builtins_exactness_guard_is_necessary as
      (_ & Horiginal & Hmutated & Hrefinement).
    repeat split; assumption.
  Qed.
End GuardMutation_ece1d6722eccf573903e.

Print Assumptions GuardMutation_ece1d6722eccf573903e.guard_necessary.
