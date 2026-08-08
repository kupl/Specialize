From Stdlib Require Import List String.
From CRIS.cpython_load_global Require Import LoadGlobal.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_2ec675df34cfe8f604e6.
  Import CPythonLoadGlobal.

  Definition mutation_identity : string := "2ec675df34cfe8f604e68da65d9a00aafcb3233c83c93d6f65374a6de59b943c".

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
End GuardMutation_2ec675df34cfe8f604e6.

Print Assumptions GuardMutation_2ec675df34cfe8f604e6.guard_necessary.
