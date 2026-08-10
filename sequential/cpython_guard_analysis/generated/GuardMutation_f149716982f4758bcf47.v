From Stdlib Require Import List String.
From CRIS.cpython_load_global Require Import LoadGlobal.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_f149716982f4758bcf47.
  Import CPythonLoadGlobal.

  Definition mutation_identity : string := "f149716982f4758bcf47af4f2b5cf24ebe1dff716dd20a7dcf4233566431e90c".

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
End GuardMutation_f149716982f4758bcf47.

Print Assumptions GuardMutation_f149716982f4758bcf47.guard_necessary.
