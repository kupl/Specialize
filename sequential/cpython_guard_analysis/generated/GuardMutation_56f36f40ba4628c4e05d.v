From Stdlib Require Import List String.
From CRIS.cpython_load_global Require Import LoadGlobal.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_56f36f40ba4628c4e05d.
  Import CPythonLoadGlobal.

  Definition mutation_identity : string := "56f36f40ba4628c4e05dcabb09962a7debd5fd8b53e0506cda1fd5bc665fcc96".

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
End GuardMutation_56f36f40ba4628c4e05d.

Print Assumptions GuardMutation_56f36f40ba4628c4e05d.guard_necessary.
