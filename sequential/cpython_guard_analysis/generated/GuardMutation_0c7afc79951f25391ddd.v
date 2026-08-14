From Stdlib Require Import List String.
From CRIS.cpython_load_global Require Import LoadGlobal.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_0c7afc79951f25391ddd.
  Import CPythonLoadGlobal.

  Definition mutation_identity : string := "0c7afc79951f25391dddb1148f2e6d80fe137dfdc6d2b8ddc5e276d721edea35".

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
End GuardMutation_0c7afc79951f25391ddd.

Print Assumptions GuardMutation_0c7afc79951f25391ddd.guard_necessary.
