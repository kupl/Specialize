From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallAllocInit.

Open Scope string_scope.

Module GuardMutation_4bfae7069f528960e9b2.
  Import CPythonCallAllocInit.

  Definition mutation_identity : string := "4bfae7069f528960e9b2511497d7a063574d3b926d2f19f355adb099376bbeb0".

  Theorem guard_necessary : direct_guard_necessary GuardRecursion.
  Proof. exact recursion_guard_necessary. Qed.
End GuardMutation_4bfae7069f528960e9b2.

Print Assumptions GuardMutation_4bfae7069f528960e9b2.guard_necessary.
