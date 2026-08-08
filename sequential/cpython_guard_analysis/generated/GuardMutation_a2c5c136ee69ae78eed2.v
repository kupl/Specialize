From Stdlib Require Import List String.
From CRIS.cpython_load_global Require Import LoadGlobal.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_a2c5c136ee69ae78eed2.
  Import CPythonLoadGlobal.

  Definition mutation_identity : string := "a2c5c136ee69ae78eed2002b02f7566630c4e61d6e29c9c40f127e4c7e206fd0".

  Theorem guard_necessary :
    guard_load_global_weakened RemoveIndexedNonNull LoadBuiltin builtin_null_cache builtin_null_state = true /\
    guard_load_global LoadBuiltin builtin_null_cache builtin_null_state = false /\
    ~ contextual_refinement
        (specialized_load_global_weakened RemoveIndexedNonNull LoadBuiltin builtin_null_cache builtin_null_state)
        (generic_load_global builtin_null_state).
  Proof.
    pose proof builtin_nonnull_guard_is_necessary as
      (_ & Horiginal & Hmutated & Hrefinement).
    repeat split; assumption.
  Qed.
End GuardMutation_a2c5c136ee69ae78eed2.

Print Assumptions GuardMutation_a2c5c136ee69ae78eed2.guard_necessary.
