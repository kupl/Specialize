From Stdlib Require Import List String.
From CRIS.cpython_load_global Require Import LoadGlobal.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_a27bc639600b2dfa8712.
  Import CPythonLoadGlobal.

  Definition mutation_identity : string := "a27bc639600b2dfa8712a48b8cadf6aa497c209d6363e1932239e835cac956ff".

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
End GuardMutation_a27bc639600b2dfa8712.

Print Assumptions GuardMutation_a27bc639600b2dfa8712.guard_necessary.
