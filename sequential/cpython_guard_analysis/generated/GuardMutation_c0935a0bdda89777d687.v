From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallAllocInit.

Open Scope string_scope.

Module GuardMutation_c0935a0bdda89777d687.
  Import CPythonCallAllocInit.

  Definition mutation_identity : string := "c0935a0bdda89777d6873d300fe728fc924d78e477595e7ac5a9a7bfe7f67cf5".

  Theorem guard_necessary : direct_guard_necessary GuardSelfNull.
  Proof. exact self_null_guard_necessary. Qed.
End GuardMutation_c0935a0bdda89777d687.

Print Assumptions GuardMutation_c0935a0bdda89777d687.guard_necessary.
