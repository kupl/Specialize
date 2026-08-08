From Stdlib Require Import List String.
From CRIS.cpython_load_global Require Import LoadGlobal.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_44726e667915909aa309.
  Import CPythonLoadGlobal.

  Definition mutation_identity : string := "44726e667915909aa309e64ca1d4dc1ac5737a31b3a0b0eb15055c685fe8a5f0".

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
End GuardMutation_44726e667915909aa309.

Print Assumptions GuardMutation_44726e667915909aa309.guard_necessary.
