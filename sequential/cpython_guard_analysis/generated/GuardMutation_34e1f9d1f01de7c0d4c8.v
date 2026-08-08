From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallAllocInit.

Open Scope string_scope.

Module GuardMutation_34e1f9d1f01de7c0d4c8.
  Import CPythonCallAllocInit.

  Definition mutation_identity : string := "34e1f9d1f01de7c0d4c8894bed8bc543231bdac698e6b61b6fe129dc086ac62c".

  Theorem guard_necessary : direct_guard_necessary GuardSelfNull.
  Proof. exact self_null_guard_necessary. Qed.
End GuardMutation_34e1f9d1f01de7c0d4c8.

Print Assumptions GuardMutation_34e1f9d1f01de7c0d4c8.guard_necessary.
