From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallAllocInit.

Open Scope string_scope.

Module GuardMutation_d1479954a8de4deb1c65.
  Import CPythonCallAllocInit.

  Definition mutation_identity : string := "d1479954a8de4deb1c650c5bd072cb88af1f2ca3e44b3218b5a87ca2430a7cf2".

  Theorem guard_necessary : direct_guard_necessary GuardRecursion.
  Proof. exact recursion_guard_necessary. Qed.
End GuardMutation_d1479954a8de4deb1c65.

Print Assumptions GuardMutation_d1479954a8de4deb1c65.guard_necessary.
