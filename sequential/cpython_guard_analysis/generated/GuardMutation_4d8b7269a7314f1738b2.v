From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallAllocInit.

Open Scope string_scope.

Module GuardMutation_4d8b7269a7314f1738b2.
  Import CPythonCallAllocInit.

  Definition mutation_identity : string := "4d8b7269a7314f1738b2a7e6f8e8cf028a00d101e2be7e7273839dd38f7e9490".

  Theorem guard_necessary : direct_guard_necessary GuardStackSpace.
  Proof. exact stack_space_guard_necessary. Qed.
End GuardMutation_4d8b7269a7314f1738b2.

Print Assumptions GuardMutation_4d8b7269a7314f1738b2.guard_necessary.
