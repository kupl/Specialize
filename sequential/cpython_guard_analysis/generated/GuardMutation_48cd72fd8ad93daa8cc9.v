From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallAllocInit.

Open Scope string_scope.

Module GuardMutation_48cd72fd8ad93daa8cc9.
  Import CPythonCallAllocInit.

  Definition mutation_identity : string := "48cd72fd8ad93daa8cc9bffbb910bda9c96d24aacf34e67d68c099ca63792a42".

  Theorem guard_necessary : direct_guard_necessary GuardRecursion.
  Proof. exact recursion_guard_necessary. Qed.
End GuardMutation_48cd72fd8ad93daa8cc9.

Print Assumptions GuardMutation_48cd72fd8ad93daa8cc9.guard_necessary.
