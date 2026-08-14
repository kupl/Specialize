From Stdlib Require Import List String.
From CRIS.cpython_load_global Require Import LoadGlobal.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_5258e386ba1f6d2d51cc.
  Import CPythonLoadGlobal.

  Definition mutation_identity : string := "5258e386ba1f6d2d51cccc5f1d3299cf362f6bc942a798567f7992709e8180aa".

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
End GuardMutation_5258e386ba1f6d2d51cc.

Print Assumptions GuardMutation_5258e386ba1f6d2d51cc.guard_necessary.
