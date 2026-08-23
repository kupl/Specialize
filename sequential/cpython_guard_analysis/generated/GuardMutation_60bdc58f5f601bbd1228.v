From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallAllocInit.

Open Scope string_scope.

Module GuardMutation_60bdc58f5f601bbd1228.
  Import CPythonCallAllocInit.

  Definition mutation_identity : string := "60bdc58f5f601bbd1228cb0f471a9c673b6488e8b1e2e77266da01dcd609a02e".

  Theorem guard_necessary : direct_guard_necessary GuardRecursion.
  Proof. exact recursion_guard_necessary. Qed.
End GuardMutation_60bdc58f5f601bbd1228.

Print Assumptions GuardMutation_60bdc58f5f601bbd1228.guard_necessary.
