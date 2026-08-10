From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallAllocInit.

Open Scope string_scope.

Module GuardMutation_a340e54e63006b4f901c.
  Import CPythonCallAllocInit.

  Definition mutation_identity : string := "a340e54e63006b4f901ca0b9d959f8ce89425f80cfcce2bfcd70a4d32ee6cb9c".

  Theorem guard_necessary : direct_guard_necessary GuardSelfNull.
  Proof. exact self_null_guard_necessary. Qed.
End GuardMutation_a340e54e63006b4f901c.

Print Assumptions GuardMutation_a340e54e63006b4f901c.guard_necessary.
