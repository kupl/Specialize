From Stdlib Require Import List String.
From CRIS.cpython_load_global Require Import LoadGlobal.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_f5c7478ef10052a45f4e.
  Import CPythonLoadGlobal.

  Definition mutation_identity : string := "f5c7478ef10052a45f4e69fb036ce3dc7f20d2284b16e015c857fc729d601342".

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
End GuardMutation_f5c7478ef10052a45f4e.

Print Assumptions GuardMutation_f5c7478ef10052a45f4e.guard_necessary.
