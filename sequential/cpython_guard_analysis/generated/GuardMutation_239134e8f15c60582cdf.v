From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallAllocInit.

Open Scope string_scope.

Module GuardMutation_239134e8f15c60582cdf.
  Import CPythonCallAllocInit.

  Definition mutation_identity : string := "239134e8f15c60582cdf2bc68fdffec60ed849de4eb6a5b197702e01cc2ebd6a".

  Theorem guard_necessary : consuming_guard_necessary GuardSelfNull.
  Proof. exact self_null_guard_necessary_consuming. Qed.
End GuardMutation_239134e8f15c60582cdf.

Print Assumptions GuardMutation_239134e8f15c60582cdf.guard_necessary.
